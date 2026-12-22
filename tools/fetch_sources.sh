#!/usr/bin/env bash
# Download every data source used by the build scripts into ./data (verbose on purpose).
set -euo pipefail
mkdir -p data && cd data

echo "== TBCL and TOCFL word lists with levels"
[ -d tocfl ] || git clone --depth 1 --progress https://github.com/ivankra/tocfl.git

echo "== Make Me a Hanzi dictionary (radicals, components, origins)"
curl -L --progress-bar -o mmah.txt https://raw.githubusercontent.com/skishore/makemeahanzi/master/dictionary.txt

echo "== Hanzi Writer stroke data"
mkdir -p hwd && (cd hwd && npm pack hanzi-writer-data@2.0 && tar xzvf hanzi-writer-data-*.tgz | tail -3)

echo "== Python packages"
pip install opencc-python-reimplemented pypinyin cairosvg pillow

ls -la
