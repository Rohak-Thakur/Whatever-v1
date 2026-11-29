import sys

import feedparser
import psycopg
import requests
from config import settings

DSN = settings.database_url
H = {"User-Agent": "Mozilla/5.0 (news-prototype; academic project)"}

urls = sys.argv[1:] or [r[0] for r in psycopg.connect(DSN).execute(
    "SELECT feed_url FROM publishers WHERE NOT active").fetchall()]

for url in urls:
    try:
        r = requests.get(url, headers=H, timeout=10)
        d = feedparser.parse(r.content)
        print(f"HTTP {r.status_code} | {r.headers.get('Content-Type')} | "
              f"entries={len(d.entries)} | malformed={bool(d.bozo)} | {url}")
    except Exception as ex:
        print(f"ERROR {type(ex).__name__} | {url}")