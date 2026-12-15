using System.Net;
using System.Text;
using System.Text.Json;
using Ubar3;

namespace Ubar3
{
    public static class MusicPlayerWindow
    {
        public sealed class KaraokeWord
        {
            public string Text { get; set; } = "";
            public double StartTime { get; set; }
            public double EndTime { get; set; }
            public int LineIndex { get; set; }
            public bool IsPartOfWord { get; set; }
            // 0 = single singer; 1 = left, 2 = right, 3 = centre (duets/trios).
            public int Singer { get; set; }
            // Backing vocal (Spicy "Background", TTML ttm:role="x-bg").
            public bool IsBackground { get; set; }
        }
    }
}

internal static class Program
{
    private static readonly LyricsProviderManager Manager = new();

    private static async Task Main()
    {
        const string prefix = "http://127.0.0.1:6969/";
        using var listener = new HttpListener();
        listener.Prefixes.Add(prefix);
        listener.Start();

        Console.WriteLine($"Upgraded Lyrics C# Server listening on {prefix}");
        Console.WriteLine("All 12 providers active (Spicy Lyrics, AMLL, Better Lyrics, KuGou, KuWo, QQ, lrc.cx, LRCLIB, lrc.red, Lyrics.ovh)");
        Console.WriteLine("Press Ctrl+C to stop.");

        while (listener.IsListening)
        {
            var context = await listener.GetContextAsync();
            _ = Task.Run(() => HandleRequestAsync(context));
        }
    }

    private static async Task HandleRequestAsync(HttpListenerContext context)
    {
        var req = context.Request;
        var res = context.Response;

        res.Headers.Add("Access-Control-Allow-Origin", "*");
        res.Headers.Add("Access-Control-Allow-Methods", "GET, OPTIONS");
        res.Headers.Add("Access-Control-Allow-Headers", "Authorization, Content-Type");

        if (req.HttpMethod == "OPTIONS")
        {
            res.StatusCode = 204;
            res.Close();
            return;
        }

        try
        {
            if (req.Url?.AbsolutePath == "/lyrics")
            {
                var q = req.QueryString;
                string title = q["title"] ?? "";
                string artist = q["artist"] ?? "";
                string album = q["album"] ?? "";
                string? spotifyTrackId = q["spotifyTrackId"];
                double? duration = double.TryParse(q["duration"], out var d) ? d : null;

                var unisonTask = TryBetterLyricsUnisonAsync(title, artist);
                var managerTask = Manager.GetLyricsAsync(
                    title,
                    artist,
                    album,
                    spotifyTrackId,
                    null,
                    duration
                );

                await Task.WhenAll(managerTask, unisonTask);
                var candidate = managerTask.Result;
                var unison = unisonTask.Result;

                if (candidate == null || !candidate.IsUsable)
                {
                    if (unison != null)
                    {
                        res.StatusCode = 200;
                        await WriteJsonAsync(res, unison);
                        return;
                    }
                    res.StatusCode = 404;
                    await WriteJsonAsync(res, new { error = "NOT_FOUND" });
                    return;
                }

                res.StatusCode = 200;
                await WriteJsonAsync(res, new
                {
                    provider = candidate.Provider,
                    source = candidate.Source,
                    syncType = candidate.SyncType,
                    isWordSynced = candidate.IsWordSynced,
                    isUnsynchronized = candidate.IsUnsynchronized,
                    words = candidate.Words.Select(w => new
                    {
                        text = w.Text,
                        startTime = w.StartTime,
                        endTime = w.EndTime,
                        lineIndex = w.LineIndex,
                        isPartOfWord = w.IsPartOfWord,
                        singer = w.Singer,
                        isBackground = w.IsBackground
                    })
                });
                return;
            }

            res.StatusCode = 404;
            await WriteJsonAsync(res, new { error = "UNKNOWN_ROUTE" });
        }
        catch (Exception ex)
        {
            res.StatusCode = 500;
            await WriteJsonAsync(res, new { error = ex.Message });
        }
        finally
        {
            res.Close();
        }
    }

    private static readonly HttpClient UnisonHttp = new() { Timeout = TimeSpan.FromSeconds(8) };

    private static async Task<object?> TryBetterLyricsUnisonAsync(string title, string artist)
    {
        try
        {
            if (string.IsNullOrWhiteSpace(title) || string.IsNullOrWhiteSpace(artist)) return null;
            var query = Uri.EscapeDataString($"{title} {artist}");
            var html = await UnisonHttp.GetStringAsync($"https://www.youtube.com/results?search_query={query}");
            var match = System.Text.RegularExpressions.Regex.Match(html, @"""videoId"":""([a-zA-Z0-9_-]{11})""");
            if (!match.Success) return null;

            var videoUrl = Uri.EscapeDataString($"https://www.youtube.com/watch?v={match.Groups[1].Value}");
            var json = await UnisonHttp.GetStringAsync($"https://unison.betterlyrics.org/lyrics?v={videoUrl}");
            using var doc = JsonDocument.Parse(json);
            var root = doc.RootElement;

            if (root.TryGetProperty("lines", out var linesEl) && linesEl.ValueKind == JsonValueKind.Array)
            {
                var words = new List<object>();
                int lineIdx = 0;
                foreach (var line in linesEl.EnumerateArray())
                {
                    string text = line.TryGetProperty("words", out var wEl) ? (wEl.GetString() ?? "")
                                : line.TryGetProperty("text", out var tEl) ? (tEl.GetString() ?? "") : "";
                    double start = line.TryGetProperty("startTimeMs", out var sEl) ? sEl.GetDouble() / 1000.0
                                 : line.TryGetProperty("startTime", out var stEl) ? stEl.GetDouble() : 0;
                    double end = line.TryGetProperty("endTimeMs", out var eEl) ? eEl.GetDouble() / 1000.0
                               : line.TryGetProperty("endTime", out var etEl) ? etEl.GetDouble() : start + 3.0;
                    if (!string.IsNullOrWhiteSpace(text))
                    {
                        words.Add(new { text, startTime = start, endTime = end, lineIndex = lineIdx++ });
                    }
                }
                if (words.Count > 0)
                {
                    return new
                    {
                        provider = "BETTER LYRICS UNISON",
                        source = "unison.betterlyrics.org",
                        syncType = "Line",
                        isWordSynced = false,
                        isUnsynchronized = false,
                        words
                    };
                }
            }
        }
        catch { }
        return null;
    }

    private static async Task WriteJsonAsync(HttpListenerResponse res, object payload)
    {
        res.ContentType = "application/json; charset=utf-8";
        var json = JsonSerializer.Serialize(payload);
        var bytes = Encoding.UTF8.GetBytes(json);
        await res.OutputStream.WriteAsync(bytes);
    }
}
