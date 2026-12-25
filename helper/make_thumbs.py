"""Make a small WebP card thumbnail for every project in portfolio.json.

    pip install -r helper/requirements.txt
    python helper/make_thumbs.py            # only missing or outdated thumbnails
    python helper/make_thumbs.py --force    # all of them again

Takes the first image of each project, cuts it from the top to 1 : 0.72
(width : height), resizes it to 640 px wide and saves it next to the image:

    images/<project>/1.png  ->  images/<project>/thumb.webp
    images/<name>.png       ->  images/<name>-thumb.webp   (many projects share
                                this folder, so one thumb.webp would collide)

portfolio.json and the original images are only read, never written.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "images"
WIDTH, RATIO, QUALITY = 640, 0.72, 80
EXIF_DESCRIPTION = 0x010E  # holds the fingerprint of the source image


def source_path(url):
    """Map a public image URL to the file in this repo."""
    _, found, rest = unquote(urlparse(url).path).partition("/images/")
    path = (IMAGES / rest).resolve()
    if not found or not path.is_relative_to(IMAGES):
        raise ValueError(f"not an image of this repo: {url}")
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {path.relative_to(ROOT)}")
    return path


def thumb_path(src):
    return src.with_name(f"{src.stem}-thumb.webp" if src.parent == IMAGES else "thumb.webp")


def fingerprint(src):
    return "src:" + hashlib.sha256(src.read_bytes()).hexdigest()[:16]


def up_to_date(src, thumb, by_content):
    if not thumb.exists():
        return False
    if not by_content:
        return thumb.stat().st_mtime > src.stat().st_mtime
    with Image.open(thumb) as im:
        return im.getexif().get(EXIF_DESCRIPTION) == fingerprint(src)


def make(src, thumb):
    with Image.open(src) as im:
        im = im.convert("RGBA" if im.has_transparency_data else "RGB")
    w, h = im.size
    cut = min(h, round(w * RATIO))  # shorter image: keep its full height
    im = im.crop((0, 0, w, cut)).resize((WIDTH, round(WIDTH * cut / w)), Image.Resampling.LANCZOS)
    exif = Image.Exif()
    exif[EXIF_DESCRIPTION] = fingerprint(src)
    tmp = thumb.with_suffix(".tmp")
    try:
        im.save(tmp, "WEBP", quality=QUALITY, method=6, exif=exif)
        os.replace(tmp, thumb)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description="Make thumbnails for all projects.")
    ap.add_argument("--force", action="store_true", help="remake every thumbnail")
    ap.add_argument("--by-content", action="store_true",
                    help="compare the source image itself, not file dates (GitHub Actions: "
                         "a fresh checkout has no useful dates)")
    args = ap.parse_args()

    projects = json.loads((ROOT / "portfolio.json").read_text(encoding="utf-8"))
    made = skipped = failed = 0
    owner = {}  # thumbnail -> source image, to catch two images wanting one thumbnail
    for p in projects:
        try:
            src = source_path(p["images"][0])
            thumb = thumb_path(src)
            if owner.setdefault(thumb, src) != src:
                raise ValueError(f"{thumb.relative_to(ROOT)} already belongs to {owner[thumb].name}")
            if not args.force and up_to_date(src, thumb, args.by_content):
                skipped += 1
                continue
            make(src, thumb)
            made += 1
            print(f"made    {thumb.relative_to(ROOT).as_posix()}")
        except Exception as e:  # one bad image must not stop the rest
            failed += 1
            print(f"FAILED  id {p.get('id')}: {e}", file=sys.stderr)

    total = sum(t.stat().st_size for t in owner if t.exists())
    print(f"{made} made, {skipped} skipped, {failed} failed, {total / 1e6:.2f} MB in total")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
