#!/bin/bash
# optimize.sh IN.gltf OUT.gltf
set -e
in="$1"; out="$2"; tmp=$(mktemp -d)
gltf-transform weld "$in" "$tmp/a.gltf" >/dev/null 2>&1
gltf-transform dedup "$tmp/a.gltf" "$tmp/b.gltf" >/dev/null 2>&1
if [ -n "$NOINST" ]; then cp "$tmp/b.gltf" "$tmp/c.gltf"; else gltf-transform instance "$tmp/b.gltf" "$tmp/c.gltf" --min 3 >/dev/null 2>&1 || cp "$tmp/b.gltf" "$tmp/c.gltf"; fi
gltf-transform quantize "$tmp/c.gltf" "$tmp/d.gltf" --quantize-position 14 --quantize-normal 8 --quantize-texcoord 12 >/dev/null 2>&1
gltf-transform prune "$tmp/d.gltf" "$tmp/e.gltf" >/dev/null 2>&1
# tulis keluaran: .gltf + .bin dengan nama dasar keluaran; gambar menunjuk ke tex/ bersama
python3 - "$tmp/e.gltf" "$out" <<'PY'
import json, sys, os, shutil
src, out = sys.argv[1], sys.argv[2]
j = json.load(open(src))
d = os.path.dirname(src); od = os.path.dirname(out); base = os.path.splitext(os.path.basename(out))[0]
for b in j.get('buffers', []):
    if 'uri' in b:
        shutil.copy(os.path.join(d, b['uri']), os.path.join(od, base + '.bin')); b['uri'] = base + '.bin'
for im in j.get('images', []):
    if 'uri' in im:
        im['uri'] = 'tex/' + os.path.basename(im['uri'])
json.dump(j, open(out, 'w'), separators=(',', ':'))
PY
rm -rf "$tmp"
