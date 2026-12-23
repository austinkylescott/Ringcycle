#!/bin/sh
# Competing constructions under one camera, pose and light. Run one at a time: builds share blender/textures.
# usage: BLENDER=... PYTHON=... sh blender/fit/prototypes.sh   (from the package folder)
set -e; out=validation/prototypes; tmp=${PROTO_TMP:-validation/prototypes/tmp}; mkdir -p $out validation/comparisons/pass
one() { n=$1; shift; env "$@" "$BLENDER" -b -P blender/build.py -- --study "$tmp/$n" --quick >/dev/null 2>&1; cp "$tmp/$n/concept.png" "$out/$n.png"; }
"$BLENDER" -b -P blender/fit/baseline.py -- validation/comparisons/pass >/dev/null 2>&1; cp validation/comparisons/pass/v10-matched.png $out/v10-refined.png
one recess CUB_MOUTH=recess; one ledge CUB_KNUCKLE=-.05; one flat "CUB_CREASE=all=0"; one smooth "CUB_CREASE=all=180"; one split "CUB_CREASE=muzzle=80"; one selected CUB_MOUTH=paint
