# 06. Implementation plan

Tasks are in order. Each commit carries the prefix shown and touches only the paths that prefix
allows (`ci/check-paths.sh`). No task changes `ci/` or `.github/`.

Status: tasks 1 to 14 are built on branch `1-public-resume-privacy` (pull request #2, approved in
review at `a857c80`, last change `ac3c430`). Each task below carries its status.

## Task 1. Acceptance tests for the PDF's content `[test]`

Add `tests/acceptance/` with a shared helper (repository root, `pdftotext` and `pdfinfo` wrappers
that fail with a clear message when the program is missing, the normalisation of `03-trd.md`
section 4.1, the patterns of 4.2 and 4.3) and tests for the privacy criteria on the PDF. Failure
messages give the criterion, the kind of match and the offset, never the matched text.

Superseded in part by task 9: the first version of these tests built private strings from
fragments and listed words from the removed clinical item.

Satisfies: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6.

Status: done (`a8514bd`, reworked by tasks 9 and 10).

Expected state after this task: AC-1 to AC-5 fail against the earlier PDF; AC-6 fails or passes
depending on the earlier file's links. That is the intended starting point.

## Task 2. Acceptance tests for format, source and repository `[test]`

Add tests for page count and paper size; for the source (text blocks present in the PDF, header
content and links, outcome sentence, cleanliness and self-containment, nothing added outside the
header relative to the pinned commit, nothing in the PDF beyond the source); and for the PDF's
path, the README link and rebuild line, and the build script's presence, mode and renderer flags.
The test for AC-13 skips with a printed reason when the pinned commit is absent.

Satisfies: AC-7, AC-8, AC-9, AC-10, AC-11, AC-12, AC-13, AC-14, AC-15, AC-16, AC-17, AC-18.

Status: done (`a8514bd`, reworked by tasks 9, 10 and 11).

Expected state after this task: AC-7, AC-8, AC-15 and AC-16 pass; the rest fail because the source
and script do not exist yet.

## Task 3. Add the source `[impl]`

Create `source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html` and
`source/resume.css` from the owner's local source: move the `<style>` block's rules to the CSS file
and link it; replace `<header>` with the structure in `05-design-brief.md` section 2; apply the
three CSS changes listed there. Change nothing else in the body.

Satisfies: AC-10, AC-12, AC-13.

Status: done (`e84f614`; the role title changed later in task 12).

## Task 4. Add the build script `[impl]`

Create `scripts/build-pdf.sh` as specified in `03-trd.md` section 3.3, with mode 100755.

Satisfies: AC-18.

Status: done (`c0d886b`; the "not found" message changed later in task 13).

## Task 5. Render and replace the PDF `[impl]`

Run `scripts/build-pdf.sh` with Lato installed and commit the resulting PDF at the same path.

Satisfies: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-11, AC-14, AC-15.

Status: done (`a1c7de3`; rendered again in task 12).

## Task 6. Verify the render by hand `[impl]`, no file change unless a fault is found

- Run `scripts/build-pdf.sh` a second time and confirm it exits 0 and prints 2 pages, A4.
- Run it with `CHROME_HEADLESS_SHELL` set to a path that does not exist and confirm it exits 1 and
  leaves the PDF's bytes unchanged.
- Confirm `pdfinfo` reports `Tagged: yes`.
- Read both pages: the header is three stacked lines; the contact line sits on one line and does
  not overflow the right margin; the four links open the right pages; no block is split awkwardly across the page break.

Satisfies: AC-7, AC-8, AC-18 (the part of AC-18 that tests cannot run).

Status: done. Two pages, A4, tagged; the failed-renderer run exits 1 and leaves the PDF unchanged;
the header and links are as specified. The page break falls after the sub-heading "Model evaluation
and investigation", as in the reference PDF; it is recorded as a known limit in `01-prd.md`.

## Task 7. Update the README `[docs]`

Add the line "Rebuild the PDF from `source/` with `scripts/build-pdf.sh`." between the list and the
closing line. Keep the existing link and text.

Satisfies: AC-16, AC-17.

Status: done (`d6df316`).

## Task 8. Run every gate

Run `bash ci/check-paths.sh origin/main`, `bash ci/check-spec.sh`, `bash ci/test.sh` and
`bash ci/test-acceptance.sh`. All four exit 0, and the acceptance run reports no skipped test in a
full clone.

Satisfies: AC-1 to AC-19 (confirmation).

Status: done. AC-19 was added after this task first ran; task 14 confirms it.

## Task 9. Derive private strings and the removed clinical item at run time `[test]`

Rework the acceptance tests so that no private string, fragment of one, hash of one, or word taken
from the removed clinical item is written in `tests/acceptance/`:

- add a helper that reads the reference PDF from the pinned commit and derives the address forms
  and phone forms (`03-trd.md`, section 4.3), and the residual segment, removed part and windows
  (section 4.4); checks that use them skip when the commit is absent;
- replace the fragment-built strings in the tests for AC-1, AC-2, AC-5, AC-12, AC-17 and AC-18 with
  the derived forms;
