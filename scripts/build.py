#!/usr/bin/env python3
"""Generate the static site from data/videos.json.

Edit the JSON, then run: python3 scripts/build.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "videos.json"
SITE = "https://nfl.sportsinthenumbers.com"
PARENT_SITE = "https://sportsinthenumbers.com"
# One measurement ID for every page. scripts/build.py injects the snippet.
GA_MEASUREMENT_ID = "G-GXXD6KZLJ0"

MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

DISCLOSURE = (
    "Visuals are generated stat graphics with AI elements. "
    "Not affiliated with the NFL or any team. "
    "No NFL or team logos. No player photos."
)

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def fmt_date(iso: str) -> str:
    year, month, day = iso.split("-")
    return f"{MONTHS[int(month) - 1]} {int(day)}, {year}"


def load() -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    channel = data["channel"]
    if "sub_confirmation=1" not in channel["subscribeUrl"]:
        raise SystemExit("channel.subscribeUrl must include sub_confirmation=1")
    excluded = {item["id"] for item in data.get("excluded", [])}
    videos = data["videos"]
    ids = [video["id"] for video in videos]
    slugs = [video["slug"] for video in videos]
    if len(ids) != len(set(ids)):
        raise SystemExit("Duplicate video id")
    if len(slugs) != len(set(slugs)):
        raise SystemExit("Duplicate slug")
    for video in videos:
        if video["id"] in excluded:
            raise SystemExit(f"{video['id']} is in the excluded list")
        if not SLUG_RE.match(video["slug"]):
            raise SystemExit(f"Bad slug: {video['slug']}")
        if not DATE_RE.match(video["date"]):
            raise SystemExit(f"Bad date on {video['id']}")
        if video["format"] not in {"short", "long"}:
            raise SystemExit(f"format must be short or long on {video['id']}")
        if not video.get("highlights") or not video.get("stats"):
            raise SystemExit(f"{video['id']} needs highlights and stats")
        for group in video["stats"]:
            if not group.get("group") or not group.get("items"):
                raise SystemExit(f"Empty stat group on {video['id']}")
            for item in group["items"]:
                if not item.get("label") or not item.get("value") or not item.get("sources"):
                    raise SystemExit(f"Incomplete stat on {video['id']}: {item.get('label')}")
                for source in item["sources"]:
                    if not source.get("name"):
                        raise SystemExit(f"Source missing name on {video['id']}")
                    url = source.get("url")
                    if url and not url.startswith("https://"):
                        raise SystemExit(f"Source URL must be https on {video['id']}: {url}")
    return data


def json_ld(obj: dict) -> str:
    raw = json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{raw}</script>'


def ga_snippet() -> str:
    gid = esc(GA_MEASUREMENT_ID)
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{gid}');
  </script>"""


def head(prefix: str, title: str, description: str, canonical_path: str, extra: str = "") -> str:
    canonical = SITE + canonical_path
    image = SITE + "/assets/og.jpg"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {ga_snippet()}
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="robots" content="index, follow">
  <meta name="theme-color" content="#07090f">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:site_name" content="Football In the Numbers">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:image" content="{image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Football In the Numbers night-stadium banner">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{image}">
  <link rel="icon" href="{prefix}favicon.ico" sizes="any">
  <link rel="icon" type="image/png" href="{prefix}assets/favicon-32.png" sizes="32x32">
  <link rel="apple-touch-icon" href="{prefix}assets/apple-touch-icon.png">
  <link rel="stylesheet" href="{prefix}css/styles.css">
  {extra}
