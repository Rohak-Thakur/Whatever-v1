import datetime as dt
import time

from ingest import clean, norm_url, pub_time


def test_clean_strips_html_and_entities():
    assert clean("<p>Hello&nbsp;&amp; <b>world</b></p>") == "Hello & world"
    assert clean("  पीएम   मोदी \n") == "पीएम मोदी"          # Devanagari survives

def test_norm_url_drops_tracking_fragment_and_trailing_slash():
    assert norm_url("https://x.com/a/?utm_source=tw&id=5#frag") == "https://x.com/a?id=5"
    assert norm_url("https://x.com/a?utm_medium=x") == "https://x.com/a"

def test_future_dates_are_clamped():
    future = time.gmtime(time.time() + 30 * 86400)
    assert pub_time({"published_parsed": future}) <= dt.datetime.now(dt.UTC)

def test_missing_date_falls_back_to_now():
    got = pub_time({})
    assert abs((dt.datetime.now(dt.UTC) - got).total_seconds()) < 5