"""The site's look (Dec 29 2026): warm black, cream, one orange, Anton headings, no labels, cards or stars.

build.py still decides WHAT is on each page (words, links, data, <head>, structured data). This module decides how the
body is laid out: it takes each built page, lifts the content blocks out of it and sets them in the new layout with
css/theme.css. A page it has no layout for (episode or watch write-ups) keeps build.py's body inside the new header,
footer and stylesheet. If build.py's markup changes and a block can't be found, the build stops with an error naming
the page and the missing block; nothing half-built is written.
"""
import datetime, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARROW = '<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
FONTS = '''<link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Anton&display=swap" rel="stylesheet">'''


class Missing(Exception):
    pass


def cut(s, start, end, inc=True):
    i = s.find(start)
    j = s.find(end, i) if i >= 0 else -1
    if i < 0 or j < 0:
        raise Missing(f"block not found: {start!r} … {end!r}")
    return s[i:j + (len(end) if inc else 0)]


def nosvg(s):
    return re.sub(r'<svg.*?</svg>\s*', '', s, flags=re.S)


def t12(hhmm):
    h, m = map(int, hhmm.split(":"))
    return f"{(h - 1) % 12 + 1}" + (f":{m:02d}" if m else "") + (" PM" if h >= 12 else " AM")


def header(home):
    p = "" if home else "/"
    return f'''<header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="{p}#top" aria-label="Evan Lopez home">Evan Lopez</a>
      <nav class="nav" aria-label="Main">
        <ul id="nav-list"><li><a href="{p}#shows">Shows</a></li><li><a href="{p}#videos">Videos</a></li><li><a href="{p}#podcast">Podcast</a></li><li><a href="{p}#about">About</a></li><li><a href="{p}#book">Booking</a></li></ul>
      </nav>
      <a class="btn btn-primary btn-sm header-cta" href="{p}#alerts"><span class="lbl-lg">Get show alerts</span><span class="lbl-sm">Alerts</span></a>
      <button class="menu-btn" aria-expanded="false" aria-controls="nav-list" aria-label="Menu"><span></span><span></span></button>
    </div>
  </header>'''


def footer(home, socials):
    return f'''<footer class="site-footer">
    <div class="wrap footer-inner">
      <a class="brand" href="{"#top" if home else "/"}">Evan Lopez</a>
      <p>Stand-up comedian in Austin, TX. Host of Seven Minutes in Evan. Founder of <a href="https://topflightcomedy.com/" target="_blank" rel="noopener">Top Flight Comedy</a>.</p>
      {socials}
      <p class="base">© <span data-year>{datetime.date.today().year}</span> Evan Lopez · Austin, Texas</p>
    </div>
  </footer>'''


def wrap(src, main, socials, home=False, bare=False):
    """Keep build.py's <head> and scripts; swap the stylesheet and the body."""
    head = src[:src.index("</head>")]
    head = head.replace('content="#03141a"', 'content="#0b0907"')
    head = re.sub(r'\n  <link rel="preload" href="/assets/fonts/space-grotesk[^>]*>', '', head)
    head, n = re.subn(r'<link rel="stylesheet" href="/css/styles\.css\?v=([^"]*)">', FONTS + r'\n  <link rel="stylesheet" href="/css/theme.css?v=\1">', head)
    if n != 1:
        raise Missing("stylesheet link in <head>")
    tail = src[src.rindex('<script src="/js/main.js'):]
    return f'''{head}</head>
<body id="top">
  <a class="skip" href="#main">Skip to content</a>
  {"" if bare else header(home)}
  <main id="main">
{main}
  </main>
  {"" if bare else footer(home, socials)}
  {tail}'''


