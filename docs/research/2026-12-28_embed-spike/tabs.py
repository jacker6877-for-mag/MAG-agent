"""창 넣기 시험판(버리는 용도): 설치된 편집기를 실행해 그 창을 탭 영역에 붙인다.

python tabs.py            사용자가 직접 써 보기
python tabs.py --selftest 탭마다 붙었는지 확인하고 화면을 찍은 뒤 닫는다
"""
import ctypes
import subprocess
import sys
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).parent
KICAD = Path(r"C:\Program Files\KiCad\10.0\bin")
APPS = {  # 탭 이름: 실행 명령
    "기구": [r"C:\Program Files\SolidCraft\solidcraft.exe"],
    "회로": [str(KICAD / "eeschema.exe"), str(HERE / "kicad" / "interview-test.kicad_sch")],
    "PCB": [str(KICAD / "pcbnew.exe"), str(HERE / "kicad" / "interview-test.kicad_pcb")],
}

# shortcut: 배율 200% 화면에서 잰 픽셀 값, 다른 배율을 쓰게 되면 배율로 곱한다
CUT = {"기구": (208, 52)}  # 오른쪽 위에서 잘라낼 너비, 높이 (SolidCraft 최소화·최대화·닫기 단추)
u = ctypes.WinDLL("user32", use_last_error=True)
ctypes.windll.shcore.SetProcessDpiAwareness(2)  # 붙인 창과 픽셀 크기를 맞춘다
GWL_STYLE, WS_CHILD, WS_POPUP = -16, 0x40000000, 0x80000000
WS_CAPTION, WS_THICKFRAME = 0x00C00000, 0x00040000
SW_HIDE, SW_SHOW, WM_CLOSE = 0, 5, 0x0010
u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
u.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
u.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
u.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
u.SetParent.restype = wintypes.HWND
u.GetAncestor.argtypes = [wintypes.HWND, ctypes.c_uint]  # 1 = GA_PARENT
u.GetAncestor.restype = wintypes.HWND
u.MoveWindow.argtypes = [wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.BOOL]
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def main_window(pid):
    """그 프로세스의 보이는 최상위 창 중 가장 큰 것(시작 화면·대화상자를 피한다)."""
    found = []

    def each(hwnd, _):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(hwnd):
            r = wintypes.RECT()
            u.GetWindowRect(hwnd, ctypes.byref(r))
            found.append(((r.right - r.left) * (r.bottom - r.top), hwnd))
        return True

    u.EnumWindows(ENUM(each), 0)
    return max(found)[1] if found else None


