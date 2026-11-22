"""Вікна AnyLogic і моделі на екрані: номер, власник, заголовок, розмір (для screencapture -l)."""

import sys

import Quartz

name = sys.argv[1] if len(sys.argv) > 1 else ""
for w in Quartz.CGWindowListCopyWindowInfo(
    Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID
):
    o = w.get("kCGWindowOwnerName", "")
    n = w.get("kCGWindowName", "") or ""
    b = w["kCGWindowBounds"]
    if o in ("AnyLogic", "Chromium", "AnyLogic Model") and b["Height"] > 60 and name in n:
        print(w["kCGWindowNumber"], o, repr(n), int(b["Width"]), int(b["Height"]))