# ---------------------------------------------------------------- home
def home(src, shows):
    socials = cut(src, '<ul class="socials hero-socials">', '</ul>').replace(' hero-socials', '')
    tagline = cut(cut(src, '<section class="hero', '</section>'), '<p class="lede">', '</p>')
    clips = cut(src, '<div class="frames clips swipe">', '</div>\n        <p class="swipe-hint"', False) + '</div>'
    listen = cut(src, '<div class="listen">', '</div>\n          <div class="latest">', False) + '</div>'
    latest = cut(src, '<div class="latest">', '</div>\n          <ul class="eps">', False) + '</div>'
    eps = cut(src, '<ul class="eps">', '</ul>')
    bio = cut(src, '<div class="bio">', '</div>')
    signup = cut(src, '<form class="signup', '</form>')
    faqs = cut(src, '<div class="faqs">', '</div></div></section>', False) + '</div>'
    contact = cut(src, '<form class="contact"', '</form>')
    pod_lede = cut(src, '<p class="lede sm">Get inside', '</p>').replace('class="lede sm"', 'class="lede"')
    latest = latest.replace('class="eyebrow"', 'class="meta"')
    clips = clips.replace('frames clips swipe', 'clips')
    listen = listen.replace('btn btn-ghost btn-sm', 'btn btn-line')

    rows = []
    for d in [x for x in shows.get("dates", []) if "date" in x]:
        dt = datetime.date.fromisoformat(d["date"])
        rows.append(f'''<li class="date-row">
            <time class="when" datetime="{d["date"]}T{d["time"]}"><small>{dt.strftime("%a")}</small><b>{dt.strftime("%b")} {dt.day}</b></time>
            <div class="what"><strong>{html.escape(d["name"])}</strong><span>{html.escape(d["venue"])} · {html.escape(d["city"])}, {d["region"]} · {t12(d["time"])}</span></div>
            <a class="btn btn-primary" href="{html.escape(d["tickets"])}" target="_blank" rel="noopener">Tickets</a>
          </li>''')
    if shows.get("weekly"):
        wk = shows["weekly"][0]
        weekly_time = cut(src, '<time data-weekly', '</time>')
        rows.append(f'''<li class="date-row weekly">
            <div class="when"><small>Every</small><b>Fri</b></div>
            <div class="what"><strong>Daywalkers Comedy Show</strong><span>East Austin Comedy Club · Austin, TX · 6 PM · Next: {weekly_time}</span></div>
            <a class="btn btn-primary" href="{html.escape(wk["tickets"])}" target="_blank" rel="noopener">Tickets</a>
          </li>''')
    dates = "\n          ".join(rows)

    main = f'''
    <section class="hero">
      <picture class="hero-photo">
        <source media="(max-width: 760px)" srcset="/assets/photos/stage-warm-m-883.webp">
        <img src="/assets/photos/stage-warm-1200.webp" srcset="/assets/photos/stage-warm-1200.webp 1200w, /assets/photos/stage-warm-1920.webp 1920w" sizes="70vw" width="1920" height="1280" alt="Evan Lopez performing stand-up comedy on stage" fetchpriority="high">
      </picture>
      <div class="wrap hero-inner">
        <h1><span>Evan</span> <span>Lopez</span></h1>
        {tagline}
        <div class="hero-ctas">
          <a class="btn btn-primary btn-lg" href="#alerts">Get show alerts</a>
          <a class="btn btn-line btn-lg" href="#shows">See dates</a>
        </div>
        {socials}
      </div>
    </section>

    <section class="section" id="shows">
      <div class="wrap">
        <h2>Come see a show</h2>
        <ul class="dates">
          {dates}
        </ul>
      </div>
      <div class="wrap room">
        <img src="/assets/photos/live-2-800.webp" width="800" height="1046" alt="Audience laughing at an Evan Lopez comedy show" loading="lazy" decoding="async">
        <img src="/assets/photos/live-4-800.webp" width="800" height="1325" alt="Evan Lopez on stage in front of a red curtain" loading="lazy" decoding="async">
        <img class="wide" src="/assets/photos/live-3-800.webp" width="800" height="888" alt="A full comedy room during Evan Lopez's set" loading="lazy" decoding="async">
      </div>
    </section>

    <section class="section" id="videos">
      <div class="wrap">
        <div class="sec-head split">
          <h2>Millions of views and counting</h2>
          <p>Check me out on social media. New videos every week on Instagram, TikTok and YouTube.</p>
        </div>
        {clips}
        <p class="follow"><a href="https://www.instagram.com/iamevanlopez" target="_blank" rel="noopener">Instagram {ARROW}</a><a href="https://www.tiktok.com/@iamevanlopez" target="_blank" rel="noopener">TikTok {ARROW}</a><a href="https://www.youtube.com/@EvanLopez" target="_blank" rel="noopener">YouTube {ARROW}</a></p>
      </div>
    </section>

    <section class="section" id="podcast">
      <div class="wrap pod-grid">
        <img class="pod-cover" src="/assets/photos/podcast-600.webp" srcset="/assets/photos/podcast-600.webp 600w, /assets/photos/podcast-1200.webp 1200w" sizes="(max-width:760px) 60vw, 360px" width="600" height="600" alt="Seven Minutes in Evan podcast cover art" loading="lazy" decoding="async">
        <div>
          <h2>Seven Minutes in Evan</h2>
          {pod_lede}
          {listen}
          {latest}
          {eps}
          <a class="text-link" href="/podcast/">All episodes {ARROW}</a>
        </div>
      </div>
    </section>

    <section class="section" id="about">
      <div class="wrap about-grid">
        <img class="about-photo" src="/assets/photos/about-800.webp" srcset="/assets/photos/about-800.webp 800w, /assets/photos/about-1200.webp 1200w" sizes="(max-width: 760px) 90vw, 440px" width="800" height="1000" alt="Portrait of Austin comedian Evan Lopez" loading="lazy" decoding="async">
        <div>
          <h2>Austin comedian, desert-raised</h2>
          {bio}
          <a class="tf" href="https://topflightcomedy.com/" target="_blank" rel="noopener">
            <small>Founder &amp; producer</small>
            <strong>Top Flight Comedy</strong>
            <span>Top Flight Comedy is the Austin production company I founded and run. We book and produce stand-up shows around town, including weekly shows at East Austin Comedy Club.</span>
            <span class="text-link">topflightcomedy.com {ARROW}</span>
          </a>
        </div>
      </div>
    </section>

    <section class="alerts" id="alerts">
      <div class="wrap narrow">
        <h2>Get an email when I&#x27;m in your city</h2>
        <p class="lede">Tell me your city and I&#x27;ll email you when I have a show there. Plus new episodes and the odd big news. No spam.</p>
        {signup}
      </div>
    </section>

    <section class="section" id="faq">
      <div class="wrap narrow">
        <h2>Questions people ask</h2>
        {faqs}
      </div>
    </section>

    <section class="section" id="book">
      <div class="wrap book-grid">
        <div>
          <h2>Work with Evan</h2>
          <p>Club and private bookings, festivals, press, brand deals or coming on the podcast. Send a note and I'll get back to you.</p>
          <p><a class="text-link" href="mailto:contact@evanlopez.com">contact@evanlopez.com</a></p>
          <p><a class="text-link" href="/press/">Press kit, bios &amp; photos {ARROW}</a></p>
        </div>
        {contact}
      </div>
    </section>
'''
    return wrap(src, main, socials, home=True), socials


