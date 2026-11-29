import os

import psycopg
import pytest

TEST_DSN = os.getenv("TEST_DATABASE_URL",
                     "postgresql://newslens:newslens@localhost:5432/newslens_test")

@pytest.fixture
def db():
    with psycopg.connect(TEST_DSN) as conn:
        conn.execute("INSERT INTO publishers(name, primary_language) VALUES ('Pub A','en'), ('Pub B','hi')")
        yield conn
        conn.rollback()          # every test starts from an empty database