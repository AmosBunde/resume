"""Shared helpers for the acceptance tests of the public résumé.

Definitions follow docs/spec/03-trd.md, section 4. Private strings are never written in full
here: they are assembled from shorter fragments, and failures report a match by its kind and
offset, never by the matched text.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
PDF_NAME = "Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf"
HTML_NAME = "Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html"
PDF = REPO / PDF_NAME
SOURCE_HTML = REPO / "source" / HTML_NAME
SOURCE_CSS = REPO / "source" / "resume.css"
README = REPO / "README.md"
BUILD_SCRIPT = REPO / "scripts" / "build-pdf.sh"

PINNED_COMMIT = "56629ed267f4e5acdc7b8b8c09d280670cef76a1"

ORCID = "0009-0003-3419-5715"
CONTACT_LINE = (
    "Nairobi, Kenya · iam-amos.io · linkedin.com/in/amos-bunde · github.com/AmosBunde · ORCID "
    + ORCID
)
HEADER_LINES = [
    "Amos Bunde",
    "Research Scientist · Empirical AI Research and Measurement",
    CONTACT_LINE,
]
HEADER_LINKS = [
    "https://iam-amos.io",
    "https://linkedin.com/in/amos-bunde",
    "https://github.com/AmosBunde",
    "https://orcid.org/" + ORCID,
]
ALLOWED_HOSTS = {"iam-amos.io", "linkedin.com", "github.com", "orcid.org"}
OUTCOME_SENTENCE = (
    "Identified and resolved a critical clinical AI safety defect and strengthened release controls"
)
OUTCOME_BLOCK_PREFIX = "Identified and resolved a critical clinical"

# TRD 4.2 and 4.3.
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_PLUS_RE = re.compile(r"\+\d")
PHONE_RUN_RE = re.compile(r"(?<!\d)\d(?:[ -]?\d){8,}")

# TRD 4.4: each marker built from two fragments.
MECHANISM_MARKERS = [
    "dos" + "ing",
    "dupli" + "cated",
    "kill " + "switch",
    "unit" + "-less",
    "block" + "ing",
]
JOB_WORDS = ["relocat", "open to", "seeking"]

# Fragments of the private header strings in the PDF at the pinned commit (PRD A3).
EMAIL_LOCAL_PART = "amos" + "_" + "bunde"
EMAIL_PROVIDER_LABEL = "ya" + "hoo"
PHONE_NATIONAL_DIGITS = "71" + "31" + "316" + "04"


# ---------------------------------------------------------------- tools


def require_tool(name: str) -> str:
    """Return the path of a program, or fail (never skip) naming the missing program."""
    path = shutil.which(name)
    if path is None:
        pytest.fail(
            f"required program '{name}' is not installed (it comes with poppler-utils); "
            "this test cannot run without it",
            pytrace=False,
        )
    return path


def pdf_text_of(path: Path) -> str:
    """Standard output of `pdftotext <pdf> -` in default mode, decoded as UTF-8."""
    tool = require_tool("pdftotext")
    res = subprocess.run([tool, str(path), "-"], capture_output=True)
    if res.returncode != 0:
        pytest.fail(f"pdftotext exited with status {res.returncode} on {path.name}", pytrace=False)
    return res.stdout.decode("utf-8")


def pdfinfo_of(path: Path, *args: str) -> str:
    tool = require_tool("pdfinfo")
    res = subprocess.run([tool, *args, str(path)], capture_output=True)
    if res.returncode != 0:
        pytest.fail(f"pdfinfo exited with status {res.returncode} on {path.name}", pytrace=False)
    return res.stdout.decode("utf-8", "replace")


def page_count(path: Path) -> int:
    m = re.search(r"^Pages:\s+(\d+)\s*$", pdfinfo_of(path), re.M)
    if not m:
        pytest.fail("pdfinfo reported no 'Pages:' line", pytrace=False)
    return int(m.group(1))


def page_sizes(path: Path, pages: int) -> dict[int, tuple[float, float]]:
    out = pdfinfo_of(path, "-f", "1", "-l", str(pages))
    sizes = {}
    for m in re.finditer(r"^Page\s+(\d+)\s+size:\s+([\d.]+)\s+x\s+([\d.]+)\s+pts", out, re.M):
        sizes[int(m.group(1))] = (float(m.group(2)), float(m.group(3)))
    return sizes


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)


# ---------------------------------------------------------------- text


def normalise(text: str) -> str:
    """TRD 4.1: NFKC, remove every whitespace character, then casefold."""
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", text)).casefold()


def without_orcid(text: str) -> str:
    return text.replace(ORCID, "")


def private_findings(text: str, *, job_words: bool = True, markers: bool = True,
                     schemes: bool = False) -> list[str]:
    """Kinds and offsets of every banned match in `text`. Never the matched text."""
    found = []
    for m in EMAIL_RE.finditer(text):
        found.append(f"email pattern matched at offset {m.start()}")
    stripped = without_orcid(text)
    for m in PHONE_PLUS_RE.finditer(stripped):
        found.append(f"phone pattern '+digit' matched at offset {m.start()} (ORCID removed)")
    for m in PHONE_RUN_RE.finditer(stripped):
        found.append(f"phone pattern 'nine or more digits' matched at offset {m.start()} (ORCID removed)")
    lower = text.lower()
    words = []
    if job_words:
        words += [(w, f"wording '{w}'") for w in JOB_WORDS]
    if markers:
        words += [(w, f"mechanism marker #{i + 1}") for i, w in enumerate(MECHANISM_MARKERS)]
    if schemes:
        words += [("mailto:", "'mailto:'"), ("tel:", "'tel:'")]
    for needle, kind in words:
        start = 0
        while (i := lower.find(needle, start)) >= 0:
            found.append(f"{kind} found at offset {i}")
            start = i + 1
    return found


def redact(text: str, limit: int = 60) -> str:
    """A short, safe preview of a text for failure messages."""
    out = EMAIL_RE.sub("[email]", text)
    out = PHONE_RUN_RE.sub("[digits]", PHONE_PLUS_RE.sub("[+d]", without_orcid(out)))
    for frag in (EMAIL_LOCAL_PART, EMAIL_PROVIDER_LABEL, PHONE_NATIONAL_DIGITS, *MECHANISM_MARKERS):
        out = re.sub(re.escape(frag), "[redacted]", out, flags=re.I)
    out = re.sub(r"\s+", " ", out).strip()
    return out if len(out) <= limit else out[:limit] + "..."


# ---------------------------------------------------------------- HTML

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


class SourceParser(HTMLParser):
    """Collects text blocks (TRD 4.5), header lines, header links and resource attributes."""

    def __init__(self) -> None:
        super().__init__()  # convert_charrefs=True by default
        self.in_body = False
        self.stack: list[str] = []
        self.header_depth: int | None = None  # stack depth of the <header> element
        self.blocks: list[tuple[str, bool]] = []  # (text, inside header)
        self.header_lines: list[list[str]] = []
        self.header_links: list[str | None] = []
        self.header_stray_text = False
        self.style_elements = 0
        self.script_elements = 0
        self.style_attrs = 0
        self.src_attrs = 0
        self.stylesheets: list[str | None] = []
        self.network_links: list[str] = []

    def _in_header(self) -> bool:
        return self.header_depth is not None

    def _open(self, tag: str, attrs: list[tuple[str, str | None]], void: bool) -> None:
        a = dict(attrs)
        names = [k for k, _ in attrs]
        if tag == "body":
            self.in_body = True
        if tag == "style":
            self.style_elements += 1
        if tag == "script":
            self.script_elements += 1
        self.style_attrs += names.count("style")
        self.src_attrs += names.count("src")
        if tag == "link":
            href = a.get("href") or ""
            if "stylesheet" in (a.get("rel") or "").lower().split():
                self.stylesheets.append(a.get("href"))
            if href.lower().startswith("http"):
                self.network_links.append(href)
        if self._in_header():
            if len(self.stack) == self.header_depth + 1 and not void:
                self.header_lines.append([])
            if tag == "a":
                self.header_links.append(a.get("href"))
        if tag == "header" and not self._in_header():
            self.header_depth = len(self.stack)
        if not void:
            self.stack.append(tag)

    def handle_starttag(self, tag, attrs):
        self._open(tag, attrs, tag in VOID)

    def handle_startendtag(self, tag, attrs):
        self._open(tag, attrs, True)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag in self.stack:
            while self.stack:
                top = self.stack.pop()
                if top == "header" and self.header_depth == len(self.stack):
                    self.header_depth = None
                if top == tag:
                    break

    def handle_data(self, data):
        if not self.in_body or not data.strip():
            if self._in_header() and self.header_lines and len(self.stack) > self.header_depth + 1:
                self.header_lines[-1].append(data)
            return
        self.blocks.append((data, self._in_header()))
        if self._in_header():
            if len(self.stack) > self.header_depth + 1 and self.header_lines:
                self.header_lines[-1].append(data)
            else:
                self.header_stray_text = True


def read_required(path: Path) -> str:
    if not path.is_file():
        pytest.fail(f"required file is missing: {path.relative_to(REPO)}", pytrace=False)
    return path.read_text(encoding="utf-8")


def parse_source() -> SourceParser:
    parser = SourceParser()
    parser.feed(read_required(SOURCE_HTML))
    parser.close()
    return parser


def header_text_lines(parser: SourceParser) -> list[str]:
    return [re.sub(r"\s+", " ", "".join(parts)).strip() for parts in parser.header_lines]
