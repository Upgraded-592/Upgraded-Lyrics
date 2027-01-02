# 🎵 Upgraded Lyrics

**Upgrade your lyrics experience.**

Upgraded Lyrics is a Spotify lyrics extension designed to improve the way lyrics are displayed, synchronized, and experienced.

Built to make lyrics more accessible, customizable, and enjoyable.

---

## ✨ Features

- 🎤 **Synchronized Lyrics** – Follow along with lyrics as the song plays.
- ⚡ **Smooth Synchronization** – Smooth playback tracking for a better reading experience.
- 🎨 **Customizable Experience** – Designed with flexibility and personalization in mind.
- 🌈 **Themes** – Song colours (taken from the cover), Glass, Electro, Hydro, Pyro, V01D and Earth, in **Settings > Quick settings**. Each one has its own background and its own buttons, sliders and font.
- 🎨 **Theme creator** – Mix any background, interface, colours and font, save as many themes as you like, and share them as a code. In **Settings > Appearance > Theme creator**.
- 🤖 **AI Sync (optional)** – Ask AI to time every word when a song has no word sync. Off by default.
- 🌐 **Many Lyrics Sources** – Checks over a dozen sources at once and shows the best-timed result. No API key needed.
- 🥁 **Your own beats (`.tbml`)** – Add a file with a song's beats, and the dots, the background and the animated themes follow it.
- 🎵 **Spotify Integration** – Works within the Spotify desktop experience through Spicetify.
- 🛠️ **Actively Developed** – Improvements, fixes, and new features as development continues.

---

## 📦 Installation

### Requirements