- replace the word-list test for AC-4 with the derived test (one residual segment, removed part of
  at least 16 characters, no 16-character window in the PDF text, the source, the README or the
  script);
- make the AC-11 test compare the whole outcome block;
- make every failure follow section 4.8: `pytest.fail(message, pytrace=False)` with kind and offset
  only, no derived value in ids, parameters, skip reasons or output.

Then confirm by search that `tests/acceptance/` and `docs/spec/` hold none of the earlier fragments
or words. This task comes before tasks 3 to 8 in time; it is numbered 9 because it was added after
them.

Satisfies: AC-1, AC-2, AC-3, AC-4, AC-5, AC-11, AC-12, AC-13, AC-17, AC-18.

Status: done (`3cbd254`).

## Task 10. Bind the local part of the address to the sign that follows it `[test]`

In the derivation helper, replace the form "the part before `@`" with the bound local form of
`03-trd.md`, section 4.3: two strings, the part followed by `@` and the part followed by `%40`,
matched without regard to case. Use it wherever derived address forms are searched (PDF text, PDF
bytes in both encodings, source files, README, build script). The whole address and the part after
`@` stay as they are. Without this the tests for AC-12, AC-17 and AC-18 contradict AC-16 and AC-18,
because the fixed file name shares a prefix with a derived form.

Satisfies: AC-1, AC-5, AC-12, AC-17, AC-18.

Status: done (`59ecf4e`).

## Task 11. Tests for the role title and the "no renderer found" message `[test]`

- Add the test for AC-19: the Aga Khan University job's title and dates, one block equal to the
  title, the title in the PDF text, the earlier title in neither the PDF text nor the source HTML.
- Update the AC-13 test: exempt exactly two blocks, the outcome block and the role title block,
  and require each to exist once.
- Update the derivation helper for AC-4 (`03-trd.md`, section 4.4, step 2): leave the role title
  block out of the unchanged blocks and add the normalised earlier title to the set; still expect
  exactly one residual segment.
- Extend the "no renderer found" test for AC-18 to two runs: with `CHROME_HEADLESS_SHELL` set to a
  path that does not exist, the output contains that path; with it unset and `HOME` set to an
  empty directory, the output contains `<that directory>/.cache/puppeteer/chrome-headless-shell`.
  Both runs exit 1 and leave the PDF's bytes unchanged.

Expected state after this task: AC-19, the AC-13 count, and both AC-18 runs fail until tasks 12 and
13 land.

Satisfies: AC-4, AC-13, AC-18, AC-19.

Status: done (`5fe8e40`).

## Task 12. Correct the role title and render again `[impl]`

In `source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html`, change the title of the
Aga Khan University job to "Manager, Data Infrastructure, AIOps and Cloud Engineering". Change nothing
else: not the dates, not the note under the title, not the CSS. Run `scripts/build-pdf.sh` and
commit the source and the PDF together. Read page 1 to confirm the title line and the place beside
it still sit on one row.

Satisfies: AC-9, AC-13, AC-14, AC-19.

Status: done (`e1c2fee`).

## Task 13. Print the paths looked at when no renderer is found `[impl]`

In `scripts/build-pdf.sh`, make the "not found" message follow `03-trd.md`, section 3.3: the value
of `CHROME_HEADLESS_SHELL` when it is set, otherwise the cache pattern with the home directory
expanded, and how to set the variable. No other behaviour changes. `HOME` is read only when the
cache is searched, so a named renderer still works without it (section 3.3).

Satisfies: AC-18.

Status: done (`a857c80`; `HOME` read only for the cache search in `ac3c430`).

## Task 14. Run every gate again

As task 8, after tasks 11 to 13.

Satisfies: AC-1 to AC-19 (confirmation).

Status: done at `ac3c430`. All four gates exit 0; the acceptance run reports 27 passed, none
skipped, in a full clone.

## Coverage

| Criterion | Tasks |
| --- | --- |
| AC-1 to AC-5 | 1, 5, 8, 9, 10 (AC-1 and AC-5), 11 (AC-4), 14 |
| AC-6 | 1, 5, 8 |
| AC-7, AC-8 | 2, 5, 6, 8 |
| AC-9 | 2, 5, 8, 12, 14 |
| AC-10 | 2, 3, 8 |
| AC-11 | 2, 5, 8, 9 |
| AC-12 | 2, 3, 8, 9, 10 |
| AC-13 | 2, 3, 8, 9, 11, 12, 14 |
| AC-14 | 2, 5, 8, 12, 14 |
| AC-15 | 2, 5, 8 |
| AC-16 | 2, 7, 8 |
| AC-17 | 2, 7, 8, 9, 10 |
| AC-18 | 2, 4, 6, 8, 9, 10, 11, 13, 14 |
| AC-19 | 11, 12, 14 |

## Outside this plan

- Removing earlier revisions of the PDF from git history. Owner decision; see `01-prd.md`.
- Updating the owner's local copy of the source to match the repository's header and role title. The repository's
  source becomes the one to edit from here on.
