#!/usr/bin/env bash
# Build the arXiv submission bundle paper/arxiv_bundle.tar.gz and test-compile it from an empty directory
# (pdflatex only, using the shipped .bbl -- as arXiv does).
set -euo pipefail
cd "$(dirname "$0")"
./build.sh >/dev/null
B=$(mktemp -d); T=$(mktemp -d)
mkdir -p "$B/figures" "$B/generated"
cp main.tex main.bbl "$B/"
for f in $(grep -o 'figures/[A-Za-z0-9_]*\.pdf' main.tex | sort -u); do cp "$f" "$B/figures/"; done
for f in $(grep -o 'generated/[A-Za-z0-9_]*\.tex' main.tex | sort -u); do cp "$f" "$B/generated/"; done
if grep -nE '(/home/|/tmp/|[A-Z]:\\)' -r "$B"; then echo "absolute path found"; exit 1; fi
rm -f arxiv_bundle.tar.gz; tar -C "$B" -czf arxiv_bundle.tar.gz .
tar -C "$T" -xzf arxiv_bundle.tar.gz
(cd "$T" && pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null && pdflatex -interaction=nonstopmode -halt-on-error main.tex > log.txt)
grep -E "^!|undefined|Citation .* undefined|File .* not found" "$T/log.txt" && { echo "bundle build has problems"; exit 1; } || true
echo "bundle OK: $(tar -tzf arxiv_bundle.tar.gz | grep -v '/$' | wc -l) files, $(du -h arxiv_bundle.tar.gz | cut -f1), $(pdfinfo "$T/main.pdf" | grep Pages)"
tar -tzf arxiv_bundle.tar.gz | grep -v '/$'
rm -rf "$B" "$T"
