# -*- coding: utf-8 -*-
"""Focus the game window (AttachThreadInput trick) and optionally send keys."""
import ctypes, ctypes.wintypes as wt, time, sys

u = ctypes.windll.user32
k = ctypes.windll.kernel32

def find_game():
    hwnd = []
    CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        n = u.GetWindowTextLengthW(h)
        b = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(h, b, n + 1)
        if b.value == 'Deep6':
            hwnd.append(h)
        return True
    u.EnumWindows(CB(cb), 0)
    return hwnd[0] if hwnd else None

h = find_game()
if not h:
    print('no window'); sys.exit(1)
u.ShowWindow(h, 9)
fg = u.GetForegroundWindow()
tfg = u.GetWindowThreadProcessId(fg, None)
tme = k.GetCurrentThreadId()
u.AttachThreadInput(tme, tfg, True)
u.BringWindowToTop(h)
u.SetForegroundWindow(h)
u.SetFocus(h)
u.AttachThreadInput(tme, tfg, False)
time.sleep(0.5)
print('foreground ok:', u.GetForegroundWindow() == h)

def key(vk, down):
    u.keybd_event(vk, 0, 0 if down else 2, 0)

cmd = sys.argv[1] if len(sys.argv) > 1 else ''
if cmd == 'w':
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    key(0x57, True); time.sleep(secs); key(0x57, False)
    print('walked', secs)
elif cmd == 'key':
    vk = int(sys.argv[2], 16)
    key(vk, True); time.sleep(0.12); key(vk, False)
    print('key', hex(vk))
