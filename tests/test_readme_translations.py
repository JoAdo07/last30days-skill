import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
READMES = {
    "English": ROOT / "README.md",
    "Français": ROOT / "README.fr.md",
    "Deutsch": ROOT / "README.de.md",
    "Español": ROOT / "README.es.md",
    "Português (Brasil)": ROOT / "README.pt-BR.md",
    "日本語": ROOT / "README.ja.md",
    "简体中文": ROOT / "README.zh-CN.md",
    "العربية": ROOT / "README.ar.md",
    "فارسی": ROOT / "README.fa.md",
    "Türkçe": ROOT / "README.tr.md",
    "Tiếng Việt": ROOT / "README.vi.md",
    "Русский": ROOT / "README.ru.md",
    "Українська": ROOT / "README.uk.md",
}


def _navigation(current: str) -> str:
    return " | ".join(
        label if label == current else f"[{label}]({path.name})"
        for label, path in READMES.items()
    )


def _code_blocks(text: str) -> list[str]:
    return re.findall(r"```[^\n]*\n(.*?)```", text, flags=re.DOTALL)


def _code_commands(text: str) -> list[str]:
    return [
        line
        for block in _code_blocks(text)
        for line in block.splitlines()
        if line and not line.lstrip().startswith("#")
    ]


def _relative_link_targets(text: str) -> set[str]:
    destinations = re.findall(r"\]\(([^)]+)\)", text)
    return {
        destination.split("#", 1)[0]
        for destination in destinations
        if destination
        and not destination.startswith(("#", "http://", "https://", "mailto:"))
    }


def _external_link_targets(text: str) -> set[str]:
    return {
        destination
        for destination in re.findall(r"\]\(([^)]+)\)", text)
        if destination.startswith(("http://", "https://"))
    }


def test_readme_translations_preserve_structure_and_commands() -> None:
    english = READMES["English"].read_text(encoding="utf-8")
    expected_code_commands = _code_commands(english)
    expected_code_fences = english.count("```")
    expected_external_links = _external_link_targets(english)
    expected_table_structure = [
        line.count("|") for line in english.splitlines() if line.startswith("|")
    ]
    expected_ordered_items = len(re.findall(r"^\d+\. ", english, flags=re.MULTILINE))

    for label, path in READMES.items():
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        assert lines[0] == "# /last30days"
        assert lines[2] == _navigation(label)
        assert text.count("```") == expected_code_fences
        assert _code_commands(text) == expected_code_commands
        assert _external_link_targets(text) == expected_external_links
        assert [line.count("|") for line in lines if line.startswith("|")] == (
            expected_table_structure
        )
        assert len(re.findall(r"^\d+\. ", text, flags=re.MULTILINE)) == expected_ordered_items
        assert not re.search(r"(?:ZXQ|XXQ|ZZQ|ZZZ)\d", text)
        assert not re.search(r"^＃", text, flags=re.MULTILINE)
        assert not re.search(r"\]\([^)]+\)\]", text)


def test_readme_translation_relative_links_exist() -> None:
    for path in READMES.values():
        for target in _relative_link_targets(path.read_text(encoding="utf-8")):
            assert (ROOT / target).exists(), f"{path.name}: missing relative link target {target}"


def test_every_readme_lists_yahoo_finance_as_a_source() -> None:
    for path in READMES.values():
        rows = [
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("| **Yahoo Finance** |")
        ]
        assert len(rows) == 1, path.name
        assert "`yahoo-finance-pp-cli`" in rows[0], path.name
        assert rows[0].count("|") == 3, path.name


def test_every_readme_lists_the_chinese_developer_sources() -> None:
    for path in READMES.values():
        text = path.read_text(encoding="utf-8")
        juejin_rows = [
            line for line in text.splitlines() if line.startswith("| **Juejin** |")
        ]
        v2ex_rows = [
            line for line in text.splitlines() if line.startswith("| **V2EX** |")
        ]
        assert len(juejin_rows) == 1, f"{path.name}: expected 1 Juejin row, got {len(juejin_rows)}"
        assert len(v2ex_rows) == 1, f"{path.name}: expected 1 V2EX row, got {len(v2ex_rows)}"
        jr = juejin_rows[0]
        vr = v2ex_rows[0]
        assert "`--search juejin`" in jr and "INCLUDE_SOURCES=juejin" in jr, path.name
        assert "`--search v2ex`" in vr and "INCLUDE_SOURCES=v2ex" in vr, path.name
        assert jr.count("|") == 3, path.name
        assert vr.count("|") == 3, path.name


