#!/usr/bin/env bash
# Render the résumé PDF from source/ with chrome-headless-shell.
# Usage: scripts/build-pdf.sh   (no arguments)
# Set CHROME_HEADLESS_SHELL to the renderer's path to override the Puppeteer cache lookup.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
html="$root/source/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.html"
pdf="$root/Amos_Bunde_Resume_ReciprocalResearch_ResearchScientist.pdf"

if [ ! -f "$html" ]; then
  echo "error: source not found: $html" >&2
  exit 1
fi

if [ -n "${CHROME_HEADLESS_SHELL:-}" ]; then
  renderer="$CHROME_HEADLESS_SHELL"
  looked="$CHROME_HEADLESS_SHELL"
else
  pattern="${HOME:-}/.cache/puppeteer/chrome-headless-shell/*/chrome-headless-shell-linux64/chrome-headless-shell"
  renderer="$(compgen -G "$pattern" | sort -V | tail -n 1 || true)"
  looked="$pattern"
fi
if [ -z "$renderer" ] || [ ! -f "$renderer" ] || [ ! -x "$renderer" ]; then
  {
    echo "error: chrome-headless-shell not found. Looked at:"
    printf '%s\n' "$looked"
    echo "Set CHROME_HEADLESS_SHELL to the renderer's path, for example:"
    echo "  CHROME_HEADLESS_SHELL=/path/to/chrome-headless-shell scripts/build-pdf.sh"
  } >&2
  exit 1
fi

tmp="$(mktemp "$root/.build-pdf.XXXXXX")"
trap 'rm -f "$tmp"' EXIT

if ! "$renderer" --headless --no-pdf-header-footer --print-to-pdf="$tmp" "file://$html"; then
  echo "error: the renderer failed; $pdf left unchanged" >&2
  exit 1
fi
if [ ! -s "$tmp" ]; then
  echo "error: the renderer wrote no output; $pdf left unchanged" >&2
  exit 1
fi

summary="size unchecked"
if command -v pdfinfo >/dev/null 2>&1; then
  if ! info="$(pdfinfo "$tmp" 2>/dev/null)"; then
    echo "error: pdfinfo could not read the output; $pdf left unchanged" >&2
    exit 1
  fi
  pages="$(printf '%s\n' "$info" | awk '/^Pages:/ { print $2 }')"
  if [ "$pages" != "1" ] && [ "$pages" != "2" ]; then
    echo "error: the output has ${pages:-an unknown number of} pages, expected 1 or 2; $pdf left unchanged" >&2
    exit 1
  fi
  if ! sizes="$(pdfinfo -f 1 -l "$pages" "$tmp" 2>/dev/null)"; then
    echo "error: pdfinfo could not read the page sizes; $pdf left unchanged" >&2
    exit 1
  fi
  if ! printf '%s\n' "$sizes" | awk -v n="$pages" '
      /^Page +[0-9]+ size:/ {
        seen++
        w = $4; h = $6
        if (w < 594.28 || w > 596.28 || h < 840.89 || h > 842.89) bad++
      }
      END { exit (seen == n && bad == 0) ? 0 : 1 }'; then
    echo "error: not every page is A4 (595.28 x 841.89 pt); $pdf left unchanged" >&2
    exit 1
  fi
  summary="$pages pages, A4"
else
  echo "warning: pdfinfo not found; page count and size not checked" >&2
  summary="pages and size unchecked"
fi

chmod 644 "$tmp"
mv -f "$tmp" "$pdf"
trap - EXIT
echo "$pdf: $summary"
