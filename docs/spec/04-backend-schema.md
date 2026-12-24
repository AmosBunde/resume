# 04. Data and storage

This repository has no backend, no database and no service. Nothing is stored outside the files in
git. This document records the structure of those files, since they are the only data the change
has, and states plainly which of the usual headings do not apply.

## 1. Entities

### 1.1 Résumé source (`source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html`)

One document. Its parts, in order:

| Part | Element | Cardinality | Content type |
| --- | --- | --- | --- |
| Document title | `head > title` | 1 | text |
| Stylesheet link | `head > link[rel=stylesheet][href="resume.css"]` | 1 | relative path |
| Header | `body > header` | 1 | see 1.2 |
| Section heading | `h2` | 7 | text |
| Summary | `p` after the first `h2` | 1 | text |
| Skill | `dl.skills > dt` with its `dd` | 6 pairs | text, text |
| Research item | `div.r` | 7 | bold title, text, `span.link` text |
| Job | `div.job` | 6 | see 1.3 |
| Earlier roles | `p.small` after the jobs | 1 | text |
| Degree | `div.edu` | 2 | institution and award, years |
| Dissertation line | `p.small` in Education | 1 | text |
| Executive education item | `li` in the sixth section | 6 | text |
| Course item | `li` in the seventh section | 7 | text |
| Languages line | `p.small.gap` | 1 | text |

The counts describe the current content. They are not limits and no test depends on them.

### 1.2 Header

| Field | Element | Type | Value |
| --- | --- | --- | --- |
| Name | `h1` | text | `Amos Bunde` |
| Role line | `div.role` | text | `Research Scientist · Empirical AI Research and Measurement` |
| Contact line | `div.contact` | text with 4 links | `Nairobi, Kenya · iam-amos.io · linkedin.com/in/amos-bunde · github.com/AmosBunde · ORCID 0009-0003-3419-5715` |
| Website link | `div.contact > a` | URL | `https://iam-amos.io` |
| LinkedIn link | `div.contact > a` | URL | `https://linkedin.com/in/amos-bunde` |
| GitHub link | `div.contact > a` | URL | `https://github.com/AmosBunde` |
| ORCID link | `div.contact > a` | URL | `https://orcid.org/0009-0003-3419-5715` |

Fields that must not exist anywhere in the document: email address, phone number, relocation or
job-seeking line.

### 1.3 Job

| Field | Element | Type | Required |
| --- | --- | --- | --- |
| Organisation | `.jh > .org` | text | yes |
| Dates | `.jh > .when` | text | yes |
| Title | `.jt > .title` | text | yes |
| Place | `.jt > .where` | text | yes |
| Note | `.note` | text | no |
| Group heading | `.sub` | text | no |
| Bullet | `ul > li` | text | at least one |

Fixed values for the job whose organisation is "Aga Khan University" (AC-19): title
"Manager, Data Infrastructure, AIOps and Cloud Engineering", dates "Sep 2022 – Oct 2026".

### 1.4 Stylesheet (`source/resume.css`)

One file. Holds the `@page` rule (A4, margins 10 mm, 12 mm, 9 mm), four colour variables on
`:root`, and the class rules the HTML uses.

### 1.5 Published document (the PDF)

| Property | Type | Constraint |
| --- | --- | --- |
| Path | string | fixed, repository root |
| Pages | integer | 1 or 2 |
| Page size | points | 595.28 x 841.89, within 1 pt |
| Text | string | the source's text blocks and nothing else |
| Link targets | set of URLs | the four header targets only |
| Title metadata | string | the source's `<title>` |

## 2. Relations

- The HTML refers to the stylesheet by the relative path `resume.css`; both live in `source/`.
- The PDF is derived from the HTML and the stylesheet by `scripts/build-pdf.sh`. The relation is
  checked in both directions by AC-9 (source in PDF) and AC-14 (nothing extra in PDF).
- `README.md` refers to the PDF by its relative path (AC-16) and to the script and the source
  folder in its rebuild line (AC-17).
- The owner's profile README, outside this repository, refers to the PDF by URL. That is why the
  path is fixed.

## 3. Indexes

Not applicable: there is no database and nothing is queried.

## 4. Migrations

There is no schema to migrate. The one-time data change is:

1. Add `source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html` and
   `source/resume.css`.
2. Add `scripts/build-pdf.sh`.
3. Replace the PDF at the same path with the render of the new source.
4. Add the rebuild line to `README.md`.

Rollback is a revert of the commits that made the change. A rollback would publish the private
details again at the tip of `main`, so it should not be used; fix forward instead.

Not migrated: git history. Earlier revisions of the PDF keep their content. See `01-prd.md`,
"Known limits and owner decisions".
