import sys, numpy as np
from sentence_transformers import SentenceTransformer
from trash.db import connect, clusters

WINDOW = 48 * 3600          # only compare articles published within 48h
FLOOR = 0.55                # similarity threshold (starting guess, tune it)
model = SentenceTransformer("all-MiniLM-L6-v2")

def migrate(db):            # adds a "processed" flag to the existing DB; safe to rerun
    try:
        db.execute("ALTER TABLE articles ADD COLUMN processed INTEGER NOT NULL DEFAULT 0")
        db.commit()
    except Exception:
        pass

def embed_missing(db, batch=64):
    rows = db.execute("SELECT id, anchor, title FROM articles WHERE emb IS NULL").fetchall()
    for i in range(0, len(rows), batch):
        chunk = rows[i:i + batch]
        vecs = model.encode([a or t for _, a, t in chunk],      # anchor if present, else title
                            normalize_embeddings=True).astype("float32")
        db.executemany("UPDATE articles SET emb=? WHERE id=?",
                       [(v.tobytes(), r[0]) for v, r in zip(vecs, chunk)])
    db.commit()
    return len(rows)

def candidates(db, aid, pub, v, k=30, floor=FLOOR):
    """Stage 1: top-k older articles in the date window above the similarity floor."""
    rows = db.execute("SELECT id, emb FROM articles WHERE id<? AND published>? AND emb IS NOT NULL",
                      (aid, pub - WINDOW)).fetchall()
    if not rows:
        return []
    M = np.vstack([np.frombuffer(e, dtype="float32") for _, e in rows])
    sims = M @ v                                   # cosine, since vectors are normalized
    return [(rows[i][0], float(sims[i])) for i in np.argsort(-sims)[:k] if sims[i] >= floor]

def cluster_new(db, floor=FLOOR):
    todo = db.execute("SELECT id, published, emb FROM articles "
                      "WHERE processed=0 AND emb IS NOT NULL ORDER BY id").fetchall()
    linked = 0
    for aid, pub, e in todo:
        c = candidates(db, aid, pub, np.frombuffer(e, dtype="float32"), floor=floor)
        parent = c[0][0] if c else None            # pass 1: just take the top match
        db.execute("UPDATE articles SET clustered_by_id=?, processed=1 WHERE id=?", (parent, aid))
        linked += parent is not None
    db.commit()
    return len(todo), linked

def report(db, min_sources=2, top=8):
    info = {r[0]: r[1:] for r in db.execute(
        "SELECT a.id, s.name, s.bias, a.title FROM articles a JOIN sources s ON s.id=a.source_id")}
    cl = clusters(db)
    big = sorted((m for m in cl.values() if len({info[i][0] for i in m}) >= min_sources),
                 key=len, reverse=True)
    for m in big[:top]:
        print(f"\n--- cluster of {len(m)} ---")
        for i in m:
            print(f"  [{info[i][1]:6}] {info[i][0]:9} {info[i][2][:90]}")
    print(f"\narticles={len(info)}  clusters={len(cl)}  multi-source={len(big)}")

if __name__ == "__main__":
    db = connect()
    migrate(db)
    floor = next((float(a) for a in sys.argv[1:] if a.replace('.', '', 1).isdigit()), FLOOR)
    if "reset" in sys.argv:                        # re-cluster from scratch, e.g. after changing the floor
        db.execute("UPDATE articles SET clustered_by_id=NULL, processed=0")
        db.commit()
    print("embedded:", embed_missing(db))
    print("processed/linked:", cluster_new(db, floor))
    report(db)