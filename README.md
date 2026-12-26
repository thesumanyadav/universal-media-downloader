# Universal Media Downloader

One tool to download public media from a link — and convert to MP3 directly.

Built by **Suman Yadav (Suman Yadav Dev)** · [sumankumaryadav.com.np](https://sumankumaryadav.com.np) · GitHub [@thesumanyadav](https://github.com/thesumanyadav)

## Features

- **Every type of media from one link box**
  - YouTube videos & Shorts
  - Facebook photos, reels, videos & stories (public)
  - Instagram reels, posts & stories (public)
  - Snapchat spotlight & stories (public)
  - TikTok, X/Twitter, Vimeo, Reddit, Pinterest, SoundCloud
  - 1,000+ sites supported by [yt-dlp](https://github.com/yt-dlp/yt-dlp)
  - **Torrent / magnet links** and `.torrent` URLs (legal content only, via aria2)
- **Every video resolution:** Best, 2160p 4K, 1440p 2K, 1080p, 720p, 480p, 360p, 240p, 144p — Preview shows which resolutions the link actually has
- **Every audio quality:** MP3 320 / 256 / 192 / 128 / 96 / 64 kbps, converted directly with FFmpeg
- **Photo / original file** mode for images and direct files
- Preview title, uploader, duration, thumbnail and available resolutions before downloading
- Clean premium web UI, mobile friendly

## Quick start

Requirements: Python 3.10+, [FFmpeg](https://ffmpeg.org/download.html) (MP3 + merging), [aria2](https://aria2.github.io/) (torrents only).

```bash
git clone https://github.com/thesumanyadav/universal-media-downloader.git
cd universal-media-downloader
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000, paste a public link or magnet link, Preview, choose resolution/audio quality, Download.

### Docker

```bash
docker build -t universal-media-downloader .
docker run -p 5000:5000 universal-media-downloader
```

Docker image includes FFmpeg + aria2, so MP3 and torrent links work out of the box.

## How it works

- Flask web app (`app.py`) with `/api/info` (preview) and `/api/download`
- yt-dlp extracts and downloads the best matching format for your chosen resolution
- FFmpeg merges video+audio to MP4 and converts audio to MP3 at your chosen kbps
- aria2 downloads magnet/.torrent links with `--seed-time=0` (no seeding after finish); multi-file torrents are delivered as one ZIP
- Files are temporary and deleted after your download finishes

## Legal use

Only download content you own or have permission to save. This tool does **not** bypass DRM, paywalls, private accounts, or login walls, and it does not include cookies or account access. Respect creators, copyright law, and each platform's terms of service. Torrent support is for legal torrents only (for example Linux ISOs and public-domain content).

## License

MIT © 2026 Suman Yadav (Suman Yadav Dev)
