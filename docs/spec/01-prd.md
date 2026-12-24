# 01. Product requirements: a public résumé that keeps contact details and internal detail private

Issue: #1, "Publish a résumé that keeps contact details and internal detail private".

## Problem

The repository is public and holds one file that matters:
`Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf`. It is linked from `README.md` and
from the owner's GitHub profile README. The PDF currently published shows, in its header, the
owner's personal email address, a mobile phone number and a line saying the owner is open to
relocation. In the experience section, one bullet describes a clinical safety fix by naming the
mechanism of the defect in a live clinical system, which is more than a public document needs.

The repository holds no source for the PDF, so the document cannot be rebuilt or reviewed as text,
and no check stops the private details from coming back.

## Users

- **The owner.** Publishes the résumé, rebuilds it when the content changes, and needs to be sure
  that a rebuild cannot put private details back without a check failing.
- **Readers.** Recruiters, hiring managers and researchers who follow the link from the profile
  README or from `README.md`. They need the same document as before, with public contact routes.
- **Reviewers of a pull request.** Need the content as reviewable text and a set of checks that
  state what the published PDF may and may not contain.

## Scope

1. Add the résumé's source to the repository as one HTML file and one CSS file under `source/`.
   The source is a copy of the owner's current local source for this résumé with the header
   changed as described below, and with one correction in the body (item 8). Nothing else in the
   text changes.
2. The header keeps the name and the role line and has one contact line, exactly:
   `Nairobi, Kenya · iam-amos.io · linkedin.com/in/amos-bunde · github.com/AmosBunde · ORCID 0009-0003-3419-5715`.
   The email address, the phone number and the relocation wording are removed. The ORCID entry
   stays: it is a public research identifier, not a private contact detail. The four entries after
   the city are links to `https://iam-amos.io`, `https://linkedin.com/in/amos-bunde`,
   `https://github.com/AmosBunde` and `https://orcid.org/0009-0003-3419-5715`.
3. The clinical safety work is stated by its outcome, as the local source already has it:
   "Identified and resolved a critical clinical AI safety defect and strengthened release
   controls". The wording that names the mechanism of the defect does not appear.
4. Replace the PDF, under the same file name and at the repository root, with one rendered from
   the source: A4, at most two pages.
5. Add a build script, `scripts/build-pdf.sh`, that renders the PDF from the source.
6. `README.md` keeps its link to the PDF and gains one line that says how to rebuild it.
7. Acceptance tests in `tests/acceptance/` that hold the criteria below, run by
   `ci/test-acceptance.sh`.
8. The role title under Aga Khan University reads as the employer's records have it:
   "Manager, Data Infrastructure, AIOps and Cloud Engineering". The dates of that role stay "Sep 2022 – Oct 2026".
   This is the only change in the body besides the clinical item of item 3.

## Non-goals

- No change to any fact, figure, date, title or claim outside the header, other than the one role
  title in scope item 8. No claim is added and none is reworded.
- No rewriting of git history. The earlier PDF stays reachable in history; see "Known limits".
- No change to the PDF's file name or location, and no second résumé.
- No rendering in continuous integration. The PDF is rendered on the owner's machine and committed;
  the checks read the committed file.
- No change to the owner's website, the profile README or any other repository.
- No change to `ci/` or `.github/`.

## Assumptions

- A1. The owner's local source for this résumé is the authority for every fact outside the header,
  with one exception: the Aga Khan University role title follows the employer's records (A7). The
  local source already carries the outcome-level clinical bullet.
- A7. The owner confirmed on 2026-12-24 that the employer's records give the Aga Khan University
  role as "Manager, Data Infrastructure, AIOps and Cloud Engineering", from September 2022 to October
  2026. The local source and the reference PDF give the title with one more term in the list
  ("Manager, Data Infrastructure, AIOps, MLOps and Cloud Engineering"). The records are the
  authority, because a background check compares the résumé with them.