</head>
"""


def header(prefix: str, channel: dict, current: str) -> str:
    home = f"{prefix}index.html"
    about = f"{prefix}about.html"

    def nav(href: str, label: str, key: str) -> str:
        current_attr = ' aria-current="page"' if current == key else ""
        return f'<a href="{href}"{current_attr}>{label}</a>'

    return f"""<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{home}">
      <img src="{prefix}assets/mark.png" alt="" width="258" height="139">
      <span class="brand-name">
        <span class="brand-line">Football</span>
        <span class="brand-sub">In the Numbers</span>
      </span>
    </a>
    <nav class="nav" aria-label="Primary">
      {nav(home, "Home", "home")}
      {nav(about, "About", "about")}
      <a class="nav-parent" href="{PARENT_SITE}" rel="noopener noreferrer"><span class="nav-parent-full">Sports In The Numbers</span><span class="nav-parent-short">All sports ↗</span></a>
      <a class="btn" href="{esc(channel["subscribeUrl"])}" rel="noopener noreferrer">Subscribe</a>
    </nav>
  </div>
</header>
"""


def footer(prefix: str, channel: dict) -> str:
    return f"""<footer class="site-footer">
  <div class="wrap footer-inner">
    <div>
      <p class="footer-name">Football In the Numbers</p>
      <p class="parent-site"><a href="{PARENT_SITE}" rel="noopener noreferrer">Part of Sports In The Numbers</a></p>
      <p class="disclosure">{esc(DISCLOSURE)}</p>
    </div>
    <div>
      <nav class="footer-links" aria-label="Footer">
        <a href="{prefix}index.html">Home</a>
        <a href="{prefix}about.html">About</a>
        <a href="{esc(channel["url"])}" rel="noopener noreferrer">YouTube</a>
        <a href="{esc(channel["subscribeUrl"])}" rel="noopener noreferrer">Subscribe</a>
      </nav>
      <p class="copyright">© 2026 Football In the Numbers</p>
    </div>
  </div>
</footer>
"""


def page(prefix: str, channel: dict, current: str, title: str, description: str, canonical_path: str, body: str, extra_head: str = "") -> str:
    return (
        "<!-- Generated from data/videos.json by scripts/build.py. Edit the JSON, then rebuild. -->\n"
        + head(prefix, title, description, canonical_path, extra_head)
        + "<body>\n"
        + header(prefix, channel, current)
        + body
        + footer(prefix, channel)
        + "</body>\n</html>\n"
    )


def sources_html(sources: list[dict]) -> str:
    parts = []
    for source in sources:
        name = esc(source["name"])
        url = source.get("url")
        if url:
            parts.append(
                f'<a href="{esc(url)}" rel="noopener noreferrer">{name}</a>'
            )
        else:
            parts.append(name)
    label = "Source" if len(parts) == 1 else "Sources"
    return f'<p class="stat-sources">{label}: {" · ".join(parts)}</p>'


def render_home(data: dict) -> str:
    channel = data["channel"]
    cards = []
    for video in data["videos"]:
        highlight = video["highlights"][0]
        badge = "Short" if video["format"] == "short" else "Long-form"
        cards.append(
            f"""<a class="video-card" href="videos/{esc(video["slug"])}.html">
        <p class="video-card-meta"><span class="badge">{badge}</span> <time datetime="{esc(video["date"])}">{fmt_date(video["date"])}</time></p>
        <p class="video-card-value">{esc(highlight["value"])}</p>
        <p class="video-card-label">{esc(highlight["label"])}</p>
        <p class="video-card-detail">{esc(highlight.get("detail", ""))}</p>
        <h2 class="video-card-title">{esc(video["title"])}</h2>
        <p class="video-card-more">The numbers</p>
      </a>"""
        )
    description = (
        "Football In the Numbers is a faceless NFL stats channel. "
        "Watch the latest videos and read the sourced figures behind each one."
    )
    schema = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "Football In the Numbers",
            "url": SITE + "/",
            "description": description,
        }
    )
    body = f"""<main id="content">
  <section class="hero">
    <img src="assets/banner.jpg" alt="Night stadium banner with the Football In the Numbers logo" width="1920" height="1080">
  </section>
  <div class="wrap">
    <section class="intro">
      <p class="kicker">NFL stats, sourced</p>
      <h1>Football In the Numbers</h1>
      <p class="lede">A faceless NFL stats channel. Shorts and longer breakdowns stick to figures that were written down, with a source, before the video went up.</p>
      <p class="lede">Pick a video to watch it and read The Numbers: the locked stats behind that upload, each with a link to its source.</p>
      <p class="actions">
        <a class="btn" href="{esc(channel["subscribeUrl"])}" rel="noopener noreferrer">Subscribe</a>
        <a class="btn btn-ghost" href="{esc(channel["url"])}" rel="noopener noreferrer">Watch the channel</a>
      </p>
    </section>
    <section class="section" aria-labelledby="latest-heading">
      <div class="section-head">
        <h2 id="latest-heading">Latest videos</h2>
      </div>
      <div class="video-grid">
        {"".join(cards)}
      </div>
    </section>
  </div>
