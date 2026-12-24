"""The reference fixture: values derived at run time from the PDF at the reference commit.

TRD 4.3 (derived address and phone forms) and 4.4 (the removed clinical item). The reference PDF
and its text live only under pytest's tmp_path and in memory. Nothing derived here is printed,
used as a test id or parameter, or put in a skip reason.
"""

from __future__ import annotations

import re

import pytest

from acceptance_support import (
    DERIVE_PHONE_RE,
    EMAIL_RE,
    PDF_NAME,
    REFERENCE_COMMIT,
    SOURCE_HTML,
    Reference,
    git,
    normalise,
    parse_source_text,
    pdf_text_of,
    without_orcid,
)


@pytest.fixture(scope="session")
def reference(tmp_path_factory) -> Reference:
    if git("cat-file", "-e", f"{REFERENCE_COMMIT}^{{commit}}").returncode != 0:
        return Reference(absent=True)
    shown = git("show", f"{REFERENCE_COMMIT}:{PDF_NAME}")
    if shown.returncode != 0:
        return Reference(error=f"git show exited with status {shown.returncode} "
                               "reading the reference PDF")
    path = tmp_path_factory.mktemp("reference") / "reference.pdf"
    path.write_bytes(shown.stdout)
    text = pdf_text_of(path)

    # Step 2: the header ends before the first section heading of the source.
    if not SOURCE_HTML.is_file():
        return Reference(error=f"the source is missing (source/{SOURCE_HTML.name}), so the "
                               "reference header cannot be delimited")
    parser = parse_source_text(SOURCE_HTML.read_text(encoding="utf-8"))
    body_blocks = [t for t, in_header in parser.blocks if not in_header]
    if not body_blocks:
        return Reference(error="the source has no text block outside <header>")
    heading = normalise(body_blocks[0])
    lines = text.splitlines()
    cut = next((i for i, ln in enumerate(lines) if normalise(ln) == heading), None)
    if cut is None:
        return Reference(error="the source's first section heading is not a line of the "
                               "reference PDF text")
    header = "\n".join(lines[:cut])
    body = normalise("\n".join(lines[cut:]))

    # Step 3: the address.
    emails = sorted(set(EMAIL_RE.findall(header)))
    if len(emails) != 1:
        return Reference(error=f"expected 1 distinct email match in the reference header, "
                               f"found {len(emails)}")
    address = emails[0].casefold()
    local, domain = address.split("@", 1)

    # Step 4: the number.
    phones = sorted(set(DERIVE_PHONE_RE.findall(without_orcid(header))))
    if len(phones) != 1:
        return Reference(error=f"expected 1 distinct phone match in the reference header, "
                               f"found {len(phones)}")
    squeezed = re.sub(r"[ -]", "", phones[0])
    phone_forms = tuple(dict.fromkeys([squeezed, squeezed.lstrip("+"), squeezed[-9:]]))

    # TRD 4.3 step 3: the part before "@" is searched only bound to the sign after it ("@" or
    # "%40"), never on its own, because the fixed file name shares a prefix with it.
    address_forms = (address, domain, local + "@", local + "%40")
    return Reference(body=body, address_forms=address_forms, phone_forms=phone_forms)