- A2. "Only iam-amos.io, LinkedIn and GitHub as contact routes" (issue #1) rules out the email
  address and the phone number. It does not rule out the ORCID entry, which is a public research
  identifier and not a way to reach the owner; the owner has confirmed it stays, with the same text
  and link target as in the header before this change. The city and country stay, because the
  required contact line starts with them.
- A3. The private strings to keep out are the ones in the header of the PDF at commit
  `56629ed267f4e5acdc7b8b8c09d280670cef76a1` (the tip of `main` when this change started): one
  personal webmail address and one Kenyan mobile number in international format. This
  specification names them by kind only. Neither they, nor the earlier clinical item, nor any
  part, fragment, word list or hash of them, is written in any file of this repository, tests
  included. Where a test needs the exact strings it reads them at run time from the PDF at that
  commit (`03-trd.md`, sections 4.3 and 4.4).
- A4. The PDF is rendered with `chrome-headless-shell` from the owner's Puppeteer cache, with the
  Lato font installed. The checks in continuous integration need only `pdftotext` and `pdfinfo`
  (poppler-utils), which the workflow installs.
- A5. The single contact line is too long to sit beside the name on one row at the current type
  sizes, so the header stacks: name, role line, contact line. This is the only layout change.
- A6. The PDF's document title stays as it is in the local source.

## Known limits and owner decisions

- **History keeps the earlier PDF.** Every earlier revision of the PDF, with the email address, the
  phone number, the relocation line and the mechanism wording, stays reachable through git history
  and through any clone or fork made before this change. Only rewriting history and force-pushing
  could remove it from this repository, and that is not part of this change. Whether to do so is
  the owner's decision. AC-13 pins a commit from that history and is skipped if the commit is no
  longer present, so a later rewrite does not break the checks.
- **This branch's own history.** Two earlier commits on this branch (the first specification
  commit and the first test commit) listed words taken from the removed clinical item and built the
  private strings from fragments. Later commits remove both from the tip. Those commits reach
  `main`'s history unless the pull request is merged by squash. Choosing the merge method is the
  owner's decision.
- **The file name and the derived address forms.** The fixed file name shares a prefix with a
  derived form: the PDF's public name necessarily contains a string that also occurs in the
  owner's personal address. The name cannot change (external pages link to it) and it must appear
  in `README.md`, the build script and the source's path, so that string on its own is not treated
  as private. The checks look for it only where it is immediately followed by `@` or `%40`, which
  is how it would appear as part of an address (`03-trd.md`, section 4.3). The whole address and
  the part after `@` are searched for as they are.
- **Role title.** The Aga Khan University title is corrected to the employer's records (A7). The
  owner's local source and every earlier PDF in history still carry the longer title; the local
  source is the owner's to update.
- **Minor review findings left as they are.** A review of this change at commit `d6df316` approved
  it with minor findings. Two are taken up here (the build script's "no renderer found" message,
  AC-18; the branch-history point is already recorded above). A second review, at commit
  `a857c80`, approved it with four minor findings: the build script read `HOME` before it looked
  at `CHROME_HEADLESS_SHELL` (fixed in `ac3c430`; see `03-trd.md`, section 3.3); three wording
  leftovers in this specification (corrected); and the AC-18 test, recorded below. The rest stay as
  known limits:
  - the build script's "`pdfinfo` not installed" path (warn and continue) has no test;
  - the byte search also reads a `qpdf` expansion when `qpdf` happens to be installed, which is not
    a listed dependency, so AC-5 and AC-6 can search a larger text on some machines than in the
    workflow;
  - AC-12 checks network loads through HTML attributes only; `source/resume.css` is not checked for
    `@import`, `@font-face` or remote `url(...)` values (it has none today);
  - AC-3 searches the PDF text without joining lines, so a two-word phrase split across a line
    break would not be matched (`relocat` and `seeking` are single words and are caught);
  - the non-goal "No change to `ci/` or `.github/`" holds from the second commit on: the first
    commit of this branch is the one that adds those files, and the workflow does not run on a
    direct push to `main`;
  - the workflow's actions are referenced by tag and pytest is not pinned to a version;
  - the page break falls between the sub-heading "Model evaluation and investigation" and its
    bullets, as it did in the reference PDF; fixing it needs a CSS rule on `.sub` that this change
    does not allow;
  - the AC-18 test for case (b) asserts only the prefix
    `<HOME>/.cache/puppeteer/chrome-headless-shell`, as AC-18 is written, while `03-trd.md`,
    section 3.3, requires the whole lookup pattern; an edit that printed only the cache directory
    would pass the test without meeting the TRD. The script prints the whole pattern today.
- **Outcome sentence.** Issue #1 quotes the outcome sentence with a closing clause about escalating
  residual risk through clinical governance. The local source has the sentence without that clause
  and joins it to a second clause about a release gate. This change keeps the local source's
  wording, because adding the clause would add a claim. If the owner wants the issue's wording, the
  local source changes first and this specification's AC-11 changes with it.

## Acceptance criteria

"PDF" means `Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf` at the repository root.
"PDF text" means the output of `pdftotext <PDF> -`. "Source" means
`source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html` and `source/resume.css`.
The patterns, the normalisation and the values derived at run time are defined in `03-trd.md`,
section 4. "Reference PDF" means the PDF stored at commit
`56629ed267f4e5acdc7b8b8c09d280670cef76a1`, read with `git show`. Each criterion is checked by a
pytest test in `tests/acceptance/`.

