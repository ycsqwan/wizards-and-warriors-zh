# -*- coding: utf-8 -*-
import ctypes, time, sys
u = ctypes.windll.user32
u.SetCursorPos(int(sys.argv[1]), int(sys.argv[2]))
time.sleep(0.3)
u.mouse_event(2, 0, 0, 0, 0)
time.sleep(0.1)
u.mouse_event(4, 0, 0, 0, 0)
time.sleep(1.2)
print('clicked', sys.argv[1], sys.argv[2])
