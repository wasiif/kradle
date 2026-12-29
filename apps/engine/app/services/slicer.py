from __future__ import annotations

import re
from dataclasses import dataclass

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from app.schemas import Language, Slice
from app.services.html_text import count_words, html_to_text

TARGET_SECONDS = 600
MAX_SECONDS = 900
HARD_CHUNK_SECONDS = 300
WPM_LATIN = 230
WPM_URDU = 160

HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
ATOMIC_TAGS = {"pre", "table", "figure", "blockquote"}

_SENTENCE_END_RE = re.compile(r"[.!?۔؟]+[\"'”’)\]]*")
_ENDS_WITH_SENTENCE_RE = re.compile(r"[.!?۔؟]+[\"'”’)\]]*$")


@dataclass
class _Block:
    html: str
    words: int
    is_atomic: bool
    is_heading: bool
    heading_text: str | None = None

    def seconds(self, wpm: int) -> float:
        return self.words / wpm * 60


@dataclass
class _Unit:
    prefix: str
    content: str
    visible_text: str
    tag_name: str | None = None
    ends_sentence: bool = False


def _word_count(html: str) -> int:
    return count_words(html_to_text(html))


def _ends_sentence(text: str) -> bool:
    return bool(_ENDS_WITH_SENTENCE_RE.search(text.rstrip()))


def _unwrap_document_wrappers(soup: BeautifulSoup) -> None:
    while True:
        wrapper = soup.find(["html", "body"])
        if wrapper is None:
            return
        wrapper.unwrap()


def _top_level_blocks(html: str) -> list[Tag]:
    soup = BeautifulSoup(html, "html.parser")
    _unwrap_document_wrappers(soup)

    blocks: list[Tag] = []
    for node in list(soup.contents):
        if isinstance(node, Tag):
            blocks.append(node)
        elif isinstance(node, NavigableString) and not isinstance(node, Comment):
            text = str(node).strip()
            if text:
                paragraph = BeautifulSoup("", "html.parser").new_tag("p")
                paragraph.string = text
                blocks.append(paragraph)
    return blocks


def _split_raw_text(raw: str) -> list[str]:
    pieces: list[str] = []
    cursor = 0
    for match in _SENTENCE_END_RE.finditer(raw):
        pieces.append(raw[cursor : match.end()])
        cursor = match.end()
    if cursor < len(raw):
        pieces.append(raw[cursor:])
    return pieces


def _units_from_block(block: Tag) -> list[_Unit]:
    units: list[_Unit] = []
    pending_prefix = ""

    for child in block.contents:
        if isinstance(child, Comment):
            continue
        if isinstance(child, NavigableString):
            raw = str(child)
            if not raw:
                continue
            for piece in _split_raw_text(raw):
                if not piece:
                    continue
                stripped_left = piece.lstrip()
                leading = piece[: len(piece) - len(stripped_left)]
                content = stripped_left
                if not content:
                    pending_prefix += piece
                    continue
                units.append(
                    _Unit(
                        prefix=pending_prefix + leading,
                        content=content,
                        visible_text=content,
                        ends_sentence=_ends_sentence(content),
                    )
                )
                pending_prefix = ""
        elif isinstance(child, Tag):
            visible = child.get_text(" ")
            units.append(
                _Unit(
                    prefix=pending_prefix,
                    content=str(child),
                    visible_text=visible,
                    tag_name=child.name,
                    ends_sentence=_ends_sentence(visible),
                )
            )
            pending_prefix = ""
    return units


def _group_units(units: list[_Unit]) -> list[list[_Unit]]:
    groups: list[list[_Unit]] = []
    current: list[_Unit] = []
    for unit in units:
        current.append(unit)
        if unit.ends_sentence:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def _group_words(group: list[_Unit]) -> int:
    text = "".join(unit.prefix + unit.visible_text for unit in group)
    return count_words(text)


