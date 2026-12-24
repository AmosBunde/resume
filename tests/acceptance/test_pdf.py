"""Acceptance criteria on the committed PDF: AC-1 to AC-8 and AC-11 (docs/spec/01-prd.md)."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

import pytest

from acceptance_support import (
    ALLOWED_HOSTS,
    EMAIL_LOCAL_PART,
    EMAIL_PROVIDER_LABEL,
    EMAIL_RE,
    HEADER_LINKS,
    JOB_WORDS,
    MECHANISM_MARKERS,
    OUTCOME_SENTENCE,
    PDF,
    PHONE_NATIONAL_DIGITS,
    PHONE_PLUS_RE,
    PHONE_RUN_RE,
    SOURCE_HTML,
    normalise,
    page_count,
    page_sizes,
    parse_source,
    pdf_text_of,
    without_orcid,
)


def _pdf_text() -> str:
    if not PDF.is_file():
        pytest.fail(f"PDF is missing: {PDF.name}", pytrace=False)
    return pdf_text_of(PDF)


def _report(problems: list[str], what: str) -> None:
    if problems:
        pytest.fail(f"{what}:\n  " + "\n  ".join(problems), pytrace=False)


def _outcome_problems(text: str) -> list[str]:
    if normalise(OUTCOME_SENTENCE) in normalise(text):
        return []
    return ["AC-11: the normalised PDF text lacks the outcome sentence "
            "'Identified and resolved a critical clinical AI safety defect and strengthened "
            "release controls'"]


def test_ac01_no_email_address_in_pdf_text():
    text = _pdf_text()
    problems = [f"email pattern matched at offset {m.start()}" for m in EMAIL_RE.finditer(text)]
    _report(problems, "AC-1: the PDF text holds an email address")


def _phone_problems(text: str) -> list[str]:
    stripped = without_orcid(text)
    problems = [f"phone pattern '+digit' matched at offset {m.start()} (ORCID removed)"
                for m in PHONE_PLUS_RE.finditer(stripped)]
    problems += [f"phone pattern 'nine or more digits' matched at offset {m.start()} (ORCID removed)"
                 for m in PHONE_RUN_RE.finditer(stripped)]
    return problems


def test_ac02_no_phone_number_in_pdf_text():
    _report(_phone_problems(_pdf_text()), "AC-2: the PDF text holds a phone number")


def test_ac03_no_relocation_or_job_seeking_wording_in_pdf_text():
    lower = _pdf_text().lower()
    problems = [f"wording '{w}' found at offset {lower.find(w)}" for w in JOB_WORDS if w in lower]
    _report(problems, "AC-3: the PDF text holds relocation or job-seeking wording")


def test_ac04_no_defect_mechanism_wording_in_pdf_text():
    lower = _pdf_text().lower()
    problems = [f"mechanism marker #{i + 1} found at offset {lower.find(m)}"
                for i, m in enumerate(MECHANISM_MARKERS) if m in lower]
    _report(problems, "AC-4: the PDF text names the defect mechanism")


def _byte_problems(data: bytes) -> list[str]:
    banned = [
        ("mailto:", "'mailto:'"),
        ("tel:", "'tel:'"),
        ("relocat", "'relocat'"),
        (EMAIL_LOCAL_PART, "local part of the personal email address"),
        (EMAIL_PROVIDER_LABEL, "domain label of the email provider"),
        (PHONE_NATIONAL_DIGITS, "national digits of the phone number"),
    ] + [(m, f"mechanism marker #{i + 1}") for i, m in enumerate(MECHANISM_MARKERS)]
    lower = data.lower()
    problems = []
    for needle, kind in banned:
        for enc in ("ascii", "utf-16-be"):
            i = lower.find(needle.lower().encode(enc))
            if i >= 0:
                problems.append(f"{kind} found in the PDF bytes ({enc}) at offset {i}")
    return problems


def test_ac05_ac02_no_private_string_in_pdf_bytes_or_phone_in_text():
    # AC-5 holds on the earlier PDF, whose private strings sit in compressed streams, so it is
    # checked here together with AC-2, which reads the same strings through the PDF text.
    if not PDF.is_file():
        pytest.fail(f"PDF is missing: {PDF.name}", pytrace=False)
    problems = ["AC-5: " + p for p in _byte_problems(PDF.read_bytes())]
    problems += ["AC-2: " + p for p in _phone_problems(_pdf_text())]
    _report(problems, "AC-5/AC-2: private strings remain in the PDF")


def _link_problems(data: bytes) -> list[str]:
    targets = [m.group(1).decode("ascii", "replace")
               for m in re.finditer(rb"/URI\s*\(([^)]*)\)", data)]
    problems = []
    hosts = set()
    for i, t in enumerate(targets):
        parts = urlsplit(t)
        host = (parts.hostname or "").lower()
        if parts.scheme != "https":
            problems.append(f"link target #{i + 1} has scheme '{parts.scheme}', not https")
        if host not in ALLOWED_HOSTS:
            problems.append(f"link target #{i + 1} has a host outside the four header hosts")
        hosts.add(host)
    for h in sorted(ALLOWED_HOSTS - hosts):
        problems.append(f"no link target with host {h}")
    return problems


def test_ac06_ac10_pdf_links_only_to_the_four_header_targets():
    # AC-6 already holds on the earlier PDF, so it is checked together with AC-10's
    # requirement that the source header carries those same four targets, in order.
    if not PDF.is_file():
        pytest.fail(f"PDF is missing: {PDF.name}", pytrace=False)
    problems = ["AC-6: " + p for p in _link_problems(PDF.read_bytes())]
    if not SOURCE_HTML.is_file():
        problems.append(f"AC-10: the source is missing: source/{SOURCE_HTML.name}")
    elif (parser := parse_source()).header_links != HEADER_LINKS:
        problems.append(f"AC-10: the source header links are {parser.header_links}, "
                        f"expected {HEADER_LINKS}")
    _report(problems, "AC-6/AC-10: link targets")


def _pages_problems() -> tuple[int, list[str]]:
    n = page_count(PDF)
    return n, ([] if n in (1, 2) else [f"AC-7: pdfinfo reports {n} pages, expected 1 or 2"])


def test_ac07_ac11_pdf_has_at_most_two_pages_and_states_the_outcome():
    # AC-7 already holds on the earlier PDF, so it is checked together with AC-11, which
    # holds only once the PDF has been replaced.
    text = _pdf_text()
    _, problems = _pages_problems()
    problems += _outcome_problems(text)
    _report(problems, "AC-7/AC-11: the replaced PDF")


def _a4_problems() -> list[str]:
    n = page_count(PDF)
    sizes = page_sizes(PDF, n)
    problems = []
    for p in range(1, n + 1):
        if p not in sizes:
            problems.append(f"AC-8: pdfinfo reports no size for page {p}")
            continue
        w, h = sizes[p]
        if abs(w - 595.28) > 1 or abs(h - 841.89) > 1:
            problems.append(f"AC-8: page {p} is {w} x {h} pt, not A4 portrait within 1 pt")
    return problems


def test_ac08_ac11_pdf_is_a4_portrait_and_states_the_outcome():
    # AC-8 already holds on the earlier PDF, so it is checked together with AC-11.
    text = _pdf_text()
    problems = _a4_problems() + _outcome_problems(text)
    _report(problems, "AC-8/AC-11: the replaced PDF")


def test_ac11_clinical_work_stated_by_its_outcome():
    _report(_outcome_problems(_pdf_text()), "AC-11: the clinical work is not stated by its outcome")