# ---------------------------------------------------------------- press
def press(src, socials):
    lede = cut(src, '<p class="lede">Bios, credits', '</p>')
    short = cut(src, '<p id="bio-short">', '</p>')
    long_ = cut(src, '<div id="bio-long">', '</div>')
    credits = cut(src, '<ul class="tips">', '</ul>')
    photos = cut(src, '<div class="press-grid">', '</div>')
    contact = cut(src, '<form class="contact"', '</form>')
    credits = re.sub(r'<li><strong>(.*?):</strong>\s*(.*?)</li>', r'<li><strong>\1</strong><span>\2</span></li>', credits, flags=re.S).replace('class="tips"', 'class="credits"')
    return wrap(src, f'''    <section class="page-head">
      <div class="wrap">
        <h1>Press kit</h1>
        {lede}
      </div>
    </section>
    <section class="kit">
      <div class="wrap">
        <div class="kit-row"><h2>Short bio</h2><div class="copy">{short}<button class="btn btn-line btn-sm" data-copy="bio-short">Copy</button></div></div>
        <div class="kit-row"><h2>Long bio</h2><div class="copy">{long_}<button class="btn btn-line btn-sm" data-copy="bio-long">Copy</button></div></div>
        <div class="kit-row"><h2>Credits</h2>{credits}</div>
        <div class="kit-row"><h2>Photos</h2>{photos}</div>
        <div class="kit-row"><h2>Links</h2>{socials}</div>
      </div>
    </section>
    <section class="section" id="book">
      <div class="wrap book-grid">
        <div><h2>Book Evan</h2><p>Clubs, colleges, festivals, private events and podcasts.</p>
        <p><a class="text-link" href="mailto:contact@evanlopez.com">contact@evanlopez.com</a></p></div>
        {contact}
      </div>
    </section>''', socials)


