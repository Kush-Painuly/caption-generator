# core/utils.py
import os
import uuid
import subprocess
from urllib.parse import urlparse
from yt_dlp import YoutubeDL

# Base directory = project root (one level up from this file's package)
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MEDIA_ROOT = os.path.join(BASE_DIR, "media")
os.makedirs(MEDIA_ROOT, exist_ok=True)


def normalize_youtube_url(url: str) -> str:
    """
    Convert youtu.be short links to canonical watch?v= form and keep regular youtube URLs as-is.
    This helps avoid malformed requests that sometimes produce HTTP 400 with some libraries.
    """
    p = urlparse(url)
    net = p.netloc.lower()
    if net.endswith("youtu.be"):
        vid = p.path.lstrip("/")
        return f"https://www.youtube.com/watch?v={vid}"
    return url


def download_youtube_audio(youtube_url: str) -> str:
    """
    Downloads YouTube audio (best quality) using yt-dlp, converts it to a 16kHz mono WAV
    suitable for Whisper transcription, and returns the path to the .wav file.

    Raises RuntimeError on failure.
    """
    url = normalize_youtube_url(youtube_url)
    uid = str(uuid.uuid4())
    out_basename = os.path.join(MEDIA_ROOT, f"{uid}.%(ext)s")

        # improved ydl_opts
    ydl_opts = {
        # prefer m4a (widely available) then any best audio; prevents some web client-only formats
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": out_basename,
        "noplaylist": True,
        "quiet": True,
        "ignoreerrors": False,
        # allow trying formats yt-dlp might otherwise mark unplayable (useful with extractor_args)
        "allow_unplayable_formats": True,
        # force extractor args for youtube to use the default player client (reduces SABR issues)
        "extractor_args": {"youtube": {"player_client": "default"}},
        # retry options
        "retries": 3,
        "continuedl": True,
        # you can enable progress_hooks if you want to capture progress for async UI
        # "progress_hooks": [my_progress_hook],
    }


    downloaded_file = None
    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            # prepare_filename returns the filename used by yt-dlp (with extension)
            downloaded_file = ydl.prepare_filename(info)
    except Exception as e:
        raise RuntimeError(f"yt-dlp download error: {e}")

    # If for some reason prepare_filename didn't match a real file, try to locate it
    if not downloaded_file or not os.path.exists(downloaded_file):
        # try to find a file beginning with uid in MEDIA_ROOT
        candidates = [f for f in os.listdir(MEDIA_ROOT) if f.startswith(uid)]
        if candidates:
            downloaded_file = os.path.join(MEDIA_ROOT, candidates[0])

    if not downloaded_file or not os.path.exists(downloaded_file):
        raise RuntimeError("Download failed: no audio file found after yt-dlp run.")

    # Convert to 16k mono WAV using ffmpeg (must be installed on system)
    wav_path = os.path.join(MEDIA_ROOT, f"{uid}.wav")
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        downloaded_file,
        "-ar",
        "16000",  # sample rate
        "-ac",
        "1",      # mono
        "-vn",    # no video
        wav_path
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        # include stderr in exception for easier debugging
        stderr = e.stderr.decode(errors="ignore") if getattr(e, "stderr", None) else str(e)
        raise RuntimeError(f"ffmpeg conversion failed: {stderr}")

    # optionally remove original downloaded file to save space
    try:
        os.remove(downloaded_file)
    except Exception:
        pass

    return wav_path
