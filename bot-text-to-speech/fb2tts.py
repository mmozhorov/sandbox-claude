#!/usr/bin/env python3
"""
fb2tts.py — Convert FB2 book to MP3 audiobook, one file per chapter.

Engines (best Russian first):
  yandex  — Yandex SpeechKit, free 1M chars/mo, best natural Russian
  openai  — OpenAI tts-1-hd, ~$15/1M chars, good quality
  edge    — Microsoft Edge TTS, free, no key needed (default)

Install:
  pip install edge-tts requests openai

Usage:
  python fb2tts.py book.fb2
  python fb2tts.py book.fb2 --engine yandex --voice alena
  python fb2tts.py book.fb2 --engine openai --voice nova
  python fb2tts.py book.fb2 --chapters 1-10
  python fb2tts.py --list-voices --engine yandex
"""

import argparse
import asyncio
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf-8-sig"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Text chunking (each engine has its own char limit)
# ---------------------------------------------------------------------------

def split_chunks(text: str, max_size: int) -> list:
    if len(text) <= max_size:
        return [text]
    chunks = []
    sentences = re.split(r"(?<=[.!?])\s+", text)
    current = ""
    for s in sentences:
        if len(current) + len(s) + 1 > max_size:
            if current:
                chunks.append(current.strip())
            if len(s) > max_size:
                for i in range(0, len(s), max_size):
                    chunks.append(s[i : i + max_size])
                current = ""
            else:
                current = s
        else:
            current = (current + " " + s).strip() if current else s
    if current:
        chunks.append(current.strip())
    return chunks


# ---------------------------------------------------------------------------
# TTS Engines
# ---------------------------------------------------------------------------

class EdgeEngine:
    """Microsoft Edge TTS — free, no API key, decent quality."""

    def __init__(self, voice="ru-RU-SvetlanaNeural"):
        self.voice = voice

    async def synthesize(self, text: str) -> bytes:
        import edge_tts, tempfile
        tmp = Path(tempfile.mktemp(suffix=".mp3"))
        await edge_tts.Communicate(text, self.voice).save(str(tmp))
        data = tmp.read_bytes()
        tmp.unlink()
        return data

    @staticmethod
    async def list_voices():
        import edge_tts
        voices = await edge_tts.list_voices()
        return [(v["ShortName"], v["FriendlyName"]) for v in voices if v["Locale"].startswith("ru-")]


class YandexEngine:
    """Yandex SpeechKit — best natural Russian, free 1M chars/month.

    Setup:
      1. console.yandex.cloud -> create cloud + folder
      2. IAM -> Service accounts -> create account -> add role ai.speechkit.tts
      3. Service account -> API keys -> create key
      4. Set env: YANDEX_API_KEY=<key>  YANDEX_FOLDER_ID=<folder_id>
    """

    URL = "https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize"
    VOICES = ["alena", "filipp", "jane", "omazh", "zahar", "ermil"]
    CHUNK = 4500

    def __init__(self, api_key: str, folder_id: str, voice="alena", emotion="neutral", speed=1.0):
        self.api_key = api_key
        self.folder_id = folder_id
        self.voice = voice
        self.emotion = emotion
        self.speed = speed

    def _call(self, text: str) -> bytes:
        import requests
        r = requests.post(
            self.URL,
            headers={"Authorization": f"Api-Key {self.api_key}"},
            data={
                "text": text,
                "lang": "ru-RU",
                "voice": self.voice,
                "emotion": self.emotion,
                "speed": str(self.speed),
                "format": "mp3",
                "folderId": self.folder_id,
            },
            timeout=90,
        )
        r.raise_for_status()
        return r.content

    async def synthesize(self, text: str) -> bytes:
        chunks = split_chunks(text, self.CHUNK)
        parts = [await asyncio.to_thread(self._call, c) for c in chunks]
        return b"".join(parts)

    @staticmethod
    async def list_voices():
        voices = {
            "alena":  "Alena — female, warm (premium)",
            "filipp": "Filipp — male, calm (premium)",
            "zahar":  "Zahar — male, friendly",
            "jane":   "Jane — female, energetic",
            "omazh":  "Omazh — female, strict",
            "ermil":  "Ermil — male, neutral",
        }
        return list(voices.items())


class OpenAIEngine:
    """OpenAI TTS — tts-1-hd, good Russian, ~$15/1M chars."""

    VOICES = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]
    CHUNK = 4000

    def __init__(self, api_key: str, voice="nova", model="tts-1-hd"):
        self.api_key = api_key
        self.voice = voice
        self.model = model

    def _call(self, text: str) -> bytes:
        from openai import OpenAI
        return OpenAI(api_key=self.api_key).audio.speech.create(
            model=self.model, voice=self.voice, input=text, response_format="mp3"
        ).read()

    async def synthesize(self, text: str) -> bytes:
        chunks = split_chunks(text, self.CHUNK)
        parts = [await asyncio.to_thread(self._call, c) for c in chunks]
        return b"".join(parts)

    @staticmethod
    async def list_voices():
        return [(v, f"OpenAI {v}") for v in OpenAIEngine.VOICES]


# ---------------------------------------------------------------------------
# FB2 Parser
# ---------------------------------------------------------------------------

def get_ns_uri(root):
    return root.tag[1 : root.tag.index("}")] if root.tag.startswith("{") else None