</main>
"""
    return page("", channel, "home", "Football In the Numbers | NFL Stats", description, "/", body, schema)


def render_about(data: dict) -> str:
    channel = data["channel"]
    description = (
        "About Football In the Numbers, a faceless NFL stats YouTube channel. "
        "How the figures are locked, sourced, and shown."
    )
    body = f"""<main id="content" class="wrap page prose">
  <img class="about-logo" src="assets/logo.png" alt="" width="377" height="289">
  <p class="kicker">The channel</p>
  <h1>About</h1>
  <p>Football In the Numbers is Chase's faceless NFL stats channel on YouTube. The videos are stat graphics: shorts, and the occasional longer breakdown, built from public numbers.</p>
  <p>This site is the public notebook for those videos. The home page lists the uploads that are public. Each video page has the title, the date, the player, a short summary, and The Numbers.</p>
  <h2>How a number gets on a page</h2>
  <ol>
    <li>The figure is taken from a public source and written into that video's stats lock.</li>
    <li>The video uses the locked figures.</li>
    <li>This site repeats the key figures from that lock and links the sources named there. It does not round them, update them, or fill in gaps.</li>
  </ol>
  <p>If a number is not on the video page, it was not locked for that video, and it is not added here.</p>
  <h2>What you will not find here</h2>
  <p>{esc(DISCLOSURE)} The channel is independent. It is not affiliated with, endorsed by, or connected to the NFL or any team.</p>
  <h2>Watch</h2>
  <ul>
    <li>Channel: <a href="{esc(channel["url"])}" rel="noopener noreferrer">Football In the Numbers on YouTube</a></li>
    <li>Channel ID: {esc(channel["id"])}</li>
    <li><a href="{esc(channel["subscribeUrl"])}" rel="noopener noreferrer">Subscribe</a></li>
  </ul>