def _build_chunk_html(block: Tag, units: list[_Unit]) -> str:
    soup = BeautifulSoup("", "html.parser")
    chunk = soup.new_tag(block.name)
    for attribute, value in block.attrs.items():
        chunk[attribute] = value

    for index, unit in enumerate(units):
        if index > 0 and unit.prefix:
            chunk.append(NavigableString(unit.prefix))
        if unit.tag_name is None:
            chunk.append(NavigableString(unit.content))
        else:
            fragment = BeautifulSoup(unit.content, "html.parser")
            node = fragment.find(unit.tag_name)
            if node is not None:
                chunk.append(node)
            else:
                chunk.append(NavigableString(unit.visible_text))

    return str(chunk)


def _split_oversized_block(
    block: Tag, is_heading: bool, wpm: int
) -> list[_Block] | None:
    units = _units_from_block(block)
    groups = _group_units(units)
    if len(groups) <= 1:
        return None

    target_words = wpm * HARD_CHUNK_SECONDS / 60
    chunks: list[list[_Unit]] = []
    current: list[_Unit] = []
    current_words = 0

    for group in groups:
        words = _group_words(group)
        if current and current_words + words > target_words:
            chunks.append(current)
            current = []
            current_words = 0
        current.extend(group)
        current_words += words

    if current:
        chunks.append(current)
    if len(chunks) <= 1:
        return None

    split_blocks: list[_Block] = []
    for chunk_units in chunks:
        chunk_html = _build_chunk_html(block, chunk_units)
        words = _word_count(chunk_html)
        split_blocks.append(
            _Block(
                html=chunk_html,
                words=words,
                is_atomic=False,
                is_heading=is_heading,
                heading_text=html_to_text(chunk_html) if is_heading else None,
            )
        )
    return split_blocks


def _prepare_blocks(html: str, wpm: int) -> list[_Block]:
    prepared: list[_Block] = []
    for block in _top_level_blocks(html):
        is_heading = block.name in HEADING_TAGS
        is_atomic = block.name in ATOMIC_TAGS
        block_html = str(block)
        words = _word_count(block_html)
        seconds = words / wpm * 60

        if not is_atomic and seconds > MAX_SECONDS:
            split = _split_oversized_block(block, is_heading, wpm)
            if split is not None:
                prepared.extend(split)
                continue

        prepared.append(
            _Block(
                html=block_html,
                words=words,
                is_atomic=is_atomic,
                is_heading=is_heading,
                heading_text=html_to_text(block_html) if is_heading else None,
            )
        )
    return prepared


def _group_with_headings(blocks: list[_Block]) -> list[list[_Block]]:
    groups: list[list[_Block]] = []
    headings: list[_Block] = []
    for block in blocks:
        if block.is_heading:
            headings.append(block)
        else:
            groups.append([*headings, block])
            headings = []
    if headings:
        groups.append(headings)
    return groups


def slice_html(html: str, language: Language) -> list[Slice]:
    wpm = WPM_URDU if language == "ur" else WPM_LATIN
    blocks = _prepare_blocks(html, wpm)
    groups = _group_with_headings(blocks)
    if not groups:
        return []

    slices: list[Slice] = []
    current_blocks: list[_Block] = []
    current_words = 0
    current_seconds = 0.0
    current_start_heading: str | None = None
    last_heading: str | None = None

    def flush() -> None:
        nonlocal current_blocks, current_words, current_seconds, current_start_heading
        if not current_blocks:
            return
        slices.append(
            Slice(
                idx=len(slices),
                html="".join(block.html for block in current_blocks),
                word_count=current_words,
                est_minutes=max(1, round(current_seconds / 60)),
                start_heading=current_start_heading,
            )
        )
        current_blocks = []
        current_words = 0
        current_seconds = 0.0
        current_start_heading = None

    for group in groups:
        group_seconds = sum(block.seconds(wpm) for block in group)
        starts_with_heading = group[0].is_heading

        if current_blocks and (
            (starts_with_heading and current_seconds >= 420)
            or current_seconds + group_seconds > TARGET_SECONDS
            or current_seconds + group_seconds > MAX_SECONDS
        ):
            flush()

        if not current_blocks:
            current_start_heading = last_heading

        for block in group:
            if block.is_heading:
                heading_text = block.heading_text or html_to_text(block.html)
                last_heading = heading_text
                if not current_blocks:
                    current_start_heading = heading_text
            current_blocks.append(block)
            current_words += block.words
            current_seconds += block.seconds(wpm)

    flush()
    return slices
