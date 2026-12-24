"""Acceptance criteria on the committed PDF: AC-1 to AC-8 and AC-11 (docs/spec/01-prd.md).

Failure messages hold only the criterion, the kind of thing found, where and an offset (TRD 4.8).
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

import pytest

from acceptance_support import (
    ADDRESS_FORM_KINDS,
    ALLOWED_HOSTS,
    HEADER_LINKS,
    OUTCOME_BLOCK,
    PDF,
    PDF_NAME,
    SOURCE_HTML,
    address_findings,
    byte_findings,
    email_findings,
    finish,
    link_mismatches,
    normalise,
    outcome_blocks,
    page_count,
    page_sizes,
    parse_source,
    pdf_corpora,
    pdf_text,
    phone_findings,
    phone_form_findings,
    use_derived,
    wording_findings,
)

TEXT = "the PDF text"
FIXED_BANNED = [("mailto:", "'mailto:'"), ("tel:", "'tel:'"), ("relocat", "'relocat'")]


def _corpora():
    if not PDF.is_file():
        pytest.fail(f"the PDF is missing: {PDF_NAME}", pytrace=False)
    return pdf_corpora(PDF)


def _outcome_in_pdf(text: str, ac: str) -> list[str]:
    if normalise(OUTCOME_BLOCK) in normalise(text):
        return []
    return [f"{ac}: the outcome block of AC-11 is absent from the normalised PDF text"]


def test_ac01_no_email_address_in_pdf_text(reference):
    text = pdf_text()
    problems = email_findings(text, "AC-1", TEXT)
    skipped = use_derived(reference, problems, "AC-1",
                          lambda ref: address_findings(ref, text, "AC-1", TEXT))
    finish(problems, skipped)


def test_ac02_no_phone_number_in_pdf_text(reference):
    text = pdf_text()
    problems = phone_findings(text, "AC-2", TEXT)
    skipped = use_derived(reference, problems, "AC-2",
                          lambda ref: phone_form_findings(ref, text, "AC-2", TEXT))
    finish(problems, skipped)


def test_ac03_no_relocation_or_job_seeking_wording_in_pdf_text():
    finish(wording_findings(pdf_text(), "AC-3", TEXT))


def test_ac05_ac02_fixed_strings_absent_from_pdf_bytes_and_no_phone_pattern_in_text():
    # The fixed byte strings of AC-5 are already absent from the earlier PDF, so they are checked
    # together with AC-2's generic phone patterns, which match in its text.
    problems = byte_findings(_corpora(), FIXED_BANNED, "AC-5")
    problems += phone_findings(pdf_text(), "AC-2", TEXT)
    finish(problems)


def test_ac05_ac01_derived_forms_absent_from_pdf_bytes_and_text(reference):
    # The derived forms are already absent from the earlier PDF's bytes and inflated streams, so
    # AC-5's derived part is checked together with AC-1's derived address forms in the text.
    text = pdf_text()
    corpora = _corpora()
    problems: list[str] = []

    def check(ref):
        banned = [(f, f"derived address form ({ADDRESS_FORM_KINDS[k]})")
                  for k, f in enumerate(ref.address_forms)]
        banned += [(f, f"derived phone form #{k + 1}") for k, f in enumerate(ref.phone_forms)]
        return byte_findings(corpora, banned, "AC-5") + address_findings(ref, text, "AC-1", TEXT)

    finish(problems, use_derived(reference, problems, "AC-5", check))


def _link_problems(corpora) -> list[str]:
    targets = [m.group(1).decode("ascii", "replace")
               for _, data in corpora for m in re.finditer(rb"/URI\s*\(([^)]*)\)", data)]
    problems, hosts = [], set()
    for i, t in enumerate(targets):
        parts = urlsplit(t)
        host = (parts.hostname or "").lower()
        if parts.scheme != "https":
            problems.append(f"AC-6: link target #{i + 1} does not use https")
        if host not in ALLOWED_HOSTS:
            problems.append(f"AC-6: link target #{i + 1} has a host outside the four header hosts")
        hosts.add(host)
    problems += [f"AC-6: no link target with host {h}" for h in sorted(ALLOWED_HOSTS - hosts)]
    return problems


def test_ac06_ac10_pdf_links_only_to_the_four_header_targets():
    # AC-6 already holds on the earlier PDF, so it is checked together with AC-10's requirement
    # that the source header carries those same four targets, in order.
    problems = _link_problems(_corpora())
    if not SOURCE_HTML.is_file():
        problems.append(f"AC-10: the source is missing: source/{SOURCE_HTML.name}")
    else:
        problems += link_mismatches(parse_source().header_links, HEADER_LINKS, "AC-10")
    finish(problems)


def test_ac07_ac11_pdf_has_at_most_two_pages_and_states_the_outcome():
    # AC-7 already holds on the earlier PDF, so it is checked together with AC-11.
    text = pdf_text()
    n = page_count(PDF)
    problems = [] if n in (1, 2) else [f"AC-7: pdfinfo reports {n} pages, expected 1 or 2"]
    finish(problems + _outcome_in_pdf(text, "AC-11"))


def test_ac08_ac11_pdf_is_a4_portrait_and_states_the_outcome():
    # AC-8 already holds on the earlier PDF, so it is checked together with AC-11.
    text = pdf_text()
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
    finish(problems + _outcome_in_pdf(text, "AC-11"))


def test_ac11_clinical_work_stated_by_its_outcome():
    text = pdf_text()
    problems = []
    if not SOURCE_HTML.is_file():
        problems.append(f"AC-11: the source is missing: source/{SOURCE_HTML.name}")
    else:
        parser = parse_source()
        found = outcome_blocks(parser)
        if len(found) != 1:
            problems.append(f"AC-11: {len(found)} source blocks begin with the outcome prefix, "
                            "expected 1")
        else:
            block = re.sub(r"\s+", " ", parser.blocks[found[0]][0]).strip()
            if block != OUTCOME_BLOCK:
                problems.append(f"AC-11: source block #{found[0] + 1} differs from the required "
                                "outcome text")
            if normalise(block) not in normalise(text):
                problems.append(f"AC-11: source block #{found[0] + 1} is absent from the "
                                "normalised PDF text")
    problems += _outcome_in_pdf(text, "AC-11")
    finish(problems)
