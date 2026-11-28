"""Add a devlog entry, rebuild the site and (with --publish) push it to GitHub Pages.

python3 -I blog/new_post.py --title "..." --summary "..." --tags a,b \
    --image /abs/shot.png [--image ...] --body-file body.md [--publish]

Images are downscaled to 1600 px wide JPEG into media/<slug>/ and named img1.jpg, img2.jpg...
In the body, refer to them as {img1}, {img2}... (replaced by the right path), e.g.
  ![Pantalla de subtítulos a 30 fps]({img1})
Body from --body-file or stdin.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "entrada"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--tags", default="")
    ap.add_argument("--image", action="append", default=[], type=Path)
    ap.add_argument("--body-file", type=Path)
    ap.add_argument("--date", help="ISO date-time; default now")
    ap.add_argument("--publish", action="store_true")
    a = ap.parse_args()

    date = datetime.fromisoformat(a.date) if a.date else datetime.now().replace(second=0, microsecond=0)
    slug = f"{date:%Y%m%d-%H%M}-{slugify(a.title)}"
    body = a.body_file.read_text() if a.body_file else sys.stdin.read()

    media = ROOT / "media" / slug
    for n, img in enumerate(a.image, 1):
        if not img.exists():
            sys.exit(f"image not found: {img}")
        media.mkdir(parents=True, exist_ok=True)
        dst = media / f"img{n}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(img),
                        "-vf", "scale='min(1600,iw)':-2", "-q:v", "3", str(dst)], check=True)
        body = body.replace(f"{{img{n}}}", f"media/{slug}/img{n}.jpg")

    post = ROOT / "posts" / f"{slug}.md"
    post.parent.mkdir(exist_ok=True)
    post.write_text(f"---\ntitle: {a.title}\ndate: {date:%Y-%m-%dT%H:%M}\nsummary: {a.summary}\n"
                    f"tags: {a.tags}\n---\n{body.strip()}\n")
    print(f"post: {post}")
    subprocess.run([sys.executable, "-I", str(ROOT / "build.py")], check=True)
    if a.publish:
        subprocess.run([str(ROOT / "publish.sh"), f"Entrada: {a.title}"], check=True)


if __name__ == "__main__":
    main()
