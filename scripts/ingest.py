import calendar
import datetime as dt
import html
import re
import sys
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import feedparser
import psycopg
import requests
from config import settings

DSN = settings.database_url
H = {"User-Agent": "Mozilla/5.0 (news-prototype; academic project)"}
#INTERVAL = 600      # seconds before the same feed is fetched again
MAX_FAILS = 5       # consecutive failures before a feed is disabled
LIMIT = 40          # newest entries taken per feed per fetch

def clean(t):
    t = re.sub(r"<[^>]+>", " ", t or "")
    return re.sub(r"\s+", " ", html.unescape(t)).strip()

def norm_url(u):
    p = urlsplit(u)
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.startswith("utm_")]
    return urlunsplit((p.scheme, p.netloc, p.path.rstrip("/"), urlencode(q), ""))

def pub_time(e):
    t = e.get("published_parsed") or e.get("updated_parsed")
    ts = min(calendar.timegm(t), time.time()) if t else time.time()
    return dt.datetime.fromtimestamp(ts, dt.UTC)

def fetch_one(db, pid, lang, url, etag, modified):
    h = dict(H)
    if etag: h["If-None-Match"] = etag
    if modified: h["If-Modified-Since"] = modified
    r = requests.get(url, headers=h, timeout=10)
    if r.status_code == 304:
        db.execute("UPDATE publishers SET last_fetched=now(), fail_count=0 WHERE id=%s", (pid,))
        return 0, 0
    r.raise_for_status()
    new = dup = 0
    for e in feedparser.parse(r.content).entries[:LIMIT]:
        title, link = clean(e.get("title")), e.get("link")
        if not title or not link:
            continue
        snippet = clean(e.get("summary") or e.get("description"))[:500] or None
        cur = db.execute(
            """INSERT INTO articles(publisher_id, original_url, title, snippet, language_code, published_at)
               VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT (original_url) DO NOTHING""",
            (pid, norm_url(link), title, snippet, lang, pub_time(e)))
        new += cur.rowcount
        dup += 1 - cur.rowcount
    db.execute("""UPDATE publishers SET last_fetched=now(), fail_count=0,
                  etag=COALESCE(%s,etag), last_modified=COALESCE(%s,last_modified) WHERE id=%s""",
               (r.headers.get("ETag"), r.headers.get("Last-Modified"), pid))
    return new, dup

def run_once(db):
    rows = db.execute("""SELECT id, name, primary_language, feed_url, etag, last_modified FROM publishers
                         WHERE active AND feed_url IS NOT NULL
                         AND (last_fetched IS NULL OR last_fetched < now() - make_interval(secs => %s))""",
                      (INTERVAL,)).fetchall()
    print(f"{time.strftime('%H:%M:%S')}  {len(rows)} feeds due")
    for pid, name, lang, url, etag, mod in rows:
        try:
            with db.transaction():                       # one feed = one atomic batch
                new, dup = fetch_one(db, pid, lang, url, etag, mod)
            print(f"  {name:18} {lang}  new={new:<3} dup={dup}")
        except Exception as ex:
            db.execute("""UPDATE publishers SET fail_count=fail_count+1,
                          active = (fail_count+1 < %s) WHERE id=%s""", (MAX_FAILS, pid))
            print(f"  {name:18} FAILED: {type(ex).__name__}")
    print("  pending by language:", db.execute(
        """SELECT a.language_code, COUNT(*) FROM articles a
           WHERE a.status='pending' GROUP BY 1 ORDER BY 1""").fetchall())

if __name__ == "__main__":
    with psycopg.connect(DSN, autocommit=True) as db:
        while True:
            run_once(db)
            if "--loop" not in sys.argv:
                break
            time.sleep(60)