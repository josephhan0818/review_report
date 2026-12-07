from __future__ import annotations

import html
import json
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "interviews.json"

FONT_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '  <link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@125,800;125,900&family=Inter:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&family=Noto+Sans+TC:wght@400;500;600&family=Noto+Serif+TC:wght@400;600&display=swap" rel="stylesheet">'
)

YT_PATTERNS = [
    re.compile(r"(?:youtu\.be/)([A-Za-z0-9_-]{11})"),
    re.compile(r"(?:youtube\.com/watch\?.*?[&?]v=|youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})"),
    re.compile(r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})"),
    re.compile(r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})"),
    re.compile(r"^([A-Za-z0-9_-]{11})$"),
]


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def extract_youtube_id(raw: str | None) -> str:
    if not raw:
        return ""
    text = raw.strip()
    if not text:
        return ""
    for pat in YT_PATTERNS:
        m = pat.search(text)
        if m:
            return m.group(1)
    return ""


def external_attrs(url: str) -> str:
    if url.startswith("http://") or url.startswith("https://"):
        return ' target="_blank" rel="noopener noreferrer"'
    return ""


def render_youtube_lite(
    *,
    video_id: str,
    title: str,
    aspect: str = "16/9",
    poster: str = "",
    play_caption: str = "",
    extra_class: str = "",
) -> str:
    aspect_cls = " is-vertical" if aspect == "9/16" else ""
    cls = f"youtube-lite{aspect_cls}{' ' + extra_class if extra_class else ''}"
    thumb_primary = poster if poster else f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg"
    fallback_attr = "" if poster else f' data-yt-fallback="https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"'
    caption_html = f'<span class="yt-play-caption">{esc(play_caption)}</span>' if play_caption else ""

    return (
        f'<div class="{cls}" data-youtube="{esc(video_id)}" data-title="{esc(title)}">\n'
        f'          <img src="{esc(thumb_primary)}"{fallback_attr} alt="{esc(title)}" loading="lazy">\n'
        f'          <div class="yt-overlay">\n'
        f'            <button type="button" class="youtube-play" aria-label="{esc(title)}">\n'
        f'              <svg viewBox="0 0 24 24" width="26" height="26" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>\n'
        f'            </button>\n'
        f'            {caption_html}\n'
        f'          </div>\n'
        f'        </div>'
    )


def render_head(
    *,
    lang_code: str,
    title: str,
    description: str,
    prefix: str,
    version: str,
    og_image: str,
    canonical_rel: str,
    zh_rel: str,
    en_rel: str,
    base_url: str,
    og_type: str = "website",
    json_ld: dict | None = None,
) -> str:
    og_locale = "zh_TW" if lang_code == "zh-Hant" else "en_US"
    canonical_url = f"{base_url.rstrip('/')}/{canonical_rel}"
    zh_url = f"{base_url.rstrip('/')}/{zh_rel}"
    en_url = f"{base_url.rstrip('/')}/{en_rel}"
    og_image_url = f"{base_url.rstrip('/')}/{og_image}"

    ld_block = ""
    if json_ld:
        ld_json = json.dumps(json_ld, ensure_ascii=False, indent=2)
        ld_block = f'\n  <script type="application/ld+json">\n{ld_json}\n  </script>'

    return f"""<!doctype html>
<html lang="{lang_code}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="ReView RePort">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical_url)}">
  <meta property="og:image" content="{esc(og_image_url)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{esc(og_image_url)}">
  <link rel="canonical" href="{esc(canonical_url)}">
  <link rel="alternate" hreflang="zh-Hant" href="{esc(zh_url)}">
  <link rel="alternate" hreflang="en" href="{esc(en_url)}">
  <link rel="alternate" hreflang="x-default" href="{esc(zh_url)}">
  {FONT_LINK}
  <link rel="stylesheet" href="{prefix}site.css?v={version}">
  <link rel="icon" type="image/png" sizes="512x512" href="{prefix}media/site-icon.png">
  <link rel="icon" href="{prefix}media/site-icon.ico" sizes="any">{ld_block}
</head>"""


