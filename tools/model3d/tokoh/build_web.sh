#!/bin/bash
# Bangun semua tokoh, kerbau, dan pedati, lalu optimalkan ke public/model3d/tokoh/.
# Prasyarat: MH_DATA (data MakeHuman dari GitHub) dan MH_SYS (isi makehuman_system_assets_cc0.zip), lihat README.
set -e
cd "$(dirname "$0")"
OUT=${1:-../../../public/model3d/tokoh}
mkdir -p build "$OUT"
python3 -W ignore build_all.py build
python3 -W ignore kerbau.py build/kerbau.glb
python3 -W ignore pedati.py build/pedati.glb
for f in build/*.glb; do
  n=$(basename "$f" .glb)
  if [ "$n" = kerbau ] || [ "$n" = pedati ]; then
    t=$(mktemp -d)
    gltf-transform dedup "$f" "$t/a.glb" >/dev/null
    gltf-transform resize "$t/a.glb" "$t/b.glb" --width 512 --height 512 >/dev/null
    gltf-transform webp "$t/b.glb" "$t/c.glb" --quality 80 >/dev/null
    gltf-transform quantize "$t/c.glb" "$t/d.glb" --quantize-position 14 --quantize-normal 8 --quantize-texcoord 12 --quantize-weight 8 >/dev/null
    gltf-transform meshopt "$t/d.glb" "$OUT/$n.glb" --level medium >/dev/null
    rm -rf "$t"
  else
    ./optimize_people.sh "$f" "$OUT/$n.glb" "$OUT/$n-lod1.glb"
  fi
  echo "$n selesai"
done
