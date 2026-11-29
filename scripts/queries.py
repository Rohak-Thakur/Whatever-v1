FIND_ROOT = """WITH RECURSIVE chain(id, parent) AS (
    SELECT id, clustered_by_id FROM articles WHERE id = %s
    UNION ALL
    SELECT a.id, a.clustered_by_id FROM articles a JOIN chain c ON a.id = c.parent)
  SELECT id FROM chain WHERE parent IS NULL"""

def find_root(db, article_id):
    row = db.execute(FIND_ROOT, (article_id,)).fetchone()
    return row[0] if row else None