from bs4 import BeautifulSoup

from app.services.html_text import count_words, html_to_text
from app.services.slicer import (
    HARD_CHUNK_SECONDS,
    MAX_SECONDS,
    TARGET_SECONDS,
    WPM_LATIN,
    WPM_URDU,
    slice_html,
)


def _words(count: int, word: str = "word") -> str:
    return " ".join([word] * count)


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def test_slicer_constants_match_spec():
    assert TARGET_SECONDS == 600
    assert MAX_SECONDS == 900
    assert HARD_CHUNK_SECONDS == 300
    assert WPM_LATIN == 230
    assert WPM_URDU == 160


def test_short_document_returns_one_slice():
    html = "<h1>Title</h1><p>Short body.</p>"

    slices = slice_html(html, "en")

    assert len(slices) == 1
    only = slices[0]
    assert only.idx == 0
    assert only.word_count == count_words(html_to_text(html)) == 3
    assert only.est_minutes == 1
    assert only.start_heading == "Title"
    assert "<h1>Title</h1>" in only.html
    assert "<p>Short body.</p>" in only.html


def test_thirty_minute_document_splits_and_preserves_words_and_estimate():
    paragraphs = "".join(f"<p>{_words(230)}</p>" for _ in range(30))
    total_words = 30 * 230

    slices = slice_html(paragraphs, "en")

    assert len(slices) > 1
    assert [item.idx for item in slices] == list(range(len(slices)))
    assert sum(item.word_count for item in slices) == total_words
    assert sum(item.est_minutes for item in slices) == round(total_words / WPM_LATIN)
    for item in slices:
        seconds = item.word_count / WPM_LATIN * 60
        assert 0 < seconds <= TARGET_SECONDS
        assert item.est_minutes == max(1, round(seconds / 60))


def test_latin_vs_urdu_timing_changes_slice_count():
    paragraph = f"<p>{_words(1000)}</p>"
    html = paragraph + paragraph

    latin_slices = slice_html(html, "en")
    urdu_slices = slice_html(html, "ur")

    assert len(latin_slices) == 1
    assert latin_slices[0].word_count == 2000
    assert latin_slices[0].est_minutes == max(1, round(2000 / WPM_LATIN))

    assert len(urdu_slices) == 2
    assert [item.word_count for item in urdu_slices] == [1000, 1000]
    assert all(
        item.est_minutes == max(1, round(1000 / WPM_URDU)) for item in urdu_slices
    )
    assert sum(item.est_minutes for item in urdu_slices) > latin_slices[0].est_minutes


def test_giant_paragraph_splits_at_sentence_boundaries_without_breaking_tags():
    sentences = []
    for index in range(200):
        prefix = " ".join(f"word{index}x{part}" for part in range(18))
        if index == 42:
            sentences.append(
                f"{prefix} has <em>inline emphasis stays whole</em> and reaches its end."
            )
        else:
            sentences.append(f"{prefix} final{index}.")
    inner = " ".join(sentences)
    html = f"<p>{inner}</p>"
    original_words = count_words(html_to_text(html))
    original_compact_text = "".join(html_to_text(html).split())

    slices = slice_html(html, "en")

    assert original_words > MAX_SECONDS / 60 * WPM_LATIN
    assert len(slices) > 1
    assert sum(item.word_count for item in slices) == original_words
    assert "".join(
        "".join(html_to_text(item.html).split()) for item in slices
    ) == original_compact_text

    em_count = 0
    chunk_word_counts = []
    target_words = WPM_LATIN * HARD_CHUNK_SECONDS / 60
    for item in slices:
        soup = _soup(item.html)
        top_level_elements = [node for node in soup.contents if getattr(node, "name", None)]
        assert top_level_elements
        assert all(node.name == "p" for node in top_level_elements)
        assert item.word_count / WPM_LATIN * 60 <= TARGET_SECONDS
        assert item.est_minutes == max(
            1, round(item.word_count / WPM_LATIN)
        )
        for node in top_level_elements:
            chunk_words = count_words(html_to_text(str(node)))
            chunk_word_counts.append(chunk_words)
            assert chunk_words <= target_words
        for emphasis in soup.find_all("em"):
            em_count += 1
            assert emphasis.get_text() == "inline emphasis stays whole"
    assert em_count == 1
    assert len(chunk_word_counts) >= 2
    assert max(chunk_word_counts) >= 900


