#!/usr/bin/env python3
"""
youtube-enrich.py — fetch full description + auto-generated transcript for a YouTube video.

Usage:
    python youtube-enrich.py <url> <slug> [<output_dir>]

Produces three files in output_dir (default: cwd):
    <slug>-description.txt   Full video description (plain text, no truncation).
    <slug>-transcript.srt    Raw auto-generated subtitles with timestamps (from yt-dlp).
    <slug>-transcript.txt    Cleaned plain-text transcript (rolling-overlap deduped).

Prints a one-line metadata summary to stdout for inlining into the wiki source page:
    META | title=... | channel=... | upload_date=YYYYMMDD | duration=Ns | views=N | desc_chars=N | transcript_chars=N

Requires: yt-dlp on PATH. Auto-installable via `pip install yt-dlp --break-system-packages`.

The dedup algorithm exploits the fact that YouTube auto-captions roll forward with overlap:
each segment's text is the previous segment's tail + new words. The script finds the longest
suffix-of-prev matching prefix-of-curr and emits only the new tail. Lossless for clean auto-subs;
may occasionally lose a word when the speaker repeats a phrase.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_ytdlp(url: str, work_dir: Path) -> tuple[Path, Path | None]:
    """Invoke yt-dlp to write info.json and (if available) auto-sub SRT.

    Returns (info_json_path, srt_path_or_None). Exits on subprocess failure.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "yt-dlp",
        "--skip-download",
        "--write-info-json",
        "--write-auto-sub",
        "--sub-lang", "en",
        "--convert-subs", "srt",
        "--no-warnings",
        "-o", str(work_dir / "%(id)s.%(ext)s"),
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(f"yt-dlp failed:\n{proc.stderr}\n")
        sys.exit(proc.returncode)

    info_json = next(work_dir.glob("*.info.json"), None)
    srt = next(work_dir.glob("*.en.srt"), None)
    if info_json is None:
        sys.stderr.write("yt-dlp produced no .info.json\n")
        sys.exit(1)
    return info_json, srt


def dedup_srt_to_text(srt_path: Path) -> str:
    """Convert SRT (with YouTube auto-sub rolling overlap) into clean plain text.

    Algorithm: walk segments in order. For each, find the longest suffix of the
    previous segment's words that prefixes the current segment's words. Emit only
    the non-overlapping tail.
    """
    text = srt_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"\n\s*\n", text.strip())
    segments: list[str] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        # Block shape: [index, timestamp, text-line-1, text-line-2, ...]
        if len(lines) < 3:
            continue
        body = " ".join(lines[2:]).strip()
        if body:
            segments.append(body)

    out_words: list[str] = []
    last_words: list[str] = []
    for seg in segments:
        words = seg.split()
        overlap = 0
        max_check = min(len(last_words), len(words))
        for i in range(max_check, 0, -1):
            if last_words[-i:] == words[:i]:
                overlap = i
                break
        new = words[overlap:]
        if new:
            out_words.extend(new)
        last_words = words

    joined = " ".join(out_words)
    joined = re.sub(r"\s+", " ", joined).strip()
    return joined


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch full description + transcript for a YouTube video.")
    ap.add_argument("url", help="YouTube URL (any form: watch?v=, youtu.be/, /shorts/).")
    ap.add_argument("slug", help="Output filename slug (e.g. '2026-04-10-some-video-title').")
    ap.add_argument("output_dir", nargs="?", default=".", help="Output directory (default: cwd).")
    args = ap.parse_args()

    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Use a system tmp dir for yt-dlp work — keeps the asset directory clean and
    # avoids permission issues on synced output paths (some sync clients refuse to
    # let another process delete just-created dotfiles in their watched folders).
    work_dir = Path(tempfile.mkdtemp(prefix=f"ytdlp-{args.slug}-"))
    try:
        info_json_path, srt_path = run_ytdlp(args.url, work_dir)
        info = json.loads(info_json_path.read_text(encoding="utf-8"))
        description = info.get("description") or ""

        desc_out = out_dir / f"{args.slug}-description.txt"
        desc_out.write_text(description, encoding="utf-8")

        transcript_chars = 0
        if srt_path is not None and srt_path.exists():
            srt_out = out_dir / f"{args.slug}-transcript.srt"
            shutil.copy2(srt_path, srt_out)
            clean = dedup_srt_to_text(srt_path)
            txt_out = out_dir / f"{args.slug}-transcript.txt"
            txt_out.write_text(clean, encoding="utf-8")
            transcript_chars = len(clean)
        else:
            (out_dir / f"{args.slug}-transcript.txt").write_text(
                "[no auto-generated subtitles available for this video]\n",
                encoding="utf-8",
            )

        meta_line = (
            f"META | "
            f"title={info.get('title') or ''!s} | "
            f"channel={info.get('uploader') or ''!s} | "
            f"upload_date={info.get('upload_date') or ''!s} | "
            f"duration={info.get('duration') or 0}s | "
            f"views={info.get('view_count') or 0} | "
            f"desc_chars={len(description)} | "
            f"transcript_chars={transcript_chars}"
        )
        print(meta_line)
        return 0
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