def elem_to_text(elem):
    parts = [elem.text or ""]
    for child in elem:
        local = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if local not in ("image", "binary", "annotation"):
            parts.append(elem_to_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def parse_fb2(path: Path) -> list:
    """Returns list of (title, text) tuples — one per chapter."""
    root = ET.parse(path).getroot()
    ns = get_ns_uri(root)

    def tag(name):
        return f"{{{ns}}}{name}" if ns else name

    chapters = []

    def process(section):
        title_elem = section.find(tag("title"))
        title = " ".join(elem_to_text(title_elem).split()) if title_elem is not None else ""

        paragraphs, subs = [], []
        for child in section:
            local = child.tag.split("}")[-1] if "}" in child.tag else child.tag
            if local == "section":
                subs.append(child)
            elif local in ("p", "v"):
                t = " ".join(elem_to_text(child).split())
                if t:
                    paragraphs.append(t)
            elif local == "subtitle":
                t = " ".join(elem_to_text(child).split())
                if t:
                    paragraphs.append(f"\n{t}\n")
            elif local == "empty-line":
                paragraphs.append("")

        text = "\n".join(paragraphs)
        if text.strip():
            chapters.append((title or f"Глава {len(chapters) + 1}", text))
        for s in subs:
            process(s)

    body = root.find(f".//{tag('body')}")
    if body is None:
        raise ValueError("No <body> in FB2 file")

    for child in body:
        local = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if local == "section":
            process(child)

    return chapters


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

def slugify(text, max_len=60):
    return re.sub(r"\s+", "_", re.sub(r"[^\w\s-]", "", text).strip())[:max_len]


async def render_chapter(num, title, text, out_dir, engine, skip_existing):
    filename = out_dir / f"{num:03d}_{slugify(title)}.mp3"
    if skip_existing and filename.exists():
        print(f"  [{num:03d}] skip: {filename.name}")
        return
    audio = await engine.synthesize(text)
    filename.write_bytes(audio)
    print(f"  [{num:03d}] {title[:55]:<55} {len(audio)//1024:>5} KB")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_engine(args):
    e = args.engine
    if e == "edge":
        try:
            import edge_tts
        except ImportError:
            print("pip install edge-tts")
            sys.exit(1)
        return EdgeEngine(voice=args.voice or "ru-RU-SvetlanaNeural")

    if e == "yandex":
        key = args.api_key or os.environ.get("YANDEX_API_KEY")
        fid = args.folder_id or os.environ.get("YANDEX_FOLDER_ID")
        if not key or not fid:
            print("Yandex requires YANDEX_API_KEY + YANDEX_FOLDER_ID (env or --api-key/--folder-id)")
            print("Setup: https://cloud.yandex.com/en/docs/speechkit/quickstart/tts-quickstart-v1")
            sys.exit(1)
        try:
            import requests
        except ImportError:
            print("pip install requests")
            sys.exit(1)
        return YandexEngine(key, fid, voice=args.voice or "alena", emotion=args.emotion or "neutral")

    if e == "openai":
        key = args.api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            print("OpenAI requires OPENAI_API_KEY (env or --api-key)")
            sys.exit(1)
        try:
            import openai
        except ImportError:
            print("pip install openai")
            sys.exit(1)
        return OpenAIEngine(key, voice=args.voice or "nova")

    print(f"Unknown engine: {e}. Use: edge | yandex | openai")
    sys.exit(1)


async def main():
    p = argparse.ArgumentParser(description="Convert FB2 to MP3 audiobook")
    p.add_argument("fb2", nargs="?", help=".fb2 file path")
    p.add_argument("--engine", default="edge", choices=["edge", "yandex", "openai"])
    p.add_argument("--voice", help="TTS voice name")
    p.add_argument("--out", help="Output directory")
    p.add_argument("--chapters", help="Range: 1-10 or single: 5")
    p.add_argument("--api-key", dest="api_key", help="API key (or use env var)")
    p.add_argument("--folder-id", dest="folder_id", help="Yandex folder ID")
    p.add_argument("--emotion", default="neutral", help="Yandex: neutral|good|evil")
    p.add_argument("--list-voices", action="store_true")
    p.add_argument("--no-skip", action="store_true", help="Re-render existing chapters")
    args = p.parse_args()

    if args.list_voices:
        engines = {"edge": EdgeEngine, "yandex": YandexEngine, "openai": OpenAIEngine}
        cls = engines.get(args.engine, EdgeEngine)
        print(f"Voices for --engine {args.engine}:")
        for name, desc in await cls.list_voices():
            print(f"  {name:<35} {desc}")
        return

    if not args.fb2:
        p.print_help()
        sys.exit(1)

    fb2_path = Path(args.fb2)
    if not fb2_path.exists():
        print(f"File not found: {fb2_path}")
        sys.exit(1)

    out_dir = Path(args.out) if args.out else fb2_path.parent / fb2_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    engine = build_engine(args)

    print(f"Parsing {fb2_path.name}...")
    chapters = parse_fb2(fb2_path)
    print(f"Found {len(chapters)} chapters -> {out_dir}")
    print(f"Engine: {args.engine}  Voice: {getattr(engine, 'voice', '?')}\n")

    ch_range = None
    if args.chapters:
        parts = args.chapters.split("-")
        ch_range = (int(parts[0]), int(parts[-1]))

    for i, (title, text) in enumerate(chapters, 1):
        if ch_range and not (ch_range[0] <= i <= ch_range[1]):
            continue
        await render_chapter(i, title, text, out_dir, engine, not args.no_skip)

    print(f"\nDone -> {out_dir}")


if __name__ == "__main__":
    asyncio.run(main())
