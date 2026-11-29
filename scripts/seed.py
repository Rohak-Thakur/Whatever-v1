import feedparser
import psycopg
import requests
from config import settings

DSN = settings.database_url
H = {"User-Agent": "Mozilla/5.0 (news-prototype; academic project)"}

# name, language, tier, feed_url. All URLs are UNVERIFIED guesses; the script tests them.
PUBLISHERS = [
    ("The Hindu",          "en", "National", "https://www.thehindu.com/news/national/feeder/default.rss"),
    ("Times of India",     "en", "National", "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms"),
    ("Hindustan Times",    "en", "National", "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml"),
    ("Indian Express",     "en", "National", "https://indianexpress.com/section/india/feed/"),
    ("NDTV",               "en", "National", "https://feeds.feedburner.com/ndtvnews-india-news"),
    ("BBC Hindi",          "hi", "National", "https://feeds.bbci.co.uk/hindi/rss.xml"),
    ("Navbharat Times",    "hi", "National", "https://navbharattimes.indiatimes.com/rssfeedstopstories.cms"),
    ("BBC Marathi",        "mr", "State",    "https://feeds.bbci.co.uk/marathi/rss.xml"),
    ("Maharashtra Times",  "mr", "State",    "https://maharashtratimes.com/rssfeedsdefault.cms"),
    ("Loksatta",           "mr", "State",    "https://www.loksatta.com/feed/"),
    ("Dainik Bhaskar", "hi", "National",
     "https://www.bhaskar.com/rss-v1--category-4587.xml"),
       ("Amar Ujala", "hi", "National",
     "https://www.amarujala.com/rss/breaking-news.xml"),

    ("ABP Majha", "mr", "State",
     "https://marathi.abplive.com/latest-news/feed"),

    ("TV9 Marathi", "mr", "State",
     "https://www.tv9marathi.com/feed"),

]

def entries(url):
    try:
        r = requests.get(url, headers=H, timeout=10); r.raise_for_status()
        return len(feedparser.parse(r.content).entries)
    except Exception:
        return 0

with psycopg.connect(DSN) as db:
    for name, lang, tier, url in PUBLISHERS:
        n = entries(url)
        db.execute("""INSERT INTO publishers(name,primary_language,reach_tier,feed_url,active)
                      VALUES(%s,%s,%s,%s,%s)
                      ON CONFLICT(name) DO UPDATE SET primary_language=EXCLUDED.primary_language,
                      reach_tier=EXCLUDED.reach_tier, feed_url=EXCLUDED.feed_url, active=EXCLUDED.active""",
                   (name, lang, tier, url, n > 0))
        print(f"{name:18} {lang}  entries={n:<3} {'OK' if n else 'BROKEN (disabled)'}")