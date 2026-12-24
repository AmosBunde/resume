"""Flow 2 of docs/spec/02-app-flow.md: the owner rebuilds the PDF with scripts/build-pdf.sh.

These tests belong to AC-18 (the build script). They do not need the real renderer: each copies
the build script into a scratch repository layout and points `CHROME_HEADLESS_SHELL` at a stand-in
program, so the success path and the failure paths of the flow can be checked in continuous
integration. The committed PDF is never touched.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from acceptance_support import BUILD_SCRIPT, HTML_NAME, PDF, PDF_NAME, require_tool

A4 = (595.28, 841.89)
LETTER = (612.0, 792.0)

FAKE_RENDERER = """#!/bin/sh
# Stand-in for chrome-headless-shell: records its arguments, optionally copies a prepared PDF
# to the --print-to-pdf target, and exits with the requested status.
out=""
for a in "$@"; do
  case "$a" in --print-to-pdf=*) out="${a#--print-to-pdf=}" ;; esac
done
: > "$FAKE_ARGS_LOG"
for a in "$@"; do printf '%s\\n' "$a" >> "$FAKE_ARGS_LOG"; done
if [ -n "${FAKE_PDF:-}" ] && [ -n "$out" ]; then cp "$FAKE_PDF" "$out"; fi
echo "stand-in renderer output"
exit "${FAKE_STATUS:-0}"
"""


def make_pdf(path: Path, pages: int, size: tuple[float, float]) -> None:
    """Write a minimal valid PDF with blank pages of the given size."""
    w, h = size
    objs = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + i} 0 R" for i in range(pages))
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {pages} >>")
    for _ in range(pages):
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("ascii")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii")
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode("ascii")
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(bytes(out))


@pytest.fixture
def scratch(tmp_path: Path):
    """A scratch repository layout holding a copy of the build script, the source and the PDF."""
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True)
    (root / "source").mkdir()
    script = root / "scripts" / "build-pdf.sh"
    if BUILD_SCRIPT.is_file():
        shutil.copy2(BUILD_SCRIPT, script)
        script.chmod(0o755)
    (root / "source" / HTML_NAME).write_text(
        "<!doctype html><html><head><link rel=\"stylesheet\" href=\"resume.css\"></head>"
        "<body><p>scratch</p></body></html>\n", encoding="utf-8")
    (root / "source" / "resume.css").write_text("body { margin: 0; }\n", encoding="utf-8")
    shutil.copy2(PDF, root / PDF_NAME)
    tools = tmp_path / "tools"
    tools.mkdir()
    renderer = tools / "chrome-headless-shell"
    renderer.write_text(FAKE_RENDERER, encoding="utf-8")
    renderer.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    return {
        "root": root,
        "script": script,
        "renderer": renderer,
        "home": home,
        "cwd": elsewhere,
        "args_log": tmp_path / "args.log",
        "tmp": tmp_path,
        "before": (root / PDF_NAME).read_bytes(),
        "listing": sorted(p.name for p in root.iterdir()),  # scripts, source and the PDF
    }


def run_build(s: dict, *, renderer: bool = True, fake_pdf: Path | None = None,
              status: int = 0, renderer_path: str | None = None) -> subprocess.CompletedProcess:
    if not s["script"].is_file():
        pytest.fail("AC-18: scripts/build-pdf.sh is missing, so Flow 2 cannot run", pytrace=False)
    env = {k: v for k, v in os.environ.items() if k != "CHROME_HEADLESS_SHELL"}
    env["HOME"] = str(s["home"])
    env["FAKE_ARGS_LOG"] = str(s["args_log"])
    env["FAKE_STATUS"] = str(status)
    if fake_pdf is not None:
        env["FAKE_PDF"] = str(fake_pdf)
    if renderer_path is not None:
        env["CHROME_HEADLESS_SHELL"] = renderer_path
    elif renderer:
        env["CHROME_HEADLESS_SHELL"] = str(s["renderer"])
    return subprocess.run(["bash", str(s["script"])], cwd=s["cwd"], env=env,
                          capture_output=True, text=True, timeout=120)


def untouched_problems(s: dict, res: subprocess.CompletedProcess) -> list[str]:
    problems = []
    if res.returncode != 1:
        problems.append(f"exit status {res.returncode}, expected 1")
    if (s["root"] / PDF_NAME).read_bytes() != s["before"]:
        problems.append("the existing PDF was changed")
    listing = sorted(p.name for p in s["root"].iterdir())
    if listing != s["listing"]:
        extra = sorted(set(listing) - set(s["listing"]))
        problems.append(f"files left in the repository root: {extra}")
    return problems


def _report(problems: list[str], what: str) -> None:
    if problems:
        pytest.fail(f"{what}:\n  " + "\n  ".join(problems), pytrace=False)


def test_ac18_flow2_build_renders_source_and_replaces_pdf(scratch):
    require_tool("pdfinfo")
    good = scratch["tmp"] / "good.pdf"
    make_pdf(good, 2, A4)
    res = run_build(scratch, fake_pdf=good)
    problems = []
    if res.returncode != 0:
        problems.append(f"exit status {res.returncode}, expected 0")
    if (scratch["root"] / PDF_NAME).read_bytes() != good.read_bytes():
        problems.append("the PDF was not replaced by the rendered file")
    leftovers = sorted(set(p.name for p in scratch["root"].iterdir()) - set(scratch["listing"]))
    if leftovers:
        problems.append(f"files left in the repository root: {leftovers}")
    args = (scratch["args_log"].read_text(encoding="utf-8").splitlines()
            if scratch["args_log"].exists() else [])
    if not args:
        problems.append("the renderer named in CHROME_HEADLESS_SHELL was not run")
    for flag in ("--headless", "--no-pdf-header-footer"):
        if args and flag not in args:
            problems.append(f"the renderer was not given {flag}")
    outs = [a.split("=", 1)[1] for a in args if a.startswith("--print-to-pdf=")]
    if args and (len(outs) != 1 or Path(outs[0]).parent.resolve() != scratch["root"].resolve()):
        problems.append("the renderer was not given one --print-to-pdf=<file> in the repository root")
    source_url = "file://" + str((scratch["root"] / "source" / HTML_NAME).resolve())
    if args and source_url not in args:
        problems.append("the renderer was not given file://<absolute source path>")
    if PDF_NAME not in res.stdout + res.stderr:
        problems.append("the script did not print the path of the PDF")
    _report(problems, "Flow 2 success path (run from another directory)")


def test_ac18_no_renderer_at_the_named_path_prints_that_path(scratch):
    # AC-18 (a): CHROME_HEADLESS_SHELL names a path that does not exist.
    missing = str(scratch["tmp"] / "no-such-dir" / "chrome-headless-shell")
    res = run_build(scratch, renderer_path=missing)
    out = res.stdout + res.stderr
    problems = ["AC-18: " + p for p in untouched_problems(scratch, res)]
    if "CHROME_HEADLESS_SHELL" not in out:
        problems.append("AC-18: the output does not name CHROME_HEADLESS_SHELL")
    if missing not in out:
        problems.append("AC-18: the output does not contain the CHROME_HEADLESS_SHELL path it "
                        "looked at")
    _report(problems, "AC-18 (a): no renderer at the named path")


def test_ac18_no_renderer_in_the_cache_prints_the_cache_path(scratch):
    # AC-18 (b): CHROME_HEADLESS_SHELL unset and HOME an empty directory.
    res = run_build(scratch, renderer=False)
    out = res.stdout + res.stderr
    expected = f"{scratch['home']}/.cache/puppeteer/chrome-headless-shell"
    problems = ["AC-18: " + p for p in untouched_problems(scratch, res)]
    if "CHROME_HEADLESS_SHELL" not in out:
        problems.append("AC-18: the output does not name CHROME_HEADLESS_SHELL")
    if expected not in out:
        problems.append("AC-18: the output does not contain <HOME>/.cache/puppeteer/"
                        "chrome-headless-shell with HOME expanded")
    _report(problems, "AC-18 (b): no renderer in the Puppeteer cache")


def test_ac18_flow2_renderer_fails_leaves_pdf_untouched(scratch):
    res = run_build(scratch, status=1)
    problems = untouched_problems(scratch, res)
    if "stand-in renderer output" not in res.stdout + res.stderr:
        problems.append("the script did not print the renderer's output")
    _report(problems, "Flow 2 failure path: the renderer fails")


def test_ac18_flow2_renderer_writes_no_file_leaves_pdf_untouched(scratch):
    res = run_build(scratch, status=0)
    _report(untouched_problems(scratch, res), "Flow 2 failure path: the renderer writes no file")


def test_ac18_flow2_more_than_two_pages_rejected(scratch):
    require_tool("pdfinfo")
    long_pdf = scratch["tmp"] / "three.pdf"
    make_pdf(long_pdf, 3, A4)
    res = run_build(scratch, fake_pdf=long_pdf)
    _report(untouched_problems(scratch, res), "Flow 2 failure path: more than two pages")


def test_ac18_flow2_not_a4_rejected(scratch):
    require_tool("pdfinfo")
    letter = scratch["tmp"] / "letter.pdf"
    make_pdf(letter, 2, LETTER)
    res = run_build(scratch, fake_pdf=letter)
    _report(untouched_problems(scratch, res), "Flow 2 failure path: not A4")
