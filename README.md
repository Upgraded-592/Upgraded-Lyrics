# 🎵 Upgraded Lyrics

**Upgrade your lyrics experience.**

Upgraded Lyrics is a Spotify lyrics extension designed to improve the way lyrics are displayed, synchronized, and experienced.

Built to make lyrics more accessible, customizable, and enjoyable.

---

## ✨ Features

- 🎤 **Synchronized Lyrics** – Follow along with lyrics as the song plays.
- ⚡ **Smooth Synchronization** – Smooth playback tracking for a better reading experience.
- 🎨 **Customizable Experience** – Designed with flexibility and personalization in mind.
- 🎵 **Spotify Integration** – Works within the Spotify desktop experience through Spicetify.
- 🛠️ **Actively Developed** – Improvements, fixes, and new features as development continues.

---

## 📦 Installation

### Requirements

- Spotify Desktop
- [Spicetify](https://spicetify.app/)
- A compatible version of Upgraded Lyrics

### Setup

1. Install Spicetify.
2. Download or clone this repository.
3. Copy the [upgraded-lyrics](upgraded-lyrics.js) file
4. Paste into your Spicetify extensions folder (most of the time its `%LOCALAPPDATA%\spicetify\Extensions` but make sure you double check because it can also be `%APPDATA%\spicetify\Extensions`)
5. Apply your Spicetify configuration `spicetify config extensions upgraded-lyrics.js`.
6. Apply Spicetify `spicetify apply`
7. For now, for most providers you need dotnet to run the [server](lyricsServer.csproj) `dotnet run --project lyricsServer.csproj` (in repo directory) and the [proxy](proxy.ps1) `.\proxy`

---

## 🧰 Technologies

- JavaScript
- Spicetify API
- Spotify Platform APIs

---

## 📟 Requirements

- Spotify
- Spicetify
- Spicy Lyrics API key stored in environment variables named `SPICY_LYRICS_API_KEY` (this is safe in the code and will not be transmitted to me or anyone else then Spicy Lyrics in any way, DO NOT SHARE THIS KEY ON THE INTERNET)
- .NET SDK and Runtime (10+)

## 🗺️ Roadmap

- [ ] Further synchronization improvements
- [ ] Additional customization options
- [ ] Interface improvements
- [ ] Performance optimizations
- [ ] More lyric-related features
- [ ] Me fixing my own mistakes :|... sowy 🥺👉👈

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
  Made with 🎵, vibes,  and a questionable amount of JavaScript.
</p>