def render_header(site: dict, lang: str, prefix: str, switch_href: str, is_home: bool) -> str:
    t = site[lang]
    home_file = "index.html" if lang == "zh" else "en.html"
    home_href = home_file if is_home else f"{prefix}{home_file}"
    anchor_prefix = "" if is_home else f"{prefix}{home_file}"
    switch_lang = "en" if lang == "zh" else "zh-Hant"
    nav_label = "主選單" if lang == "zh" else "Main navigation"
    skip_text = "跳到主要內容" if lang == "zh" else "Skip to content"

    return f"""<a class="skip-link" href="#main">{skip_text}</a>
<header class="site-header">
  <div class="bar">
    <a class="brand" href="{home_href}">
      <img class="brand-mark" src="{prefix}media/site-icon.png" alt="" width="36" height="36">
      <span class="brand-name">ReView RePort</span>
    </a>
    <nav class="site-nav" aria-label="{nav_label}">
      <a href="{anchor_prefix}#series">{esc(t['nav']['talent'])}</a>
      <a href="{anchor_prefix}#story">{esc(t['nav']['story'])}</a>
      <a href="{anchor_prefix}#join">{esc(t['nav']['join'])}</a>
      <a class="language-switch" href="{switch_href}" hreflang="{switch_lang}" lang="{switch_lang}">{esc(t['nav']['langSwitch'])}</a>
    </nav>
  </div>
</header>"""


def render_footer(site: dict, lang: str, prefix: str, is_home: bool) -> str:
    t = site[lang]
    home_file = "index.html" if lang == "zh" else "en.html"
    anchor_prefix = "" if is_home else f"{prefix}{home_file}"
    tagline = (
        "台灣 X 歐洲 永續設計資料庫"
        if lang == "zh"
        else "Taiwan X Europe Sustainable Design Directory"
    )
    credit = (
        "ReView RePort · Joseph Han 韓松庭"
        if lang == "zh"
        else "ReView RePort · Joseph Han"
    )
    yt_channel_link = ""
    if site.get("youtubeChannelUrl"):
        yt_channel_link = (
            f'\n      <a href="{esc(site["youtubeChannelUrl"])}" target="_blank" rel="noopener noreferrer">'
            f'{esc(site.get("youtubeChannelHandle", "YouTube"))}</a>'
        )

    return f"""<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-brand">
      <img class="footer-logo" src="{prefix}media/review-report-logo.png" width="52" height="74" alt="ReView RePort">
      <div>
        <p class="footer-tagline">{esc(tagline)}</p>
        <p class="footer-credit">{esc(credit)}</p>
      </div>
    </div>
    <div class="footer-links">
      <a href="{anchor_prefix}#series">{esc(t['nav']['talent'])}</a>
      <a href="{anchor_prefix}#story">{esc(t['nav']['story'])}</a>
      <a href="{anchor_prefix}#join">{esc(t['nav']['join'])}</a>
      <a href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>
      <a href="{esc(site['instagramUrl'])}" target="_blank" rel="noopener noreferrer">{esc(site['instagramHandle'])}</a>{yt_channel_link}
    </div>
  </div>
</footer>"""


def render_home_hero_video(site: dict, lang: str) -> str:
    t = site[lang]
    hero = site.get("heroVideo", {})
    yt_id = extract_youtube_id(hero.get("youtubeUrl"))
    video_aria = "綜合採訪精華影片" if lang == "zh" else "Compilation interview film"
    aspect = hero.get("aspect", "9/16")

    if yt_id:
        poster = hero.get("poster", "")
        play_caption = "播放精華影片（YouTube）" if lang == "zh" else "Play reel (YouTube)"
        yt_link_label = "在 YouTube 觀看" if lang == "zh" else "Watch on YouTube"
        wrap_cls = "banner-film is-widescreen" if aspect == "16/9" else "banner-film"
        return (
            f'    <div class="{wrap_cls}">\n'
            f'      <div class="banner-frame">\n'
            f'        {render_youtube_lite(video_id=yt_id, title=video_aria, aspect=aspect, poster=poster, play_caption=play_caption)}\n'
            f'      </div>\n'
            f'      <a class="banner-yt-link" href="https://youtu.be/{yt_id}" target="_blank" rel="noopener noreferrer">{yt_link_label} ↗</a>\n'
            f'    </div>'
        )

    mp4 = hero.get("mp4", "media/overview.mp4")
    poster = hero.get("poster", "media/overview.jpg")
    sound_on = t["interviewUi"]["soundOn"]
    return f"""    <div class="banner-film" data-banner-wrap>
      <div class="banner-frame">
        <video data-banner autoplay muted loop playsinline controls preload="metadata" poster="{esc(poster)}" aria-label="{video_aria}">
          <source src="{esc(mp4)}" type="video/mp4">
        </video>
        <button type="button" class="sound-pill" data-sound aria-pressed="false">
          <svg class="sound-icon" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
            <path d="M11 5L6 9H2v6h4l5 4V5z"/>
            <path class="sound-wave" d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/>
          </svg>
          <span data-sound-label>{esc(sound_on)}</span>
        </button>
      </div>
    </div>"""


