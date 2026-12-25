"""AI word sync helper for Upgraded Lyrics.

Listens to one full play of a song (Spotify's sound only, kept in memory, never saved),
times each word with HyperSync, and stores only the timings. The extension can also send a song's
sound itself (/align), which needs no play.
Self-check: python helper.py --test
"""
import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

PORT = 4877
ORIGIN = "https://xpui.app.spotify.com"  # only Spotify's own page may use the helper
HOME = Path(os.environ["LOCALAPPDATA"]) / "UpgradedLyrics" / "ai"
RATE = 48000
MAX_SEC = 600  # shortcut: longer songs may not fit in 12 GB of video memory; split them if ever needed


class Failed(Exception):
    """The message is shown to the user in Quick settings."""


class Job:
    def __init__(self, uri, title):
        self.uri, self.title = uri, title
        self.lines = None
        self.cancelled = False
        self.state = "waiting"
        self.error = ""


lock = threading.Lock()
align_lock = threading.Lock()  # one song at a time on the graphics card
job = None  # the latest job


def song_file(uri):
    return HOME / "songs" / (hashlib.sha1(uri.encode()).hexdigest() + ".json")


# ---- recording ----
def load_recorder():
    """Slow the first time (10 s or more), so it runs at startup: a song's start would be missed otherwise."""
    import numpy, proctap, psutil, winrt.windows.foundation.collections, winrt.windows.media.control  # noqa: F401


def spotify_pid():
    import psutil
    found = {p.pid: p for p in psutil.process_iter(["name", "ppid", "create_time"]) if (p.info["name"] or "").lower() == "spotify.exe"}
    roots = [p for p in found.values() if p.info["ppid"] not in found]
    if not roots:
        raise Failed("Spotify isn't running.")
    return max(roots, key=lambda p: p.info["create_time"]).pid


async def playback(manager):
    """(title, playing, position, length) of Spotify, or None."""
    s = next((s for s in manager.get_sessions() if "spotify" in s.source_app_user_model_id.lower()), None)
    if not s:
        return None
    try:
        t = s.get_timeline_properties()
        title = (await s.try_get_media_properties_async()).title
        playing = int(s.get_playback_info().playback_status) == 4
    except OSError:  # Spotify is switching songs
        return None
    pos = t.position.total_seconds() + (time.time() - t.last_updated_time.timestamp() if playing else 0)
    return title.casefold().strip(), playing, pos, t.end_time.total_seconds()


async def record(j):
    """Stereo float32 audio of one full play, starting at 0:00. None if cancelled."""
    import numpy as np
    from proctap import ProcessAudioCapture
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

    manager = await Manager.request_async()
    chunks, stamps = [], []

    def on_audio(data, _frames):
        chunks.append(data)
        stamps.append(time.time())

    capture = ProcessAudioCapture(spotify_pid(), on_data=on_audio)
    capture.start()
    zeros = []  # when 0:00 of the song was, by the clock; constant unless paused or moved
    armed = time.time()
    pos = length = 0
    title = j.title.casefold().strip()
    try:
        while not j.cancelled:
            await asyncio.sleep(0.4)
            p = await playback(manager)
            if not zeros:
                if p and p[0] == title and p[1] and p[2] < 7:
                    zeros.append(time.time() - p[2])
                    j.state = "recording"
                elif time.time() - armed > 12:
                    raise Failed("The song didn't start from the beginning.")
                continue
            if not p:
                continue
            if p[0] != title:
                break  # next song
            if not p[1]:
                if length and pos > length - 3:
                    break  # stopped at the end
                raise Failed("The song was paused. AI sync needs one full play.")
            pos, length = p[2], p[3]
            zero = time.time() - pos
            if abs(zero - zeros[0]) > 1.5:
                if pos > 7:
                    raise Failed("The song was moved. AI sync needs one full play.")
                zeros = []  # started over
                armed = time.time()
                continue
            zeros.append(zero)
            if length > MAX_SEC:
                raise Failed("Songs over 10 minutes are too long for AI sync.")
            if length and pos > length - 1:
                break
    finally:
        capture.stop()
    if j.cancelled:
        return None
    if not length or pos < length - 5:
        raise Failed("The song was skipped. AI sync needs one full play.")
    if not chunks:
        raise Failed("No sound came from Spotify.")
    audio = np.frombuffer(b"".join(chunks), np.float32).reshape(-1, 2)
    seconds = len(audio) / RATE
    if abs((stamps[-1] - stamps[0]) - seconds) > 0.5:
        raise Failed("The recording had gaps. Play the song again.")
    # Move the start to 0:00 of the song.
    lead = (stamps[-1] - seconds) - float(np.median(zeros))
    if lead < 0:
        audio = audio[int(-lead * RATE):]
    else:
        audio = np.vstack([np.zeros((int(lead * RATE), 2), np.float32), audio])
    if float(np.sqrt((audio ** 2).mean())) < 1e-4:
        raise Failed("Spotify was muted.")
    return audio


