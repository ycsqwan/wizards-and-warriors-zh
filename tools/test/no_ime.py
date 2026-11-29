# -*- coding: utf-8 -*-
"""Detach IME from the game window so keystrokes don't open candidate windows."""
import ctypes, ctypes.wintypes as wt, sys, time
u = ctypes.windll.user32
imm = ctypes.windll.imm32

def find_game():
    out = []
    CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        n = u.GetWindowTextLengthW(h)
        b = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(h, b, n + 1)
        if b.value == 'Deep6':
            out.append(h)
        return True
    u.EnumWindows(CB(cb), 0)
    return out[0] if out else None

h = find_game()
if not h:
    print('no window'); sys.exit(1)
old = imm.ImmAssociateContext(h, None)
print('ime context detached, old =', old)
# also set the keyboard layout of the window to en-US if present
hwnd_fg = u.GetForegroundWindow()
print('fg is game:', hwnd_fg == h)