</main>
"""
    return page("", channel, "about", "About | Football In the Numbers", description, "/about.html", body)


def render_video(data: dict, video: dict) -> str:
    channel = data["channel"]
    prefix = "../"
    badge = "Short" if video["format"] == "short" else "Long-form"
    player_class = "player-short" if video["format"] == "short" else "player-long"
    lede_class = "lede-grid lede-short" if video["format"] == "short" else "lede-grid"
    watch = f"https://www.youtube.com/watch?v={video['id']}"
    embed = f"https://www.youtube-nocookie.com/embed/{video['id']}"
    highlights = []
    for item in video["highlights"]:
        detail = item.get("detail", "")
        highlights.append(
            f"""<article class="highlight">
        <p class="highlight-value">{esc(item["value"])}</p>
        <p class="highlight-label">{esc(item["label"])}</p>
        <p class="highlight-detail">{esc(detail)}</p>
      </article>"""
        )
    groups = []
    for group in video["stats"]:
        cards = []
        for item in group["items"]:
            wide = " stat-wide" if item.get("wide") else ""
            cards.append(
                f"""<article class="stat{wide}">
            <p class="stat-label">{esc(item["label"])}</p>
            <p class="stat-value">{esc(item["value"])}</p>
            {sources_html(item["sources"])}
          </article>"""
            )
        groups.append(
            f"""<section class="stat-group">
        <h3>{esc(group["group"])}</h3>
        <div class="stat-grid">
          {"".join(cards)}
        </div>
      </section>"""
        )
    others = []
    for other in data["videos"]:
        if other["id"] == video["id"]:
            continue
        others.append(
            f"""<li><a href="{esc(other["slug"])}.html"><span>{esc(other["title"])}</span><small><time datetime="{esc(other["date"])}">{fmt_date(other["date"])}</time></small></a></li>"""
        )
    schema = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "VideoObject",
            "name": video["title"],
            "description": video["description"],
            "thumbnailUrl": f"https://i.ytimg.com/vi/{video['id']}/hqdefault.jpg",
            "uploadDate": video["date"],
            "embedUrl": embed,
            "url": watch,
            "publisher": {
                "@type": "Organization",
                "name": channel["name"],
                "url": channel["url"],
            },
        }
    )
    body = f"""<main id="content" class="wrap page">
  <p class="back"><a href="../index.html">All videos</a></p>
  <h1>{esc(video["title"])}</h1>
  <p class="meta-row"><span class="badge">{badge}</span> <time datetime="{esc(video["date"])}">{fmt_date(video["date"])}</time></p>
  <div class="{lede_class}">
    <div class="player {player_class}">
      <iframe src="{esc(embed)}" title="{esc(video["title"])}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
    </div>
    <div>
      <p class="summary">{esc(video["summary"])}</p>
      <p class="actions"><a class="btn btn-ghost" href="{esc(watch)}" rel="noopener noreferrer">Watch on YouTube</a></p>
    </div>
  </div>
  <section aria-labelledby="numbers-heading">
    <div class="section-head">
      <h2 id="numbers-heading">The Numbers</h2>
    </div>
    <p class="section-note">Key figures locked for this video. A number that was not locked is not listed. Links go to the sources named in the lock.</p>
    <div class="highlights">
      {"".join(highlights)}
    </div>
    {"".join(groups)}
  </section>
  <section class="more" aria-labelledby="more-heading">
    <div class="section-head">
      <h2 id="more-heading">More videos</h2>
    </div>
    <ul>
      {"".join(others)}
    </ul>
  </section>
</main>
"""
    title = f"{video['title']} | Football In the Numbers"
    canonical = f"/videos/{video['slug']}.html"
    return page(prefix, channel, "", title, video["description"], canonical, body, schema)


def render_sitemap(data: dict) -> str:
    dates = [video["date"] for video in data["videos"]]
    latest = max(dates) if dates else "2026-12-10"
    urls = [("/", latest), ("/about.html", latest)]
    urls.extend((f"/videos/{video['slug']}.html", video["date"]) for video in data["videos"])
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{SITE}{path}</loc>")
        lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    lines.append("")
    return "\n".join(lines)


def render_robots() -> str:
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"


def main() -> None:
    data = load()
    (ROOT / "index.html").write_text(render_home(data), encoding="utf-8")
    (ROOT / "about.html").write_text(render_about(data), encoding="utf-8")
    video_dir = ROOT / "videos"
    video_dir.mkdir(exist_ok=True)
    expected = set()
    for video in data["videos"]:
        name = f"{video['slug']}.html"
        expected.add(name)
        (video_dir / name).write_text(render_video(data, video), encoding="utf-8")
    for path in video_dir.glob("*.html"):
        if path.name not in expected:
            path.unlink()
    (ROOT / "sitemap.xml").write_text(render_sitemap(data), encoding="utf-8")
    (ROOT / "robots.txt").write_text(render_robots(), encoding="utf-8")
    print(f"Built {len(data['videos'])} video pages")


if __name__ == "__main__":
    main()
