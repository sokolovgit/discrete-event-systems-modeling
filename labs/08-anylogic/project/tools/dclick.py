"""Подвійний клік (відкрити елемент у дереві, розгорнути редактор)."""

import sys
import time

import Quartz
from guard import require

require()
x, y = float(sys.argv[1]), float(sys.argv[2])


def post(t, n):
    e = Quartz.CGEventCreateMouseEvent(None, t, (x, y), Quartz.kCGMouseButtonLeft)
    Quartz.CGEventSetIntegerValueField(e, Quartz.kCGMouseEventClickState, n)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)


post(Quartz.kCGEventMouseMoved, 1)
time.sleep(0.3)
for n in (1, 2):
    post(Quartz.kCGEventLeftMouseDown, n)
    time.sleep(0.05)
    post(Quartz.kCGEventLeftMouseUp, n)
    time.sleep(0.05)
