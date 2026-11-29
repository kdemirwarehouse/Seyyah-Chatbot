"""Türkçe'ye uygun metin normalizasyonu (büyük/küçük harf, aksan, kök yaklaşımı)."""

from __future__ import annotations

import re
import unicodedata

_FOLD = str.maketrans({
    "ı": "i", "İ": "i", "I": "i",
    "ğ": "g", "Ğ": "g", "ü": "u", "Ü": "u",
    "ş": "s", "Ş": "s", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
})
_WORD = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "ve veya ile icin bir bu su o de da mi mu ne nedir neler nerede nasil hangi en cok daha gibi"
    " var yok olan olarak ama ya ki mi ben bana bize bence lutfen tavsiye oner onerir misin musun"
    " bul bulunur bulunan anlat anlatir soyle hakkinda dair"
    # niyet sözcükleri: kategori/şehir süzgecini belirler, aranacak terim değildir
    " peki yenir yenilir yiyecek yemek yemekler alinir hediye hediyelik gezilir gezilecek gorulur gorulecek"
    " nereleri neresi nereye gezmeliyim gezmek istiyorum".split()
)


def fold(text: str) -> str:
    """Küçük harfe çevirir ve Türkçe harfleri ASCII karşılığına indirger (ı/İ dahil)."""
    text = text.translate(_FOLD).lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def tokens(text: str) -> list[str]:
    """Aranabilir, katlanmış sözcükler (durak sözcükler çıkarılır)."""
    return [t for t in _WORD.findall(fold(text)) if t not in STOPWORDS and len(t) > 1]


def stem(token: str, keep: int = 4) -> str:
    """Çok kaba bir kök yaklaşımı: uzun sözcükleri ilk `keep` harfe kısaltır.

    Türkçe sondan eklemeli olduğundan 'kebap', 'kebabı', 'kebapçı' gibi biçimleri
    ortak bir önek altında toplamak için kullanılır. (Tam bir morfolojik çözümleyici değildir.)
    """
    if len(token) <= keep:
        return token
    head = token[:keep]
    # ünsüz yumuşaması: kebap -> kebabı, kitap -> kitabı, ağaç gibi (b/d/g -> p/t/k)
    return head[:-1] + {"b": "p", "d": "t", "g": "k"}.get(head[-1], head[-1])


def title_case_tr(text: str) -> str:
    """'SİDE ANTİK KENTİ' -> 'Side Antik Kenti' (Türkçe I/İ kurallarıyla)."""
    def cap(word: str) -> str:
        if not word:
            return word
        lower = word.replace("İ", "i").replace("I", "ı").lower()
        first = {"i": "İ", "ı": "I"}.get(lower[0], lower[0].upper())
        return first + lower[1:]

    return " ".join(cap(w) for w in text.split())
