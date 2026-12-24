"""Acceptance criteria on the source and its match with the PDF: AC-9, AC-10, AC-12 to AC-14."""

from __future__ import annotations

import tempfile
from collections import Counter
from pathlib import Path

import pytest

from acceptance_support import (
    CONTACT_LINE,
    HEADER_LINES,
    HEADER_LINKS,
    OUTCOME_BLOCK_PREFIX,
    PDF,
    PDF_NAME,
    PINNED_COMMIT,
    SOURCE_CSS,
    SOURCE_HTML,
    git,
    header_text_lines,
    normalise,
    parse_source,
    pdf_text_of,
    private_findings,
    read_required,
    redact,
    require_tool,
)


def _pdf_text() -> str:
    if not PDF.is_file():
        pytest.fail(f"PDF is missing: {PDF.name}", pytrace=False)
    return pdf_text_of(PDF)


def _report(problems: list[str], what: str) -> None:
    if problems:
        pytest.fail(f"{what}:\n  " + "\n  ".join(problems), pytrace=False)


def test_ac09_every_source_text_block_is_in_the_pdf():
    parser = parse_source()
    if not parser.blocks:
        pytest.fail("AC-9: the source HTML has no text blocks inside <body>", pytrace=False)
    target = normalise(_pdf_text())
    problems = [f"block #{i + 1} absent from the PDF text: '{redact(text)}'"
                for i, (text, _) in enumerate(parser.blocks) if normalise(text) not in target]
    _report(problems, "AC-9: source text blocks missing from the PDF")


def test_ac10_header_is_the_required_one():
    parser = parse_source()
    problems = []
    lines = header_text_lines(parser)
    if lines != HEADER_LINES:
        problems.append(f"header text lines are {[redact(x, 120) for x in lines]}, "
                        f"expected {HEADER_LINES}")
    if parser.header_stray_text:
        problems.append("the header holds text outside its child elements")
    if parser.header_links != HEADER_LINKS:
        problems.append(f"header links are {parser.header_links}, expected {HEADER_LINKS}")
    if normalise(CONTACT_LINE) not in normalise(_pdf_text()):
        problems.append("the normalised contact line is not in the normalised PDF text")
    _report(problems, "AC-10: the header")


def test_ac12_source_is_clean_and_self_contained():
    problems = []
    for path in (SOURCE_HTML, SOURCE_CSS):
        text = read_required(path)
        problems += [f"{path.name}: {p}" for p in private_findings(text, schemes=True)]
    parser = parse_source()
    if parser.style_elements:
        problems.append(f"HTML has {parser.style_elements} <style> element(s)")
    if parser.style_attrs:
        problems.append(f"HTML has {parser.style_attrs} style attribute(s)")
    if parser.script_elements:
        problems.append(f"HTML has {parser.script_elements} <script> element(s)")
    if parser.stylesheets != ["resume.css"]:
        problems.append(f"HTML stylesheet links are {parser.stylesheets}, expected ['resume.css']")
    if parser.src_attrs:
        problems.append(f"HTML has {parser.src_attrs} src attribute(s)")
    if parser.network_links:
        problems.append(f"HTML has <link> elements loading over the network: {parser.network_links}")
    _report(problems, "AC-12: the source")


def test_ac13_nothing_outside_the_header_was_added_or_reworded():
    if git("cat-file", "-e", f"{PINNED_COMMIT}^{{commit}}").returncode != 0:
        pytest.skip(f"commit {PINNED_COMMIT} is not present in this clone "
                    "(shallow clone or rewritten history)")
    parser = parse_source()
    shown = git("show", f"{PINNED_COMMIT}:{PDF_NAME}")
    if shown.returncode != 0:
        pytest.fail(f"AC-13: cannot read {PDF_NAME} at {PINNED_COMMIT}", pytrace=False)
    require_tool("pdftotext")
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / "earlier.pdf"
        old.write_bytes(shown.stdout)
        earlier = normalise(pdf_text_of(old))
    problems = []
    for i, (text, in_header) in enumerate(parser.blocks):
        if in_header or text.strip().startswith(OUTCOME_BLOCK_PREFIX):
            continue
        if normalise(text) not in earlier:
            problems.append(f"block #{i + 1} is not in the earlier PDF: '{redact(text)}'")
    if not any(not h for _, h in parser.blocks):
        problems.append("the source has no text blocks outside <header>")
    _report(problems, "AC-13: text added or reworded outside the header")


def test_ac14_pdf_holds_nothing_the_source_does_not():
    parser = parse_source()
    source_chars = Counter(normalise("".join(t for t, _ in parser.blocks)))
    pdf_chars = Counter(normalise(_pdf_text()))
    problems = []
    for ch in sorted(set(source_chars) | set(pdf_chars)):
        if source_chars[ch] != pdf_chars[ch]:
            problems.append(f"character U+{ord(ch):04X}: source {source_chars[ch]}, "
                            f"PDF {pdf_chars[ch]}")
    _report(problems, "AC-14: the PDF and the source differ in characters")

