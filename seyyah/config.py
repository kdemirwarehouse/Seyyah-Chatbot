"""Şehirler, kategoriler ve çalışma ayarları."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("SEYYAH_DATA_DIR") or ROOT / "data")

# dosya adındaki anahtar -> gösterim adı
CITIES: dict[str, str] = {
    "istanbul": "İstanbul",
    "antalya": "Antalya",
    "elazig": "Elazığ",
}

# veri klasörü -> (kategori anahtarı, gösterim adı)
CATEGORIES: dict[str, str] = {
    "history": "Tarih",
    "places": "Gezilecek yerler",
    "foods": "Yemekler",
    "gift": "Hediyelik",
}


@dataclass(frozen=True)
class Settings:
    """Ortam değişkenlerinden okunan ayarlar.

    OPENAI_API_KEY          Anahtar ve SEYYAH_LLM_MODEL birlikte verilirse LLM kullanılır; aksi halde kaynaklardan alıntı yapan çevrimdışı mod.
    OPENAI_BASE_URL         OpenAI uyumlu başka bir sağlayıcı için (varsayılan: OpenAI).
    SEYYAH_LLM_MODEL        Kullanılacak model adı (zorunlu; anahtar tek başına yetmez, bayat model adı sabitlenmesin diye).
    SEYYAH_DAILY_LLM_CAP    Günlük toplam LLM isteği sınırı; aşılınca çevrimdışı moda düşer.
    SEYYAH_RATE_LIMIT       IP başına dakikada sohbet isteği.
    SEYYAH_DATA_DIR         Veri klasörü (varsayılan: depo kökündeki data/; Docker'da /app/data).
    SEYYAH_CORS_ORIGINS     Virgülle ayrılmış izinli kaynaklar (varsayılan: *).
    """

    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    llm_model: str | None = None
    daily_llm_cap: int = 500
    rate_limit_per_min: int = 20
    cors_origins: tuple[str, ...] = field(default_factory=lambda: ("*",))

    @classmethod
    def from_env(cls) -> "Settings":
        origins = os.environ.get("SEYYAH_CORS_ORIGINS", "*")
        return cls(
            openai_api_key=os.environ.get("OPENAI_API_KEY") or None,
            openai_base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            llm_model=os.environ.get("SEYYAH_LLM_MODEL") or None,
            daily_llm_cap=int(os.environ.get("SEYYAH_DAILY_LLM_CAP", "500")),
            rate_limit_per_min=int(os.environ.get("SEYYAH_RATE_LIMIT", "20")),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        )