# ---- alignment ----
# U+0900 to U+0972 in Latin letters; the extension has the same list
DEVANAGARI = (",n,n,,a,a,a,i,i,u,u,ri,l,e,e,e,ai,o,o,o,au,k,kh,g,gh,ng,ch,chh,j,jh,ny,t,th,d,dh,n,t,th,d,dh,n,n,p,ph,b,bh,m,y,r,r,l,l,l,v,sh,sh,s,h,"
              "e,o,,,a,i,i,u,u,ri,ri,e,e,e,ai,o,o,o,au,,e,au,om,,,,,e,u,u,k,kh,g,z,d,dh,f,y,ri,l,l,l,।,॥,0,1,2,3,4,5,6,7,8,9,,,a").split(",")


def latin(text):
    """text with its Devanagari in Latin letters, because HyperSync can't read Devanagari,
    and for each character of that its place in text."""
    # A consonant ends in "a" before another letter, or as a word of its own.
    own_a = {m.end() - 1 for m in re.finditer("[\u0915-\u0939\u0958-\u095f]\u093c?(?:(?=[\u0900-\u0939\u0958-\u0963])|(?<![\u0900-\u0963].)(?![\u0900-\u0963]))", text)}
    new, places = "", []
    for i, c in enumerate(text):
        if "\u0900" <= c <= "\u0972":
            c = DEVANAGARI[ord(c) - 0x900] + "a" * (i in own_a)
        elif c in "\u200c\u200d":  # joiners inside a word
            c = ""
        new += c
        places += [i] * len(c)
    return new, places + [len(text)]


def timed_lines(lines, aligned):
    """Lyric lines plus HyperSync's lines -> the extension's line format (times in ms)."""
    if len(lines) != len(aligned):
        raise Failed("The AI returned a different number of lines.")
    words = [w for l in aligned for w in l["words"]]
    if not words or sum(w["skipped"] for w in words) > 0.3 * len(words):
        raise Failed("The sound didn't match these lyrics.")
    # Words the AI could not hear sit between their neighbours.
    known = [i for i, w in enumerate(words) if not w["skipped"]]
    for i, w in enumerate(words):
        if w["skipped"]:
            before = max((k for k in known if k < i), default=None)
            after = min((k for k in known if k > i), default=None)
            a = words[before]["end"] if before is not None else max(0, words[after]["start"] - 0.3)
            b = max(a, words[after]["start"]) if after is not None else a + 0.3
            first = before + 1 if before is not None else 0
            count = (after if after is not None else len(words)) - first
            w["start"] = a + (b - a) * (i - first) / count
            w["end"] = a + (b - a) * (i - first + 1) / count
    out = []
    for line, al in zip(lines, aligned):
        text, at, shown = line["text"], 0, []
        sent, places = latin(text)
        for w in al["words"]:
            found = sent.find(w["text"], at)
            shown_text = w["text"]
            if found >= 0:
                # The AI leaves out punctuation; it stays with the word it touches.
                begin, at = at, found + len(w["text"])
                while at < len(sent) and not sent[at].isspace() and not sent[at].isalnum():
                    at += 1
                before = sent[begin:found].split()
                keep = before[-1] if before and not sent[found - 1].isspace() and not any(c.isalnum() for c in before[-1]) else ""
                shown_text = text[places[found - len(keep)]:places[at]]
            start = round(w["start"] * 1000)
            shown.append({
                "text": shown_text,
                "startTimeMs": start,
                "endTimeMs": max(start + 1, round(w["end"] * 1000)),
                "isPartOfWord": found >= 0 and at < len(sent) and not sent[at].isspace(),
            })
        if not shown:
            continue
        shown[-1]["isPartOfWord"] = False
        part = {"startTimeMs": shown[0]["startTimeMs"], "endTimeMs": max(w["endTimeMs"] for w in shown), "words": shown}
        if line.get("bg") and out:
            out[-1]["bg"] = part
        else:
            out.append({**part, "text": text, "singer": line.get("singer") or 0})
    return out


