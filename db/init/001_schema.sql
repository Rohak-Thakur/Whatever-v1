CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE publishers (
  id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,
  primary_language TEXT NOT NULL,
  reach_tier TEXT, ownership_type TEXT,
  factuality_score NUMERIC(3,2),
  feed_url TEXT, active BOOLEAN NOT NULL DEFAULT TRUE,
  last_fetched TIMESTAMPTZ, etag TEXT, last_modified TEXT,
  fail_count INT NOT NULL DEFAULT 0
);

CREATE TABLE publisher_bias (
  publisher_id INT NOT NULL REFERENCES publishers(id),
  dimension TEXT NOT NULL,
  value NUMERIC(3,2) NOT NULL CHECK (value BETWEEN -1 AND 1),
  method TEXT, rated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (publisher_id, dimension)
);

CREATE TABLE articles (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  publisher_id INT NOT NULL REFERENCES publishers(id),
  original_url TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL, snippet TEXT,
  language_code TEXT NOT NULL,
  published_at TIMESTAMPTZ NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending','processing','done','failed')),
  anchor_text TEXT, anchor_embedding vector(1024), named_entities JSONB,
  article_type TEXT CHECK (article_type IN ('news','opinion','wire','other')),
  category TEXT,
  clustered_by_id BIGINT REFERENCES articles(id),
  CHECK (clustered_by_id IS NULL OR clustered_by_id < id)
);
CREATE INDEX idx_articles_pub ON articles(published_at DESC);
CREATE INDEX idx_articles_parent ON articles(clustered_by_id);
CREATE INDEX idx_articles_pending ON articles(id) WHERE status = 'pending';