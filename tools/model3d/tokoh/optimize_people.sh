#!/bin/bash
# optimize_people.sh masuk.glb keluar-lod0.glb keluar-lod1.glb
set -e
in="$1"; o0="$2"; o1="$3"; t=$(mktemp -d)
gltf-transform dedup "$in" "$t/a.glb" >/dev/null
gltf-transform resize "$t/a.glb" "$t/b.glb" --width 1024 --height 1024 >/dev/null
gltf-transform webp "$t/b.glb" "$t/c.glb" --quality 82 >/dev/null
gltf-transform quantize "$t/c.glb" "$t/d.glb" --quantize-position 14 --quantize-normal 8 --quantize-texcoord 12 --quantize-weight 8 >/dev/null
gltf-transform meshopt "$t/d.glb" "$o0" --level medium >/dev/null
# LOD1: geometri disederhanakan, tekstur kecil
gltf-transform weld "$t/a.glb" "$t/e.glb" >/dev/null
gltf-transform simplify "$t/e.glb" "$t/f.glb" --ratio 0.12 --error 0.004 >/dev/null
gltf-transform resize "$t/f.glb" "$t/g.glb" --width 256 --height 256 >/dev/null
gltf-transform webp "$t/g.glb" "$t/h.glb" --quality 75 >/dev/null
gltf-transform quantize "$t/h.glb" "$t/i.glb" --quantize-position 14 --quantize-normal 8 --quantize-texcoord 12 --quantize-weight 8 >/dev/null
gltf-transform meshopt "$t/i.glb" "$o1" --level medium >/dev/null
rm -rf "$t"