def align_child():
    """Runs in its own process, so video memory is free again afterwards. Audio comes in on stdin."""
    real_out, sys.stdout = sys.stdout, sys.stderr
    import numpy as np
    import torch
    import torchaudio
    from hypersync import HyperSync, api

    texts = json.loads(sys.stdin.buffer.readline())
    audio = np.frombuffer(sys.stdin.buffer.read(), np.float32).reshape(-1, 2).T.copy()
    if not torch.cuda.is_available():
        raise SystemExit("no NVIDIA graphics card")
    wav = torchaudio.functional.resample(torch.from_numpy(audio), RATE, 24000)
    api.load_audio_24k = lambda _path, stereo=True: wav if stereo else wav.mean(0)  # memory, not a file
    result = HyperSync.from_pretrained(str(HOME / "model")).align("song", texts)
    real_out.write(json.dumps(result.lines))
    real_out.flush()


def align(lines, audio):
    data = json.dumps([latin(l["text"])[0] for l in lines]).encode() + b"\n" + audio.tobytes()
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONUTF8": "1"}
    with align_lock:
        try:
            r = subprocess.run([sys.executable, __file__, "--align"], input=data, capture_output=True, timeout=300, env=env,
                               creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        except subprocess.TimeoutExpired:
            raise Failed("The AI took too long.")
    if r.returncode:
        detail = r.stderr.decode("utf8", "replace")
        print(f"AI process exit code {r.returncode:#x}\n{detail[-3000:]}", flush=True)
        raise Failed("Not enough video memory. Close other apps and play it again." if "out of memory" in detail.lower()
                     else "The AI model failed. Details are in helper.log, in %LOCALAPPDATA%\\UpgradedLyrics\\ai.")
    return timed_lines(lines, json.loads(r.stdout))


def run(j):
    try:
        audio = asyncio.run(record(j))
        until = time.time() + 60  # slow lyric sources
        while audio is not None and j.lines is None and not j.cancelled and time.time() < until:
            time.sleep(0.5)
        if audio is None or j.cancelled or not j.lines:
            j.state = "idle"
            return
        j.state = "aligning"
        lines = align(j.lines, audio)
        target = song_file(j.uri)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps({"uri": j.uri, "title": j.title, "lines": lines}), encoding="utf8")
        temp.replace(target)
        j.state = "done"
    except Failed as e:
        j.state, j.error = "failed", str(e)
    except Exception as e:
        j.state, j.error = "failed", "Unexpected error. Details are in helper.log, in %LOCALAPPDATA%\\UpgradedLyrics\\ai."
        print(repr(e), flush=True)
    finally:
        print(f"{j.title}: {j.state} {j.error}", flush=True)


def align_sent(raw):
    """One line of JSON ({"lines": [...]}), then the song as 48 kHz stereo 16-bit samples."""
    import numpy as np
    head, _, sound = raw.partition(b"\n")
    lines = clean_lines(json.loads(head).get("lines") or [])
    if not lines or not sound or len(sound) % 4:
        raise ValueError("no lyrics or sound")
    try:
        return {"lines": align(lines, np.frombuffer(sound, "<i2").astype(np.float32) / 32768)}
    except Failed as e:
        print(f"Sent song: failed {e}", flush=True)
        return {"error": str(e)}


# ---- finding the song on YouTube Music ----
VERSIONS = re.compile(r"\b(remix|mix|live|cover|karaoke|instrumental|sped|slowed|nightcore|reverb|8d|acoustic|reaction|demo)\b", re.I)


def pick_video(rows, title, artists, seconds):
    """Id of the first (id, title, artists, seconds) row that is the same recording, or None."""
    key = lambda s: "".join(c for c in s.casefold() if c.isalnum())
    versions = lambda s: {v.lower() for v in VERSIONS.findall(s)}
    plain = key(re.sub(r"\s*[(\[].*?[)\]]|\s+-\s.*$", "", title)) or key(title)
    singers = [k for k in map(key, artists.split(",")) if k]
    return next((r[0] for r in rows if abs(r[3] - seconds) <= 2 and plain in key(r[1]) and versions(r[1]) == versions(title)
                 and any(k in key(r[1] + r[2]) for k in singers)), None)


