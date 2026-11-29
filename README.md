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
