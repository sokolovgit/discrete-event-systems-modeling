"""Клік правою кнопкою (контекстне меню): той самий виклик, що й click.py."""

import sys
import time

import Quartz
from guard import require

require()
x, y = float(sys.argv[1]), float(sys.argv[2])


def post(t, b=Quartz.kCGMouseButtonRight):
    e = Quartz.CGEventCreateMouseEvent(None, t, (x, y), b)
    Quartz.CGEventSetIntegerValueField(e, Quartz.kCGMouseEventClickState, 1)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)


post(Quartz.kCGEventMouseMoved, Quartz.kCGMouseButtonLeft)
time.sleep(0.3)
post(Quartz.kCGEventRightMouseDown)
time.sleep(0.15)
post(Quartz.kCGEventRightMouseUp)