def song_rows(o):
    """(id, title, artists, seconds) of every song in YouTube Music's answer."""
    item = o.get("musicResponsiveListItemRenderer") if isinstance(o, dict) else None
    if item:
        title, about = ("".join(r["text"] for r in c["musicResponsiveListItemFlexColumnRenderer"]["text"].get("runs", []))
                        for c in item["flexColumns"][:2])
        about = about.split(" • ")  # artists, album, length
        if "playlistItemData" in item and re.fullmatch(r"(\d+:)?\d+:\d\d", about[-1]):
            seconds = sum(int(n) * 60 ** i for i, n in enumerate(reversed(about[-1].split(":"))))
            yield item["playlistItemData"]["videoId"], title, about[0], seconds
    elif isinstance(o, (dict, list)):
        for v in o.values() if isinstance(o, dict) else o:
            yield from song_rows(v)


def find_video(body):
    title, artists = (" ".join(str(body.get(k) or "").split())[:200] for k in ("title", "artists"))
    seconds = float(body.get("seconds") or 0)
    if not title or not artists or not seconds:
        return {}
    ask = {"context": {"client": {"clientName": "WEB_REMIX", "clientVersion": time.strftime("1.%Y%m%d.01.00"), "hl": "en"}},
           "query": f"{artists.split(',')[0]} {title}", "params": "EgWKAQIIAWoKEAkQBRAKEAMQBA=="}  # params: songs only
    try:
        with urlopen(Request("https://music.youtube.com/youtubei/v1/search?prettyPrint=false", json.dumps(ask).encode(),
                             {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}), timeout=15) as reply:
            return {"videoId": pick_video(song_rows(json.load(reply)), title, artists, seconds)}
    except (OSError, LookupError, TypeError, ValueError) as e:  # offline, or YouTube changed its answer
        print(f"YouTube Music search failed: {e!r}", flush=True)
        return {}


# ---- requests from the extension ----
def clean_lines(raw):
    lines = []
    for l in raw[:1000]:
        text = " ".join(str(l.get("text") or "").split())[:500]
        if any(c.isalnum() for c in text):
            lines.append({"text": text, "singer": int(l.get("singer") or 0), "bg": bool(l.get("bg"))})
    return lines


def handle(path, query, body):
    global job
    uri = str((body or {}).get("uri") or query.get("uri", [""])[0])[:500]
    with lock:
        current = job if job and job.uri == uri else None
        if path == "/status":
            return {"state": job.state, "error": job.error, "title": job.title, "uri": job.uri} if job else {"state": "idle"}
        if not uri:
            return {"error": "no uri"}
        if path == "/song":
            f = song_file(uri)
            return json.loads(f.read_text(encoding="utf8")) if f.exists() else {}
        if body is None:
            return {"error": "unknown request"}
        if path == "/record":
            if song_file(uri).exists():
                return {"saved": True}
            if job and job.state in ("waiting", "recording"):
                job.cancelled = True
            job = Job(uri, str(body.get("title") or "")[:500])
            threading.Thread(target=run, args=(job,), daemon=True).start()
        elif path == "/lines":
            if current:
                current.lines = clean_lines(body.get("lines") or [])
        elif path == "/cancel":
            if current:
                current.cancelled = True
        elif path == "/delete":
            song_file(uri).unlink(missing_ok=True)
        else:
            return {"error": "unknown request"}
        return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data=None):
        out = json.dumps(data).encode() if data is not None else b""
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", ORIGIN)
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def serve(self):
        # Other websites must not be able to start a recording or read the results.
        if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"127.0.0.1:{PORT}":
            return self.reply(403, {"error": "not allowed"})
        if self.command == "OPTIONS":
            return self.reply(204)
        url = urlparse(self.path)
        try:
            body = None
            if self.command == "POST":
                size = int(self.headers.get("Content-Length") or 0)
                if size > (1_000_000 + MAX_SEC * RATE * 4 if url.path == "/align" else 1_000_000):
                    return self.reply(413, {"error": "too large"})
                if url.path == "/align":
                    return self.reply(200, align_sent(self.rfile.read(size)))
                body = json.loads(self.rfile.read(size))
                if url.path == "/find":
                    return self.reply(200, find_video(body))
            self.reply(200, handle(url.path, parse_qs(url.query), body))
        except (ValueError, TypeError, AttributeError):
            self.reply(400, {"error": "bad request"})

    do_GET = do_POST = do_OPTIONS = serve

    def log_message(self, *_):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows, True would let two helpers share the port


