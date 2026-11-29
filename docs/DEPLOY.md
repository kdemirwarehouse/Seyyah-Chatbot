# Dağıtım: Railway (API) + Vercel (web)

Önerilen yerleşim: **API Railway'de, arayüz Vercel'de**. API tek süreçli, durumsuz ve veriyi açılışta bellekte kurar (SQLite `:memory:`), bu yüzden kalıcı disk gerekmez.

> Sunucusuz (serverless) ortamlara bu API'yi koymayın: akışlı (SSE) yanıtlar uzun süren bağlantılar ister. Vercel yalnızca arayüz için kullanılır.

## 1. API'yi Railway'e alın

1. railway.com → **New Project → Deploy from GitHub repo** → bu depoyu seçin. Kök dizindeki `railway.json` Dockerfile ile derlemeyi ve `/health` kontrolünü ayarlar.
2. **Variables** sekmesine ekleyin:

   | Değişken | Değer | Not |
   |---|---|---|
   | `SEYYAH_CORS_ORIGINS` | `https://<vercel-alan-adınız>` | Vercel adresini aldıktan sonra güncelleyin (virgülle birden fazla) |
   | `OPENAI_API_KEY` | `sk-…` | *İsteğe bağlı.* Yoksa **kaynak modu** çalışır (ücretsiz) |
   | `SEYYAH_LLM_MODEL` | kullanmak istediğiniz model adı | Anahtarla birlikte zorunlu |
   | `OPENAI_BASE_URL` | örn. başka bir OpenAI uyumlu sağlayıcı | İsteğe bağlı |
   | `SEYYAH_DAILY_LLM_CAP` | `300` | Günlük toplam LLM isteği sınırı; aşılınca kaynak moduna düşer |
   | `SEYYAH_RATE_LIMIT` | `20` | IP başına dakikada sohbet isteği |

3. **Settings → Networking → Generate Domain**. `https://<alan>/health` şunu döndürmelidir:
   `{"status":"ok","mode":"offline"|"llm",…}`.

## 2. Arayüzü Vercel'e alın

1. vercel.com → **Add New → Project** → aynı depoyu içe aktarın.
2. **Root Directory:** `web` (framework otomatik *Next.js* seçilir).
3. **Environment Variables:** `NEXT_PUBLIC_API_URL` = Railway adresiniz (sonunda `/` olmadan).
4. Deploy. Sonra Railway'de `SEYYAH_CORS_ORIGINS` değerini Vercel adresinizle güncelleyin.

`NEXT_PUBLIC_*` değişkenleri **derleme anında** gömülür; API adresi değişirse Vercel'de yeniden dağıtım gerekir.

## Maliyet ve güvenlik notları

- Kaynak modu LLM çağırmaz; maliyet yalnızca barındırmadır.
- LLM modunda maliyet `SEYYAH_DAILY_LLM_CAP` ile sınırlıdır. Kota dolunca kullanıcıya bildirilir ve kaynak moduna düşülür.
- Anahtarlar yalnızca Railway değişkenlerinde durur; arayüze hiçbir sır gönderilmez (arayüz yalnızca API adresini bilir).
- Hız sınırı bellek içidir ve `X-Forwarded-For` başlığının ilk değerine bakar; yatay ölçekleme yapılacaksa Redis tabanlı bir sınırlayıcıya geçin.

## Yerelde çalıştırma

```bash
pip install -e .
python -m seyyah serve                         # http://localhost:8000
cd web && cp .env.example .env.local && npm install && npm run dev   # http://localhost:3000
```

Docker ile yalnızca API: `docker build -t seyyah . && docker run -p 8000:8000 seyyah`
