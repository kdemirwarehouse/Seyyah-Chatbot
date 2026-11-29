<div align="center">

# 🧭 Seyyah

**Türkiye seyahat asistanı.** İstanbul, Antalya ve Elazığ için Kültür Portalı verisiyle çalışan, **kaynak atıflı** RAG asistanı: araç kullanan ajan, akışlı sohbet, gün gün gezi planı ve MCP sunucusu.

[![CI](https://github.com/kdemirwarehouse/Seyyah-Chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/kdemirwarehouse/Seyyah-Chatbot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Next.js-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-SSE-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

<img src="docs/img/chat.png" alt="Seyyah: kaynak kartlı sohbet" width="720">

</div>

*English: a Turkish travel assistant for Istanbul, Antalya and Elazığ. Answers are grounded in the official Turkey Culture Portal, every claim carries a numbered citation and a source card, and it runs with or without an LLM key. Python (FastAPI, SQLite FTS5) API, Next.js (TypeScript) UI, an agent with tool calling, and an MCP server.*

---

## Neden farklı?

Çoğu seyahat sohbet botu ezberden konuşur. Seyyah **bulduğu kaynağa dayanır** ve bunu gösterir:

- **Her bilgi atıflı.** Yanıttaki `[1]` numarasına tıklayınca ilgili kaynak kartına gidilir; karttan Kültür Portalı sayfası açılır.
- **Anahtarsız da çalışır.** LLM anahtarı yoksa yanıtlar doğrudan kaynaklardan alıntılanır (ücretsiz, deterministik). Anahtar varsa model araç çağırarak yanıt yazar.
- **Maliyet kontrolü.** Günlük LLM kotası ve IP başına hız sınırı vardır; kota dolunca kaynak moduna düşer.
- **Ölçülür.** Erişim kalitesi 60 soruluk değerlendirme setiyle ölçülür, sınırlar [açıkça yazılıdır](docs/EVAL.md).
- **Hafif.** Docker imajı ≈ 210 MB; torch ve vektör veritabanı gerektirmez (eski sürüm sentence-transformers + ChromaDB kullanıyordu).

## Özellikler

| | |
|---|---|
| 💬 **Akışlı sohbet** | SSE ile token token yanıt, durdurma, örnek sorular, `?q=` ile paylaşılabilir soru bağlantıları |
| 🔗 **Kaynak atıfları** | `[n]` → kaynak kartı → Kültür Portalı bağlantısı |
| 🗺️ **Gezi planı** | Şehir + gün + ilgi alanı → her gün için yerler, bir yemek, hediyelik; `/plan?city=antalya&days=2&interests=şelale` bağlantısıyla paylaşılır |
| 🤖 **Ajan** | `search_guide` ve `plan_trip` araçlarını çağıran döngü; LLM hatasında otomatik kaynak moduna düşme |
| 🔌 **MCP sunucusu** | Aynı araçlar Claude Desktop, Cursor gibi MCP istemcilerinde kullanılır |
| 🔍 **Türkçe arama** | ı/İ, ğ, ş katlama, kök yaklaşımı, cümle-duyarlı parçalama, SQLite FTS5 BM25 |
| 🛡️ **Güvenlik** | Hız sınırı, günlük LLM kotası, girdi sınırları, HTML enjeksiyonuna karşı güvenli çıktı |
| 🌗 **Arayüz** | Koyu/açık tema, klavye ve ekran okuyucu uyumu, mobil |

## Hızlı başlangıç

```bash
git clone https://github.com/kdemirwarehouse/Seyyah-Chatbot.git
cd Seyyah-Chatbot

# 1) API  (anahtarsız çalışır → "kaynak modu")
pip install -e .
python -m seyyah serve            # http://localhost:8000  (Swagger: /docs)

# 2) Arayüz
cd web
cp .env.example .env.local        # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install && npm run dev        # http://localhost:3000
```

Yalnızca API'yi Docker ile: `docker build -t seyyah . && docker run -p 8000:8000 seyyah`

Terminalden: `python -m seyyah ask "Side antik kentinde ne görebilirim?"`

### Yapay zekâ modunu açmak

LLM modu, **anahtar ve model adı birlikte** verilince açılır (kodda sabit model adı yoktur):

```bash
export OPENAI_API_KEY=sk-...
export SEYYAH_LLM_MODEL=<kullanmak-istediğiniz-model>
# isteğe bağlı: OpenAI uyumlu başka sağlayıcı için
export OPENAI_BASE_URL=https://.../v1
python -m seyyah serve
```

## Nasıl çalışır?

```mermaid
flowchart LR
    U([Kullanıcı]) --> W["Next.js (Vercel)"]
    W -- "SSE" --> A["FastAPI (Railway)"]
    A --> G{{"Ajan"}}
    G -- "araç çağrısı" --> T["search_guide · plan_trip"]
    T --> R["niyet + BM25"] --> D[("SQLite FTS5")]
    G -. "anahtar varsa" .-> L["LLM"]
    G -- "yoksa" --> O["kaynaktan alıntı"]
    M(["MCP istemcileri"]) --> S["MCP sunucusu"] --> T
```

1. Sorudan **şehir ve kategori** (tarih / gezilecek yer / yemek / hediyelik) çıkarılır.
2. **BM25** (SQLite FTS5) Türkçe'ye göre normalleştirilmiş kayıt parçalarını sıralar.
3. **Ajan** bulunan kaynakları numaralar; model yalnızca bunlara dayanarak yazar ya da kaynak modu alıntı yapar.
4. Arayüz akışı okur, `[n]` atıflarını kaynak kartlarına bağlar.

Ayrıntı: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Kalite: ölçülen sonuçlar

```bash
python -m seyyah eval -v
```

| Set | Mod | hit@1 | hit@3 | MRR |
|---|---|---|---|---|
| 45 doğal soru | düz BM25 | 0.82 | 0.96 | 0.89 |
| 45 doğal soru | **+ niyet süzgeci** | **1.00** | **1.00** | **1.00** |
| 15 dolaylı soru *(ayar yapılmadı)* | düz BM25 | 0.60 | 0.73 | 0.66 |
| 15 dolaylı soru *(ayar yapılmadı)* | + niyet süzgeci | 0.53 | 0.67 | 0.61 |

> **Dürüst okuma:** 45 soruluk sette %100, genelleme iddiası değildir; sorular başlıklara bakılarak yazıldı ve bazı ayarlar bu sette yapıldı. Asıl bulgu düz BM25'e göre kazançtır. Dolaylı anlatımlarda ("Bizans'tan kalma yeraltı su deposu") sözcük tabanlı arama zorlanır ve niyet süzgeci orada yardımcı olmaz. Nedenleri soru soru [docs/EVAL.md](docs/EVAL.md)'de; sonraki adım anlamsal (embedding) aramadır.

## MCP sunucusu

Asistanın araçlarını Claude Desktop / Cursor gibi istemcilere açın:

```bash
pip install -e ".[mcp]"
```

```json
{
  "mcpServers": {
    "seyyah": { "command": "python", "args": ["-m", "seyyah.mcp_server"] }
  }
}
```

Araçlar: `search_guide_tool`, `plan_trip`, `list_cities`. Yanıtlar kaynak bağlantılarıyla gelir.

## API

| Yöntem | Yol | Açıklama |
|---|---|---|
| `GET` | `/health` | Sürüm, mod (`llm`/`offline`), kayıt sayısı |
| `GET` | `/api/cities` | Şehirler, kategoriler, kayıt sayıları |
| `GET` | `/api/search?q=&city=&category=` | Atıflı arama sonuçları |
| `GET` | `/api/entries/{id}` | Tam kayıt ve kaynak bağlantısı |
| `POST` | `/api/plan` | `{city, days, interests}` → gün gün plan |
| `POST` | `/api/chat` | `{message, history}` → **SSE**: `mode`, `notice`, `tool`, `token`, `sources`, `done` |

## Yapılandırma

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `OPENAI_API_KEY` | – | Verilirse (model adıyla birlikte) LLM modu açılır |
| `SEYYAH_LLM_MODEL` | – | Kullanılacak model adı (anahtarla birlikte zorunlu) |
| `OPENAI_BASE_URL` | OpenAI | OpenAI uyumlu başka sağlayıcı |
| `SEYYAH_DAILY_LLM_CAP` | `500` | Günlük toplam LLM isteği sınırı |
| `SEYYAH_RATE_LIMIT` | `20` | IP başına dakikada sohbet isteği |
| `SEYYAH_CORS_ORIGINS` | `*` | İzinli arayüz adresleri (virgülle) |
| `SEYYAH_DATA_DIR` | `data/` | Veri klasörü |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | *(web)* API adresi |

## Dağıtım: Railway + Vercel

| Parça | Platform | Nasıl |
|---|---|---|
| **API** | Railway | Depoyu bağlayın; `railway.json` Dockerfile + `/health` kontrolünü ayarlar |
| **Web** | Vercel | Depoyu içe aktarın, **Root Directory = `web`**, `NEXT_PUBLIC_API_URL` = Railway adresi |

Adım adım rehber, ortam değişkenleri ve maliyet notları: **[docs/DEPLOY.md](docs/DEPLOY.md)**.

## Proje yapısı

```
seyyah/        Python paketi: ingest, textnorm, db (SQLite FTS5), search, retrieval, intent,
               planner, tools, llm, agent, api, ratelimit, mcp_server, evaluate, cli
web/           Next.js (TypeScript): akışlı sohbet, atıf bağlantıları, gezi planı
data/          Kültür Portalı metinleri (şehir × kategori)
eval/          Erişim değerlendirme setleri
tests/         70 Python testi · web/lib: 16 Vitest testi
docs/          ARCHITECTURE · EVAL · DEPLOY
```

```bash
python -m pytest            # API: 70 test
cd web && npm test          # arayüz yardımcıları: 16 test
python -m seyyah eval       # erişim kalitesi
```

CI; Python 3.10–3.12'de testleri, web için tip denetimi + test + derlemeyi çalıştırır.

## Yol haritası

- [ ] Anlamsal arama (embedding) ile hibrit sıralama; `qa_hard` karşılaştırma ölçütü
- [ ] Niyet süzgecini katı elemeden sıralama ağırlığına çevirme
- [ ] Daha fazla şehir (veri hazırlama hattı hazır: `data/<kategori>/<şehir>_<kategori>.txt`)
- [ ] Kayıtlara konum eklenip plan rotalarının mesafeye göre optimize edilmesi
- [ ] Çok kopyalı dağıtım için Redis tabanlı hız sınırı

## Veri ve lisans

- **Kod:** MIT ([LICENSE](LICENSE)).
- **İçerik:** `data/` altındaki metinler T.C. Kültür ve Turizm Bakanlığı [Türkiye Kültür Portalı](https://www.kulturportali.gov.tr/) sayfalarından derlenmiştir; her kaydın kaynak bağlantısı saklanır ve arayüzde gösterilir. İçeriğin hakları kaynağına aittir; yeniden dağıtım ve ticari kullanım öncesinde kaynağın kullanım koşullarını kontrol edin.
- **Eski sürüm:** Flask + ChromaDB + sentence-transformers tabanlı ilk sürüm [`v0.1-flask`](../../tree/v0.1-flask) etiketinde durur.

**Kadir** · [@kdemirwarehouse](https://github.com/kdemirwarehouse)
