# 02. Flows

There is no application and no server. The flows are a reader opening a document, the owner
rebuilding it, and the checks that run on a branch.

## Flow 1. A reader opens the résumé

1. The reader follows the link in the owner's GitHub profile README, or the link in this
   repository's `README.md`.
2. GitHub serves `Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf` from the default
   branch.
3. The reader sees a two-page A4 document. The header shows the name, the role line and one contact
   line: city and country, website, LinkedIn, GitHub, ORCID. The four entries after the city are
   clickable.
4. To get in touch, the reader follows the website link (which has a contact form), LinkedIn or
   GitHub. The ORCID link leads to the owner's public research record.

Failure paths:

- **The file was renamed or moved.** Both links break and GitHub shows a not-found page. AC-15 and
  AC-16 fail before this can merge.
- **The reader looks for an email address or a phone number.** There is none, by design. The
  website's contact form is the route.

## Flow 2. The owner changes the résumé and rebuilds the PDF

1. The owner edits `source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html`, and
   `source/resume.css` if the layout needs it.
2. The owner runs `scripts/build-pdf.sh` from any directory.
3. The script finds the repository root from its own location, then finds the renderer: the path in
   the environment variable `CHROME_HEADLESS_SHELL` if it is set, otherwise the highest version
   under `~/.cache/puppeteer/chrome-headless-shell/*/chrome-headless-shell-linux64/`.
4. The script renders the source to a temporary file in the repository root with
   `--headless --no-pdf-header-footer --print-to-pdf=<temporary file> file://<absolute source path>`.
5. If `pdfinfo` is installed, the script reads the page count and the page size of the temporary
   file.
6. The script moves the temporary file over the PDF and prints the path, the page count and the
   page size.
7. The owner runs `bash ci/test-acceptance.sh`, reads the PDF, and commits the source and the PDF
   together.

Failure paths:

- **No renderer found** (step 3). The script prints which paths it looked at (the value of
  `CHROME_HEADLESS_SHELL` when it is set, otherwise the cache pattern with the home directory
  expanded) and how to set `CHROME_HEADLESS_SHELL`, and exits with status 1. The existing PDF is
  not touched. AC-18 checks both cases.
- **The renderer fails or writes no file** (step 4). The script prints the renderer's output,
  removes the temporary file if there is one, and exits with status 1. The existing PDF is not
  touched.
- **More than two pages, or not A4** (step 5). The script prints the measured page count and size,
  removes the temporary file and exits with status 1. The existing PDF is not touched. The owner
  shortens the content or fixes the CSS and runs the script again.
- **`pdfinfo` is not installed** (step 5). The script prints a one-line warning that the page count
  and size were not checked, and continues. AC-7 and AC-8 still hold the limit in the tests.
- **Lato is not installed.** The browser falls back to Liberation Sans, which is wider, and the
  page count may rise; the check in step 5 catches it. The script does not check fonts itself.
- **The owner edits the source and forgets to rebuild, or rebuilds and commits only one of the
  two.** AC-9 or AC-14 fails in step 7 and in the branch checks.
- **A private detail is typed back into the source.** AC-12 fails on the source; after a rebuild
  AC-1 to AC-6 fail on the PDF.

## Flow 3. Checks on a branch or pull request

1. A push to any branch other than `main`, or a pull request into `main`, starts the "Checks"
   workflow.
2. The workflow installs poppler-utils, then runs the path rules, the specification check, the unit
   test step (which reports that there is nothing to run, because there is no `pyproject.toml`) and
   `ci/test-acceptance.sh`.
3. `ci/test-acceptance.sh` runs `uv run --with pytest pytest -q tests/acceptance`.
4. The tests read the committed PDF, the source, `README.md` and `scripts/build-pdf.sh`, and check
   AC-1 to AC-19.
5. All tests pass and the workflow is green.

Failure paths:

- **`pdftotext` or `pdfinfo` is missing** (a local run without poppler-utils). The tests that need
  them fail with a message naming the missing program. They do not skip, so a missing program can
  never look like a pass.
- **The reference commit is absent** (a shallow clone, or history rewritten later). AC-4, AC-13 and
  the derived-string parts of AC-1, AC-2, AC-5, AC-12, AC-17 and AC-18 are skipped with the reason
  printed. Every check built on the generic patterns still runs. The workflow fetches full
  history, so the test runs there.
- **Any criterion fails.** The message names the criterion and gives the kind of thing found and
  its offset (for example "AC-1: email pattern at offset N in the PDF text"). It never shows the
  matched text, a value derived from the reference PDF, or the text around the match, so the logs
  of a public repository never repeat a private string.

## Flow 4. First delivery of this change

1. Acceptance tests are added under `tests/acceptance/`. They fail, because the PDF on the branch
   is still the earlier one and there is no source.
2. The source, the build script and the re-rendered PDF are added. The README gains its rebuild
   line.
3. The tests pass. The owner reads the PDF and merges the pull request.
4. From the merge on, the PDF at the tip of `main` carries no private detail. Earlier revisions
   remain in history (see `01-prd.md`, "Known limits and owner decisions").
