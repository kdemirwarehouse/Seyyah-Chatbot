# Mimari

```mermaid
flowchart LR
    U([Kullanıcı]) --> W["Next.js (Vercel)\nsohbet · gezi planı"]
    W -- "SSE (POST /api/chat)" --> A["FastAPI (Railway)"]
    A --> G{{"Ajan\nrun_agent"}}
    G -- "araç çağrısı" --> T["search_guide · plan_trip"]
    T --> R["retrieve()\nniyet + BM25"]
    R --> D[("SQLite FTS5\n216 kayıt · 590 parça")]
    G -. "OPENAI_API_KEY + SEYYAH_LLM_MODEL" .-> L["OpenAI uyumlu LLM"]
    G -- "anahtar yoksa" --> O["Çevrimdışı mod\nkaynaklardan alıntı"]
    M(["MCP istemcileri\nClaude Desktop, Cursor"]) --> S["MCP sunucusu"] --> T
```

## Bir sorunun yolculuğu

1. **Arayüz** soruyu ve son 8 konuşma turunu `POST /api/chat` ile gönderir; yanıtı **SSE** olaylarıyla okur (`mode`, `notice`, `tool`, `token`, `sources`, `done`/`error`).
2. **API** istek boyutunu doğrular, IP başına hız sınırını ve günlük LLM kotasını uygular.
3. **Ajan** (`agent.py`):
   - LLM varsa: sistem istemi + geçmiş + soru gönderilir; model `search_guide`/`plan_trip` çağırabilir (en fazla 3 tur). Araç çıktıları numaralı kaynaklar (`[1]`, `[2]`) içerir; model bunları yanıtta atıf olarak kullanır.
   - LLM yoksa ya da ulaşılamıyorsa: çevrimdışı mod, en alakalı kayıtların ilk cümlelerini aynı numaralı atıflarla döndürür.
4. **Erişim** (`retrieval.py`): sorudan şehir/kategori çıkarılır (`intent.py`), `search.py` FTS5 BM25 ile kayıt başına en iyi parçayı bulur. Sonuç yoksa süzgeçler sırayla gevşetilir; aranabilir terim yoksa şehrin öne çıkan kayıtları listelenir.
5. **Kaynaklar** `SourceBook` ile tekilleştirilip numaralanır ve `sources` olayıyla arayüze gider; arayüz `[n]` atıflarını kaynak kartlarına bağlar.

## Modüller

| Modül | Sorumluluk |
|---|---|
| `ingest.py`, `chunking.py` | `data/*.txt` → kayıtlar → cümle sınırında parçalar (kısaltma/sıra sayısı duyarlı) |
| `textnorm.py` | Türkçe katlama (ı/İ, ğ, ş…), durak ve niyet sözcükleri, kaba kök yaklaşımı |
| `schema.sql`, `db.py` | SQLite şeması, FTS5 indeksi; veri statik olduğundan açılışta bellekte kurulur |
| `search.py`, `retrieval.py`, `intent.py` | BM25 arama, süzgeçler, kademeli gevşetme |
| `planner.py` | Gün gün plan (yer + yemek + hediyelik); konum verisi olmadığından mesafe hesaplanmaz |
| `tools.py` | Ajan araçları, OpenAI fonksiyon şemaları, güvenli çağrı, kaynak numaralama |
| `llm.py` | Bağımlılıksız (`httpx`) OpenAI uyumlu akışlı istemci; parça parça gelen araç çağrılarını birleştirir |
| `agent.py` | Araç döngüsü, çevrimdışı mod, LLM hatasında düşme |
| `api.py`, `ratelimit.py` | FastAPI, SSE, CORS, hız sınırı, günlük kota |
| `mcp_server.py` | Aynı araçları MCP üzerinden açar |
| `evaluate.py` | hit@k ve MRR |
| `web/` | Next.js (TypeScript): akışlı sohbet, atıf bağlantıları, gezi planı |

## Tasarım kararları

- **Sabit model adı yok.** LLM modu, `OPENAI_API_KEY` ve `SEYYAH_LLM_MODEL` birlikte verilince açılır. Kodda bayatlayacak bir model adı bulunmaz; `OPENAI_BASE_URL` ile OpenAI uyumlu herhangi bir sağlayıcı kullanılabilir.
- **Anahtarsız da çalışır.** Çevrimdışı mod; demoyu, testleri, CI'ı ve maliyetsiz dağıtımı mümkün kılar.
- **Ağır bağımlılık yok.** Eski sürümdeki `sentence-transformers` + ChromaDB (torch ile GB'lar düzeyinde) yerine SQLite FTS5 kullanılır; Docker imajı ≈ 210 MB.
- **Atıf zorunluluğu.** Sistem istemi yalnızca araç sonuçlarına dayanmayı ve `[n]` atfını ister; arayüz, var olmayan bir kaynağa işaret eden atfı bağlantıya çevirmez.
- **Maliyet koruması.** Günlük toplam LLM kotası ve IP başına hız sınırı; kota dolunca kaynak moduna düşer ve kullanıcıya bildirilir.
- **Güvenli çıktı.** Arayüz, model çıktısını HTML olarak yorumlamaz; küçük bir biçimlendirici AST üretir, React düğümlerine çevrilir.

## Bilinçli sınırlar

- Arama sözcük tabanlıdır (bkz. [EVAL.md](EVAL.md)); anlamsal arama yol haritasındadır.
- Üç şehir, 216 kayıt. Veri statiktir ve Kültür Portalı'ndan derlenmiştir.
- Hız sınırı ve kota bellek içidir (tek süreç). Birden fazla kopya için Redis gerekir.
- Konuşma geçmişi sunucuda tutulmaz; arayüz her istekte son turları gönderir.
