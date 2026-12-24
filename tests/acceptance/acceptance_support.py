"""Shared helpers for the acceptance tests of the public résumé.

Definitions follow docs/spec/03-trd.md, section 4. No private string, no part of one and no
wording of the removed clinical item is written here. Values that the tests need are derived at
run time from the reference PDF (see conftest.py), held in memory only and never printed. Every
failure is reported with pytest.fail(message, pytrace=False), and a message holds only the
criterion, the kind of thing found, where it was searched and an offset, index or length
(TRD 4.8).
"""

from __future__ import annotations

import re
import shutil
import subprocess
import unicodedata
import zlib
from dataclasses import dataclass, field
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

REFERENCE_COMMIT = "56629ed267f4e5acdc7b8b8c09d280670cef76a1"
REFERENCE_ABSENT = "reference commit not present"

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
OUTCOME_BLOCK_PREFIX = "Identified and resolved a critical clinical"
OUTCOME_BLOCK = (
    "Identified and resolved a critical clinical AI safety defect and strengthened release "
    "controls; built a judge-free release gate that caught a silent failure missed across four "
    "releases."
)
WINDOW = 16

# TRD 4.2 and 4.3.
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_PLUS_RE = re.compile(r"\+\d")
PHONE_RUN_RE = re.compile(r"(?<!\d)\d(?:[ -]?\d){8,}")
DERIVE_PHONE_RE = re.compile(r"\+?\d(?:[ -]?\d){8,}")

# Order of Reference.address_forms (TRD 4.3 step 3), used to name a match by kind.
ADDRESS_FORM_KINDS = ("whole address", "part after @", "bound local form with @",
                      "bound local form with %40")

RELOCATION = ["relocat"]
JOB_SEEKING = ["open to", "seeking"]


# ---------------------------------------------------------------- reporting


def finish(problems: list[str], derived_skipped: bool = False) -> None:
    """Fail with the collected messages; otherwise skip if the derived part could not run."""
    if problems:
        pytest.fail("\n".join(problems), pytrace=False)
    if derived_skipped:
        pytest.skip(REFERENCE_ABSENT)


def offsets(haystack: str, needle: str) -> list[int]:
    """Every offset of `needle` in `haystack`, overlapping ones included."""
    found, i = [], haystack.find(needle)
    while i >= 0 and needle:
        found.append(i)
        i = haystack.find(needle, i + 1)
    return found


# ---------------------------------------------------------------- tools


def require_tool(name: str) -> str:
    """Return the path of a program, or fail (never skip) naming the missing program."""
    path = shutil.which(name)
    if path is None:
        pytest.fail(f"required program '{name}' is not installed (it comes with poppler-utils); "
                    "this test cannot run without it", pytrace=False)
    return path


def pdf_text_of(path: Path) -> str:
    """Standard output of `pdftotext <pdf> -` in default mode, decoded as UTF-8."""
    tool = require_tool("pdftotext")
    res = subprocess.run([tool, str(path), "-"], capture_output=True)
    if res.returncode != 0:
        pytest.fail(f"pdftotext exited with status {res.returncode}", pytrace=False)
    return res.stdout.decode("utf-8")


def pdf_text() -> str:
    if not PDF.is_file():
        pytest.fail(f"the PDF is missing: {PDF_NAME}", pytrace=False)
    return pdf_text_of(PDF)


def pdfinfo_of(path: Path, *args: str) -> str:
    tool = require_tool("pdfinfo")
    res = subprocess.run([tool, *args, str(path)], capture_output=True)
    if res.returncode != 0:
        pytest.fail(f"pdfinfo exited with status {res.returncode}", pytrace=False)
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


def email_findings(text: str, ac: str, where: str) -> list[str]:
    return [f"{ac}: email pattern at offset {m.start()} in {where}" for m in EMAIL_RE.finditer(text)]


def phone_findings(text: str, ac: str, where: str) -> list[str]:
    stripped = without_orcid(text)
    found = [f"{ac}: phone pattern '+digit' at offset {m.start()} in {where} (ORCID removed)"
             for m in PHONE_PLUS_RE.finditer(stripped)]
    found += [f"{ac}: phone pattern 'nine or more digits' at offset {m.start()} in {where} "
              "(ORCID removed)" for m in PHONE_RUN_RE.finditer(stripped)]
    return found


def wording_findings(text: str, ac: str, where: str, *, schemes: bool = False) -> list[str]:
    lower = text.lower()
    kinds = [(w, "relocation wording") for w in RELOCATION]
    kinds += [(w, "job-seeking wording") for w in JOB_SEEKING]
    if schemes:
        kinds += [("mailto:", "'mailto:'"), ("tel:", "'tel:'")]
    return [f"{ac}: {kind} at offset {i} in {where}"
            for needle, kind in kinds for i in offsets(lower, needle)]


