"""Capture only the process-owned lab window. No desktop-wide input or recording."""
import ctypes as c
from ctypes import wintypes as w
import struct
import time
import cv2
import numpy as np

u = c.windll.user32
g = c.windll.gdi32
callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


def owner(hwnd):
    pid = w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(hwnd), c.byref(pid))
    return pid.value


def dialog(pid, action, file):
    def find(hwnd, found):
        buf = c.create_unicode_buffer(128)
        u.GetClassNameW(w.HWND(hwnd), buf, 128)
        if u.IsWindowVisible(w.HWND(hwnd)) and owner(hwnd) == pid and buf.value == '#32770':
            found.append(hwnd)
        return True
    found = []
    for _ in range(60):
        u.EnumWindows(callback(lambda h, _: find(h, found)), 0)
        if found:
            break
        time.sleep(.1)
    assert len(found) == 1
    hwnd = w.HWND(found[0])
    time.sleep(.5)
    if action == 'select':
        # Standard file dialog file-name combo, never a global key sequence.
        combo = u.GetDlgItem(hwnd, 1148)
        assert combo
        edit = u.FindWindowExW(w.HWND(combo), None, 'ComboBox', None) or combo
        field = u.FindWindowExW(w.HWND(edit), None, 'Edit', None)
        assert field and owner(field) == pid
        assert u.SendMessageW(w.HWND(field), 12, 0, str(file))
    assert owner(hwnd.value) == pid
    u.PostMessageW(hwnd, 0x111, 1 if action == 'select' else 2, 0)


def frame(handle, pid):
    assert owner(handle) == pid
    hwnd = w.HWND(handle)
    rect = w.RECT()
    assert u.GetWindowRect(hwnd, c.byref(rect))
    x, y = rect.right - rect.left, rect.bottom - rect.top
    assert 100 < x < 4096 and 100 < y < 4096
    dc = u.GetWindowDC(hwnd)
    mem = g.CreateCompatibleDC(dc)
    bmp = g.CreateCompatibleBitmap(dc, x, y)
    old = g.SelectObject(mem, bmp)
    try:
        assert u.PrintWindow(hwnd, mem, 2)
        g.SelectObject(mem, old)
        header = struct.pack('<IiiHHIIiiII', 40, x, -y, 1, 32, 0, 0, 0, 0, 0, 0)
        pixels = np.zeros((y, x, 4), dtype=np.uint8)
        assert g.GetDIBits(mem, bmp, 0, y, c.c_void_p(pixels.ctypes.data), header, 0)
        return pixels[:, :, :3].copy()
    finally:
        g.DeleteObject(bmp)
        g.DeleteDC(mem)
        u.ReleaseDC(hwnd, dc)


def capture(handle, pid, out):
    image = frame(handle, pid)
    assert image.std() > 5
    assert cv2.imwrite(str(out / 'native.png'), image)


def movie(handle, pid, out):
    """Time-sampled 33 s native HWND recording. Never read a screen DC."""
    first = frame(handle, pid)
    assert first.std() > 5
    path = out / 'walkthrough.avi'
    size = first.shape[1], first.shape[0]
    video = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 4, size)
    assert video.isOpened()
    try:
        start = time.monotonic()
        for i in range(132):
            time.sleep(max(0, start + i/4 - time.monotonic()))
            video.write(frame(handle, pid))
    except Exception:
        video.release()
        path.unlink(missing_ok=True)
        return
    finally:
        video.release()
