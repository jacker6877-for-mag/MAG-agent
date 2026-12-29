"""시험판 창을 바깥에서 조작한다(버리는 용도). 좌표는 시험판 창 안쪽 기준 픽셀."""
import ctypes, sys, time
from ctypes import wintypes
from PIL import ImageGrab
u = ctypes.WinDLL("user32"); ctypes.windll.shcore.SetProcessDpiAwareness(2)
u.FindWindowW.restype = wintypes.HWND
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
VK = dict(ctrl=0x11, alt=0x12, shift=0x10, esc=0x1B, enter=0x0D, delete=0x2E, tab=0x09, f1=0x70, f10=0x79,
          left=0x25, up=0x26, right=0x27, down=0x28, home=0x24, space=0x20)
def host():
    h = u.FindWindowW(None, "창 넣기 시험판")
    if not h: sys.exit("시험판 창 없음")
    return h
def origin():
    p = wintypes.POINT(0, 0); u.ClientToScreen(host(), ctypes.byref(p)); return p.x, p.y
def size():
    r = wintypes.RECT(); u.GetClientRect(host(), ctypes.byref(r)); return r.right, r.bottom
def click(x, y, n=1, right=False):
    ox, oy = origin(); u.SetCursorPos(ox + x, oy + y); time.sleep(0.15)
    d, up = (8, 16) if right else (2, 4)
    for _ in range(n):
        u.mouse_event(d, 0, 0, 0, 0); u.mouse_event(up, 0, 0, 0, 0); time.sleep(0.08)
def fginfo():
    f = u.GetForegroundWindow()
    t = ctypes.create_unicode_buffer(200); u.GetWindowTextW(f, t, 200)
    p = wintypes.DWORD(); u.GetWindowThreadProcessId(f, ctypes.byref(p))
    import subprocess
    name = subprocess.run(["tasklist", "/FI", f"PID eq {p.value}", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout.split(",")[0]
    return f, t.value, name.strip('"')
def key(combo):
    f, t, name = fginfo()  # 다른 프로그램에 키가 들어가지 않게 한다
    if name.lower() not in ("python.exe", "eeschema.exe", "pcbnew.exe", "solidcraft.exe"):
        print("키 생략:", combo, "앞 창 =", name, repr(t)); return
    ks = [VK.get(k) or ord(k.upper()) for k in combo.split("+")]
    for k in ks: u.keybd_event(k, 0, 0, 0)
    for k in reversed(ks): u.keybd_event(k, 0, 2, 0)
def shot(name, full=False):
    ox, oy = origin(); w, h = size()
    ImageGrab.grab(None if full else (ox, oy, ox + w, oy + h)).save(name + ".png")
def wins():
    def each(h, _):
        if u.IsWindowVisible(h):
            t = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, t, 200)
            c = ctypes.create_unicode_buffer(100); u.GetClassNameW(h, c, 100)
            p = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
            r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r))
            if t.value: print(p.value, repr(t.value), c.value, (r.left, r.top, r.right, r.bottom), "owner", u.GetWindow(h, 4))
        return True
    u.EnumWindows(ENUM(each), 0)
    print("host origin", origin(), "size", size(), "fg", u.GetForegroundWindow(), "host", host())
if __name__ == "__main__":
    for a in sys.argv[1:]:
        c, _, v = a.partition(":")
        if c == "click": click(*map(int, v.split(",")))
        elif c == "dbl": click(*map(int, v.split(",")), n=2)
        elif c == "rclick": click(*map(int, v.split(",")), right=True)
        elif c == "key": key(v)
        elif c == "type":
            for ch in v: key(ch); time.sleep(0.03)
        elif c == "wait": time.sleep(float(v))
        elif c == "shot": shot(v)
        elif c == "full": shot(v, True)
        elif c == "wins": wins()
        elif c == "fg": print("fg", fginfo())
        elif c == "resize":
            w, h = map(int, v.split(",")); u.SetWindowPos(host(), 0, 60, 40, w, h, 0x0004)
        elif c == "front":
            u.ShowWindow(host(), 6); u.ShowWindow(host(), 9); u.SetForegroundWindow(host())
        time.sleep(0.4)