# ---------------------------------------------------------------- podcast
def podcast(src, socials):
    cover = cut(src, '<img class="pod-img"', '>').replace('class="pod-img"', 'class="pod-cover"')
    lede = cut(cut(src, '<section class="hero', '</section>'), '<p class="lede">', '</p>')
    listen = cut(src, '<div class="listen">', '</div>').replace('btn btn-listen', 'btn btn-line')
    spot = nosvg(cut(src, '<button class="spot-facade"', '</button>')).replace('class="spot-facade"', 'class="spot-facade text-link"')
    eps = cut(src, '<ol class="ep-list">', '</ol>')
    eps = re.sub(r'<div class="ep-links">(.*?)</div>', lambda m: '<div class="ep-links">' + nosvg(m.group(1)) + '</div>', eps, flags=re.S)
    m = re.search(r'<a class="btn btn-ghost" href="([^"]+)"[^>]*>Full archive on Spotify</a>', src)
    if not m:
        raise Missing("Full archive on Spotify link")
    signup = cut(src, '<form class="signup', '</form>')
    return wrap(src, f'''    <section class="page-head pod-head">
      <div class="wrap pod-grid">
        {cover}
        <div>
          <h1 class="h1-mid">Seven Minutes in Evan</h1>
          {lede}
          {listen}
          {spot}
        </div>
      </div>
    </section>
    <section class="kit">
      <div class="wrap">
        <div class="kit-row">
          <h2>Latest episodes</h2>
          <div>
            {eps}
            <p class="more"><a class="text-link" href="{m.group(1)}" target="_blank" rel="noopener">Full archive on Spotify {ARROW}</a></p>
          </div>
        </div>
      </div>
    </section>
    <section class="alerts" id="alerts">
      <div class="wrap narrow">
        <h2>Get new episodes, shows and drops</h2>
        {signup}
      </div>
    </section>''', socials)


# ---------------------------------------------------------------- join
def join(src, socials):
    h1 = cut(src, '<h1>', '</h1>')[4:-5]
    lede = cut(src, '<p class="lede sm">', '</p>').replace('lede sm', 'lede')
    signup = cut(src, '<form class="signup', '</form>')
    links = re.findall(r'<a class="btn btn-ghost" href="([^"]+)"([^>]*)>(.*?)</a>', cut(src, '<div class="join-links">', '</div>'), flags=re.S)
    links = "".join(f'<a class="text-link" href="{h}"{a}>{nosvg(t).strip()} {ARROW}</a>' for h, a, t in links if h != "/#merch")
    return wrap(src, f'''    <section class="page-head join-head">
      <div class="wrap narrow">
        <h1 class="h1-mid">{h1}</h1>
        {lede}
        {signup}
        <div class="next-links">{links}</div>
      </div>
    </section>''', socials)


# ---------------------------------------------------------------- links (link in bio: no site header or footer)
def links(src, socials):
    av = cut(src, '<img class="links-av"', '>')
    sub = cut(cut(src, '<a class="links-me"', '</a>'), '<small>', '</small>')
    h1 = cut(src, '<h1>', '</h1>')
    signup = cut(src, '<form class="signup', '</form>')
    rows = re.findall(r'<a class="lk" href="([^"]+)"([^>]*)>.*?<b>(.*?)</b><small>(.*?)</small></span></a>', src, flags=re.S)
    if not rows:
        raise Missing("link rows")
    rows = "".join(f'<a class="lk" href="{h}"{a}><span><b>{b}</b><small>{s}</small></span>{ARROW}</a>' for h, a, b, s in rows)
    return wrap(src, f'''    <section class="links">
      <div class="links-wrap">
        <a class="links-me" href="/">{av}<b>Evan Lopez</b>{sub}</a>
        <div class="links-form">
          {h1}
          {signup}
        </div>
        <nav class="links-list" aria-label="Links">{rows}</nav>
        {socials}
      </div>
    </section>''', socials, bare=True)


