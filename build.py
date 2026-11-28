"""Builds the devlog: blog/posts/*.md -> blog/docs/ (served by GitHub Pages from /docs).

Standard library only. Run: python3 -I blog/build.py

Post file: posts/YYYYMMDD-HHMM-slug.md
  ---
  title: Día 1 — El juego arranca
  date: 2026-11-28T08:30
  summary: Una línea.
  tags: arranque, menús
  cover: media/<slug>/cover.jpg        (optional; else the first image)
  ---
  Markdown body. Extra block:
  ```metrics
  FPS en menús | 30 | estables 320 s
  RAM del proceso | 2,5 GB | pico
  ```
"""

from __future__ import annotations

import html
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS = ROOT / "posts"
OUT = ROOT / "docs"
SITE_TITLE = "VI · MAC DEVLOG"
SITE_SUB = "Port nativo en Apple Silicon — diario técnico"
MONTHS = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]


# ------------------------------------------------------------------ markdown (small subset)

def inline(text: str) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)",
                  lambda m: f'<img src="{m.group(2)}" alt="{m.group(1)}" loading="lazy">', text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def metrics(lines: list[str]) -> str:
    tiles = []
    for line in lines:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 2:
            continue
        note = f'<span class="m-note">{inline(parts[2])}</span>' if len(parts) > 2 and parts[2] else ""
        tiles.append(f'<div class="metric"><span class="m-label">{inline(parts[0])}</span>'
                     f'<span class="m-value">{inline(parts[1])}</span>{note}</div>')
    return f'<div class="metrics">{"".join(tiles)}</div>'


def figure(line: str) -> str | None:
    m = re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)\)", line.strip())
    if not m:
        return None
    alt, src = html.escape(m.group(1)), m.group(2)
    cap = f"<figcaption>{alt}</figcaption>" if alt else ""
    return (f'<figure><a class="shot" href="{src}" data-lightbox><img src="{src}" alt="{alt}" '
            f'loading="lazy"></a>{cap}</figure>')