Three rules hold for every criterion. First, a failure message gives the criterion, the kind of
thing found and its offset, and never the matched text, a derived value or the text around it
(`03-trd.md`, section 4.8). Second, a check that needs the reference PDF is skipped, with the
reason printed, when that commit is not present in the clone; the checks built on the generic
patterns always run. Third, "derived address form" always means the three forms of `03-trd.md`,
section 4.3: the whole address, the part after `@`, and the part before `@` only where `@` or `%40`
follows it directly. The part before `@` alone is not a form.

- **AC-1. No email address in the PDF text.** The PDF text has no match for the email pattern. In
  addition, no derived address form (`03-trd.md`, section 4.3) occurs in the normalised PDF text.
  Test: run `pdftotext`, search with the pattern; derive the address forms from the reference PDF
  and search for each.
- **AC-2. No phone number in the PDF text.** Once every occurrence of the ORCID identifier
  `0009-0003-3419-5715` has been removed, the PDF text has no match for either phone pattern (a
  plus sign followed by a digit; a run of nine or more digits). In addition, no derived phone form
  (`03-trd.md`, section 4.3) occurs in the PDF text with spaces and hyphens removed. Test: as AC-1
  with the phone patterns and the derived phone forms.
- **AC-3. No relocation or job-seeking wording in the PDF text.** The lower-cased PDF text does not
  contain `relocat`, `open to` or `seeking`. Test: substring search on the lower-cased text; a
  failure names the kind ("relocation wording" or "job-seeking wording") and the offset.
- **AC-4. The removed clinical wording is absent.** The removed clinical item is derived at run
  time from the reference PDF and the source (`03-trd.md`, section 4.4); no wording from it is
  written in the repository. Three things hold: (a) the derivation finds exactly one residual
  segment in the reference PDF's body; (b) the removed part of that segment is at least 16
  characters long; (c) no 16-character window of the removed part occurs in the normalised PDF text
  or in the normalised text of either source file, `README.md` or `scripts/build-pdf.sh`. Test:
  derive, count the segments, slide the window. Skipped when the reference PDF is absent.
- **AC-5. No private string in the PDF bytes.** The raw bytes of the PDF contain none of the
  following, in ASCII or in UTF-16BE, compared without regard to case: `mailto:`, `tel:`,
  `relocat`, each derived address form and each derived phone form (`03-trd.md`, section 4.3; the
  part before `@` counts only with `@` or `%40` directly after it).
  Test: read the file as bytes and search for each string in both encodings. The three fixed
  strings are always checked; the derived forms are checked when the reference PDF is present.
- **AC-6. The PDF links only to the four header targets.** Every `/URI (...)` action in the PDF
  bytes has a target whose scheme is `https` and whose host is `iam-amos.io`, `linkedin.com`,
  `github.com` or `orcid.org`, and each of the four hosts occurs at least once. Test: extract the targets with a
  regular expression over the bytes and compare the set of hosts.
- **AC-7. At most two pages.** `pdfinfo` reports a page count of 1 or 2. Test: parse `Pages:`.
- **AC-8. A4 paper.** For every page, `pdfinfo -f 1 -l <pages>` reports a size within 1 pt of
  595.28 x 841.89 pt, portrait. Test: parse each `Page N size:` line.
- **AC-9. Every text block of the source is in the PDF.** Each text block of the source HTML (as
  defined in `03-trd.md`, section 4.5), normalised, is a substring of the normalised PDF text.
  Test: parse the HTML with the standard library, normalise both sides, report every block that is
  absent.
- **AC-10. The header is the required one.** The source's `<header>` holds exactly three text
  lines: `Amos Bunde`; `Research Scientist · Empirical AI Research and Measurement`; and
  `Nairobi, Kenya · iam-amos.io · linkedin.com/in/amos-bunde · github.com/AmosBunde · ORCID 0009-0003-3419-5715`. It holds
  exactly four links, in this order, to `https://iam-amos.io`,
  `https://linkedin.com/in/amos-bunde`, `https://github.com/AmosBunde` and
  `https://orcid.org/0009-0003-3419-5715`. The normalised contact line is a substring of the normalised PDF
  text. Test: parse the header, compare its text and its `href` values, search the PDF text.
- **AC-11. The clinical work is stated by its outcome.** Exactly one text block of the source
  begins "Identified and resolved a critical clinical", and its whole text is "Identified and
  resolved a critical clinical AI safety defect and strengthened release controls; built a
  judge-free release gate that caught a silent failure missed across four releases." The
  normalised form of that block is a substring of the normalised PDF text. Test: collect the
  blocks, compare, search.
