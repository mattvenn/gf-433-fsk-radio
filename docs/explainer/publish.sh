#!/bin/sh
# Copy the built explainer into the Zero to ASIC Course website, where it is served at
# https://zerotoasiccourse.com/fsk-radio/ (static/fsk-radio/ in the Hugo site): the page, its social-preview image and the
# opening page's 3D animation (the page loads it as explainer/gf433_spin.mp4, beside itself).
# Then deploy the website as usual (its build.sh: hugo, then rsync to the server).
#   docs/explainer/publish.sh [path to zero-to-asic-www]     default: ../zero-to-asic-www next to this repo
set -e
here=$(cd "$(dirname "$0")" && pwd)
www=${1:-$here/../../../zero-to-asic-www}
[ -f "$www/config.toml" ] || { echo "no Hugo site at $www (pass its path)"; exit 1; }
mkdir -p "$www/static/fsk-radio/explainer"
cp "$here/../explainer.html" "$www/static/fsk-radio/index.html"
cp "$here/og-image.png" "$www/static/fsk-radio/og-image.png"
cp "$here/gf433_spin.mp4" "$www/static/fsk-radio/explainer/gf433_spin.mp4"
echo "copied to $www/static/fsk-radio/ ($(git -C "$here" log -1 --format='%h %s' -- ../explainer.html | cut -c1-70))"
echo "next: commit there, then run its build.sh to deploy"
