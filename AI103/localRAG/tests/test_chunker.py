import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from rag.chunker import split_text


def test_short_text_is_one_chunk():
    assert split_text("Hello world.", 100, 10) == ["Hello world."]


def test_empty_text():
    assert split_text("   \n\n  ", 100, 10) == []


def test_chunks_respect_size():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 60 for i in range(30))
    chunks = split_text(text, 500, 100)
    assert len(chunks) > 1
    assert all(len(c) <= 500 for c in chunks)


def test_overlap_shares_text():
    text = " ".join(f"sentence{i}." for i in range(400))
    chunks = split_text(text, 300, 80)
    for a, b in zip(chunks, chunks[1:]):
        assert a.split()[-1] in b  # last word of a chunk reappears in the next


def test_long_unbroken_string():
    chunks = split_text("x" * 2500, 1000, 100)
    assert all(len(c) <= 1000 for c in chunks)
    assert sum(len(c) for c in chunks) >= 2500


def test_invalid_overlap():
    with pytest.raises(ValueError):
        split_text("abc", 100, 100)
