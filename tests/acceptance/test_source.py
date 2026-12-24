"""Acceptance criteria on the source and its match with the PDF: AC-4, AC-9, AC-10, AC-12 to
AC-14 and AC-19. Failure messages hold only the criterion, the kind of thing found, where, and an offset,
index or length (TRD 4.8).
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter

import pytest

from acceptance_support import (
    AKU_DATES,
    AKU_EARLIER_TITLE,
    AKU_ORG,
    AKU_TITLE,
    BUILD_SCRIPT,
    CONTACT_LINE,
    HEADER_LINES,
    HEADER_LINKS,
    OUTCOME_BLOCK_PREFIX,
    README,
    REFERENCE_ABSENT,
    SOURCE_CSS,
    SOURCE_HTML,
    WINDOW,
    child_field,
    derived_text_findings,
    element_tree,
    finish,
    generic_findings,
    header_text_lines,
    link_mismatches,
    normalise,
    offsets,
    parse_source,
    pdf_text,
    read_required,
    removed_part,
    use_derived,
)


def test_ac04_removed_clinical_wording_absent(reference):
    if reference.absent:
        pytest.skip(REFERENCE_ABSENT)
    if reference.error:
        finish([f"AC-4: {reference.error}"])
    parser = parse_source()
    removed, error = removed_part(reference, parser)
    if error:
        finish([f"AC-4: {error}"])
    if len(removed) < WINDOW:
        finish([f"AC-4: the removed part is {len(removed)} characters long, expected at least "
                f"{WINDOW}"])
    places = [("the PDF text", pdf_text()),
              (f"source/{SOURCE_HTML.name}", read_required(SOURCE_HTML)),
              (f"source/{SOURCE_CSS.name}", read_required(SOURCE_CSS)),
              ("README.md", read_required(README))]
    if BUILD_SCRIPT.is_file():
        places.append(("scripts/build-pdf.sh", BUILD_SCRIPT.read_text(encoding="utf-8")))
    windows = {removed[i:i + WINDOW] for i in range(len(removed) - WINDOW + 1)}
    problems = []
    for where, text in places:
        n = normalise(text)
        hits = sorted(i for w in windows for i in offsets(n, w))
        if hits:
            problems.append(f"AC-4: {len(hits)} window(s) of the removed clinical item in {where} "
                            f"(normalised), first at offset {hits[0]}")
    finish(problems)


def test_ac09_every_source_text_block_is_in_the_pdf():
    parser = parse_source()
    if not parser.blocks:
        finish(["AC-9: the source HTML has no text blocks inside <body>"])
    target = normalise(pdf_text())
    finish([f"AC-9: source block #{i + 1} (length {len(t)}) is absent from the PDF text"
            for i, (t, _) in enumerate(parser.blocks) if normalise(t) not in target])


def test_ac10_header_is_the_required_one():
    parser = parse_source()
    problems = []
    lines = header_text_lines(parser)
    if len(lines) != len(HEADER_LINES):
        problems.append(f"AC-10: the header has {len(lines)} text lines, expected "
                        f"{len(HEADER_LINES)}")
    for i, (got, want) in enumerate(zip(lines, HEADER_LINES)):
        if got != want:
            problems.append(f"AC-10: header line #{i + 1} differs from the required text")
    if parser.header_stray_text:
        problems.append("AC-10: the header holds text outside its child elements")
    problems += link_mismatches(parser.header_links, HEADER_LINKS, "AC-10")
    if normalise(CONTACT_LINE) not in normalise(pdf_text()):
        problems.append("AC-10: the normalised contact line is absent from the normalised PDF text")
    finish(problems)


def test_ac12_source_is_clean_and_self_contained(reference):
    texts = [(f"source/{p.name}", read_required(p)) for p in (SOURCE_HTML, SOURCE_CSS)]
    problems = []
    for where, text in texts:
        problems += generic_findings(text, "AC-12", where, schemes=True)
    parser = parse_source()
    if parser.style_elements:
        problems.append(f"AC-12: the HTML has {parser.style_elements} <style> element(s)")
    if parser.style_attrs:
        problems.append(f"AC-12: the HTML has {parser.style_attrs} style attribute(s)")
    if parser.script_elements:
        problems.append(f"AC-12: the HTML has {parser.script_elements} <script> element(s)")
    if len(parser.stylesheets) != 1:
        problems.append(f"AC-12: the HTML has {len(parser.stylesheets)} stylesheet links, "
                        "expected 1")
    elif parser.stylesheets[0] != "resume.css":
        problems.append("AC-12: the stylesheet link does not point at resume.css")
    if parser.src_attrs:
        problems.append(f"AC-12: the HTML has {parser.src_attrs} src attribute(s)")
    if parser.network_links:
        problems.append(f"AC-12: the HTML has {parser.network_links} <link> element(s) "
                        "loading over the network")
    skipped = use_derived(reference, problems, "AC-12", lambda ref: [
        p for where, text in texts for p in derived_text_findings(ref, text, "AC-12", where)])
    finish(problems, skipped)


def test_ac13_nothing_outside_the_header_was_added_or_reworded(reference):
    if reference.absent:
        pytest.skip(REFERENCE_ABSENT)
    if reference.error:
        finish([f"AC-13: {reference.error}"])
    parser = parse_source()
    problems = []
    body_blocks = [(i, t) for i, (t, h) in enumerate(parser.blocks) if not h]
    if not body_blocks:
        problems.append("AC-13: the source has no text blocks outside <header>")
    outcome = [i for i, t in body_blocks if t.strip().startswith(OUTCOME_BLOCK_PREFIX)]
    title = [i for i, t in body_blocks if _collapse(t) == AKU_TITLE]
    for name, found in (("outcome block of AC-11", outcome), ("role title block of AC-19", title)):
        if len(found) != 1:
            problems.append(f"AC-13: the {name} occurs {len(found)} times, expected exactly once")
    exempt = set(outcome) | set(title)
    for i, t in body_blocks:
        if i in exempt:
            continue
        if normalise(t) not in reference.body:
            problems.append(f"AC-13: source block #{i + 1} (length {len(t)}) is absent from the "
                            "reference body text")
    finish(problems)


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_ac19_aku_role_carries_the_recorded_title():
    html_text = read_required(SOURCE_HTML)
    problems = []
    jobs = [el for el in element_tree(html_text).descendants()
            if el.tag == "div" and "job" in el.classes
            and child_field(el, "jh", "org") == [AKU_ORG]]
    if len(jobs) != 1:
        problems.append(f"AC-19: {len(jobs)} div.job elements have the organisation {AKU_ORG}, "
                        "expected 1")
    else:
        for parent, child, want, name in (("jt", "title", AKU_TITLE, "title"),
                                          ("jh", "when", AKU_DATES, "dates")):
            got = child_field(jobs[0], parent, child)
            if len(got) != 1:
                problems.append(f"AC-19: the role has {len(got)} .{parent} > .{child} elements, "
                                "expected 1")
            elif got[0] != want:
                problems.append(f"AC-19: the role's {name} is not exactly '{want}'")
    parser = parse_source()
    count = sum(1 for t, _ in parser.blocks if _collapse(t) == AKU_TITLE)
    if count != 1:
        problems.append(f"AC-19: {count} source text blocks equal the recorded title, expected 1")
    text = pdf_text()
    if normalise(AKU_TITLE) not in normalise(text):
        problems.append("AC-19: the recorded title is absent from the normalised PDF text")
    for where, haystack in (("the PDF text", text), (f"source/{SOURCE_HTML.name}", html_text)):
        hits = offsets(normalise(haystack), normalise(AKU_EARLIER_TITLE))
        if hits:
            problems.append(f"AC-19: the earlier title occurs {len(hits)} time(s) in {where} "
                            f"(normalised), first at offset {hits[0]}")
    finish(problems)


def test_ac14_pdf_holds_nothing_the_source_does_not():
    parser = parse_source()
    source_chars = Counter(normalise("".join(t for t, _ in parser.blocks)))
    pdf_chars = Counter(normalise(pdf_text()))
    differing = [c for c in set(source_chars) | set(pdf_chars) if source_chars[c] != pdf_chars[c]]
    if differing:
        by_category = Counter(unicodedata.category(c) for c in differing)
        summary = ", ".join(f"{cat}: {n}" for cat, n in sorted(by_category.items()))
        finish([f"AC-14: {len(differing)} distinct characters differ in count (by Unicode "
                f"category: {summary}); source total {sum(source_chars.values())}, PDF total "
                f"{sum(pdf_chars.values())}"])
