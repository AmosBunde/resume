"""Acceptance criteria on the repository files: AC-15 to AC-18 (docs/spec/01-prd.md).

Failure messages hold only the criterion, the kind of thing found, where and an index (TRD 4.8).
"""

from __future__ import annotations

import re

import pytest

from acceptance_support import (
    BUILD_SCRIPT,
    HTML_NAME,
    PDF,
    PDF_NAME,
    README,
    derived_text_findings,
    email_findings,
    finish,
    generic_findings,
    git,
    phone_findings,
    read_required,
    use_derived,
)

SCRIPT = "scripts/build-pdf.sh"


def _tracked(*pathspec: str) -> list[str]:
    res = git("ls-files", "-z", "--", *pathspec)
    if res.returncode != 0:
        pytest.fail(f"git ls-files exited with status {res.returncode}", pytrace=False)
    return [p for p in res.stdout.decode("utf-8").split("\0") if p]


def _pdf_place_problems() -> list[str]:
    if not PDF.is_file():
        return [f"AC-15: {PDF_NAME} is missing at the repository root"]
    problems = []
    if not PDF.read_bytes().startswith(b"%PDF-"):
        problems.append(f"AC-15: {PDF_NAME} does not begin with %PDF-")
    pdfs = _tracked("*.pdf")
    if pdfs != [PDF_NAME]:
        problems.append(f"AC-15: {len(pdfs)} PDF files are tracked; expected only {PDF_NAME}")
    return problems


def _build_script_problems() -> list[str]:
    entry = git("ls-files", "-s", "--", SCRIPT).stdout.decode("utf-8").split()
    if not entry:
        return [f"AC-18: {SCRIPT} is not tracked"]
    problems = []
    if entry[0] != "100755":
        problems.append(f"AC-18: {SCRIPT} has git mode {entry[0]}, expected 100755")
    if not BUILD_SCRIPT.is_file():
        return problems + [f"AC-18: {SCRIPT} is missing from the working tree"]
    text = BUILD_SCRIPT.read_text(encoding="utf-8")
    for needle in ("chrome-headless-shell", "--headless", "--no-pdf-header-footer",
                   "--print-to-pdf", HTML_NAME, PDF_NAME):
        if needle not in text:
            problems.append(f"AC-18: {SCRIPT} does not contain '{needle}'")
    problems += email_findings(text, "AC-18", SCRIPT) + phone_findings(text, "AC-18", SCRIPT)
    return problems


def test_ac15_ac18_pdf_name_and_place_unchanged_and_build_script_beside_it():
    # AC-15 already holds on the earlier PDF, so it is checked together with AC-18, which adds
    # the only other file that writes to that path.
    finish(_pdf_place_problems() + _build_script_problems())


def test_ac18_build_script_present_and_uses_the_agreed_renderer(reference):
    problems = _build_script_problems()
    text = BUILD_SCRIPT.read_text(encoding="utf-8") if BUILD_SCRIPT.is_file() else ""
    skipped = use_derived(reference, problems, "AC-18",
                          lambda ref: derived_text_findings(ref, text, "AC-18", SCRIPT))
    finish(problems, skipped)


def _readme_link_problems(text: str) -> list[str]:
    targets = re.findall(r"\]\(([^)\s]+)\)", text)
    problems = []
    if PDF_NAME not in targets:
        problems.append(f"AC-16: README.md has no Markdown link whose target is exactly {PDF_NAME}")
    tracked = set(_tracked())
    for i, t in enumerate(targets):
        if t.startswith("http"):
            continue
        path = t.split("#", 1)[0]
        if path and path not in tracked:
            problems.append(f"AC-16: README.md link #{i + 1} names no tracked file")
    return problems


def _readme_rebuild_problems(text: str) -> list[str]:
    lines = [ln for ln in text.splitlines() if "scripts/build-pdf.sh" in ln]
    if len(lines) != 1:
        return [f"AC-17: {len(lines)} README.md lines contain 'scripts/build-pdf.sh', expected 1"]
    if "source/" not in lines[0]:
        return ["AC-17: the README.md rebuild line does not contain 'source/'"]
    return []


def test_ac16_ac17_readme_link_resolves_and_readme_says_how_to_rebuild():
    # AC-16 already holds on the current README, so it is checked together with AC-17's rebuild
    # line, which sits beside the link it serves.
    text = read_required(README)
    finish(_readme_link_problems(text) + _readme_rebuild_problems(text))


def test_ac17_readme_rebuild_line_and_readme_clean(reference):
    text = read_required(README)
    problems = _readme_rebuild_problems(text) + generic_findings(text, "AC-17", "README.md")
    skipped = use_derived(reference, problems, "AC-17",
                          lambda ref: derived_text_findings(ref, text, "AC-17", "README.md"))
    finish(problems, skipped)
