"""
OCR bawaan Windows (Windows.Media.Ocr) lewat ocr_win.ps1, tanpa paket Python tambahan.

read_lines(img) -> [{"text", "x", "y", "w", "h"}] dalam koordinat gambar asli.
Gambar diperbesar dulu (default 3x): teks di jendela scrcpy 342x733 terlalu kecil untuk OCR.
Satu panggilan sekitar 1 detik (start PowerShell), jadi hanya dipakai sesekali (locator).
"""
import json
import logging
import subprocess
import tempfile
from pathlib import Path

import cv2

logger = logging.getLogger(__name__)

SCRIPT = Path(__file__).with_name("ocr_win.ps1")
TIMEOUT = 30


def read_lines_many(images, scale=3):
    """OCR beberapa gambar (BGR) sekaligus dalam satu proses PowerShell."""
    if not images:
        return []
    with tempfile.TemporaryDirectory(prefix="eatv_ocr_") as tmp:
        paths = []
        for i, img in enumerate(images):
            p = Path(tmp) / f"img{i}.png"
            big = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            cv2.imwrite(str(p), big)
            paths.append(str(p))
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), *paths]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if out.returncode != 0:
            raise RuntimeError(f"OCR gagal: {out.stderr.strip()[:300]}")
        by_file = {}
        for line in out.stdout.splitlines():
            line = line.strip()
            if line.startswith("{"):
                d = json.loads(line, strict=False)
                by_file[d["file"]] = d.get("lines") or []
    results = []
    for p in paths:
        lines = []
        for ln in by_file.get(p, []):
            lines.append({"text": ln["text"], "x": ln["x"] / scale, "y": ln["y"] / scale,
                          "w": ln["w"] / scale, "h": ln["h"] / scale})
        results.append(lines)
    return results


def read_lines(img, scale=3):
    return read_lines_many([img], scale)[0]
