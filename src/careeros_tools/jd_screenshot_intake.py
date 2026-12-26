"""Download job description screenshot emails and save raw OCR with source metadata."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import tempfile
from pathlib import Path

from .gmail_client import (
    connect,
    header,
    iter_images,
    iter_messages,
    mime_parts,
    read_part,
)
from .ocr import bytes_to_text

LINKEDIN_URL = re.compile(r"https?://(?:[\w-]+\.)?linkedin\.com/jobs/view/(\d+)", re.I)


def source_links(service, message: dict) -> list[str]:
    links: set[str] = set()
    for part in mime_parts(message.get("payload", {})):
        if part.get("mimeType") in {"text/plain", "text/html"} and not part.get("filename"):
            raw_body = read_part(service, message["id"], part).decode("utf-8", errors="replace")
            body = html.unescape(raw_body)
            links.update(
                f"https://www.linkedin.com/jobs/view/{job_id}/"
                for job_id in LINKEDIN_URL.findall(body)
            )
    return sorted(links)


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temp = Path(handle.name)
        try:
            handle.write(text)
            handle.flush()
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def process_message(service, message: dict, output: Path, language: str = "eng") -> int:
    subject = header(message.get("payload", {}), "Subject")
    if not re.match(r"^\s*JOB(?:\b|$)", subject, re.I):
        return 0
    msg_id = message["id"]
    # Don't use arbitrary MIME filenames or subjects as output paths.
    message_key = hashlib.sha256(msg_id.encode()).hexdigest()[:20]
    links = source_links(service, message)
    new = 0
    for index, (filename, image) in enumerate(iter_images(service, message), 1):
        digest = hashlib.sha256(image).hexdigest()
        stem = f"{message_key}-{index:02d}-{digest[:16]}"
        txt_path, meta_path = output / f"{stem}.txt", output / f"{stem}.json"
        if txt_path.exists() and meta_path.exists():
            continue
        suffix = Path(filename).suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}:
            suffix = ".png"
        text = bytes_to_text(image, suffix=suffix, language=language)
        if not text:
            raise ValueError(f"No OCR text from attachment {index} in message {msg_id}")
        metadata = {
            "gmail_message_id": msg_id,
            "gmail_thread_id": message.get("threadId"),
            "subject": subject,
            "received_timestamp_ms": message.get("internalDate"),
            "source_urls": links,
            "filename": filename,
            "sha256": digest,
            "text_file": txt_path.name,
            "review_status": "unreviewed_ocr",
        }
        atomic_write(txt_path, text + "\n")
        atomic_write(meta_path, json.dumps(metadata, indent=2, ensure_ascii=False) + "\n")
        new += 1
    return new


def main() -> int:
    from .config import load_settings

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=None, help="Path to TOML/JSON config file")
    parser.add_argument("--credentials", type=Path, default=None)
    parser.add_argument("--token", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--llm-wiki", type=Path, default=None)
    parser.add_argument("--query", default=None)
    parser.add_argument("--language", default=None)
    args = parser.parse_args()

    settings = load_settings(args.config)
    credentials = (args.credentials or settings.gmail.credentials_path).expanduser()
    token = (args.token or settings.gmail.token_path).expanduser()
    output = (args.output or settings.jd_intake.output_dir).expanduser()
    query = args.query or settings.jd_intake.query
    language = args.language or settings.jd_intake.language
    _ = (args.llm_wiki or settings.llm_wiki_dir).expanduser()

    service = connect(credentials, token)
    total = failures = 0
    for message in iter_messages(service, query):
        try:
            total += process_message(service, message, output, language)
        except Exception as exc:
            failures += 1
            print(f"Failed message {message['id']}: {type(exc).__name__}", file=sys.stderr)
    print(f"Saved {total} new OCR file(s); {failures} message(s) failed. Output: {output}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