- **AC-12. The source is clean and self-contained.** Neither source file matches the email pattern
  or, once every occurrence of the ORCID identifier has been removed, a phone pattern, or contains
  `relocat`, `open to`, `seeking`, `mailto:` or `tel:` (compared in lower case). Neither file
  contains a derived address form or a derived phone form (`03-trd.md`, section 4.3; the part
  before `@` counts only with `@` or `%40` directly after it). The HTML has
  no `<style>` element, no `style` attribute and no `<script>` element; it has exactly one
  stylesheet link, to `resume.css`; and no element loads a resource over the network (no `src`
  attribute, and no `<link>` whose `href` begins with `http`). Test: text search on both files and
  a parse of the HTML. The removed clinical wording is kept out of the source by AC-4.
- **AC-13. Nothing outside the header was added or reworded, with two stated exceptions.** Every
  text block of the source that lies outside `<header>`, other than the outcome block of AC-11 and
  the role title block of AC-19, is, once normalised, a substring of the normalised body text of
  the reference PDF (`03-trd.md`, section 4.4). Exactly those two blocks are exempt, and each must
  exist exactly once. Together with AC-4 (a) this means the reference PDF's body and the source's
  body differ in exactly two places, the clinical item and the role title, and AC-11 and AC-19 fix
  what stands there now. Test: `git show <commit>:<PDF>` into a temporary file, run `pdftotext`,
  compare; a failure gives the index of the block in the source and its length, not its text.
  Skipped when the reference PDF is absent.
- **AC-14. The PDF holds nothing the source does not.** The multiset of characters of the
  normalised PDF text equals the multiset of characters of the normalised source text blocks joined
  together. Test: compare the two character counts and report any difference. Together with AC-9
  this fails when the committed PDF was not rendered from the committed source.
- **AC-15. The file name and place are unchanged.** The PDF exists at the repository root under
  the name above, begins with the bytes `%PDF-`, and is the only `*.pdf` file tracked in the
  repository. Test: check the path, the first bytes and `git ls-files '*.pdf'`.
- **AC-16. The README link resolves.** `README.md` contains a Markdown link whose target is exactly
  `Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf`, and every relative link target in
  `README.md` names a file that exists in the repository. Test: extract `](target)` pairs, skip
  targets that begin with `http`, and check each path.
- **AC-17. The README says how to rebuild, in one line, and is clean.** Exactly one line of
  `README.md` contains `scripts/build-pdf.sh`, and that line also contains `source/`. `README.md`
  does not match the email pattern or a phone pattern, does not contain `relocat`, `open to` or
  `seeking`, and contains no derived address form or derived phone form. The link to the PDF does
  not conflict with this: the part before `@` counts only with `@` or `%40` directly after it.
  Test: line and text search.
- **AC-18. The build script is present, uses the agreed renderer, and says where it looked.**
  `scripts/build-pdf.sh` is tracked with the executable bit set (git mode `100755`), and its text
  contains `chrome-headless-shell`, `--headless`, `--no-pdf-header-footer` and `--print-to-pdf`,
  and names both the source HTML file and the PDF. It does not match the email pattern or a phone
  pattern and contains no derived address form or derived phone form; naming the source file and
  the PDF does not conflict with this, because the part before `@` counts only with `@` or `%40`
  directly after it. When no renderer is found the script exits with status 1, leaves the PDF's
  bytes unchanged, and its output names `CHROME_HEADLESS_SHELL` and every path it looked at: (a)
  with `CHROME_HEADLESS_SHELL` set to a path that does not exist, the output contains that path;
  (b) with `CHROME_HEADLESS_SHELL` unset and `HOME` set to an empty directory, the output contains
  `<that directory>/.cache/puppeteer/chrome-headless-shell`. Test: `git ls-files -s` for the mode,
  a text search, and two runs of the script in a scratch copy of the layout, one for (a) and one
  for (b), each checking the exit status, the output and the PDF's bytes. A real render is verified
  by hand (see `06-implementation-plan.md`, task 6), because the renderer is not installed in
  continuous integration.
- **AC-19. The Aga Khan University role carries the recorded title.** In the source, exactly one
  `div.job` has an organisation (`.jh > .org`) reading "Aga Khan University". Its title
  (`.jt > .title`) is exactly "Manager, Data Infrastructure, AIOps and Cloud Engineering", and its
  dates (`.jh > .when`) are exactly "Sep 2022 – Oct 2026". Exactly one text block of the source
  equals that title. The normalised title is a substring of the normalised PDF text. The
  normalised earlier title, "Manager, Data Infrastructure, AIOps, MLOps and Cloud Engineering", occurs
  neither in the normalised PDF text nor in the normalised text of the source HTML. Test: parse the
  source, compare the three fields, count the blocks, search both texts.