def test_giant_pre_stays_whole_in_its_own_slice():
    code = _words(4000, "code")
    pre = f"<pre>{code}</pre>"
    html = f"<p>Before text.</p>{pre}<p>After text.</p>"

    slices = slice_html(html, "en")

    assert len(slices) == 3
    assert slices[0].word_count == 2
    assert slices[1].word_count == 4000
    assert slices[1].est_minutes == max(1, round(4000 / WPM_LATIN))
    pre_soup = _soup(slices[1].html)
    assert len(pre_soup.find_all("pre")) == 1
    assert pre_soup.find_all("p") == []
    assert " ".join(pre_soup.find("pre").get_text().split()) == code
    assert "Before" in slices[0].html
    assert "After" in slices[2].html
    assert sum(item.word_count for item in slices) == 4004


def test_giant_table_stays_whole_in_its_own_slice():
    cells = "".join(f"<td>{_words(1000, 'cell')}</td>" for _ in range(4))
    table = f"<table><tbody><tr>{cells}</tr></tbody></table>"
    html = f"<p>Intro text.</p>{table}<p>Outro text.</p>"

    slices = slice_html(html, "en")

    assert len(slices) == 3
    assert slices[1].word_count == 4000
    table_soup = _soup(slices[1].html)
    assert len(table_soup.find_all("table")) == 1
    assert len(table_soup.find_all("td")) == 4
    assert table_soup.find_all("p") == []
    assert slices[0].word_count == 2
    assert slices[2].word_count == 2


def test_closes_before_heading_when_current_slice_is_at_least_seven_minutes():
    first = _words(1700)
    second = _words(100, "more")
    html = f"<p>{first}</p><h2>Next Section</h2><p>{second}</p>"

    slices = slice_html(html, "en")

    assert len(slices) == 2
    assert slices[0].word_count == 1700
    assert slices[0].start_heading is None
    assert "<h2>" not in slices[0].html
    assert slices[1].word_count == 102
    assert slices[1].start_heading == "Next Section"
    assert "Next Section" in slices[1].html


def test_closes_before_heading_when_heading_group_would_exceed_target():
    intro = _words(500, "intro")
    body = _words(1800, "body")
    html = f"<p>{intro}</p><h2>Big Section</h2><p>{body}</p>"

    slices = slice_html(html, "en")

    assert len(slices) == 2
    assert slices[0].word_count == 500
    assert "<h2>" not in slices[0].html
    assert slices[1].word_count == 1802
    assert slices[1].start_heading == "Big Section"
    soup = _soup(slices[1].html)
    top_level = [node for node in soup.contents if getattr(node, "name", None)]
    assert [node.name for node in top_level] == ["h2", "p"]
    assert top_level[0].get_text() == "Big Section"


def test_entities_are_counted_after_decoding():
    nbsp_slices = slice_html("<p>alpha&nbsp;beta gamma</p>", "en")
    amp_slices = slice_html("<p>alpha &amp; beta</p>", "en")

    assert len(nbsp_slices) == 1
    assert nbsp_slices[0].word_count == 3
    assert amp_slices[0].word_count == 3


def test_start_heading_tracks_sections_across_slices():
    section_a = _words(2300, "alpha")
    continuation = _words(1800, "beta")
    section_b = _words(100, "gamma")
    html = (
        f"<h2>Section A</h2><p>{section_a}</p>"
        f"<p>{continuation}</p>"
        f"<h2>Section B</h2><p>{section_b}</p>"
    )

    slices = slice_html(html, "en")

    assert len(slices) == 3
    assert [item.word_count for item in slices] == [2302, 1800, 102]
    assert [item.start_heading for item in slices] == [
        "Section A",
        "Section A",
        "Section B",
    ]


def test_trailing_heading_does_not_crash():
    html = "<p>Body text.</p><h2>Trailing heading</h2>"

    slices = slice_html(html, "en")

    assert len(slices) >= 1
    assert sum(item.word_count for item in slices) == 4
    assert "Trailing heading" in "".join(item.html for item in slices)
