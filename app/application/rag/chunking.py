"""Split a parsed document into passages sized for the embedding model."""

import re
from dataclasses import dataclass

from app.application.rag.parsing import Block

# About 300 tokens: the best of 800, 1200 and 1600 in scripts/evaluate_retrieval.py.
# The default embedding model reads at most 512 tokens and ignores the rest.
MAX_CHARS = 1200
# Repeated from the previous passage, so a sentence near a cut keeps context.
OVERLAP_CHARS = 200
# A new section starts a new passage, unless the current one is this short.
MIN_CHARS = 200


@dataclass(frozen=True)
class Chunk:
    content: str
    heading: str | None
    page_start: int | None
    page_end: int | None


def chunk_blocks(blocks: list[Block]) -> list[Chunk]:
    chunks: list[Chunk] = []
    current: list[Block] = []
    size = 0
    has_new = False  # False while `current` holds only overlap

    def flush() -> None:
        if not has_new:
            return
        pages = [b.page for b in current if b.page is not None]
        chunks.append(
            Chunk(
                content="\n\n".join(b.text for b in current),
                heading=current[0].heading,
                page_start=min(pages, default=None),
                page_end=max(pages, default=None),
            )
        )

    for block in (piece for b in blocks for piece in _split(b)):
        new_section = bool(current) and block.heading != current[-1].heading
        too_long = size + len(block.text) + 2 > MAX_CHARS
        if current and (too_long or (new_section and size >= MIN_CHARS)):
            flush()
            tail = None if new_section else _tail(current[-1], MAX_CHARS - len(block.text) - 2)
            current = [tail] if tail else []
            size = len(tail.text) if tail else 0
            has_new = False
        current.append(block)
        size += len(block.text) + 2
        has_new = True
    flush()
    return chunks


def _tail(block: Block, room: int) -> Block | None:
    """The end of `block`, starting at a word boundary, if there is room."""
    limit = min(OVERLAP_CHARS, room)
    if limit < 40:
        return None
    text = block.text
    if len(text) > limit:
        _, space, text = text[-limit:].partition(" ")
        if not space:
            return None
    return Block(text, block.page, block.heading)


def _split(block: Block) -> list[Block]:
    """Break an oversized paragraph at sentence ends, then words, then anywhere."""
    if len(block.text) <= MAX_CHARS:
        return [block]
    pieces: list[str] = []
    current = ""
    for part in re.split(r"(?<=[.!?])\s+|\n", block.text):
        while len(part) > MAX_CHARS:
            if current:
                pieces.append(current)
                current = ""
            cut = part.rfind(" ", 0, MAX_CHARS)
            cut = cut if cut > 0 else MAX_CHARS
            pieces.append(part[:cut])
            part = part[cut:].lstrip()
        if current and len(current) + len(part) + 1 > MAX_CHARS:
            pieces.append(current)
            current = part
        else:
            current = f"{current} {part}".strip()
    if current:
        pieces.append(current)
    return [Block(p, block.page, block.heading) for p in pieces]
