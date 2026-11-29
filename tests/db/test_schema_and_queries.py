import psycopg
import pytest
from anchor_worker import CLAIM
from queries import find_root


def add(db, url, parent=None, status="pending", pub="Pub A"):
    return db.execute(
        """INSERT INTO articles(publisher_id, original_url, title, language_code,
                                published_at, status, clustered_by_id)
           VALUES ((SELECT id FROM publishers WHERE name=%s), %s, 't', 'en', now(), %s, %s)
           RETURNING id""", (pub, url, status, parent)).fetchone()[0]

def test_article_cannot_point_to_itself(db):
    a = add(db, "u1")
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute("UPDATE articles SET clustered_by_id = id WHERE id=%s", (a,))

def test_pointer_to_newer_article_is_rejected(db):
    a, b = add(db, "u1"), add(db, "u2")
    with pytest.raises(psycopg.errors.CheckViolation):
        db.execute("UPDATE articles SET clustered_by_id=%s WHERE id=%s", (b, a))

def test_duplicate_url_is_rejected(db):
    add(db, "u1")
    with pytest.raises(psycopg.errors.UniqueViolation):
        add(db, "u1")

def test_find_root_follows_the_pointer_chain(db):
    a = add(db, "u1")
    b = add(db, "u2", parent=a)
    c = add(db, "u3", parent=b)
    assert find_root(db, c) == a and find_root(db, a) == a

def test_claim_takes_oldest_pending_and_marks_processing(db):
    ids = [add(db, f"u{i}") for i in range(3)]
    rows = db.execute(CLAIM, (2,)).fetchall()
    assert sorted(r[0] for r in rows) == ids[:2]
    status = dict(db.execute("SELECT id, status FROM articles").fetchall())
    assert status[ids[0]] == "processing" and status[ids[2]] == "pending"