def generic_findings(text: str, ac: str, where: str, *, schemes: bool = False) -> list[str]:
    return (email_findings(text, ac, where) + phone_findings(text, ac, where)
            + wording_findings(text, ac, where, schemes=schemes))


# ---------------------------------------------------------------- derived values


@dataclass
class Reference:
    """Values derived from the reference PDF (TRD 4.3 and 4.4). Never print any field."""

    absent: bool = False
    error: str | None = None
    body: str = field(default="", repr=False)
    address_forms: tuple[str, ...] = field(default=(), repr=False)
    phone_forms: tuple[str, ...] = field(default=(), repr=False)

    def __repr__(self) -> str:  # keep derived values out of any report
        return f"Reference(absent={self.absent}, error={self.error!r})"


def use_derived(ref: Reference, problems: list[str], ac: str, check) -> bool:
    """Run a derived-value check. Returns True if it was skipped because the commit is absent."""
    if ref.absent:
        return True
    if ref.error:
        problems.append(f"{ac}: {ref.error}")
        return False
    problems.extend(check(ref))
    return False


def address_findings(ref: Reference, text: str, ac: str, where: str) -> list[str]:
    n = normalise(text)
    return [f"{ac}: derived address form ({ADDRESS_FORM_KINDS[k]}) at offset {i} in {where} "
            "(normalised)" for k, form in enumerate(ref.address_forms) for i in offsets(n, form)]


def phone_form_findings(ref: Reference, text: str, ac: str, where: str) -> list[str]:
    squeezed = re.sub(r"[ -]", "", without_orcid(text))
    return [f"{ac}: derived phone form #{k + 1} at offset {i} in {where} "
            "(ORCID, spaces and hyphens removed)"
            for k, form in enumerate(ref.phone_forms) for i in offsets(squeezed, form)]


def derived_text_findings(ref: Reference, text: str, ac: str, where: str) -> list[str]:
    return address_findings(ref, text, ac, where) + phone_form_findings(ref, text, ac, where)



def removed_part(ref: Reference, parser) -> tuple[str | None, str | None]:
    """TRD 4.4 steps 2 to 5. Returns (removed part, error). Never print the removed part."""
    body = ref.body
    outcome = [t for t, h in parser.blocks if t.strip().startswith(OUTCOME_BLOCK_PREFIX)]
    if len(outcome) != 1:
        return None, f"expected 1 outcome block in the source, found {len(outcome)}"
    # TRD 4.4 step 2: the outcome block and the role title block are exempt, and the earlier
    # title takes the role title's place so that its position in the reference body is covered.
    unchanged = [normalise(t) for t, h in parser.blocks
                 if not h and not t.strip().startswith(OUTCOME_BLOCK_PREFIX)
                 and re.sub(r"\s+", " ", t).strip() != AKU_TITLE]
    unchanged.append(normalise(AKU_EARLIER_TITLE))
    covered = [False] * len(body)
    for block in unchanged:
        i = body.find(block) if block else -1
        while i >= 0:
            for j in range(i, i + len(block)):
                covered[j] = True
            i = body.find(block, i + 1)
    segments, start = [], None
    for i, c in enumerate(covered + [True]):
        if not c and start is None:
            start = i
        elif c and start is not None:
            segments.append((start, i))
            start = None
    if len(segments) != 1:
        lengths = ", ".join(str(b - a) for a, b in segments)
        return None, (f"expected 1 residual segment in the reference body, found {len(segments)}"
                      + (f" (lengths {lengths})" if segments else ""))
    a, b = segments[0]
    residual = body[a:b]
    target = normalise(outcome[0])
    k = 0
    while k < len(residual) and k < len(target) and residual[-1 - k] == target[-1 - k]:
        k += 1
    return residual[:len(residual) - k], None


# ---------------------------------------------------------------- PDF bytes


def pdf_corpora(path: Path) -> list[tuple[str, bytes]]:
    """The raw bytes of a PDF plus every stream that inflates with zlib (FlateDecode streams,
    compressed object streams included), as (label, bytes) pairs. When qpdf is installed, its
    `--qdf --object-streams=disable` output is searched as well."""
    data = path.read_bytes()
    corpora = [("the PDF bytes", data)]
    k = 0
    for m in re.finditer(rb"stream\r?\n", data):
        if data[max(0, m.start() - 3):m.start()] == b"end":
            continue
        try:
            inflated = zlib.decompressobj().decompress(data[m.end():])
        except zlib.error:
            continue
        if inflated:
            k += 1
            corpora.append((f"inflated stream #{k} of the PDF", inflated))
    qpdf = shutil.which("qpdf")
    if qpdf:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "qdf.pdf"
            res = subprocess.run([qpdf, "--qdf", "--object-streams=disable", str(path), str(out)],
                                 capture_output=True)
            if res.returncode in (0, 3) and out.is_file():
                corpora.append(("the qpdf expansion of the PDF", out.read_bytes()))
    return corpora


