"""Клік лівою кнопкою в точці екрана (x y у точках).

uv run --with pyobjc-framework-Quartz python tools/click.py X Y
"""

import sys
import time

import Quartz
from guard import require

require()
x, y = float(sys.argv[1]), float(sys.argv[2])


def post(t):
    e = Quartz.CGEventCreateMouseEvent(None, t, (x, y), Quartz.kCGMouseButtonLeft)
    Quartz.CGEventSetIntegerValueField(e, Quartz.kCGMouseEventClickState, 1)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)


post(Quartz.kCGEventMouseMoved)
time.sleep(0.4)
post(Quartz.kCGEventLeftMouseDown)
time.sleep(0.2)
post(Quartz.kCGEventLeftMouseUp)
