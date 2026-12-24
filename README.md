# 🎵 Upgraded Lyrics

**Upgrade your lyrics experience.**

Upgraded Lyrics is a Spotify lyrics extension designed to improve the way lyrics are displayed, synchronized, and experienced.

Built to make lyrics more accessible, customizable, and enjoyable.

---

## ✨ Features

- 🎤 **Synchronized Lyrics** – Follow along with lyrics as the song plays.
- ⚡ **Smooth Synchronization** – Smooth playback tracking for a better reading experience.
- 🎨 **Customizable Experience** – Designed with flexibility and personalization in mind.
- 🤖 **AI Sync (optional)** – Ask AI to time every word when a song has no word sync. Off by default.
- 🌐 **Many Lyrics Sources** – Checks over a dozen sources at once and shows the best-timed result. No API key needed.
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

### Local backup (Windows, advanced)

When lrc.red can't time a song, the extension uses a helper on your own PC if it is running. It needs Python 3.12, Git, an NVIDIA graphics card (about 4.6 GB of video memory while timing) and about 6 GB of disk space.

1. Download this repository and run `AiSync\setup.ps1` once.
2. Run `AiSync\start.ps1` whenever you want to use it. Close its window to stop it.

The helper listens to one full play with the lyrics open, and the word timing shows from the next play. Pausing, skipping or moving the song cancels it. Only Spotify's sound is heard, it stays in memory, and only the timings are saved.

It uses [HyperSync](https://github.com/HyperAGILab/HyperSync), whose model is for non-commercial use only (CC BY-NC-SA 4.0).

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

This project is licensed under the **MIT License**.

See the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**Upgraded 592**

*Upgrade, don't replace.*

---

<p align="center">
  Made with 🎵, vibes, sleepless nights, no caffeine and a concerningly concerning amount of JavaScript.
</p>
