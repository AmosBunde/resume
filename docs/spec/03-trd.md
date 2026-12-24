# 03. Technical requirements

## 1. Constraints

- The PDF's path is fixed: `Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf` at the
  repository root. External pages link to it.
- The repository is public. No file in it, at the tip of the branch, may hold the owner's personal
  email address, the phone number or the earlier clinical item, whether whole, in parts, as a list
  of words taken from it, or as a hash. Tests that need the exact strings derive them at run time
  from the reference PDF (sections 4.3 and 4.4). Test failure messages report the kind of match
  and its offset, never the matched text (section 4.8).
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
| `tests/acceptance/` | new | pytest tests for AC-1 to AC-19 |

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
- When no renderer is found (the named path, or the lookup's result, is empty or not an
  executable file), the script writes to standard error a message that holds: every path it looked
  at, and how to set `CHROME_HEADLESS_SHELL`. "Every path it looked at" means the value of
  `CHROME_HEADLESS_SHELL` when it is set, and otherwise the lookup pattern with the home directory
  expanded, that is
  `$HOME/.cache/puppeteer/chrome-headless-shell/*/chrome-headless-shell-linux64/chrome-headless-shell`
  with `$HOME` replaced by its value. The paths are printed as they are, one per line.
- `HOME` is read only when `CHROME_HEADLESS_SHELL` is unset or empty, so a named renderer works in an
  environment without `HOME`. When the cache is searched and `HOME` is unset, it counts as empty
  (`${HOME:-}`) and the lookup finds nothing, so the "not found" message above is printed rather
  than a shell error.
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

### 4.3 Phone patterns and derived private strings

Phone patterns:

- A plus sign immediately followed by a digit: `\+\d`.
- A run of nine or more digits in which neighbouring digits are separated by nothing, one space or
  one ASCII hyphen: `(?<!\d)\d(?:[ -]?\d){8,}`.

The header's ORCID identifier, `0009-0003-3419-5715`, is sixteen digits in hyphenated groups and
would match the second pattern. Before either phone pattern is applied, every occurrence of that
exact string is removed from the text under test. Nothing else is exempt.

The résumé's other legitimate numbers (years, percentages, counts, decimals, year ranges written
with an en dash) match neither pattern; this was checked against the text of the current content.

Derived private strings. The exact address and number are never written in the repository. Tests
obtain them at run time:

1. Reference PDF: `git show 56629ed267f4e5acdc7b8b8c09d280670cef76a1:<PDF path>` written to a
   temporary file under pytest's `tmp_path`, then `pdftotext <file> -`.
2. Reference header lines: the lines of that text that come before the first line whose normalised
   form equals the normalised first text block of the source outside `<header>` (the first section
   heading). With the current files these are the first 8 lines.
3. Address: the matches of the email pattern in the header lines. Exactly one distinct match is
   expected; any other count fails the test with the count only. Derived address forms, all
   case-folded, are three: the whole address; the part after `@`; and the bound local form, which
   is the part before `@` immediately followed by `@` or by `%40` (the percent-encoded sign,
   matched without regard to case). The part before `@` on its own is not a form and is never
   searched for: the fixed file name shares a prefix with a derived form, and that file name must
   appear in `README.md`, in `scripts/build-pdf.sh`, in the source's path and in this
   specification. Bound to the sign that follows it, the form still catches the address written
   plainly or inside a link target, and cannot match the file name.
4. Number: with the ORCID identifier removed from the header lines, the matches of
   `\+?\d(?:[ -]?\d){8,}`. Exactly one distinct match is expected; any other count fails with the
   count only. Derived phone forms: the match with spaces and hyphens removed, the same without a
   leading plus sign, and the last nine digits of it.
5. Where they are searched: derived address forms in case-folded text (the bound local form as
   two strings, one ending in `@` and one ending in `%40`); derived phone forms in text
   from which spaces and hyphens have been removed (and from which the ORCID identifier was removed
   first). For the PDF bytes, see section 4.6.

When the commit is not present, step 1 fails and every check that uses a derived form is skipped
with the reason "reference commit not present". The generic patterns above and in section 4.2 do
not depend on it and always run.

### 4.4 The removed clinical item, derived