def _table_cells(text: str) -> list[str]:
    """Every table row's description, code spans replaced by CODE.

    The first cell holds the source or tool name, which stays the same in every
    language, and a cell that is only code holds a command, which is not translated
    either. Neither can be prose that a translation was supposed to rewrite.
    """
    return [
        " ".join(re.sub(r"`[^`]*`", "CODE", cell).split())
        for line in text.splitlines()
        if line.startswith("|")
        for cell in line.strip().strip("|").split("|")[1:]
    ]


def _prose_cells(text: str) -> list[str]:
    """Body paragraphs outside tables, headings, HTML and fenced code, code spans as CODE.

    Paragraphs, not lines: the READMEs wrap at different columns in each language, so a
    line-by-line cell would break a sentence where the translation does not. HTML tags
    are stripped, because the badge block and the demo GIF's alt text carry English
    inside their attributes in every translation by design.
    """
    cells, paragraph, fenced = [], [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        line = re.sub(r"</?[A-Za-z!][^>]*>", " ", line)
        line = re.sub(r"`[^`]*`", "CODE", line).strip()
        if line.startswith(("|", "#")) or not line:
            if paragraph:
                cells.append(" ".join(paragraph))
                paragraph = []
            continue
        paragraph.append(line)
    if paragraph:
        cells.append(" ".join(paragraph))
    return [" ".join(cell.split()) for cell in cells]


def _split_sentences(cell: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", cell) if s]


ENGLISH_FUNCTION_WORDS = frozenset(
    "the a an of to in on for with when that this from your its is are was were be been "
    "and or but not no by as at has have had do does did will can may would should could "
    "they them their which while without into than then it".split()
)


def _looks_like_english_prose(sentence: str, min_words: int) -> bool:
    """At least `min_words` words, and at least one English function word.

    The function word is what separates a sentence from a list of names that stays the
    same in every language, such as `DEV Community (dev.to)` or `arXiv + Techmeme + Yahoo
    Finance`, which are four words each and correctly untranslated.
    """
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z’'-]*", sentence)]
    return len(words) >= min_words and any(
        word in ENGLISH_FUNCTION_WORDS for word in words
    )


TABLE_MIN_WORDS = 4
PROSE_MIN_WORDS = 6


def _english_patterns(cells: list[str], min_words: int) -> list[tuple[str, re.Pattern[str]]]:
    """One compiled search per English sentence in these cells.

    The closing full stop is stripped, because an English clause pasted into a translated
    cell often loses it, and the match requires a word boundary, so `Free, no API key`
    does not match `Free, no API keys` nor `API keychain`. Sentences collapse to one
    entry each, so two rows ending the same way report once.
    """
    sentences = {
        sentence
        for cell in cells
        for sentence in _split_sentences(cell)
        if _looks_like_english_prose(sentence, min_words)
    }
    return [
        (sentence, re.compile(rf"(?<!\w){re.escape(sentence.rstrip('.!?'))}(?!\w)"))
        for sentence in sentences
    ]


def _offenders(patterns, cells: list[str], name: str) -> list[str]:
    return [
        f"{name}: {sentence}"
        for cell in cells
        for sentence, pattern in patterns
        if pattern.search(cell)
    ]


def _untranslated_readmes(text_of, patterns) -> list[str]:
    """Every translated README's hits, as `file: sentence` strings."""
    english = READMES["English"]
    return [
        offender
        for path in READMES.values()
        if path != english
        for offender in _offenders(patterns, text_of(path), path.name)
    ]


def test_translated_readmes_carry_no_english_sentences() -> None:
    """A row copied over in English is the drift the translations are meant to prevent."""
    english = READMES["English"]
    patterns = _english_patterns(
        _table_cells(english.read_text(encoding="utf-8")), TABLE_MIN_WORDS
    )
    assert patterns, "the English README yielded no table sentences to compare against"

    offenders = _untranslated_readmes(
        lambda path: _table_cells(path.read_text(encoding="utf-8")), patterns
    )
    assert not offenders, "English left untranslated in a translated README:\n" + "\n".join(
        offenders
    )


def test_translated_readmes_carry_no_english_prose() -> None:
    """The prose outside the tables is translated too, and drift there is easier to miss.

    Six words rather than four: a short prose fragment is more likely to be a shared name
    than a sentence someone forgot to translate.
    """
    english = READMES["English"]
    patterns = _english_patterns(
        _prose_cells(english.read_text(encoding="utf-8")), PROSE_MIN_WORDS
    )
    assert patterns, "the English README yielded no prose sentences to compare against"

    offenders = _untranslated_readmes(
        lambda path: _prose_cells(path.read_text(encoding="utf-8")), patterns
    )
    assert not offenders, "English left untranslated in a translated README:\n" + "\n".join(
        offenders
    )
