"""Acceptance criteria on the repository files: AC-15 to AC-18 (docs/spec/01-prd.md)."""

from __future__ import annotations

import re

import pytest

from acceptance_support import (
    BUILD_SCRIPT,
    HTML_NAME,
    PDF,
    PDF_NAME,
    README,
    REPO,
    git,
    private_findings,
    read_required,
)


def _report(problems: list[str], what: str) -> None:
    if problems:
        pytest.fail(f"{what}:\n  " + "\n  ".join(problems), pytrace=False)


def _tracked(*pathspec: str) -> list[str]:
    res = git("ls-files", "-z", "--", *pathspec)
    if res.returncode != 0:
        pytest.fail("git ls-files failed", pytrace=False)
    return [p for p in res.stdout.decode("utf-8").split("\0") if p]


def _pdf_place_problems() -> list[str]:
    problems = []
    if not PDF.is_file():
        return [f"AC-15: {PDF_NAME} is missing at the repository root"]
    if not PDF.read_bytes().startswith(b"%PDF-"):
        problems.append(f"AC-15: {PDF_NAME} does not begin with %PDF-")
    pdfs = _tracked("*.pdf")
    if pdfs != [PDF_NAME]:
        problems.append(f"AC-15: tracked PDF files are {pdfs}, expected only [{PDF_NAME}]")
    return problems


def _build_script_problems() -> list[str]:
    rel = "scripts/build-pdf.sh"
    res = git("ls-files", "-s", "--", rel)
    entry = res.stdout.decode("utf-8").split()
    if not entry:
        return [f"AC-18: {rel} is not tracked"]
    problems = []
    if entry[0] != "100755":
        problems.append(f"AC-18: {rel} has git mode {entry[0]}, expected 100755")
    if not BUILD_SCRIPT.is_file():
        return problems + [f"AC-18: {rel} is missing from the working tree"]
    text = BUILD_SCRIPT.read_text(encoding="utf-8")
    for needle in ("chrome-headless-shell", "--headless", "--no-pdf-header-footer",
                   "--print-to-pdf", HTML_NAME, PDF_NAME):
        if needle not in text:
            problems.append(f"AC-18: {rel} does not contain '{needle}'")
    problems += [f"AC-18: {rel}: {p}"
                 for p in private_findings(text, job_words=False, markers=False)]
    return problems


def test_ac15_ac18_pdf_name_and_place_unchanged_and_build_script_beside_it():
    # AC-15 already holds on the earlier PDF, so it is checked together with AC-18, which
    # adds the only other file that writes to that path.
    _report(_pdf_place_problems() + _build_script_problems(), "AC-15/AC-18: repository files")


def test_ac18_build_script_present_and_uses_the_agreed_renderer():
    _report(_build_script_problems(), "AC-18: the build script")


def _readme_link_problems(text: str) -> list[str]:
    targets = re.findall(r"\]\(([^)\s]+)\)", text)
    problems = []
    if PDF_NAME not in targets:
        problems.append(f"AC-16: README.md has no Markdown link whose target is exactly {PDF_NAME}")
    tracked = set(_tracked())
    for t in targets:
        if t.startswith("http"):
            continue
        path = t.split("#", 1)[0]
        if not path:
            continue
        if path not in tracked and not (REPO / path).is_file():
            problems.append(f"AC-16: README.md links to '{t}', which is not a file in the repository")
        elif path not in tracked:
            problems.append(f"AC-16: README.md links to '{t}', which is not tracked")
    return problems


def _readme_rebuild_problems(text: str) -> list[str]:
    lines = [ln for ln in text.splitlines() if "scripts/build-pdf.sh" in ln]
    if len(lines) != 1:
        return [f"AC-17: {len(lines)} README.md lines contain 'scripts/build-pdf.sh', expected 1"]
    if "source/" not in lines[0]:
        return ["AC-17: the README.md rebuild line does not contain 'source/'"]
    return []


def test_ac16_ac17_readme_link_resolves_and_readme_says_how_to_rebuild():
    # AC-16 already holds on the current README, so it is checked together with AC-17's
    # rebuild line, which sits beside the link it serves.
    text = read_required(README)
    _report(_readme_link_problems(text) + _readme_rebuild_problems(text), "AC-16/AC-17: README.md")


def test_ac17_readme_rebuild_line_and_readme_clean():
    text = read_required(README)
    problems = _readme_rebuild_problems(text)
    problems += ["AC-17: README.md: " + p for p in private_findings(text, markers=False)]
    _report(problems, "AC-17: README.md")
