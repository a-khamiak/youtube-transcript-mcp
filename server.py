"""
YouTube Transcript MCP Server

Extracts transcripts/captions from YouTube videos so Claude can work
with video content. Claude should use this tool automatically whenever
a YouTube URL appears in conversation.

Usage:
    pip install mcp youtube-transcript-api
    python server.py
"""

import json
import re
from typing import Optional

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field, field_validator, ConfigDict
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

mcp = FastMCP("youtube_mcp")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

YOUTUBE_URL_PATTERNS = [
    r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/v/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})",
]


def extract_video_id(url_or_id: str) -> str:
    """Extract the 11-char video ID from any YouTube URL format, or return as-is if already an ID."""
    url_or_id = url_or_id.strip()
    for pattern in YOUTUBE_URL_PATTERNS:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    # Might already be a bare video ID
    if re.fullmatch(r"[a-zA-Z0-9_-]{11}", url_or_id):
        return url_or_id
    raise ValueError(
        f"Could not extract a YouTube video ID from: {url_or_id}. "
        "Please provide a valid YouTube URL or 11-character video ID."
    )


def format_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS or MM:SS."""
    total = int(seconds)
    h, remainder = divmod(total, 3600)
    m, s = divmod(remainder, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def format_transcript(entries: list[dict], include_timestamps: bool) -> str:
    """Format raw transcript entries into readable text."""
    if not include_timestamps:
        return " ".join(e["text"] for e in entries)

    lines = []
    for e in entries:
        ts = format_timestamp(e["start"])
        lines.append(f"[{ts}] {e['text']}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Tool input model
# ---------------------------------------------------------------------------


class GetTranscriptInput(BaseModel):
    """Input for fetching a YouTube video transcript."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    url: str = Field(
        ...,
        description=(
            "YouTube video URL (any format) or 11-character video ID. "
            "Examples: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ', "
            "'https://youtu.be/dQw4w9WgXcQ', 'dQw4w9WgXcQ'"
        ),
        min_length=1,
    )
    languages: Optional[list[str]] = Field(
        default=None,
        description=(
            "Preferred transcript languages as ISO 639-1 codes, in priority order. "
            "Defaults to ['en']. Example: ['en', 'ru', 'be'] to prefer English, "
            "then Russian, then Belarusian."
        ),
    )
    include_timestamps: bool = Field(
        default=True,
        description="Include [MM:SS] timestamps before each caption segment.",
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        extract_video_id(v)  # raises ValueError if invalid
        return v


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------


@mcp.tool(
    name="youtube_get_transcript",
    annotations={
        "title": "Get YouTube Video Transcript",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def youtube_get_transcript(params: GetTranscriptInput) -> str:
    """Fetch the transcript / captions of a YouTube video.

    Use this tool AUTOMATICALLY whenever a YouTube URL or video ID appears
    in the conversation — the user does not need to ask explicitly.
    This enables Claude to discuss, summarise, analyse, or answer questions
    about any YouTube video's spoken content.

    Returns the full transcript text, optionally with timestamps.
    If the requested language is unavailable, falls back to any available
    transcript (auto-generated captions included).

    Args:
        params (GetTranscriptInput): Validated input containing:
            - url (str): YouTube URL or video ID
            - languages (Optional[list[str]]): Preferred language codes
            - include_timestamps (bool): Whether to prepend timestamps

    Returns:
        str: The transcript text, or an error message if unavailable.
    """
    video_id = extract_video_id(params.url)
    langs = params.languages or ["en"]

    try:
        ytt_api = YouTubeTranscriptApi()
        transcript = ytt_api.fetch(video_id, languages=langs)
        entries = [
            {"text": snippet.text, "start": snippet.start, "duration": snippet.duration}
            for snippet in transcript.snippets
        ]
    except NoTranscriptFound:
        # Try to list what IS available and grab the first one
        try:
            transcript_list = ytt_api.list(video_id)
            available = list(transcript_list)
            if available:
                first = available[0]
                transcript = first.fetch()
                entries = [
                    {"text": snippet.text, "start": snippet.start, "duration": snippet.duration}
                    for snippet in transcript.snippets
                ]
                lang_note = (
                    f"(Note: requested languages {langs} were unavailable. "
                    f"Using '{first.language_code}' instead.)\n\n"
                )
                return lang_note + format_transcript(entries, params.include_timestamps)
            else:
                return "Error: No transcripts available for this video."
        except Exception as e:
            return f"Error: Could not list available transcripts. {type(e).__name__}: {e}"
    except TranscriptsDisabled:
        return (
            "Error: Transcripts are disabled for this video. "
            "The video owner has turned off captions."
        )
    except VideoUnavailable:
        return (
            "Error: Video is unavailable. It may be private, deleted, "
            "or region-restricted."
        )
    except Exception as e:
        return f"Error: Failed to fetch transcript. {type(e).__name__}: {e}"

    return format_transcript(entries, params.include_timestamps)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
