"""Universal Media Downloader — one tool for public media links.

Paste a public link (YouTube video/Short, Facebook photo/reel/video/story,
Instagram reel/post/story, Snapchat spotlight/story, TikTok, X, and 1000+
sites supported by yt-dlp), preview it, then download in high quality
or convert directly to MP3. Torrent/magnet links supported via aria2.

Only download content you own or have permission to save. This tool does
not bypass DRM, paywalls, private accounts, or login walls.
"""
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template, request, send_file
import yt_dlp

app = Flask(__name__)
DOWNLOAD_DIR = Path(tempfile.gettempdir()) / "universal-media-downloader"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_HINTS = [
    "youtube.com", "youtu.be", "facebook.com", "fb.watch", "instagram.com",
    "snapchat.com", "tiktok.com", "x.com", "twitter.com", "vimeo.com",
    "dailymotion.com", "reddit.com", "pinterest.com", "soundcloud.com",
]

QUALITY_FORMATS = {
    "best": "bestvideo+bestaudio/best",
    "2160": "bestvideo[height<=2160]+bestaudio/best[height<=2160]/best",
    "1440": "bestvideo[height<=1440]+bestaudio/best[height<=1440]/best",
    "1080": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
    "720": "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
    "480": "bestvideo[height<=480]+bestaudio/best[height<=480]/best",
    "360": "bestvideo[height<=360]+bestaudio/best[height<=360]/best",
    "240": "bestvideo[height<=240]+bestaudio/best[height<=240]/best",
    "144": "bestvideo[height<=144]+bestaudio/best[height<=144]/best",
}


def valid_url(url: str) -> bool:
    if not url or len(url) > 4096:
        return False
    url = url.strip()
    if url.startswith("magnet:?xt=urn:btih:"):
        return True
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def is_torrent(url: str) -> bool:
    return url.strip().startswith("magnet:?") or urlparse(url.strip()).path.lower().endswith(".torrent")


def download_torrent(url: str, job: Path):
    """Download a legal torrent/magnet link with aria2. No seeding after finish."""
    if not shutil.which("aria2c"):
        raise RuntimeError("aria2 is required for torrent links. Install aria2 (aria2c) and retry.")
    cmd = [
        "aria2c", "--seed-time=0", "--bt-stop-timeout=120", "--timeout=60",
        "--max-tries=3", "--summary-interval=0", "--console-log-level=warn",
        f"--dir={job}", url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "Torrent download failed.")[-300:])
    files = [p for p in job.rglob("*") if p.is_file() and not p.name.endswith((".aria2", ".part"))]
    if not files:
        raise RuntimeError("Torrent finished but no files were produced. It may have no seeders.")
    if len(files) == 1:
        return files[0], files[0].name
    archive = job / "torrent-download.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            zf.write(path, path.relative_to(job))
    return archive, archive.name


def clean_name(name: str) -> str:
    name = re.sub(r"[^\w\- ]+", "", name or "media").strip()
    return (name[:80] or "media").replace(" ", "-")


@app.get("/")
def index():
    return render_template("index.html", sites=SUPPORTED_HINTS)


@app.post("/api/info")
def info():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not valid_url(url):
        return jsonify(error="Paste a valid http/https or magnet link."), 400
    if is_torrent(url):
        return jsonify(title="Torrent / magnet link", uploader="", duration=None,
                       thumbnail="", extractor="Torrent (aria2)", webpage_url=url, resolutions=[])
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            meta = ydl.extract_info(url, download=False)
    except Exception as exc:
        return jsonify(error=f"Could not read this link. It may be private, removed, or unsupported. ({str(exc)[:180]})"), 422
    if meta.get("_type") == "playlist" and meta.get("entries"):
        meta = next((e for e in meta["entries"] if e), meta)
    heights = sorted({f.get("height") for f in (meta.get("formats") or []) if f.get("height")}, reverse=True)
    return jsonify(
        resolutions=heights,
        title=meta.get("title") or "Untitled media",
        uploader=meta.get("uploader") or meta.get("channel") or "",
        duration=meta.get("duration"),
        thumbnail=meta.get("thumbnail") or "",
        extractor=meta.get("extractor_key") or meta.get("extractor") or "",
        webpage_url=meta.get("webpage_url") or url,
    )


@app.post("/api/download")
def download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    mode = (data.get("mode") or "video").lower()
    quality = (data.get("quality") or "best").lower()
    audio_quality = str(data.get("audio_quality") or "320")
    if audio_quality not in ("320", "256", "192", "128", "96", "64"):
        audio_quality = "320"
    if not valid_url(url):
        return jsonify(error="Paste a valid http/https link."), 400
    if mode not in ("video", "mp3", "photo"):
        return jsonify(error="Mode must be video, mp3, or photo."), 400
    job = DOWNLOAD_DIR / uuid.uuid4().hex
    job.mkdir(parents=True, exist_ok=True)
    if is_torrent(url):
        try:
            chosen, download_name = download_torrent(url, job)
        except Exception as exc:
            shutil.rmtree(job, ignore_errors=True)
            return jsonify(error=f"Torrent download failed. Use only legal torrents with seeders. ({str(exc)[:220]})"), 422

        @app.after_request
        def cleanup_torrent(response):
            shutil.rmtree(job, ignore_errors=True)
            return response

        return send_file(chosen, as_attachment=True, download_name=download_name)
    base_opts = {
        "quiet": True, "no_warnings": True, "noplaylist": True,
        "outtmpl": str(job / "%(title).80s.%(ext)s"),
        "restrictfilenames": True,
    }
    if mode == "mp3":
        if not shutil.which("ffmpeg"):
            return jsonify(error="FFmpeg is required for MP3 conversion. Install FFmpeg and retry."), 500
        opts = {**base_opts, "format": "bestaudio/best", "postprocessors": [{
            "key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": audio_quality,
        }]}
    elif mode == "photo":
        opts = {**base_opts, "format": "best"}
    else:
        opts = {**base_opts, "format": QUALITY_FORMATS.get(quality, QUALITY_FORMATS["best"]),
                "merge_output_format": "mp4"}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            meta = ydl.extract_info(url, download=True)
            title = clean_name(meta.get("title") or "media")
    except Exception as exc:
        shutil.rmtree(job, ignore_errors=True)
        return jsonify(error=f"Download failed. The link may be private, removed, region-locked, or unsupported. ({str(exc)[:180]})"), 422
    files = [p for p in job.iterdir() if p.is_file() and not p.name.endswith(".part")]
    if not files:
        shutil.rmtree(job, ignore_errors=True)
        return jsonify(error="No media file was produced for this link."), 422
    preferred = [p for p in files if p.suffix.lower() in (".mp3", ".mp4", ".jpg", ".jpeg", ".png", ".webp")]
    chosen = max(preferred or files, key=lambda p: p.stat().st_size)
    download_name = f"{title}{chosen.suffix.lower()}"

    @app.after_request
    def cleanup(response):
        shutil.rmtree(job, ignore_errors=True)
        return response

    return send_file(chosen, as_attachment=True, download_name=download_name)


@app.get("/health")
def health():
    return jsonify(ok=True, ffmpeg=bool(shutil.which("ffmpeg")), aria2=bool(shutil.which("aria2c")))


@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Expose-Headers"] = "Content-Disposition"
    return response


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