def markdown(src: str) -> str:
    lines = src.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            lang = line[3:].strip()
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            out.append(metrics(body) if lang == "metrics"
                       else f"<pre><code>{html.escape(chr(10).join(body))}</code></pre>")
            continue
        if not line.strip():
            i += 1
            continue
        if m := re.match(r"(#{1,4})\s+(.*)", line):
            n = min(len(m.group(1)) + 1, 4)
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            i += 1
            continue
        if fig := figure(line):
            out.append(fig)
            i += 1
            continue
        if line.startswith(">"):
            body = []
            while i < len(lines) and lines[i].startswith(">"):
                body.append(lines[i][1:].strip())
                i += 1
            out.append(f"<blockquote>{inline(' '.join(body))}</blockquote>")
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<div class="table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
            continue
        if re.match(r"(\s*[-*]|\s*\d+\.)\s+", line):
            ordered = bool(re.match(r"\s*\d+\.", line))
            items = []
            while i < len(lines) and re.match(r"(\s*[-*]|\s*\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^(\s*[-*]|\s*\d+\.)\s+", "", lines[i]))
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip():
                    items[-1] += " " + lines[i].strip()
                    i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,4}\s|```|>|\||\s*[-*]\s|\s*\d+\.\s|!\[)", lines[i]):
            para.append(lines[i].strip())
            i += 1
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
        else:
            i += 1
    return "\n".join(out)


# ------------------------------------------------------------------ posts

def parse(path: Path) -> dict:
    text = path.read_text()
    meta: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        head, body = text[3:].split("\n---", 1)
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    slug = path.stem
    date = datetime.fromisoformat(meta.get("date", slug[:8]))
    imgs = re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", body)
    return {
        "slug": slug, "title": meta.get("title", slug), "summary": meta.get("summary", ""),
        "date": date, "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
        "cover": meta.get("cover") or (imgs[0] if imgs else ""), "body": body.strip(),
    }


def nice_date(d: datetime) -> str:
    return f"{d.day:02d} {MONTHS[d.month - 1]} {d.year} · {d:%H:%M}"


def page(title: str, body: str, depth: int, desc: str = "") -> str:
    up = "../" * depth
    return f"""<!doctype html>
<html lang="es"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#3d2244">
<meta name="description" content="{html.escape(desc or SITE_SUB)}">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="{up}assets/style.css">
<link rel="alternate" type="application/atom+xml" href="{up}feed.xml">
</head><body>
<div class="bg" aria-hidden="true"><i></i><i></i><i></i></div>
{body}
<script src="{up}assets/app.js" defer></script>
</body></html>
"""


def header(depth: int, crumb: str = "") -> str:
    up = "../" * depth
    tail = f'<span class="crumb">{html.escape(crumb)}</span>' if crumb else ""
    return (f'<header class="top"><a class="brand" href="{up}index.html">{SITE_TITLE}</a>{tail}'
            f'<span class="status"><b></b>EN DESARROLLO</span></header>')


def hints(*pairs: tuple[str, str]) -> str:
    return '<nav class="hints">' + "".join(f'<span><kbd>{k}</kbd>{v}</span>' for k, v in pairs) + "</nav>"


def build() -> None:
    posts = sorted((parse(p) for p in POSTS.glob("*.md")), key=lambda p: p["date"], reverse=True)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "p").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if (ROOT / "media").exists():
        shutil.copytree(ROOT / "media", OUT / "media")
    (OUT / ".nojekyll").write_text("")

    # index: menu list + featured preview
    items = []
    for n, p in enumerate(posts):
        tags = "".join(f"<em>{html.escape(t)}</em>" for t in p["tags"][:3])
        cover = f'<img src="{p["cover"]}" alt="" loading="lazy">' if p["cover"] else ""
        items.append(
            f'<li><a class="item" href="p/{p["slug"]}.html" data-idx="{n}">'
            f'<span class="i-num">{len(posts) - n:02d}</span>'
            f'<span class="i-main"><span class="i-title">{html.escape(p["title"])}</span>'
            f'<span class="i-date">{nice_date(p["date"])}</span></span>'
            f'<span class="i-cover">{cover}</span>'
            f'<span class="i-sum">{html.escape(p["summary"])}</span><span class="i-tags">{tags}</span></a></li>')
    latest = posts[0] if posts else None
    hero = ""
    if latest:
        hero = (f'<section class="hero"><p class="kicker">ÚLTIMA ENTRADA</p>'
                f'<h1>{html.escape(latest["title"])}</h1><p class="lead">{html.escape(latest["summary"])}</p>'
                f'<a class="cta" href="p/{latest["slug"]}.html">LEER <span>›</span></a></section>')
    body = (header(0) + '<main class="index">'
            f'<div class="intro"><h2 class="screen-title">ENTRADAS</h2><p>{SITE_SUB}. '
            f'{len(posts)} {"entrada" if len(posts) == 1 else "entradas"}.</p></div>{hero}'
            f'<ol class="menu">{"".join(items)}</ol></main>'
            + hints(("↑↓", "NAVEGAR"), ("↵", "LEER")))
    (OUT / "index.html").write_text(page(SITE_TITLE, body, 0))

    # posts
    for n, p in enumerate(posts):
        newer = posts[n - 1] if n > 0 else None
        older = posts[n + 1] if n + 1 < len(posts) else None
        content = markdown(p["body"]).replace('src="media/', 'src="../media/').replace('href="media/', 'href="../media/')
        tags = "".join(f"<em>{html.escape(t)}</em>" for t in p["tags"])
        nav = '<nav class="pager">'
        nav += f'<a href="{older["slug"]}.html"><small>ANTERIOR</small>{html.escape(older["title"])}</a>' if older else "<span></span>"
        nav += f'<a class="next" href="{newer["slug"]}.html"><small>SIGUIENTE</small>{html.escape(newer["title"])}</a>' if newer else "<span></span>"
        nav += "</nav>"
        body = (header(1, "ENTRADA") + f'<main class="post"><article>'
                f'<p class="kicker">{nice_date(p["date"])}</p><h1>{html.escape(p["title"])}</h1>'
                f'<p class="lead">{html.escape(p["summary"])}</p><p class="tags">{tags}</p>'
                f'<div class="content">{content}</div></article>{nav}</main>'
                + hints(("←", "ANTERIOR"), ("→", "SIGUIENTE"), ("ESC", "VOLVER"))
                + '<div class="lightbox" hidden><img alt=""></div>')
        (OUT / "p" / f"{p['slug']}.html").write_text(page(f"{p['title']} — {SITE_TITLE}", body, 1, p["summary"]))

    # feed
    entries = "".join(
        f"<entry><title>{html.escape(p['title'])}</title><id>{p['slug']}</id>"
        f"<link href=\"p/{p['slug']}.html\"/><updated>{p['date'].isoformat()}:00Z</updated>"
        f"<summary>{html.escape(p['summary'])}</summary></entry>" for p in posts)
    updated = posts[0]["date"].isoformat() if posts else "2026-01-01T00:00"
    (OUT / "feed.xml").write_text(f'<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom">'
                                  f"<title>{SITE_TITLE}</title><id>vi-mac-devlog</id><updated>{updated}:00Z</updated>{entries}</feed>")
    print(f"built {len(posts)} posts -> {OUT}")


if __name__ == "__main__":
    build()
