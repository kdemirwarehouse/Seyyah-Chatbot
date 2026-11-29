import pytest

from seyyah.textnorm import fold, stem, title_case_tr, tokens


@pytest.mark.parametrize("raw,expected", [
    ("İstanbul", "istanbul"), ("ISPARTA", "isparta"), ("Elazığ", "elazig"),
    ("ÇİĞ KÖFTE", "cig kofte"), ("şiş", "sis"), ("Ağın Leblebisi", "agin leblebisi"),
])
def test_fold_handles_turkish_letters(raw, expected):
    assert fold(raw) == expected


def test_tokens_drop_stopwords_and_punctuation():
    assert tokens("Antalya'da ne yenir? Kebap önerir misin!") == ["antalya", "yenir", "kebap"]


def test_stem_groups_inflected_forms():
    assert stem("kebap") == stem("kebabi") == stem("kebapci") == "keba"
    assert stem("cami") == stem("camii") == stem("camisi") == "cami"
    assert stem("side") == "side"
    assert stem("kulturportali") == "kult"


@pytest.mark.parametrize("raw,expected", [
    ("SİDE ANTİK KENTİ", "Side Antik Kenti"),
    ("IŞIK KULESİ", "Işık Kulesi"),
    ("ELAZIĞ TARİHÇESİ", "Elazığ Tarihçesi"),
])
def test_title_case_tr(raw, expected):
    assert title_case_tr(raw) == expected
