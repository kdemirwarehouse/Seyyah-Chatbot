-- Seyyah bilgi tabanı şeması (SQLite + FTS5)

CREATE TABLE IF NOT EXISTS entries (
    id         INTEGER PRIMARY KEY,
    city       TEXT NOT NULL,
    category   TEXT NOT NULL,
    title      TEXT NOT NULL,
    text       TEXT NOT NULL,
    source_url TEXT
);
CREATE INDEX IF NOT EXISTS idx_entries_city_category ON entries (city, category);

-- Uzun kayıtlar cümle sınırlarında parçalanır; arama parça düzeyinde yapılır.
CREATE TABLE IF NOT EXISTS chunks (
    id       INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES entries (id) ON DELETE CASCADE,
    idx      INTEGER NOT NULL,
    text     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_entry ON chunks (entry_id);

-- Tam metin indeksi. İçerik sütunları Türkçe'ye göre katlanmış ve kökleştirilmiş
-- sözcüklerdir (bkz. textnorm.py); rowid = chunks.id. BM25 sıralaması FTS5'ten gelir.
CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5 (
    title,
    body,
    tokenize = 'unicode61'
);