def render_home(data: dict, lang: str) -> str:
    site = data["site"]
    t = site[lang]
    interviews = data["interviews"]
    lang_code = "zh-Hant" if lang == "zh" else "en"
    page_file = "index.html" if lang == "zh" else "en.html"
    switch_file = "en.html" if lang == "zh" else "index.html"
    cat_map = {c["id"]: c["label"] for c in t["categories"]}

    json_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": t["title"],
        "description": t["description"],
        "url": f"{site['baseUrl']}/{page_file}",
        "inLanguage": lang_code,
        "author": {"@type": "Person", "name": "Joseph Han"},
    }

    head = render_head(
        lang_code=lang_code,
        title=t["title"],
        description=t["description"],
        prefix="",
        version=site["version"],
        og_image="media/og-cover.jpg",
        canonical_rel=page_file,
        zh_rel="index.html",
        en_rel="en.html",
        base_url=site["baseUrl"],
        og_type="website",
        json_ld=json_ld,
    )

    stats_html = "\n          ".join(f"<li>{esc(s)}</li>" for s in t["stats"])

    counts = {"all": len(interviews)}
    for item in interviews:
        counts[item["category"]] = counts.get(item["category"], 0) + 1

    filter_pills_html = []
    for idx, cat in enumerate(t["categories"]):
        cid = cat["id"]
        pressed = "true" if idx == 0 else "false"
        active_cls = " is-active" if idx == 0 else ""
        filter_pills_html.append(
            f'<button type="button" class="filter-pill{active_cls}" data-filter="{cid}" aria-pressed="{pressed}">'
            f'{esc(cat["label"])} <span class="pill-count">{counts.get(cid, 0)}</span></button>'
        )

    cards_html = []
    rows_html = []
    full_badge_text = t["interviewUi"]["videoUi"]["fullBadge"]

    for item in interviews:
        loc = item[lang]
        href = f"interviews/{item['slug']}/{page_file}"
        cat_label = cat_map.get(item["category"], "")
        has_full_yt = bool(extract_youtube_id(item.get("videos", {}).get("full", {}).get("youtubeUrl")))
        full_badge_card = (
            f'\n            <span class="talent-video-badge"><span aria-hidden="true">▶</span> {esc(full_badge_text)}</span>'
            if has_full_yt
            else ""
        )
        full_badge_row = (
            f' <span class="dir-video-badge">▶ {esc(full_badge_text)}</span>'
            if has_full_yt
            else ""
        )

        search_blob = " ".join(
            [
                item["organization"],
                loc["personShort"],
                loc["roleShort"],
                loc["city"],
                cat_label,
                loc["headline"],
                loc["expertise"],
                loc["collaboration"],
                loc["taiwanFitShort"],
                " ".join(loc["tags"]),
            ]
        ).lower()
        tags_markup = "".join(f"<li>{esc(tag)}</li>" for tag in loc["tags"])
        tags_aria = "標籤" if lang == "zh" else "Tags"
        contact_label = item["directContactLabel"] if lang == "zh" else item.get("directContactLabelEn", item["directContactLabel"])
        fit_colon = "：" if lang == "zh" else ": "

        cards_html.append(
            f"""      <article class="talent-card" data-entry data-category="{item['category']}" data-search="{esc(search_blob)}">
        <a class="talent-card-link" href="{href}">
          <div class="talent-image">
            <img src="{item['coverImage']}" alt="{esc(loc['personShort'])}" width="800" height="1000" loading="lazy">
            <span class="talent-city">{esc(loc['city'])}</span>{full_badge_card}
          </div>
          <div class="talent-body">
            <p class="talent-category">{esc(cat_label)}</p>
            <h3>{esc(loc['headline'])}</h3>
            <p class="talent-credit"><strong>{esc(loc['personShort'])}</strong><span>{esc(item['organization'])}</span></p>
            <ul class="tag-list" aria-label="{tags_aria}">{tags_markup}</ul>
            <span class="card-cta">{esc(t['directory']['readInterview'])} <span aria-hidden="true">→</span></span>
          </div>
        </a>
      </article>"""
        )

        contact_attrs = external_attrs(item["directContactUrl"])
        rows_html.append(
            f"""          <tr data-entry data-category="{item['category']}" data-search="{esc(search_blob)}">
            <td data-label="{esc(t['directory']['colOrg'])}">
              <div class="dir-org">
                <img class="dir-avatar" src="{item['relatedPortrait']}" alt="" width="48" height="48" loading="lazy">
                <div>
                  <a class="dir-org-name" href="{href}">{esc(item['organization'])}</a>{full_badge_row}
                  <p class="dir-person">{esc(loc['personShort'])} · {esc(loc['roleShort'])}</p>
                </div>
              </div>
            </td>
            <td data-label="{esc(t['directory']['colCity'])}">
              <p class="dir-city">{esc(loc['city'])}</p>
              <ul class="tag-list compact">{tags_markup}</ul>
            </td>
            <td data-label="{esc(t['directory']['colFocus'])}">
              <p class="dir-expertise">{esc(loc['expertise'])}</p>
              <p class="dir-fit"><strong>{esc(t['interviewUi']['quickFacts']['taiwanFit'])}{fit_colon}</strong>{esc(loc['taiwanFitShort'])}</p>
            </td>
            <td data-label="{esc(t['directory']['colAction'])}">
              <div class="dir-actions">
                <a class="dir-link-primary" href="{href}">{esc(t['directory']['readInterview'])} →</a>
                <a class="dir-link-secondary" href="{esc(item['directContactUrl'])}"{contact_attrs}>{esc(contact_label)}</a>
              </div>
            </td>
          </tr>"""
        )

    story_paras = "\n        ".join(f"<p>{esc(p)}</p>" for p in t["story"]["paragraphs"])

    join_cards = []
    for path in t["join"]["paths"]:
        mailto = f"mailto:{site['email']}?subject={urllib.parse.quote(path['subject'])}"
        join_cards.append(
            f"""        <div class="join-card">
          <h3>{esc(path['title'])}</h3>
          <p>{esc(path['desc'])}</p>
          <a class="text-cta" href="{esc(mailto)}">{esc(path['cta'])} <span aria-hidden="true">→</span></a>
        </div>"""
        )

    yt_id = site["youtubeIntroId"]
    stats_aria = "專案概況" if lang == "zh" else "Project overview"
    view_aria = "切換檢視模式" if lang == "zh" else "Switch view mode"
    filter_aria = "依領域篩選" if lang == "zh" else "Filter by category"

    return f"""{head}
<body class="page-home">
{render_header(site, lang, "", switch_file, True)}
<main id="main">
  <section class="section masthead">
    <div class="masthead-copy">
      <h1 aria-label="{esc(t['title'])}">
        <span class="brand-line">ReView RePort</span>
        <span class="theme-line">{esc(t['themeLine1'])}</span>
        <span class="theme-line">{esc(t['themeLine2'])}</span>
      </h1>
      <p class="masthead-lead">{esc(t['lead'])}</p>
      <div class="masthead-actions">
        <a class="button" href="#series">{esc(t['ctaPrimary'])}</a>
        <a class="button button-ghost" href="#join">{esc(t['ctaSecondary'])}</a>
      </div>
      <ul class="hero-stats" aria-label="{stats_aria}">
        {stats_html}
      </ul>
    </div>
{render_home_hero_video(site, lang)}
  </section>

  <section id="series" class="section directory-section" data-directory>
    <div class="section-heading">
      <div>
        <h2>{esc(t['directory']['heading'])}</h2>
        <p class="section-sub">{esc(t['directory']['subheading'])}</p>
      </div>
      <div class="view-toggle" role="group" aria-label="{view_aria}">
        <button type="button" class="view-btn is-active" data-view="editorial" aria-pressed="true">{esc(t['directory']['viewEditorial'])}</button>
        <button type="button" class="view-btn" data-view="table" aria-pressed="false">{esc(t['directory']['viewTable'])}</button>
      </div>
    </div>

    <div class="directory-controls">
      <div class="filter-bar" role="group" aria-label="{filter_aria}">
        {''.join(filter_pills_html)}
      </div>
      <div class="search-box">
        <label class="sr-only" for="directory-search">{esc(t['directory']['searchPlaceholder'])}</label>
        <svg class="search-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
          <circle cx="11" cy="11" r="7"/>
          <path d="M20 20l-3.5-3.5"/>
        </svg>
        <input id="directory-search" type="search" data-search-input placeholder="{esc(t['directory']['searchPlaceholder'])}" autocomplete="off">
      </div>
    </div>

    <p class="directory-status" data-directory-count data-template="{esc(t['directory']['countTemplate'])}" data-total="{len(interviews)}" aria-live="polite"></p>

    <div class="talent-grid" data-view-panel="editorial">
{chr(10).join(cards_html)}
    </div>

    <div class="directory-table-wrap" data-view-panel="table" hidden>
      <table class="directory-table">
        <thead>
          <tr>
            <th scope="col">{esc(t['directory']['colOrg'])}</th>
            <th scope="col">{esc(t['directory']['colCity'])}</th>
            <th scope="col">{esc(t['directory']['colFocus'])}</th>
            <th scope="col">{esc(t['directory']['colAction'])}</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(rows_html)}
        </tbody>
      </table>
    </div>

    <div class="directory-empty" data-directory-empty hidden>
      <p>{esc(t['directory']['emptyText'])}</p>
      <button type="button" class="button button-ghost" data-reset-filter>{esc(t['directory']['resetFilter'])}</button>
    </div>
  </section>

  <section id="story" class="section project-story">
    <div class="story-copy">
      <h2>{esc(t['story']['heading'])}</h2>
      {story_paras}
    </div>
    <div class="youtube-wrap">
      {render_youtube_lite(video_id=yt_id, title=t['story']['videoLabel'], aspect="16/9")}
      <a class="text-cta" href="{esc(site['youtubeIntroUrl'])}" target="_blank" rel="noopener noreferrer">{esc(t['story']['youtubeLink'])} <span aria-hidden="true">↗</span></a>
    </div>
  </section>

  <section id="join" class="section join">
    <div class="join-header">
      <div>
        <h2>{esc(t['join']['heading'])}</h2>
        <p class="join-lead">{esc(t['join']['lead'])}</p>
      </div>
      <div class="host-card">
        <img class="host-photo" src="media/joseph-han.jpg" alt="{esc(t['join']['hostName'])}" width="88" height="88" loading="lazy">
        <div class="host-meta">
          <p class="host-name">{esc(t['join']['hostName'])}</p>
          <p class="host-role">{esc(t['join']['hostRole'])}</p>
          <div class="host-actions">
            <a href="mailto:{esc(site['email'])}">{esc(site['email'])}</a>
            <button type="button" class="copy-btn" data-copy-email="{esc(site['email'])}" data-label-default="{esc(t['join']['copyEmail'])}" data-label-copied="{esc(t['join']['copied'])}">{esc(t['join']['copyEmail'])}</button>
          </div>
        </div>
      </div>
    </div>
    <div class="join-paths">
{chr(10).join(join_cards)}
    </div>
  </section>
</main>
{render_footer(site, lang, "", True)}
<script defer src="site.js?v={site['version']}"></script>
</body>
</html>
"""


