import json
import sys
import time

import psycopg
from config import settings
from openai import OpenAI, RateLimitError
from psycopg.types.json import Jsonb

client = OpenAI(base_url=settings.llm_base_url, api_key=settings.openrouter_api_key, max_retries=0)
FALLBACKS = [m.strip() for m in settings.llm_fallbacks.split(",") if m.strip()]
TYPES = {"news", "opinion", "wire", "other"}

SYSTEM = """You convert news items (any Indian language) into structured English JSON.
You receive a JSON list of items. Return ONLY a JSON list (no markdown), one object per item, same order:
{"id": <same id>,
 "anchor": ONE neutral, factual English sentence stating only the event: who did what, where, when.
   Keep names, places, numbers. Remove adjectives, opinion, emotive and political framing.
   If the item reports a statement or claim, write "X said that ..."; never state a claim as fact.
   If the headline asks a question or speculates, state only the underlying event.,
 "entities": {"persons": [], "places": [], "orgs": []}   (English spellings),
 "article_type": "news" | "opinion" | "wire" | "other"   (other = explainers, features, human-interest),
 "category": "politics" | "crime" | "accident" | "business" | "sports" | "entertainment" | "world" | "other"}"""

CLAIM = """UPDATE articles SET status='processing'
           WHERE id IN (SELECT id FROM articles WHERE status='pending'
                        ORDER BY id LIMIT %s FOR UPDATE SKIP LOCKED)
           RETURNING id, title, snippet, language_code"""

def parse_list(txt):
    a, b = txt.find("["), txt.rfind("]")
    return json.loads(txt[a:b + 1])

def analyse_batch(rows):
    """Returns ({id: result}, error). Missing or invalid items are simply absent."""
    items = [{"id": r[0], "language": r[3], "title": r[1], "summary": r[2] or ""} for r in rows]
    extra = {"models": FALLBACKS} if FALLBACKS else {}
    last_err = "unknown error"
    for _ in range(2):
        try:
            r = client.chat.completions.create(
                model=settings.llm_model, temperature=0, max_tokens=3000, extra_body=extra,
                messages=[{"role": "system", "content": SYSTEM},
                          {"role": "user", "content": json.dumps(items, ensure_ascii=False)}])
            text = r.choices[0].message.content
            if not text:
                return {}, f"empty reply (finish_reason={r.choices[0].finish_reason})"
            out = {}
            for d in parse_list(text):
                if (isinstance(d, dict) and isinstance(d.get("anchor"), str) and d["anchor"].strip()
                        and isinstance(d.get("id"), int)):
                    if not isinstance(d.get("entities"), dict):
                        d["entities"] = {}
                    if d.get("article_type") not in TYPES:
                        d["article_type"] = "other"
                    out[d["id"]] = d
            return out, None
        except RateLimitError as ex:
            last_err = f"rate limited: {ex}"
            time.sleep(30)
        except Exception as ex:  # noqa: BLE001
            return {}, f"{type(ex).__name__}: {ex}"
    return {}, last_err

if __name__ == "__main__":
    if not settings.openrouter_api_key or not settings.llm_model:
        sys.exit("Set OPENROUTER_API_KEY and LLM_MODEL in .env")
    max_articles = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9
    done = requests_made = 0
    with psycopg.connect(settings.database_url, autocommit=True) as db:
        db.execute("UPDATE articles SET status='pending' WHERE status='processing'")  # recover crashed run
        while done < max_articles and requests_made < settings.llm_max_requests:
            rows = db.execute(CLAIM, (min(settings.llm_batch_size, max_articles - done),)).fetchall()
            if not rows:
                break
            results, err = analyse_batch(rows)
            requests_made += 1
            for aid, title, _, lang in rows:
                d = results.get(aid)
                if d:
                    db.execute("""UPDATE articles SET anchor_text=%s, named_entities=%s,
                                  article_type=%s, category=%s, status='anchored' WHERE id=%s""",
                               (d["anchor"].strip(), Jsonb(d["entities"]), d["article_type"],
                                d.get("category"), aid))
                    print(f"[{lang}] {title[:45]} -> {d['anchor'][:110]}")
                else:
                    db.execute("UPDATE articles SET status='failed' WHERE id=%s", (aid,))
                    print(f"[{lang}] FAILED {aid} {err or 'missing from model output'}")
            done += len(rows)
            time.sleep(settings.llm_min_interval)
    print(f"articles: {done}, requests used: {requests_made}")