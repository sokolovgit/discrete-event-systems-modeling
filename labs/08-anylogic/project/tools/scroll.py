"""Прокрутка в точці X Y на DY DX пікселів (додатні – вгору / вліво)."""

import sys
import time

import Quartz
from guard import require

require()
x, y, dy, dx = (
    float(sys.argv[1]),
    float(sys.argv[2]),
    int(sys.argv[3]),
    int(sys.argv[4]) if len(sys.argv) > 4 else 0,
)
Quartz.CGEventPost(
    Quartz.kCGHIDEventTap,
    Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventMouseMoved, (x, y), 0),
)
time.sleep(0.2)
e = Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitPixel, 2, dy, dx)
Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)
