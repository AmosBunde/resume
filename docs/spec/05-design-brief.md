# 05. Design brief

One surface: a two-page A4 document. It is designed for print and for reading as a PDF on screen.
The design is the existing one. The header is the only part that changes.

## 1. Page

- A4 portrait. Margins: 10 mm top, 12 mm left and right, 9 mm bottom.
- At most two pages. With the current content the document fills page one and most of page two.
- No running header, no footer, no page numbers, no date stamp (`--no-pdf-header-footer`).
- Type: Lato, falling back to Liberation Sans, then the generic sans-serif. Body 8.5 pt, line
  height 1.3.
- Colour: ink `#16202c`, muted `#4f5b69`, accent `#0f5d6b`, rule `#d5dde3`, on white.

## 2. Header

### Content

Three lines, in this order, left-aligned:

1. `Amos Bunde`
2. `Research Scientist · Empirical AI Research and Measurement`
3. `Nairobi, Kenya · iam-amos.io · linkedin.com/in/amos-bunde · github.com/AmosBunde · ORCID 0009-0003-3419-5715`

The separator is a middle dot (U+00B7) with one space on each side. Line 3 has four links:
`iam-amos.io` to `https://iam-amos.io`, `linkedin.com/in/amos-bunde` to
`https://linkedin.com/in/amos-bunde`, `github.com/AmosBunde` to `https://github.com/AmosBunde`, and
`ORCID 0009-0003-3419-5715` to `https://orcid.org/0009-0003-3419-5715` (the same text and target as
in the header before this change). `Nairobi, Kenya` is plain text.

The header carries nothing else: no email address, no phone number, no relocation or availability
wording.

### Structure

```html
<header>
  <h1>Amos Bunde</h1>
  <div class="role">Research Scientist · Empirical AI Research and Measurement</div>
  <div class="contact">Nairobi, Kenya · <a href="https://iam-amos.io">iam-amos.io</a> · <a href="https://linkedin.com/in/amos-bunde">linkedin.com/in/amos-bunde</a> · <a href="https://github.com/AmosBunde">github.com/AmosBunde</a> · <a href="https://orcid.org/0009-0003-3419-5715">ORCID 0009-0003-3419-5715</a></div>
</header>
```

### Layout

Before this change the header was a two-column row: name and role on the left, four short contact
lines on the right. The single contact line is about 160 mm wide at 8.2 pt and the role line about
110 mm at 10.2 pt, against 186 mm of usable width, so they cannot share a row. On its own row the
contact line fits without wrapping. The header becomes a
plain stacked block:

- `header`: `border-bottom: 2px solid var(--accent); padding-bottom: 6px;` (the `display: flex`,
  `justify-content` and `align-items` declarations are removed).
- `h1`: unchanged (21 pt, weight 900).
- `.role`: unchanged (10.2 pt, weight 700, accent colour, 3 px above).
- `.contact`: `font-size: 8.2pt; color: var(--muted); line-height: 1.45; margin-top: 2px;` (the
  `white-space: nowrap` and `text-align: right` declarations are removed).
- `.contact b`: removed; the line has no bold text.
- Links keep the document-wide rule: inherited colour, no underline.

The stacked header is about as tall as the old one (three lines against four contact lines), so the
rest of the document keeps its position and the page count stays at two.

## 3. Body

Unchanged, in this order: Summary; Technical skills (two-column definition list, 128 px label
column); Research; Experience; an "Earlier" line; Education; Executive and professional education;
Courses and certifications; a Languages line. Section headings are 8.4 pt capitals with 1.4 px
letter spacing in the accent colour over a thin rule. Blocks marked `.keep` do not break across
pages.

Two content points to verify in the body, both under Aga Khan University. The role title reads
"Manager, Data Infrastructure, AIOps and Cloud Engineering", beside the dates "Sep 2022 – Oct 2026";
it is shorter than the title it replaces, so the line still fits and the layout does not move. The
last bullet of "Model evaluation and investigation" begins "Identified and resolved a critical
clinical AI safety defect and strengthened release controls" and says nothing about how the defect
arose.

## 4. States

A printed document has one state. The cases that matter:

| Case | Expected |
| --- | --- |
| Rendered with Lato installed | Two pages, as designed |
| Rendered without Lato | Liberation Sans is used; if the text runs to a third page the build script refuses the result |
| Opened in a PDF viewer | The four entries after the city in the contact line are clickable; nothing else is a link |
| Printed in black and white | All text stays legible; colour carries no meaning on its own |
| Text copied or searched | Reading order follows the visual order: header, then sections top to bottom |

## 5. README

```markdown
# Amos Bunde — Résumé

- [Research Scientist](Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf): empirical AI research and measurement (December 2026).

Rebuild the PDF from `source/` with `scripts/build-pdf.sh`.

More at [iam-amos.io](https://iam-amos.io).
```

Only the "Rebuild" line is new.

## 6. Accessibility

- The source declares `lang="en"` and a `<title>`; the PDF carries the title in its metadata.
- Headings are real elements: one `h1`, then `h2` for each section. Lists are `ul`/`li` and `dl`.
  The renderer writes a tagged PDF from this structure; `pdfinfo` must report `Tagged: yes`. This is
  checked by hand at delivery (task 6), not by an acceptance criterion.
- Contrast on white: ink 16.4:1, muted 6.9:1, accent 7.5:1. All exceed 4.5:1, the WCAG 2 AA level
  for body text. The contact line uses the muted colour and meets it.
- Link text is the visible address itself, so each link's purpose is clear out of context and
  survives printing.
- Text is real text, not an image: it can be selected, searched and read aloud. AC-9 depends on
  this and so guards it.
- The smallest type is 8 pt (repository addresses under Research). This is unchanged from the
  current document and is a known compromise for fitting two pages.
