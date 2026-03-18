"""
YouTube Ingestion Service
Pipeline: URL → metadata → captions → (Whisper fallback) → transcript
"""
import os
import asyncio
import tempfile
import contextlib
import json
from typing import Optional
from core.config import get_settings

settings = get_settings()


# ── Metadata ─────────────────────────────────────────────────────────────────

async def fetch_video_metadata(url: str) -> dict:
    """Use yt-dlp to fetch video metadata without downloading."""
    import yt_dlp

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
        "skip_download": True,
    }

    loop = asyncio.get_event_loop()

    def _extract():
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", ""),
                "channel": info.get("uploader", ""),
                "views": info.get("view_count", 0) or 0,
                "likes": info.get("like_count", 0) or 0,
                "duration_seconds": info.get("duration", 0) or 0,
                "video_id": info.get("id", ""),
                "description": (info.get("description") or "")[:500],
            }

    try:
        return await asyncio.wait_for(
            loop.run_in_executor(None, _extract),
            timeout=settings.ingest_timeout_seconds
        )
    except asyncio.TimeoutError:
        raise Exception(f"Metadata fetch timed out after {settings.ingest_timeout_seconds}s")


# ── Caption retrieval ─────────────────────────────────────────────────────────

async def fetch_captions(url: str) -> Optional[str]:
    """
    Attempt to fetch captions via youtube-transcript-api.
    Returns full transcript text or None if unavailable.
    """
    from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

    # Extract video ID from URL
    video_id = _extract_video_id(url)
    if not video_id:
        return None

    langs = [l.strip() for l in settings.transcript_langs.split(",")]

    loop = asyncio.get_event_loop()

    def _fetch():
        try:
            transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=langs)
            return " ".join(entry["text"] for entry in transcript)
        except (TranscriptsDisabled, NoTranscriptFound):
            return None
        except Exception:
            return None

    try:
        return await asyncio.wait_for(
            loop.run_in_executor(None, _fetch),
            timeout=settings.ingest_timeout_seconds
        )
    except asyncio.TimeoutError:
        return None


def _extract_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from various URL formats."""
    import re
    patterns = [
        r"(?:v=|\/videos\/|embed\/|youtu\.be\/|\/v\/|\/e\/|watch\?v=|&v=)([^#&?\/\s]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


# ── Whisper STT fallback ──────────────────────────────────────────────────────

@contextlib.asynccontextmanager
async def _managed_audio_file():
    """Context manager ensuring temp audio files are always cleaned up."""
    os.makedirs(settings.whisper_temp_dir, exist_ok=True)
    path = tempfile.mktemp(dir=settings.whisper_temp_dir, suffix=".mp3")
    try:
        yield path
    finally:
        if os.path.exists(path):
            os.unlink(path)


async def transcribe_with_whisper(url: str) -> Optional[str]:
    """
    Download audio using yt-dlp and transcribe with OpenAI Whisper.
    Returns transcript text or None on failure.
    """
    if not settings.enable_stt_fallback:
        return None

    import yt_dlp
    import whisper

    async with _managed_audio_file() as audio_path:
        loop = asyncio.get_event_loop()

        # Step 1: Download audio
        def _download():
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": audio_path,
                "quiet": True,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "64",
                }],
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

        try:
            await asyncio.wait_for(
                loop.run_in_executor(None, _download),
                timeout=settings.ingest_timeout_seconds,
            )
        except (asyncio.TimeoutError, Exception) as e:
            return None

        # Step 2: Transcribe
        # Use audio_path + .mp3 if yt-dlp added extension
        actual_path = audio_path if os.path.exists(audio_path) else audio_path + ".mp3"
        if not os.path.exists(actual_path):
            return None

        def _transcribe():
            device = settings.whisper_device if settings.whisper_device != "auto" else "cpu"
            try:
                import torch
                if torch.cuda.is_available():
                    device = "cuda"
            except ImportError:
                pass

            model = whisper.load_model(settings.whisper_model, device=device)
            result = model.transcribe(actual_path, language="en")
            return result["text"]

        try:
            text = await loop.run_in_executor(None, _transcribe)
            return text
        except Exception:
            return None


# ── Main ingestion orchestrator ───────────────────────────────────────────────

async def ingest_youtube_url(url: str) -> dict:
    """
    Full ingestion pipeline for a single YouTube URL.
    Returns a dict with: transcript, source, video_meta, error_msg.
    """
    result = {
        "transcript": None,
        "source": None,
        "video_meta": {},
        "error_msg": None,
    }

    # Step 1: Fetch metadata
    try:
        result["video_meta"] = await fetch_video_metadata(url)
    except Exception as e:
        result["video_meta"] = {}

    # Step 2: Try captions first
    for attempt in range(settings.ingest_max_retries):
        try:
            transcript = await fetch_captions(url)
            if transcript and len(transcript.strip()) > 50:
                result["transcript"] = transcript.strip()
                result["source"] = "youtube_captions"
                return result
        except Exception:
            if attempt < settings.ingest_max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # exponential backoff

    # Step 3: Whisper fallback
    if settings.enable_stt_fallback:
        for attempt in range(settings.ingest_max_retries):
            try:
                transcript = await transcribe_with_whisper(url)
                if transcript and len(transcript.strip()) > 50:
                    result["transcript"] = transcript.strip()
                    result["source"] = "youtube_whisper"
                    return result
            except Exception:
                if attempt < settings.ingest_max_retries - 1:
                    await asyncio.sleep(5 * (attempt + 1))

    result["error_msg"] = "Could not retrieve transcript via captions or Whisper"
    return result
