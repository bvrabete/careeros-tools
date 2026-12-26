"""Tesseract wrapper; no Python OCR package or cloud service required."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path


def image_to_text(image: Path, language: str = "eng", psm: int = 3) -> str:
    executable = shutil.which("tesseract")
    if not executable:
        raise RuntimeError("Install tesseract-ocr and the appropriate language pack first.")
    result = subprocess.run(
        [executable, str(image), "stdout", "-l", language, "--psm", str(psm)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=True, timeout=180,
    )
    return result.stdout.strip()


def bytes_to_text(data: bytes, suffix: str = ".png", language: str = "eng") -> str:
    # Keep temporary images outside the repo and remove them automatically.
    with tempfile.TemporaryDirectory() as directory:
        image = Path(directory) / ("screenshot" + suffix)
        image.write_bytes(data)
        return image_to_text(image, language=language)


def main() -> int:
    parser = argparse.ArgumentParser(description="OCR a local screenshot")
    parser.add_argument("image", type=Path)
    parser.add_argument("--language", default="eng")
    args = parser.parse_args()
    print(image_to_text(args.image, args.language))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
