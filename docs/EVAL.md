# Erişim kalitesi değerlendirmesi

Asistanın doğruluğu, ilgili kaydı bulmasına bağlıdır. Bu yüzden erişim katmanı (niyet + arama) ayrı ölçülür. LLM'den bağımsızdır ve anahtarsız çalışır:

```bash
python -m seyyah eval -v
```

## Veri setleri

| Dosya | İçerik | Kullanım |
|---|---|---|
| `eval/qa.json` | 45 doğal Türkçe soru; her biri kabul edilen kayıt başlıklarıyla | Geliştirme sırasında kullanıldı (kök uzunluğu ve yazım tablosu bu sette ayarlandı) |
| `eval/qa_hard.json` | 15 dolaylı anlatım ("Bizans'tan kalma yeraltı su deposu") | **Ayar yapılmadı**; yalnızca sınırları ölçmek için |

Metrikler: **hit@k** (doğru kayıt ilk k sonuçta mı) ve **MRR** (doğru kaydın sırasının ortalama tersi). *düz* = yalnızca BM25; *niyet* = sorudan şehir/kategori çıkarılıp süzgeç olarak kullanılır.

## Sonuçlar

| Set | Mod | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|
| qa (45) | düz | 0.822 | 0.956 | 0.978 | 0.890 |
| qa (45) | niyet | 1.000 | 1.000 | 1.000 | 1.000 |
| qa_hard (15) | düz | 0.600 | 0.733 | 0.733 | 0.656 |
| qa_hard (15) | niyet | 0.533 | 0.667 | 0.733 | 0.606 |

## Nasıl okunmalı

- **`qa` setindeki %100 genelleme iddiası değildir.** Sorular başlıklara bakılarak yazıldı ve bazı ayarlar (4 harfli kök, Olimpos/Olympos yazım tablosu) bu sette yapıldı. Asıl bilgi, düz BM25'e göre kazançtır (hit@1: 0.82 → 1.00).
- **Gerçekçi beklenti `qa_hard` setidir:** sözcük tabanlı arama, sorudaki sözcükler kayıtta geçmiyorsa zorlanır. Niyet süzgeci bu sette **yardımcı olmadı** (hit@1 0.60 → 0.53); sorudaki bir kategori ipucu yanlışsa doğru kaydı eler.
- 15 soruluk bir setle ±0.1'lik farklar istatistiksel olarak anlamlı değildir.

## Başarısız örnekler (qa_hard)

| Soru | Beklenen | Neden |
|---|---|---|
| "Bizans döneminden kalma yeraltı su deposu…" | Yerebatan Sarnıcı | "sarnıç" sözcüğü sorguda yok; anlam eşleşmesi gerekiyor |
| "Sıcak su ile şifa arayanlar nereye gitmeli" | Golan Kaplıcaları | "kaplıca" ↔ "sıcak su" eş anlamı |
| "Mısır'dan gelen ürünlerin satıldığı tarihi çarşı" | Mısır Çarşısı | "Mısır" ülke adı olarak değil, kayıtta çarşı adı olarak geçiyor |

## Sonraki adım

Anlamsal (embedding) arama ile hibrit sıralama; `qa_hard` bunun için karşılaştırma ölçütüdür. Yalnızca hit@3 ve MRR'yi anlamlı biçimde artırırsa kullanılmalıdır; gecikme ve imaj boyutu maliyeti düşük tutulmalıdır (şu an Docker imajı ≈ 210 MB).
