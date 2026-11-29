import re, html, sys, time, calendar, requests, feedparser
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from trash.db import connect, add_source, add_article, due_sources, mark_fetch

SEED = [  # run once with: python ingest.py seed. After that, add sources as DB rows.
    ("Guardian", "left",   "https://www.theguardian.com/world/rss"),
    ("HuffPost", "left",   "https://www.huffpost.com/section/world-news/feed"),
    ("BBC",      "center", "http://feeds.bbci.co.uk/news/world/rss.xml"),
    ("NPR",      "center", "https://feeds.npr.org/1004/rss.xml"),
    ("Fox News", "right",  "https://moxie.foxnews.com/google-publisher/world.xml"),
    ("NY Post",  "right",  "https://nypost.com/news/feed/"),
]
HEADERS = {"User-Agent": "Mozilla/5.0 (news-prototype; academic project)"}

def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()

def norm_url(u):
    p = urlsplit(u)
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.startswith("utm_")]
    return urlunsplit((p.scheme, p.netloc, p.path.rstrip("/"), urlencode(q), ""))

def pub_time(e):
    t = e.get("published_parsed") or e.get("updated_parsed")
    return min(calendar.timegm(t) if t else time.time(), time.time())

def fetch_source(db, sid, name, url, etag, modified, limit=40):
    h = dict(HEADERS)
    if etag: h["If-None-Match"] = etag                 # conditional GET
    if modified: h["If-Modified-Since"] = modified
    r = requests.get(url, headers=h, timeout=10)
    if r.status_code == 304:
        mark_fetch(db, sid, True); return 0, 0, "unchanged"
    r.raise_for_status()
    new = dup = 0
    for e in feedparser.parse(r.content).entries[:limit]:
        title, link = clean(e.get("title")), e.get("link")
        if not title or not link: continue
        body = clean(e.get("summary") or e.get("description"))[:1000] or None
        if add_article(db, norm_url(link), name, title, pub_time(e), body=body): new += 1
        else: dup += 1
    mark_fetch(db, sid, True, r.headers.get("ETag"), r.headers.get("Last-Modified"))
    return new, dup, "ok"

def run(db_path="news.db"):
    db = connect(db_path)
    if "seed" in sys.argv:
        for name, bias, url in SEED:
            add_source(db, name, bias, "manual", url)
    src = due_sources(db)
    print(f"{len(src)} sources due")
    for sid, name, url, etag, modified in src:
        try:
            new, dup, status = fetch_source(db, sid, name, url, etag, modified)
            print(f"{name:10} new={new:<3} dup={dup:<3} {status}")
        except Exception as ex:
            mark_fetch(db, sid, False)
            print(f"{name:10} FAILED: {type(ex).__name__}: {ex}")

if __name__ == "__main__":
    run()