def self_test():
    w = lambda t, s=0.0, e=0.0, skip=False: {"text": t, "start": s, "end": e, "skipped": skip}
    got = timed_lines(
        [{"text": "one two-three", "singer": 2}, {"text": "echo", "bg": True}, {"text": "four five six seven"}],
        [{"words": [w("one", 1, 2), w("two-", 2, 3), w("three", 3, 4)]}, {"words": [w("echo", 4, 5)]},
         {"words": [w("four", 5, 6), w("five", skip=True), w("six", skip=True), w("seven", 8, 9)]}])
    assert [x["isPartOfWord"] for x in got[0]["words"]] == [False, True, False]
    marks = timed_lines([{"text": 'Oh, (my "love"), two-three'}],
                        [{"words": [w(t, i, i + 1) for i, t in enumerate(["Oh", "my", "love", "two", "three"])]}])[0]["words"]
    assert [(x["text"], x["isPartOfWord"]) for x in marks] == [
        ("Oh,", False), ("(my", False), ('"love"),', False), ("two-", True), ("three", False)], marks
    hindi = 'ज़िंदगी, (क्या "मैं") अ\u200d\u0945प है। न जनम ॐ १२ ok'
    assert latin(hindi)[0] == 'jindagi, (kya "main") aep hai। na janam om 12 ok', latin(hindi)
    assert all(latin(chr(c))[0].isascii() for c in range(0x900, 0x973) if c not in (0x964, 0x965)) and len(DEVANAGARI) == 0x73
    words = timed_lines([{"text": hindi}], [{"words": [w(t, i, i + 1) for i, t in enumerate("jindagi kya main aep hai na janam om 12 ok".split())]}])[0]["words"]
    assert [x["text"] for x in words] == hindi.split() and not any(x["isPartOfWord"] for x in words), words
    assert got[0]["bg"]["startTimeMs"] == 4000 and got[0]["singer"] == 2 and len(got) == 2
    assert [x["startTimeMs"] for x in got[1]["words"]] == [5000, 6000, 7000, 8000]
    try:
        timed_lines([{"text": "a b"}], [{"words": [w("a", 1, 2), w("b", skip=True)]}])
        raise AssertionError("mismatch was accepted")
    except Failed:
        pass
    assert clean_lines([{"text": " ♪ "}, {"text": "a  b", "singer": None}]) == [{"text": "a b", "singer": 0, "bg": False}]
    for bad in (b"", b'{"lines": [{"text": "a"}]}\n', b'{"lines": []}\n1234', b'{"lines": [{"text": "a"}]}\n123'):
        try:
            align_sent(bad)
            raise AssertionError("bad request was accepted")
        except ValueError:
            pass
    column = lambda t: {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": t}]}}}
    item = lambda i, *t: {"musicResponsiveListItemRenderer": {"playlistItemData": {"videoId": i}, "flexColumns": [*map(column, t)]}}
    rows = [*song_rows({"a": [item("remix", "Song (X Remix)", "Ann • Album • 3:20"), item("long", "Song", "Ann • Album • 4:20"),
                              {"b": item("other", "Song", "Bob • Album • 3:20")}, item("none", "Song", "Ann • Album"),
                              item("right", "Song (feat. Cy)", "Ann & Cy • Album • 3:21"), item("hour", "Song", "Ann • Album • 1:00:05")]})]
    assert [(r[0], r[3]) for r in rows] == [("remix", 200), ("long", 260), ("other", 200), ("right", 201), ("hour", 3605)]
    assert pick_video(rows, "Song", "Ann", 200) == "right"
    assert pick_video(rows, "Song - X Remix", "Ann", 200) == "remix"
    assert pick_video(rows[:3], "Song", "Ann", 200) is None
    print("ok")


if __name__ == "__main__":
    if "--align" in sys.argv:
        align_child()
    elif "--test" in sys.argv:
        self_test()
    else:
        server = Server(("127.0.0.1", PORT), Handler)  # first, so a second copy stops here and leaves the log alone
        if sys.stdout is None:  # pythonw has no window
            sys.stdout = sys.stderr = open(HOME / "helper.log", "w", encoding="utf8", buffering=1)
        print("Starting...", flush=True)
        load_recorder()
        print(f"AI sync helper is running on 127.0.0.1:{PORT}.", flush=True)
        server.serve_forever()
