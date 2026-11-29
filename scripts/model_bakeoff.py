import csv
import os
import sys
import time

import psycopg

sys.path.insert(0, "scripts")
import anchor_worker as aw
from config import settings

N = 24
models = sys.argv[1:]
if not models:
    sys.exit("usage: python scripts/model_bakeoff.py <model_id_1> <model_id_2> ...")

with psycopg.connect(settings.database_url) as db:
    rows = db.execute("""SELECT id, title, snippet, language_code FROM articles
                         WHERE language_code='mr' ORDER BY md5(id::text) LIMIT %s""", (N,)).fetchall()
print(f"{len(rows)} Marathi articles, same set for every model")

aw.FALLBACKS = []                       # no fallback, so each model is judged alone
results = {}
for m in models:
    settings.llm_model = m
    got, secs = {}, []
    for i in range(0, len(rows), settings.llm_batch_size):
        t = time.time()
        out, err = aw.analyse_batch(rows[i:i + settings.llm_batch_size])
        secs.append(time.time() - t)
        got.update(out)
        time.sleep(settings.llm_min_interval)
    results[m] = got
    print(f"{m}: valid {len(got)}/{len(rows)}, avg {sum(secs)/len(secs):.1f}s per request")

os.makedirs("eval", exist_ok=True)
with open("eval/bakeoff.csv", "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig so Excel shows Marathi
    w = csv.writer(f)
    w.writerow(["id", "title"] + [c for m in models for c in (f"{m} anchor", f"{m} score 0-2")])
    for r in rows:
        line = [r[0], r[1]]
        for m in models:
            d = results[m].get(r[0])
            line += [d["anchor"] if d else "INVALID", ""]
        w.writerow(line)
print("wrote eval/bakeoff.csv")