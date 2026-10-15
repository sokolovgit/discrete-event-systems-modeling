#!/usr/bin/env bash
# відкрити PNML у PetriObjModelPaint і зберегти знімок лише вікна редактора
set -euo pipefail
pnml=$(realpath "$1"); out=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
lab=$(dirname "$0")/../../labs/05-petri-formalization/project
pkill -f OpenNet.java || true
(cd "$lab" && just open "$pnml")
sleep 6
pid=$(pgrep -f OpenNet.java | head -1)
wid=$(uv run --quiet --no-project --with pyobjc-framework-Quartz python -I -c "
import sys, Quartz
ws = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, Quartz.kCGNullWindowID)
c = [w for w in ws if w['kCGWindowOwnerPID'] == int(sys.argv[1]) and w.get('kCGWindowLayer') == 0]
print(max(c, key=lambda w: w['kCGWindowBounds']['Width'] * w['kCGWindowBounds']['Height'])['kCGWindowNumber'])
" "$pid")
screencapture -x -o -l "$wid" "$out"
