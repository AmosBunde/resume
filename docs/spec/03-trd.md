# 03. Technical requirements

## 1. Constraints

- The PDF's path is fixed: `Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf` at the
  repository root. External pages link to it.
- The repository is public. No file in it, at the tip of the branch, may hold the owner's personal
  email address, the phone number or the earlier mechanism sentence in full. Tests assemble such
  strings from fragments. Test failure messages report the kind of match and its offset, not the
  matched text.
- Commits follow the path rules in `ci/check-paths.sh`: tests only under `tests/acceptance/`,
  specification only under `docs/spec/`, everything else outside the protected folders.
- No `pyproject.toml` is added. With none present, `ci/test-acceptance.sh` runs
  `uv run --with pytest pytest -q tests/acceptance` and `ci/test.sh` reports that there is nothing
  to run.
- No symbolic links and no submodules.

## 2. Files

| Path | Kind | Purpose |
| --- | --- | --- |
| `Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf` | binary, replaced | The published document |
| `source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html` | new | Content and structure |
| `source/resume.css` | new | All styling, including the `@page` rule |
| `scripts/build-pdf.sh` | new, mode 100755 | Renders the PDF from the source |
| `README.md` | edited | Link kept, one rebuild line added |
| `tests/acceptance/` | new | pytest tests for AC-1 to AC-18 |

## 3. Interfaces

### 3.1 Source HTML

- UTF-8, `<!DOCTYPE html>`, `<html lang="en">`.
- `<head>` holds `<meta charset="UTF-8">`, the `<title>` exactly as in the owner's local source,
  and one `<link rel="stylesheet" href="resume.css">`. No `<style>` element, no `style` attribute,
  no `<script>`, no web fonts, no images, nothing fetched over the network.
- `<body>` is the body of the owner's local source, unchanged outside `<header>`: same elements,
  same class names, same text, same order.
- `<header>` is replaced by the structure in `05-design-brief.md`, section 2.

### 3.2 Source CSS

- The rules of the local source's `<style>` block, moved to `source/resume.css` unchanged, except
  the `header` and `.contact` rules, which change as set out in `05-design-brief.md`, section 2,
  and `.contact b`, which is removed because nothing uses it.
- `@page { size: A4; margin: 10mm 12mm 9mm; }` stays as it is.

### 3.3 Build script

`scripts/build-pdf.sh`, Bash, `set -euo pipefail`. No arguments.

- Input: the source HTML (and the CSS it links).
- Output: the PDF at the repository root, replaced only on success.
- Environment: `CHROME_HEADLESS_SHELL` (optional) is the path of the renderer. Without it the script
  takes the last entry, in version order (`sort -V`), of
  `~/.cache/puppeteer/chrome-headless-shell/*/chrome-headless-shell-linux64/chrome-headless-shell`.
- Command:
  `<renderer> --headless --no-pdf-header-footer --print-to-pdf=<temporary pdf> file://<absolute source html>`.
- The temporary file is created in the repository root (same filesystem as the target, so the final
  move is atomic) and removed on any exit by a `trap`.
- After rendering, when `pdfinfo` is on the `PATH`: fail unless the page count is 1 or 2 and every
  page is within 1 pt of 595.28 x 841.89 pt. When `pdfinfo` is absent: print a warning and continue.
- Exit status: 0 on success; 1 when the renderer is not found, the render fails, the output is
  empty, or the page check fails. On any failure the existing PDF is left as it was.
- Output on success: one line with the PDF's path, page count and page size.

### 3.4 README

The existing list item with the link stays. One new line is added:
"Rebuild the PDF from `source/` with `scripts/build-pdf.sh`." No other text is added.

## 4. Definitions used by the acceptance criteria

### 4.1 PDF text and normalisation

- PDF text: standard output of `pdftotext <pdf> -`, decoded as UTF-8. The default mode is used, not
  `-layout` and not `-raw`: in `-layout` mode the two-column skills list interleaves its columns
  and blocks are split.
- Normalise: apply Unicode NFKC, remove every whitespace character (including form feeds), then
  apply `str.casefold()`. Section headings are rendered in capitals with letter spacing, so the PDF
  text shows them as spaced capitals; this normalisation makes them comparable with the source.

### 4.2 Email pattern

`[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}`

### 4.3 Phone patterns

