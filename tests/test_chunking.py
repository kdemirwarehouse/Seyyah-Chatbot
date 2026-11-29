from seyyah.chunking import chunk_text


def test_empty_text_has_no_chunks():
    assert chunk_text("  \n ") == []


def test_chunks_respect_limit_and_keep_all_text():
    sentences = [f"Bu {i}. cümledir ve biraz uzundur." for i in range(60)]
    text = " ".join(sentences)
    chunks = chunk_text(text, max_chars=200)
    assert len(chunks) > 5
    assert all(len(c) <= 200 for c in chunks)
    assert " ".join(chunks).split() == text.split()


def test_single_long_sentence_is_not_split():
    long = "kelime " * 300 + "."
    assert chunk_text(long, max_chars=100) == [long.strip()]
