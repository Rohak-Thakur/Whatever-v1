import sqlite3
from collections import defaultdict

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS sources(
  id INTEGER PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,
  bias TEXT NOT NULL CHECK (bias IN ('left','center','right','unrated')),
  rating_org TEXT,
  feed_url TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  last_fetched REAL,
  etag TEXT,
  last_modified TEXT,
  fail_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS articles(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT UNIQUE NOT NULL,
  source_id INTEGER NOT NULL REFERENCES sources(id),
  title TEXT NOT NULL,
  body TEXT,
  anchor TEXT,
  published REAL NOT NULL,
  emb BLOB,
  clustered_by_id INTEGER REFERENCES articles(id)
);
CREATE INDEX IF NOT EXISTS idx_pub ON articles(published);
CREATE INDEX IF NOT EXISTS idx_parent ON articles(clustered_by_id);
"""

def connect(path="news.db"):
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db

def add_source(db, name, bias, rating_org=None, feed_url=None):
    """Insert or update a source (rerunning the seed is safe)."""
    db.execute("""INSERT INTO sources(name,bias,rating_org,feed_url) VALUES(?,?,?,?)
                  ON CONFLICT(name) DO UPDATE SET bias=excluded.bias,
                  rating_org=excluded.rating_org, feed_url=excluded.feed_url""",
               (name, bias, rating_org, feed_url))
    db.commit()

def due_sources(db, min_interval=600):
    """Active sources not fetched in the last `min_interval` seconds."""
    return db.execute("""SELECT id,name,feed_url,etag,last_modified FROM sources
                         WHERE active=1 AND feed_url IS NOT NULL
                         AND (last_fetched IS NULL OR last_fetched < strftime('%s','now') - ?)""",
                      (min_interval,)).fetchall()

def mark_fetch(db, sid, ok, etag=None, last_modified=None, max_fails=5):
    if ok:
        db.execute("""UPDATE sources SET last_fetched=strftime('%s','now'), fail_count=0,
                      etag=COALESCE(?,etag), last_modified=COALESCE(?,last_modified)
                      WHERE id=?""", (etag, last_modified, sid))
    else:                                   # auto-disable dead feeds after repeated failures
        db.execute("""UPDATE sources SET fail_count=fail_count+1,
                      active=CASE WHEN fail_count+1>=? THEN 0 ELSE 1 END WHERE id=?""",
                   (max_fails, sid))
    db.commit()

def add_article(db, url, source, title, published,
                body=None, anchor=None, emb=None, parent=None):
    """Returns new id, or None if the URL already exists."""
    sid = db.execute("SELECT id FROM sources WHERE name=?", (source,)).fetchone()[0]
    cur = db.execute(
        "INSERT OR IGNORE INTO articles(url,source_id,title,body,anchor,published,emb,clustered_by_id)"
        " VALUES(?,?,?,?,?,?,?,?)",
        (url, sid, title, body, anchor, published, emb, parent))
    db.commit()
    return cur.lastrowid if cur.rowcount else None

def find_root(db, article_id):
    """Walk the pointer chain to the cluster root (clustered_by_id IS NULL)."""
    q = """WITH RECURSIVE chain(id, parent) AS (
             SELECT id, clustered_by_id FROM articles WHERE id = ?
             UNION ALL
             SELECT a.id, a.clustered_by_id FROM articles a JOIN chain c ON a.id = c.parent)
           SELECT id FROM chain WHERE parent IS NULL"""
    return db.execute(q, (article_id,)).fetchone()[0]

def cluster_bias(db, root_id):
    """Bias breakdown for the whole cluster under a root."""
    q = """WITH RECURSIVE m(id) AS (
             SELECT ? UNION ALL
             SELECT a.id FROM articles a JOIN m ON a.clustered_by_id = m.id)
           SELECT s.bias, COUNT(*) FROM m
           JOIN articles a ON a.id = m.id JOIN sources s ON s.id = a.source_id
           GROUP BY s.bias"""
    return dict(db.execute(q, (root_id,)))

def clusters(db):
    """All clusters as {root_id: [member_ids]} in O(N), with in-memory path compression."""
    parent = dict(db.execute("SELECT id, clustered_by_id FROM articles"))
    memo = {}
    def root(i):
        path = []
        while parent[i] is not None and i not in memo:
            path.append(i); i = parent[i]
        r = memo.get(i, i)
        for p in path: memo[p] = r
        return r
    out = defaultdict(list)
    for i in parent: out[root(i)].append(i)
    return dict(out)

if __name__ == "__main__":
    db = connect(":memory:")
    for n, b in [("Fox News", "right"), ("Guardian", "left"), ("BBC", "center")]:
        add_source(db, n, b, "AllSides")
    a = add_article(db, "u1", "Fox News", "Dems ram through reckless border bill", 1.0)
    b = add_article(db, "u2", "Guardian", "Senate approves landmark border package", 2.0, parent=a)
    c = add_article(db, "u3", "BBC", "US Senate votes on border legislation", 3.0, parent=b)
    d = add_article(db, "u4", "BBC", "Unrelated storm story", 4.0)
    assert find_root(db, c) == a
    print(cluster_bias(db, a))   # {'center': 1, 'left': 1, 'right': 1}
    print(clusters(db))          # {1: [1, 2, 3], 4: [4]}