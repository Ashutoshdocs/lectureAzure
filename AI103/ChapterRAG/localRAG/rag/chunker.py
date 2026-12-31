"""Recursive character splitter: tries to break on paragraphs, then lines,
then sentences, then words, and keeps an overlap between neighbouring chunks."""
import re

SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def _normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\t", " ")
    text = re.sub(r"[  ]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def _split(text: str, size: int, seps: list[str]) -> list[str]:
    if len(text) <= size:
        return [text]
    sep, rest = seps[0], seps[1:]
    if sep == "":
        return [text[i : i + size] for i in range(0, len(text), size)]
    parts = text.split(sep)
    out = []
    for i, part in enumerate(parts):
        piece = part + (sep if i < len(parts) - 1 else "")
        if not piece:
            continue
        out.extend([piece] if len(piece) <= size else _split(piece, size, rest))
    return out


def split_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    text = _normalize(text)
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks, current, cur_len = [], [], 0
    for piece in _split(text, chunk_size, SEPARATORS):
        if current and cur_len + len(piece) > chunk_size:
            chunks.append("".join(current).strip())
            # drop pieces from the front until only the overlap remains
            while current and (cur_len > overlap or cur_len + len(piece) > chunk_size):
                cur_len -= len(current.pop(0))
        current.append(piece)
        cur_len += len(piece)
    if current:
        chunks.append("".join(current).strip())
    return [c for c in chunks if c]
