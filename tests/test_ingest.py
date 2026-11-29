from collections import Counter

from seyyah.ingest import iter_entries, parse_file

SAMPLE = """
### SİDE ANTİK KENTİ

Side, Pamfilya'nın liman kentidir.

Kaynak:
https://www.kulturportali.gov.tr/turkiye/antalya/gezilecekyer/side

==================================================


### BOŞ KAYIT

Kaynak:
https://example.org/x
"""


def test_parse_file_extracts_title_text_and_source():
    entries = parse_file(SAMPLE, "antalya", "places")
    assert len(entries) == 1  # gövdesi olmayan kayıt atlanır
    e = entries[0]
    assert e.title == "Side Antik Kenti"
    assert e.text == "Side, Pamfilya'nın liman kentidir."
    assert e.source_url.endswith("/gezilecekyer/side")
    assert (e.city, e.category) == ("antalya", "places")


def test_repository_data_is_fully_ingested():
    entries = list(iter_entries())
    assert len(entries) >= 200
    assert all(e.source_url and e.text and e.title for e in entries)
    counts = Counter(e.category for e in entries)
    assert set(counts) == {"history", "places", "foods", "gift"}
    assert {e.city for e in entries} == {"istanbul", "antalya", "elazig"}