No wording from the earlier clinical item is written in the repository, and no list of words taken
from it. The item is found by difference:

1. Reference body: the reference PDF text from the first line after the reference header lines
   (section 4.3, step 2) to the end, normalised (section 4.1).
2. Unchanged blocks: every text block of the source outside `<header>`, normalised, except the
   outcome block (the one block that begins "Identified and resolved a critical clinical") and the
   role title block of AC-19 (the one block equal to
   "Manager, Data Infrastructure, AIOps and Cloud Engineering"). In place of the role title block,
   the normalised earlier title, "Manager, Data Infrastructure, AIOps, MLOps and Cloud Engineering", is
   added to the set, so that the place where the title stood in the reference body is covered. The
   earlier title is public and not sensitive; it is the only fixed string in the set.
3. Coverage: for each unchanged block, mark every occurrence of it in the reference body as
   covered. Occurrences are found with plain substring search, all of them, overlapping ones
   included. The order of blocks does not matter; `pdftotext` does not keep the source's order in
   the two-column skills list, so an in-order walk must not be used.
4. Residual segments: the maximal runs of characters in the reference body that are not covered.
   Exactly one is expected. With the current files there is one, 209 characters long. (Without the
   earlier title in the set there would be a second, 57 characters long, where the title stood.)
5. Removed part: the residual segment with its longest common suffix with the normalised outcome
   block cut off. The old and the new item end with the same clause, which is public and stays;
   with the current files the common suffix is 77 characters and the removed part 132.
6. Windows: every substring of the removed part that is 16 characters long.

AC-4 requires exactly one residual segment, a removed part of at least 16 characters, and no window
present in the normalised PDF text or in the normalised text of the source files, `README.md` or
`scripts/build-pdf.sh`. With the current content no window as short as 12 characters occurs, so 16
leaves a margin against chance matches while still catching any phrase carried over.

Why this is enough: AC-13 shows every other body block is unchanged from the reference and that
the reference differs from the source in exactly two places, the clinical item and the role title;
step 4, with the earlier title in the set (step 2), leaves the clinical item as the one uncovered
place; AC-11 fixes the exact text now in that place and AC-19 the title in the other; AC-14 shows
the PDF holds nothing beyond the source; and the windows show that no phrase of the removed part
was put back anywhere.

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
non-ASCII metadata strings). The banned strings are the three fixed ones of AC-5 and, when the
reference PDF is present, the derived address forms and derived phone forms of section 4.3 (the bound local
form as its two strings, never the part before `@` alone). Page
content streams are compressed and are covered by the text
criteria AC-1 to AC-4; the byte search covers the document information dictionary, link targets and
any other uncompressed object.

### 4.7 Link targets (AC-6)

Targets are the captures of `/URI\s*\(([^)]*)\)` over the bytes, decoded as ASCII. Each is parsed
with `urllib.parse.urlsplit`; the scheme must be `https` and the host must be one of
`iam-amos.io`, `linkedin.com`, `github.com`, `orcid.org`.

### 4.8 Failure messages

Every acceptance test reports a failure with a message that holds only: the criterion number, the
kind of thing found (for example "email pattern", "derived phone form", "window of the removed
clinical item", "relocation wording"), the name of the file or text searched, and the offset or
index and length. A message never holds matched text, a derived value, or text from around the
match.

pytest prints the operands of a failing `assert` and, in tracebacks, source lines and local values.
To keep derived values out of public logs:

- checks that touch matched text or a derived value compute a plain boolean or a list of offsets
  first and then call `pytest.fail(message, pytrace=False)`; they do not `assert` on the values
  themselves;
- derived values are never used as test ids, parametrisation values, fixture ids or skip reasons;
- nothing is printed or logged from them, and no temporary file holding the reference PDF or its
  text is left outside `tmp_path`;
- subprocess errors are reported by program name and exit status, without the program's output.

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

- Private strings are never written in the repository's files, whole or in parts: not in the
  source, the README, the script, the tests or this specification. The same holds for the earlier
  clinical item and for any list of words taken from it. Tests derive what they need at run time
  from the reference PDF, which is already public in history.
- Test output never shows a matched or derived string (section 4.8).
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