- A plus sign immediately followed by a digit: `\+\d`.
- A run of nine or more digits in which neighbouring digits are separated by nothing, one space or
  one ASCII hyphen: `(?<!\d)\d(?:[ -]?\d){8,}`.

The header's ORCID identifier, `0009-0003-3419-5715`, is sixteen digits in hyphenated groups and
would match the second pattern. Before either phone pattern is applied, every occurrence of that
exact string is removed from the text under test. Nothing else is exempt.

The résumé's other legitimate numbers (years, percentages, counts, decimals, year ranges written with an
en dash) match neither pattern; this was checked against the text of the current content.

### 4.4 Mechanism markers

Compared in lower case: `dosing`, `duplicated`, `kill switch`, `unit-less`, `blocking`. Each comes
from the earlier bullet that named the mechanism of the clinical defect; none occurs anywhere else
in the résumé. Tests build each marker from two fragments.

### 4.5 Text block

A text block is a text node inside `<body>` of the source HTML that contains at least one
non-whitespace character: a maximal run of character data between two tags, with character
references decoded. Tests collect them with `html.parser.HTMLParser` (default
`convert_charrefs=True`) from `handle_data` calls made after the `<body>` start tag. The current
source has 125 such blocks, 10 of them inside `<header>`. The count is information, not a criterion.

A "text line" of the header (AC-10) is the concatenated text of one direct child element of
`<header>`, with runs of whitespace collapsed to one space and the ends trimmed.

### 4.6 Byte search (AC-5)

The PDF is read as bytes and lower-cased with `bytes.lower()`. Each banned string is lower-cased
and searched for twice: encoded as ASCII, and encoded as UTF-16BE (the encoding PDF uses for
non-ASCII metadata strings). Page content streams are compressed and are covered by the text
criteria AC-1 to AC-4; the byte search covers the document information dictionary, link targets and
any other uncompressed object.

### 4.7 Link targets (AC-6)

Targets are the captures of `/URI\s*\(([^)]*)\)` over the bytes, decoded as ASCII. Each is parsed
with `urllib.parse.urlsplit`; the scheme must be `https` and the host must be one of
`iam-amos.io`, `linkedin.com`, `github.com`, `orcid.org`.

## 5. Dependencies

| Where | What | Version |
| --- | --- | --- |
| Owner's machine, rebuild only | `chrome-headless-shell` from the Puppeteer cache | the highest installed |
| Owner's machine, rebuild only | Lato font (fallback Liberation Sans) | any |
| Tests, locally and in the workflow | `pdftotext`, `pdfinfo` (poppler-utils) | as packaged for Ubuntu |
| Tests | Python 3.12, pytest, run through `uv run --with pytest` | pytest current release |
| Tests | `git` (AC-13, AC-15, AC-18) | any |

Tests use the Python standard library and pytest only: `subprocess`, `re`, `unicodedata`,
`html.parser`, `urllib.parse`, `collections`, `pathlib`. No PDF library is added.

## 6. Performance

- The whole acceptance suite finishes in under 30 seconds on the workflow runner, excluding the
  time `uv` takes to fetch pytest. It runs `pdftotext` and `pdfinfo` a handful of times on a file of
  about 110 kB.
- The PDF stays under 500 kB.
- A rebuild takes a few seconds; no limit is set.

## 7. Security and privacy

- Private strings are never written in full in the repository's files: not in the source, the
  README, the script, the tests or this specification.
- Test output never echoes a matched private string. Assertions report the criterion, the kind of
  pattern and the offset.
- The source loads nothing from the network, so rendering does not contact any host and the PDF
  cannot pick up remote content.
- The PDF's only link targets are the four in the header (AC-6); no `mailto:` or `tel:` target
  exists (AC-5).
- The PDF's metadata is limited to what the renderer writes: title, creator, producer and dates. The
  title is the source's `<title>`. No author field is set.
- The build script runs a local binary on a local file and takes no input from the network. It
  quotes every path it expands.
- History: the earlier PDF remains reachable in git history. This is recorded as a known limit in
  `01-prd.md` and is an owner decision outside this change.

## 8. Compatibility

- The build script targets Linux, the owner's platform (`chrome-headless-shell-linux64`). On other
  platforms the owner sets `CHROME_HEADLESS_SHELL`.
- The tests run wherever poppler-utils, git and Python 3.12 are available.