# ---------------------------------------------------------------- Austin comedy guide
def austin(src, socials):
    h1 = cut(src, '<h1>', '</h1>')[4:-5]
    lede = cut(src, '<p class="lede">', '</p>')
    by = cut(src, '<p class="muted small">', '</p>').replace('muted small', 'byline')
    clubs = cut(src, '<ul class="clubs">', '</ul>')
    clubs = re.sub(r'<li class="club"><h3>(.*?)</h3><p>(.*?)</p></li>', r'<li><strong>\1</strong><span>\2</span></li>', clubs, flags=re.S).replace('class="clubs"', 'class="credits"')
    tips = cut(src, '<ul class="tips">', '</ul>')
    tips = re.sub(r'<li><strong>(.*?)</strong>\s*(.*?)</li>', r'<li><strong>\1</strong><span>\2</span></li>', tips, flags=re.S).replace('class="tips"', 'class="credits"')
    cta_p = cut(cut(src, '<div class="cta-box">', '</div>'), '<p>', '</p>')
    faqs = cut(src, '<div class="faqs">', '</div></div></section>', False) + '</div>'
    return wrap(src, f'''    <section class="page-head">
      <div class="wrap">
        <h1 class="h1-mid">{h1}</h1>
        {lede}
        {by}
      </div>
    </section>
    <section class="kit">
      <div class="wrap">
        <div class="kit-row"><h2>Austin comedy clubs</h2>{clubs}</div>
        <div class="kit-row"><h2>Tips for your first Austin comedy show</h2>{tips}</div>
        <div class="kit-row"><h2>Catch me live</h2><div>{cta_p}
          <div class="cta-row"><a class="btn btn-primary" href="/#shows">See my shows</a><a class="btn btn-line" href="/#alerts">Get alerts</a></div></div></div>
        <div class="kit-row" id="faq"><h2>Austin comedy FAQ</h2>{faqs}</div>
      </div>
    </section>''', socials)


# ---------------------------------------------------------------- 404
def lost(src, socials):
    h1 = cut(src, '<h1>', '</h1>')[4:-5]
    lede = cut(src, '<p class="lede">', '</p>')
    return wrap(src, f'''    <section class="page-head lost">
      <div class="wrap">
        <h1 class="h1-mid">{h1}</h1>
        {lede}
        <div class="cta-row"><a class="btn btn-primary" href="/">Home</a><a class="btn btn-line" href="/#shows">Shows</a><a class="btn btn-line" href="/podcast/">Podcast</a></div>
      </div>
    </section>''', socials)


# ---------------------------------------------------------------- any other page: build.py's body, new chrome
def generic(src, socials):
    body = src[src.index('<main id="main">') + len('<main id="main">'):src.rindex('</main>')]
    return wrap(src, body.replace('btn btn-ghost', 'btn btn-line'), socials)


LAYOUTS = {"press/index.html": press, "podcast/index.html": podcast, "join/index.html": join,
           "links/index.html": links, "austin-comedy/index.html": austin, "404.html": lost}


def apply(pages):
    shows = json.load(open(os.path.join(ROOT, "data/shows.json"), encoding="utf-8"))
    out = {}
    try:
        out["index.html"], socials = home(pages["index.html"], shows)
    except Missing as err:
        raise SystemExit(f"theme.py: index.html: {err}")
    for path, src in pages.items():
        if path == "index.html":
            continue
        try:
            out[path] = LAYOUTS.get(path, generic)(src, socials)
        except Missing as err:
            raise SystemExit(f"theme.py: {path}: {err}")
    return out