class Host(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("창 넣기 시험판")
        self.geometry("1500x950")
        bar = tk.Frame(self)
        bar.pack(fill="x")
        self.area = tk.Frame(self, bg="#1b2332")  # SolidCraft 상단 줄과 같은 색
        self.area.pack(fill="both", expand=True)
        self.note = tk.Label(self.area, fg="white", bg="#202020", font=("Malgun Gothic", 14))
        self.note.place(relx=0.5, rely=0.5, anchor="center")
        self.procs, self.hwnds, self.current, self.closing = {}, {}, None, False
        for name in APPS:
            tk.Button(bar, text=name, width=12, command=lambda n=name: self.pick(n)).pack(side="left")
        self.area.bind("<Configure>", lambda e: self.fit())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(500, self.watch)

    def pick(self, name):
        self.closing = False
        self.show(name)

    def show(self, name):
        if self.current in self.hwnds:
            u.ShowWindow(self.hwnds[self.current], SW_HIDE)
        self.current = name
        if name in self.hwnds:
            u.ShowWindow(self.hwnds[name], SW_SHOW)
            self.fit()
        elif name not in self.procs:
            self.note.config(text=f"{name} 편집기를 여는 중…")
            self.procs[name] = subprocess.Popen(APPS[name])
            self.after(500, self.attach, name, time.time())

    def attach(self, name, t0, last=None, stable=0):
        """창 크기가 2초 동안 그대로면 주 창으로 보고 붙인다."""
        if name not in self.procs:
            return
        hwnd = main_window(self.procs[name].pid)
        stable = stable + 1 if hwnd and hwnd == last else 0
        if stable < 24:  # 기판을 읽는 도중에 붙이면 화면이 비어서 12초 기다린다
            if time.time() - t0 > 90:
                self.note.config(text=f"{name}: 90초 안에 창을 찾지 못했습니다")
                return
            self.after(500, self.attach, name, t0, hwnd, stable)
            return
        style = u.GetWindowLongPtrW(hwnd, GWL_STYLE)
        style = style & ~(WS_CAPTION | WS_THICKFRAME)  # WS_CHILD를 주면 메뉴 줄이 사라진다
        u.SetWindowLongPtrW(hwnd, GWL_STYLE, style)
        u.SetParent(hwnd, self.area.winfo_id())
        self.hwnds[name] = hwnd
        self.note.config(text="")
        if self.current == name:
            self.fit()
        else:
            u.ShowWindow(hwnd, SW_HIDE)

    def fit(self):
        hwnd = self.hwnds.get(self.current)
        if hwnd:
            w, h = self.area.winfo_width(), self.area.winfo_height()
            u.MoveWindow(hwnd, 0, 0, w, h, True)
            if self.current in CUT:  # 창 단추 자리를 창 모양에서 잘라내 보이지도 눌리지도 않게 한다
                cw, ch = CUT[self.current]
                g = ctypes.windll.gdi32
                rgn, cut = g.CreateRectRgn(0, 0, w, h), g.CreateRectRgn(w - cw, 0, w, ch)
                g.CombineRgn(rgn, rgn, cut, 4)  # RGN_DIFF
                g.DeleteObject(cut)
                u.SetWindowRgn(hwnd, rgn, True)

    def watch(self):
        """편집기가 스스로 닫히거나 최소화·최대화되면 탭을 맞춘다."""
        for name, p in list(self.procs.items()):
            if p.poll() is not None:  # 닫힌 편집기는 탭을 다시 누르면 새로 연다
                del self.procs[name]
                self.hwnds.pop(name, None)
        hwnd = self.hwnds.get(self.current)
        if hwnd and (u.IsIconic(hwnd) or u.IsZoomed(hwnd)):
            u.ShowWindow(hwnd, 9)  # SW_RESTORE
            self.fit()
        if self.closing:
            if not self.procs:
                self.destroy()
                return
            if self.current not in self.hwnds and self.hwnds:
                self.show(next(iter(self.hwnds)))  # 남은 편집기의 저장 물음이 보이게
        self.after(500, self.watch)

    def close(self):
        """편집기가 모두 닫힌 뒤에만 닫는다. 먼저 닫으면 저장 물음 없이 편집기 창이 사라진다."""
        self.closing = True
        for name, p in self.procs.items():
            if name in self.hwnds:
                u.PostMessageW(self.hwnds[name], WM_CLOSE, 0, 0)  # 저장 물음은 각 편집기가 띄운다
            else:
                p.kill()  # 아직 여는 중이라 고친 것이 없다

    # --- 자체 확인 ---
    def selftest(self, names=None, i=0, t0=None):
        from PIL import ImageGrab

        names = names or list(APPS)
        if i == len(names):
            ok = all(u.GetAncestor(self.hwnds.get(n, 0), 1) == self.area.winfo_id() for n in names)
            print("RESULT", "PASS" if ok else "FAIL")
            self.close()  # 정상 종료(강제 종료하면 SolidCraft가 다음에 안전 모드로 뜬다)
            return
        name = names[i]
        if t0 is None:
            self.show(name)
            self.after(1000, self.selftest, names, i, time.time())
        elif name in self.hwnds:
            self.update()
            time.sleep(12)  # 화면이 다 그려지기를 기다린다
            box = (self.winfo_rootx(), self.winfo_rooty(),
                   self.winfo_rootx() + self.winfo_width(), self.winfo_rooty() + self.winfo_height())
            ImageGrab.grab(box).save(HERE / f"shot_{i}.png")
            print(name, "붙음", f"{time.time() - t0:.0f}s",
                  "부모 일치" if u.GetAncestor(self.hwnds[name], 1) == self.area.winfo_id() else "부모 불일치",
                  "메뉴 있음" if u.GetMenu(self.hwnds[name]) else "메뉴 없음")
            self.selftest(names, i + 1)
        elif time.time() - t0 > 95:
            print(name, "붙지 않음")
            self.selftest(names, i + 1)
        else:
            self.after(1000, self.selftest, names, i, t0)


if __name__ == "__main__":
    host = Host()
    if "--selftest" in sys.argv:
        host.attributes("-topmost", True)
        host.after(500, host.selftest, sys.argv[2:] or None)
    host.mainloop()