def byte_findings(corpora: list[tuple[str, bytes]], banned: list[tuple[str, str]],
                  ac: str) -> list[str]:
    """TRD 4.6: lower-case the bytes; search each banned string in ASCII and UTF-16BE."""
    found = []
    for label, data in corpora:
        lower = data.lower()
        for needle, kind in banned:
            for enc in ("utf-8", "utf-16-be"):
                i = lower.find(needle.lower().encode(enc))
                if i >= 0:
                    name = "ASCII" if enc == "utf-8" else "UTF-16BE"
                    found.append(f"{ac}: {kind} ({name}) at offset {i} in {label}")
    return found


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
        self.network_links = 0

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
            if "stylesheet" in (a.get("rel") or "").lower().split():
                self.stylesheets.append(a.get("href"))
            if (a.get("href") or "").lower().startswith("http"):
                self.network_links += 1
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
        if tag in VOID or tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            if top == "header" and self.header_depth == len(self.stack):
                self.header_depth = None
            if top == tag:
                break

    def handle_data(self, data):
        inside_child = (self._in_header() and self.header_lines
                        and len(self.stack) > self.header_depth + 1)
        if not self.in_body or not data.strip():
            if inside_child:
                self.header_lines[-1].append(data)
            return
        self.blocks.append((data, self._in_header()))
        if inside_child:
            self.header_lines[-1].append(data)
        elif self._in_header():
            self.header_stray_text = True


def read_required(path: Path) -> str:
    if not path.is_file():
        pytest.fail(f"required file is missing: {path.relative_to(REPO)}", pytrace=False)
    return path.read_text(encoding="utf-8")


def parse_source_text(text: str) -> SourceParser:
    parser = SourceParser()
    parser.feed(text)
    parser.close()
    return parser


def parse_source() -> SourceParser:
    return parse_source_text(read_required(SOURCE_HTML))


def header_text_lines(parser: SourceParser) -> list[str]:
    return [re.sub(r"\s+", " ", "".join(parts)).strip() for parts in parser.header_lines]


def outcome_blocks(parser: SourceParser) -> list[int]:
    return [i for i, (t, _) in enumerate(parser.blocks) if t.strip().startswith(OUTCOME_BLOCK_PREFIX)]


def link_mismatches(actual: list[str | None], expected: list[str], ac: str) -> list[str]:
    """Index and kind of each header-link mismatch; never the actual href."""
    found = []
    for i in range(max(len(actual), len(expected))):
        if i >= len(actual):
            found.append(f"{ac}: header link #{i + 1} is missing")
        elif i >= len(expected):
            found.append(f"{ac}: header link #{i + 1} is unexpected (only {len(expected)} allowed)")
        elif actual[i] != expected[i]:
            found.append(f"{ac}: header link #{i + 1} does not target {expected[i]}")
    return found


# ---------------------------------------------------------------- AC-19: the role title

AKU_ORG = "Aga Khan University"
AKU_TITLE = "Manager, Data Infrastructure, AIOps and Cloud Engineering"
AKU_DATES = "Sep 2022 – Oct 2026"
# Public and not sensitive (TRD 4.4 step 2): the title as the reference PDF gave it.
AKU_EARLIER_TITLE = "Manager, Data Infrastructure, AIOps, MLOps and Cloud Engineering"


class Element:
    def __init__(self, tag: str, attrs: dict, parent: "Element | None") -> None:
        self.tag = tag
        self.classes = set((attrs.get("class") or "").split())
        self.parent = parent
        self.children: list[Element | str] = []

    def elements(self) -> list["Element"]:
        return [c for c in self.children if isinstance(c, Element)]

    def descendants(self):
        for c in self.elements():
            yield c
            yield from c.descendants()

    def text(self) -> str:
        parts = [c if isinstance(c, str) else c.text() for c in self.children]
        return re.sub(r"\s+", " ", "".join(parts)).strip()


class TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.root = Element("#root", {}, None)
        self.current = self.root

    def handle_starttag(self, tag, attrs):
        el = Element(tag, dict(attrs), self.current)
        self.current.children.append(el)
        if tag not in VOID:
            self.current = el

    def handle_startendtag(self, tag, attrs):
        self.current.children.append(Element(tag, dict(attrs), self.current))

    def handle_endtag(self, tag):
        node = self.current
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self.current = node.parent

    def handle_data(self, data):
        self.current.children.append(data)


def element_tree(html_text: str) -> Element:
    builder = TreeBuilder()
    builder.feed(html_text)
    builder.close()
    return builder.root


def child_field(job: Element, parent_class: str, child_class: str) -> list[str]:
    """Texts of `.parent_class > .child_class` elements inside `job`."""
    return [c.text() for p in job.descendants() if parent_class in p.classes
            for c in p.elements() if child_class in c.classes]