def render_short_player(short_cfg: dict, prefix: str, video_aria: str, play_short_caption: str) -> str:
    yt_short_id = extract_youtube_id(short_cfg.get("youtubeUrl"))
    aspect = short_cfg.get("aspect", "9/16")
    poster = f"{prefix}{short_cfg['poster']}" if short_cfg.get("poster") else ""
    if yt_short_id:
        return render_youtube_lite(
            video_id=yt_short_id,
            title=video_aria,
            aspect=aspect,
            poster=poster,
            play_caption=play_short_caption,
        )
    mp4 = f"{prefix}{short_cfg['mp4']}"
    return (
        f'<video controls playsinline preload="metadata" poster="{esc(poster)}" '
        f'src="{esc(mp4)}" aria-label="{esc(video_aria)}"></video>'
    )


def render_interview(data: dict, item: dict, lang: str) -> str:
    site = data["site"]
    t = site[lang]
    ui = t["interviewUi"]
    vui = ui["videoUi"]
    loc = item[lang]
    lang_code = "zh-Hant" if lang == "zh" else "en"
    page_file = "index.html" if lang == "zh" else "en.html"
    switch_file = "en.html" if lang == "zh" else "index.html"
    prefix = "../../"
    cat_map = {c["id"]: c["label"] for c in t["categories"]}
    cat_label = cat_map.get(item["category"], "")

    videos = item.get("videos", {})
    full_cfg = videos.get("full", {})
    short_cfg = videos.get("short", {})
    full_yt_id = extract_youtube_id(full_cfg.get("youtubeUrl"))
    short_yt_id = extract_youtube_id(short_cfg.get("youtubeUrl"))
    has_short = bool(short_yt_id or short_cfg.get("mp4"))
    has_full_cinema = bool(full_yt_id)

    full_title = f"{loc['headline']}｜ReView RePort"
    canonical_rel = f"interviews/{item['slug']}/{page_file}"

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": loc["headline"],
        "description": loc["metaDescription"],
        "image": f"{site['baseUrl']}/{item['coverImage']}",
        "inLanguage": lang_code,
        "author": {"@type": "Person", "name": "Joseph Han"},
        "publisher": {"@type": "Organization", "name": "ReView RePort"},
    }

    head = render_head(
        lang_code=lang_code,
        title=full_title,
        description=loc["metaDescription"],
        prefix=prefix,
        version=site["version"],
        og_image=item["coverImage"],
        canonical_rel=canonical_rel,
        zh_rel=f"interviews/{item['slug']}/index.html",
        en_rel=f"interviews/{item['slug']}/en.html",
        base_url=site["baseUrl"],
        og_type="article",
        json_ld=json_ld,
    )

    # Render Q&A with a Pull Quote inserted cleanly after Q04
    qa_items = []
    for idx, (question, answer) in enumerate(loc["qa"], start=1):
        num = f"{idx:02d}"
        qa_items.append(
            f'        <li><h3><span class="qa-marker">{esc(ui["qPrefix"])}{num}</span> {esc(question)}</h3>'
            f'<p><span class="qa-marker">{esc(ui["aLabel"])}</span> {esc(answer)}</p></li>'
        )
        if idx == 4 and loc.get("pullQuote"):
            quote_aria = "訪談金句" if lang == "zh" else "Pull quote"
            qa_items.append(
                f'        <li class="qa-pullquote" aria-label="{quote_aria}"><blockquote><p>“{esc(loc["pullQuote"])}”</p>'
                f'<cite>— {esc(loc["personShort"])}, {esc(item["organization"])}</cite></blockquote></li>'
            )

    people_blocks = []
    for p in loc["people"]:
        people_blocks.append(
            f"""        <div class="profile-intro">
          <img class="portrait-large" src="{prefix}{p['portrait']}" width="240" height="240" alt="{esc(p['alt'])}" loading="lazy">
          <div class="profile-bio">
            <h3>{esc(p['name'])}</h3>
            <p class="eyebrow">{esc(p['role'])}</p>
            <p>{esc(p['bio'])}</p>
          </div>
        </div>"""
        )

    links_html = []
    for link in loc["links"]:
        attrs = external_attrs(link["url"])
        arrow = " ↗" if attrs else ""
        links_html.append(f'<li><a href="{esc(link["url"])}"{attrs}>{esc(link["label"])}{arrow}</a></li>')

    case = loc["case"]
    case_cls = "comparison is-network" if case.get("isNetwork") else "comparison"
    before_badge_text = ui["aiCaptionBadge"] if case.get("isAiBefore") else case["beforeLabel"]
    case_source_attrs = external_attrs(case["sourceUrl"])
    tags_markup = "".join(f"<li>{esc(tag)}</li>" for tag in loc["tags"])

    related_html = []
    for other in data["interviews"]:
        if other["slug"] == item["slug"]:
            continue
        oloc = other[lang]
        ohref = f"../{other['slug']}/{page_file}"
        related_html.append(
            f"""      <li>
        <a class="related-card" href="{ohref}">
          <div class="related-thumb">
            <img src="{prefix}{other['coverImage']}" width="800" height="1000" alt="{esc(oloc['personShort'])}" loading="lazy">
          </div>
          <p class="eyebrow">{esc(oloc['personShort'])} · {esc(oloc['city'])}</p>
          <h3>{esc(oloc['headline'])}</h3>
          <p class="related-org">{esc(other['organization'])}</p>
        </a>
      </li>"""
        )

    home_file = "index.html" if lang == "zh" else "en.html"
    choose_view_aria = "選擇檢視圖片" if lang == "zh" else "Choose a view"
    shortcuts_aria = "本頁內容" if lang == "zh" else "On this page"

    # Build top lead + video section depending on whether a 16:9 YouTube full interview is linked
    if has_full_cinema:
        full_video_title = full_cfg.get("titleZh" if lang == "zh" else "titleEn") or loc["headline"]
        full_yt_href = full_cfg.get("youtubeUrl") or f"https://youtu.be/{full_yt_id}"
        video_shortcut = f'<a href="#video-stage">{esc(ui["shortcuts"]["video"])}</a>'
        tab_aria = "切換專訪影片版本" if lang == "zh" else "Switch interview video format"

        tabs_html = ""
        short_panel_html = ""
        if has_short:
            tabs_html = f"""        <div class="video-tabs" role="tablist" aria-label="{tab_aria}">
          <button type="button" class="video-tab is-active" role="tab" aria-selected="true" data-video-tab="full">{esc(vui['tabFull'])} · YouTube</button>
          <button type="button" class="video-tab" role="tab" aria-selected="false" data-video-tab="short">{esc(vui['tabShort'])}</button>
        </div>"""
            short_player = render_short_player(short_cfg, prefix, loc["videoAria"], vui["playShort"])
            short_yt_footer = (
                f'\n          <a class="text-cta" href="https://youtu.be/{short_yt_id}" target="_blank" rel="noopener noreferrer">{esc(vui["watchOnYoutube"])} ↗</a>'
                if short_yt_id
                else ""
            )
            short_panel_html = f"""        <div class="video-panel is-short-panel" data-video-panel="short" hidden>
          <div class="short-stage-frame">
            {short_player}
          </div>{short_yt_footer}
        </div>"""

        channel_link_html = ""
        if site.get("youtubeChannelUrl"):
            channel_link_html = (
                f' · <a href="{esc(site["youtubeChannelUrl"])}" target="_blank" rel="noopener noreferrer">'
                f'{esc(vui["subscribeChannel"])} ↗</a>'
            )

        lead_and_video_html = f"""    <div class="feature-lead is-cinema">
      <div class="feature-lead-copy">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="{prefix}{home_file}">{esc(ui['breadcrumbHome'])}</a>
          <span aria-hidden="true">/</span>
          <a href="{prefix}{home_file}#series">{esc(ui['breadcrumbSeries'])}</a>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{esc(item['organization'])}</span>
        </nav>
        <header class="feature-heading">
          <p class="eyebrow">{esc(loc['eyebrow'])}</p>
          <h1>{esc(loc['headline'])}</h1>
        </header>
        <p class="byline">{esc(ui['bylinePrefix'])} <strong>{esc(ui['author'])}</strong></p>
        <dl class="quick-facts">
          <div>
            <dt>{esc(ui['quickFacts']['location'])}</dt>
            <dd>{esc(loc['city'])}</dd>
          </div>
          <div>
            <dt>{esc(ui['quickFacts']['discipline'])}</dt>
            <dd>{esc(cat_label)}</dd>
          </div>
          <div>
            <dt>{esc(ui['quickFacts']['taiwanFit'])}</dt>
            <dd>{esc(loc['taiwanFitShort'])}</dd>
          </div>
        </dl>
        <nav class="feature-shortcuts" aria-label="{shortcuts_aria}">
          {video_shortcut}
          <a href="#story-title">{esc(ui['shortcuts']['story'])}</a>
          <a href="#bio-title">{esc(ui['shortcuts']['bio'])}</a>
          <a href="#case-title">{esc(ui['shortcuts']['case'])}</a>
        </nav>
      </div>

      <section id="video-stage" class="video-cinema" data-video-switcher aria-label="{esc(full_video_title)}">
        <div class="video-stage-bar">
{tabs_html}
          <a class="text-cta" href="{esc(full_yt_href)}" target="_blank" rel="noopener noreferrer">{esc(vui['watchOnYoutube'])} <span aria-hidden="true">↗</span></a>
        </div>
        <div class="video-panel" data-video-panel="full">
          {render_youtube_lite(video_id=full_yt_id, title=full_video_title, aspect=full_cfg.get('aspect', '16/9'), play_caption=vui['playFull'], extra_class='is-cinema-player')}
          <p class="video-caption">{esc(full_video_title)}{channel_link_html}</p>
        </div>
{short_panel_html}
      </section>
    </div>"""
    else:
        short_player = render_short_player(short_cfg, prefix, loc["videoAria"], vui["playShort"])
        short_yt_note = (
            f'<a class="banner-yt-link" href="https://youtu.be/{short_yt_id}" target="_blank" rel="noopener noreferrer">{esc(vui["watchOnYoutube"])} ↗</a>'
            if short_yt_id
            else ""
        )
        lead_and_video_html = f"""    <div class="feature-lead">
      <div class="feature-lead-copy">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="{prefix}{home_file}">{esc(ui['breadcrumbHome'])}</a>
          <span aria-hidden="true">/</span>
          <a href="{prefix}{home_file}#series">{esc(ui['breadcrumbSeries'])}</a>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{esc(item['organization'])}</span>
        </nav>
        <header class="feature-heading">
          <p class="eyebrow">{esc(loc['eyebrow'])}</p>
          <h1>{esc(loc['headline'])}</h1>
        </header>
        <p class="byline">{esc(ui['bylinePrefix'])} <strong>{esc(ui['author'])}</strong></p>
        <dl class="quick-facts">
          <div>
            <dt>{esc(ui['quickFacts']['location'])}</dt>
            <dd>{esc(loc['city'])}</dd>
          </div>
          <div>
            <dt>{esc(ui['quickFacts']['discipline'])}</dt>
            <dd>{esc(cat_label)}</dd>
          </div>
          <div>
            <dt>{esc(ui['quickFacts']['taiwanFit'])}</dt>
            <dd>{esc(loc['taiwanFitShort'])}</dd>
          </div>
        </dl>
        <nav class="feature-shortcuts" aria-label="{shortcuts_aria}">
          <a href="#story-title">{esc(ui['shortcuts']['story'])}</a>
          <a href="#bio-title">{esc(ui['shortcuts']['bio'])}</a>
          <a href="#case-title">{esc(ui['shortcuts']['case'])}</a>
        </nav>
      </div>
      <div class="feature-photo-wrap">
        <div class="feature-photo">
          {short_player}
        </div>
        {short_yt_note}
      </div>
    </div>"""

    return f"""{head}
<body class="page-interview">
<div class="reading-progress" data-reading-progress aria-hidden="true"></div>
{render_header(site, lang, prefix, switch_file, False)}
<main id="main" class="feature">
  <article>
{lead_and_video_html}

    <section class="section feature-story" aria-labelledby="story-title">
      <div class="story-sidebar">
        <h2 id="story-title">{esc(ui['qaHeading'])}</h2>
        <p class="sidebar-meta">{esc(ui['qaSub'])}</p>
        <ul class="tag-list">{tags_markup}</ul>
      </div>
      <ol class="qa-list">
{chr(10).join(qa_items)}
      </ol>
    </section>

    <section class="section interview-contact" aria-labelledby="bio-title">
      <div class="contact-inner">
        <h2 id="bio-title">{esc(ui['bioHeading'])}</h2>
        <div class="people-stack">
{chr(10).join(people_blocks)}
        </div>
        <div class="matching-grid">
          <div class="matching-card">
            <h3>{esc(ui['expertiseHeading'])}</h3>
            <p>{esc(loc['expertise'])}</p>
          </div>
          <div class="matching-card">
            <h3>{esc(ui['collabHeading'])}</h3>
            <p>{esc(loc['collaboration'])}</p>
          </div>
        </div>
        <div class="profile-links">
          <h3>{esc(ui['linksHeading'])}</h3>
          <ul>{''.join(links_html)}</ul>
        </div>
      </div>
    </section>
  </article>

  <section class="section project-comparison" aria-labelledby="case-title">
    <div class="case-heading">
      <h2 id="case-title">{esc(case['title'])}</h2>
      <p class="case-prompt">{esc(ui['casePrompt'])}</p>
    </div>
    <div class="{case_cls}" data-comparison>
      <div class="compare-buttons" role="group" aria-label="{choose_view_aria}">
        <button type="button" data-state="before" aria-pressed="false">{esc(case['beforeLabel'])}</button>
        <button type="button" data-state="after" aria-pressed="false">{esc(case['afterLabel'])}</button>
      </div>
      <div class="compare-stage" style="--position:50%">
        <div class="after-image"><img src="{prefix}{case['afterImg']}" alt="{esc(case['afterAlt'])}" loading="lazy"></div>
        <div class="before-image"><img src="{prefix}{case['beforeImg']}" alt="{esc(case['beforeAlt'])}" loading="lazy"></div>
        <span class="compare-badge before-label">{esc(before_badge_text)}</span>
        <span class="compare-badge after-label">{esc(case['afterLabel'])}</span>
        <div class="compare-divider" aria-hidden="true"><span class="compare-grip">↔</span></div>
      </div>
      <label class="sr-only" for="comparison-range">{esc(ui['rangeLabel'])}</label>
      <input id="comparison-range" type="range" min="0" max="100" step="1" value="50" aria-label="{esc(ui['rangeAria'])}">
      <p class="comparison-note">{esc(case['note'])}</p>
      <div class="case-sources"><a href="{esc(case['sourceUrl'])}"{case_source_attrs}>{esc(case['sourceLabel'])} ↗</a></div>
    </div>
  </section>

  <section class="section related-section" aria-labelledby="related-title">
    <div class="section-heading">
      <h2 id="related-title">{esc(ui['moreHeading'])}</h2>
      <a class="text-cta" href="{prefix}{home_file}#series">{esc(ui['backToDirectory'])} <span aria-hidden="true">→</span></a>
    </div>
    <ul class="episodes">
{chr(10).join(related_html)}
    </ul>
  </section>
</main>
{render_footer(site, lang, prefix, False)}
<script defer src="{prefix}site.js?v={site['version']}"></script>
</body>
</html>
"""


def render_sitemap(data: dict) -> str:
    base = data["site"]["baseUrl"].rstrip("/")
    urls = [f"{base}/index.html", f"{base}/en.html"]
    for item in data["interviews"]:
        urls.append(f"{base}/interviews/{item['slug']}/index.html")
        urls.append(f"{base}/interviews/{item['slug']}/en.html")
    body = "\n".join(f"  <url><loc>{esc(u)}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'


def build() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    (ROOT / "index.html").write_text(render_home(data, "zh"), encoding="utf-8")
    (ROOT / "en.html").write_text(render_home(data, "en"), encoding="utf-8")

    for item in data["interviews"]:
        out_dir = ROOT / "interviews" / item["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_interview(data, item, "zh"), encoding="utf-8")
        (out_dir / "en.html").write_text(render_interview(data, item, "en"), encoding="utf-8")

    (ROOT / "sitemap.xml").write_text(render_sitemap(data), encoding="utf-8")
    print(f"Built 2 homepages + {len(data['interviews']) * 2} interview pages + sitemap.xml")


if __name__ == "__main__":
    build()
