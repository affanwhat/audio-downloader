# Audio Downloader

A collection of Python utility scripts for downloading audio from URLs, losslessly extracting audio from local video files with cover art, and fetching Niconico Live thumbnails.

## Features

- **Batch & Interactive Audio Downloading (`yt-dlp.py`)** — Downloads audio in the best available format with embedded thumbnails and metadata via `yt-dlp`, reading URLs from `input/urls.txt` or falling back to an interactive prompt.
- **Lossless Video-to-Audio Conversion (`converter.py`)** — Extracts the raw audio stream from local video files using FFmpeg stream copy (zero re-encoding), automatically selects `.m4a` (for AAC) or `.mka` (for all other codecs), and embeds cover art with a live `tqdm` progress bar.
- **Niconico Live Thumbnail Downloader (`thumbnail-nico.py`)** — Fetches and saves high-resolution thumbnails for Niconico Live broadcasts (`live.nicovideo.jp`).

## Project Structure

```text
audio-downloader-main/
├── input/
│   └── urls.txt         # Place URLs here (one per line) and/or local video & cover files
├── output/              # Generated audio files and thumbnails (auto-created by yt-dlp.py & converter.py)
├── yt-dlp.py            # Batch/interactive audio downloader using yt-dlp
├── converter.py         # Lossless FFmpeg audio extractor + cover art embedder
└── thumbnail-nico.py    # Niconico Live thumbnail fetcher
```

## Prerequisites

- **Python 3.8+**
- **[FFmpeg](https://ffmpeg.org/)** (including `ffprobe`) installed and available in your system `PATH`
- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** installed and available in your system `PATH`

### Install Python Dependencies

```bash
pip install yt-dlp ffmpeg-python tqdm requests beautifulsoup4
```

## Usage

### 1. Download Audio from URLs (`yt-dlp.py`)

Add one or more URLs (starting with `http`) to `input/urls.txt`, one per line, then run:

```bash
python yt-dlp.py
```

- If `input/urls.txt` is empty or missing, the script prompts you to paste a URL directly.
- Downloaded files are saved to `./output` in the best available audio format with embedded thumbnails and metadata.

### 2. Extract Lossless Audio from a Local Video (`converter.py`)

Place a video file (`.mp4`, `.mkv`, `.mov`, `.avi`, `.webm`, `.flv`, or `.m4v`) inside `./input/`, then run:

```bash
python converter.py
```

**Output container selection:**
- AAC audio streams are saved as `.m4a`.
- All other audio codecs are saved as `.mka`.

**Cover image priority:**
1. Any standalone image (`.jpg`, `.jpeg`, `.png`, `.webp`) found in `./input/`.
2. Embedded cover artwork (`attached_pic`) already inside the video file.
3. A randomly captured frame from the video as a fallback.

Output files are saved to `./output/`.

### 3. Download a Niconico Live Thumbnail (`thumbnail-nico.py`)

Ensure the `./output` directory exists, update the program ID at the bottom of `thumbnail-nico.py` (e.g., `download_niconico_live_thumbnail("lv351132329")`), and run:

```bash
python thumbnail-nico.py
```

The script fetches the highest available resolution thumbnail from `https://live.nicovideo.jp/watch/<program_id>` and saves it to `./output/<program_id>.jpg`.