- Spotify Desktop
- [Spicetify](https://spicetify.app/)
- A compatible version of Upgraded Lyrics

### Marketplace

Open the [Spicetify Marketplace](https://github.com/spicetify/marketplace), search for **Upgraded Lyrics** under Extensions and click install.

### Manual setup

1. Install Spicetify.
2. Download or clone this repository.
3. Copy the [upgraded-lyrics](upgraded-lyrics.js) file
4. Paste into your Spicetify extensions folder (most of the time its `%LOCALAPPDATA%\spicetify\Extensions` but make sure you double check because it can also be `%APPDATA%\spicetify\Extensions`)
5. Apply your Spicetify configuration `spicetify config extensions upgraded-lyrics.js`.
6. Apply Spicetify `spicetify apply`

---

## 🧰 Technologies

- JavaScript
- Spicetify API
- Spotify Platform APIs

---

## 📟 Requirements

- Spotify
- Spicetify
- Optional: a Spicy Lyrics API key, which adds Spicy Lyrics as one more source. Paste it in **Settings > Lyrics sources > Spicy Lyrics API** (it is only sent to Spicy Lyrics, DO NOT SHARE THIS KEY ON THE INTERNET)

---

## 🤖 AI Sync

Both controls are in **Settings > Quick settings**:

- **AI sync** – Only for songs where no source has word timing. Off by default.
- **Sync this song with AI** – Times the current song, even if it already has word sync.

AI timing is never shown unless you use one of these. It is made by [lrc.red](https://lrc.red), so there is nothing to install. It only works for songs in their catalogue and while their AI is available. lrc.red may keep the result for others to use.

### With Composer Bridge (no graphics card needed)

When lrc.red can't time a song, **Sync this song with AI** can do it inside Spotify, using [Composer](https://github.com/better-lyrics/composer)'s auto-align:

1. Install [Composer Bridge](https://github.com/better-lyrics/composer-bridge) and keep it running.
2. In its networking settings, add `https://xpui.app.spotify.com` to the allowed origins, then restart it. Every Spicetify extension you use can then reach Bridge.
3. Open **Settings > Quick settings**, and press **Sync** next to **Sync this song with AI**. The video comes from Unison if it knows the song, otherwise from a YouTube Music search by the helper below. Without either, paste the song's YouTube or YouTube Music link in the box first. A pasted link always wins. If a video is more than 3 seconds longer or shorter than the song, you get a warning first and can use it anyway.

It takes about 2 to 3 minutes, and you can keep listening. With an NVIDIA graphics card, add the helper below: it then uses CUDA and takes about 30 seconds. The first time also downloads a 420 MB model from [Hugging Face](https://huggingface.co/Upgraded592/upgraded-lyrics-aligner). The song needs lyrics with line timing; with the helper, any lyrics will do. Wrong lyrics are not noticed, so check them first. Bridge downloads the audio from YouTube, which YouTube's terms don't allow; whether to use it is up to you.

### With an NVIDIA graphics card (Windows)

A small helper on your own PC makes AI sync faster and finds the song's video for you. It needs about 6 GB of disk space, and about 4.6 GB of video memory while timing. Open PowerShell and paste:

```powershell
irm https://raw.githubusercontent.com/Upgraded-592/Upgraded-Lyrics/main/AiSync/setup.ps1 | iex
```

This downloads about 5 GB once. The helper then runs in the background and starts with Windows. Paste the same line again to update it. To stop it from starting, turn off **Upgraded Lyrics AI sync** in Task Manager > Startup apps. To remove it, end it in Task Manager (`pythonw.exe`) and delete `%LOCALAPPDATA%\UpgradedLyrics` and its shortcut in `shell:startup`.

**Sync this song with AI** also needs Composer Bridge (above) when lrc.red can't time a song.

**Sync this song with AI** never needs a full play. Only the automatic **AI sync** switch does: while a song without word timing plays with the lyrics open, the helper listens to it, and the word timing shows from the next play. Pausing, skipping or moving the song cancels it. Only Spotify's sound is heard, it stays in memory, and only the timings are saved.

It uses [HyperSync](https://github.com/HyperAGILab/HyperSync), whose model is for non-commercial use only (CC BY-NC-SA 4.0).

---

## 🥁 Your own beats (`.tbml`)

TBML (Timed Beats Markup Language) is an XML file with the beats of one song. When a song has one, the dots, the background and the animated themes follow it instead of Spotify's loudness data.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<tbml version="1.0">
  <body dur="3:05.200">
    <beat begin="0:42.100" end="0:42.560" strength="0.85"/>
    <beat begin="0:42.560" end="0:43.020" strength="1" drop="true"/>
  </body>
</tbml>
```

| Attribute | Meaning |
| --- | --- |
| `begin`, `end` | When the beat hits and when it has faded out. Same time formats as TTML: `0:42.100`, `42.1s` or `42100ms` |
| `strength` | How hard it hits, from 0 to 1 |
| `drop` | `true` if the beat is part of a beat drop: it then hits 1.5 times harder. Leave it out otherwise |

`dur`, the song's length, is optional and not used yet.

Under **Edit song**:

- **Save TBML** makes a file from Spotify's own beats, to use as it is or correct by hand. Spotify doesn't mark drops, so those are estimated from jumps in loudness: check them. Songs Spotify has no analysis for can't be saved.
- **Add TBML** uses a file for the current song, and **Remove TBML** goes back to Spotify's loudness data.

The Sync sliders move the lyrics, not the beats in a file.

### TBML Composer

An editor for `.tbml` files. **[Open it in your browser](https://upgraded-592.github.io/Upgraded-Lyrics/TbmlComposer/)**, nothing to install. Your audio and beats stay on your computer.

1. **Import**: add the song's audio, and the file from **Save TBML** if you have one.
2. **Sync**: press Space on every beat while the song plays. The strength comes from the music.
3. **Timeline**: drag beats to move them, their sides to change their length and their top to change their strength. Drag across the **Drops** row to mark a drop.
4. **Export**: download the file, then use **Add TBML** in Upgraded Lyrics.

YouTube links need [Composer Bridge](https://github.com/better-lyrics/composer-bridge) running, with `https://upgraded-592.github.io` added to the allowed origins in its networking settings. Or run `TbmlComposer\start.ps1` from a copy of this repository, which Bridge accepts as it is.

The look, the themes and the shortcut presets come from [Composer](https://github.com/better-lyrics/composer) by Better Lyrics (AGPL-3.0). After changing themes or shortcuts, run `node tests/composer.mjs`. After changing how `.tbml` is read or written, run `node tests/tbml.mjs`.

---

## 🌐 Lyrics Sources

[Unison](https://unison.betterlyrics.org), [lrc.red](https://lrc.red), Apple Music (through the community LyricsPlus server), Spicy Lyrics, Better Lyrics, QQ Music, KuGou, Kuwo, AMLL, lrc.cx, [LRCLIB](https://lrclib.net) and lyrics.ovh.

To find lyrics, the extension sends the song's title, artist, album and similar details to these services. Turn any of them off in **Settings > Lyrics sources**.

---

## 🗺️ Roadmap

- [ ] Further synchronization improvements
- [ ] Additional customization options
- [ ] Interface improvements
- [ ] Performance optimizations
- [ ] More lyric-related features
- [x] Me fixing my own mistakes :|... sowy 🥺👉👈

---

## 🤝 Contributing

Contributions, suggestions, and bug reports are welcome!

Feel free to fork the repository, experiment, and submit pull requests.

Please make sure your changes are tested before submitting them.

---

## 📄 License

This project is licensed under the **GNU AGPL v3**, because `upgraded-lyrics-aligner.js` is built from [Composer](https://github.com/better-lyrics/composer) (AGPL v3, commit `642071a`). Its source is that commit plus the `Aligner` folder.

See the [LICENSE](LICENSE) file for details. Versions released before this change stay under the MIT License.

The word timing model is [HubertFA](https://github.com/wolfgitpr/HubertFA) v0.0.7 (Apache 2.0).

---

## 👤 Author

**Upgraded 592**

*Upgrade, don't replace.*

---

<p align="center">
  Made with 🎵, vibes, sleepless nights, no caffeine and a concerningly concerning amount of JavaScript.
</p>
