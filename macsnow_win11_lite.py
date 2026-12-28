import sys, os, random, math, ctypes, subprocess
from ctypes import wintypes
from PyQt6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QPixmap, QIcon, QAction, QPainterPath

MAX_VLOER = 55.0
MAX_VENSTER = 22.0

user32 = ctypes.WinDLL("user32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
dwmapi.DwmGetWindowAttribute.restype = ctypes.HRESULT

def create_desktop_shortcut():
    if not getattr(sys, "frozen", False):
        return
    try:
        exe = sys.executable
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
        lnk = os.path.join(desktop, "Sneeuw.lnk")
        if os.path.exists(lnk):
            return
        ps = f'$s=(New-Object -COM WScript.Shell).CreateShortcut("{lnk}");$s.TargetPath="{exe}";$s.WorkingDirectory="{os.path.dirname(exe)}";$s.Save()'
        subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], creationflags=0x08000000)
    except Exception:
        pass

def get_open_windows(own_hwnd, floor_y):
    wins = []
    def callback(hwnd, _):
        if hwnd == own_hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        cloaked = ctypes.c_int(0)
        dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        if cloaked.value != 0:
            return True
        rect = wintypes.RECT()
        if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect)) != 0:
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
        wx, wy = rect.left, rect.top
        ww, wh = rect.right - rect.left, rect.bottom - rect.top
        ok = not (ww < 140 or wh < 90 or wy < 15 or wy > floor_y - 30)
        wins.append({"id": hwnd, "x": wx, "y": wy, "w": ww, "h": wh, "ok": ok})
        return True
    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return wins
def make_flake_sprites():
    sprites = []
    for sz, al in ((3.2, 185), (4.4, 210), (5.6, 230), (6.8, 250)):
        dim = int(sz * 2 + 6)
        pm = QPixmap(dim, dim); pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = dim / 2.0; p.translate(c, c)
        pen = QPen(QColor(255, 255, 255, al), max(1.0, sz * 0.17)); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
        for _ in range(6):
            p.rotate(60); p.drawLine(QPointF(0, 0), QPointF(0, -sz))
            by, bl = -sz * 0.58, sz * 0.34
            p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65))
            p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
        p.end(); sprites.append(pm)
    return sprites

class MacSnowLite(QWidget):
    def __init__(self):
        super().__init__()
        create_desktop_shortcut()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        sc = QApplication.primaryScreen(); full, avail = sc.geometry(), sc.availableGeometry()
        self.setGeometry(full); self.w, self.h = full.width(), full.height()
        self.floor_y = avail.bottom() + 1 if avail.bottom() < full.bottom() - 5 else self.h - 48
        self.sprites = make_flake_sprites()
        self.tray = QSystemTrayIcon(QIcon(self.sprites[3]), self); menu = QMenu()
        q = QAction("Afsluiten (Stop sneeuw)", self); q.triggered.connect(QApplication.quit); menu.addAction(q); self.tray.setContextMenu(menu); self.tray.show()
        self.step = 6; self.cols = (self.w // self.step) + 2; self.pile = [0.0] * self.cols
        self.puffs, self.win_data, self.active_windows = [], {}, []
        self.tick, self.plow_active, self.plow_x, self.beacon = 0, False, -160.0, 0.0
        self.flakes = [{"x": random.uniform(0, self.w), "y": random.uniform(-self.h, self.floor_y), "sp": i % 4, "sy": 1.6 + (i % 4) * 0.8, "dr": random.uniform(-0.4, 0.4), "sw": random.uniform(0, 6.28)} for i in range(90)]
        self.timer = QTimer(self); self.timer.timeout.connect(self.on_tick); self.timer.start(30); self.show()

    def puff(self, x, y, boost=1.0):
        for _ in range(2):
            ang = random.uniform(-2.67, -0.47); spd = random.uniform(0.9, 2.2) * boost
            self.puffs.append({"x": x, "y": y - 1, "vx": math.cos(ang)*spd, "vy": math.sin(ang)*spd, "r": random.uniform(1.2, 2.1), "l": 1.0})

    def covered(self, px, py, idx):
        for i in range(idx):
            w = self.active_windows[i]; m = MAX_VENSTER + 10 if w["ok"] else 0
            if w["x"] - 4 <= px <= w["x"] + w["w"] + 4 and w["y"] - m <= py <= w["y"] + w["h"]: return True
        return False
    def on_tick(self):
        self.tick += 1; self.beacon += 0.45
        if self.tick % 14 == 0:
            raw = get_open_windows(int(self.winId()), self.floor_y); vis, seen = [], set()
            for w in raw:
                if not w["ok"]: vis.append(w); continue
                wid = w["id"]; seen.add(wid); cols = (w["w"] // self.step) + 1
                if wid not in self.win_data or len(self.win_data[wid]["pile"]) != cols:
                    self.win_data[wid] = {"pile": [0.0] * cols, "plow": False, "px": -90.0, "lx": w["x"], "ly": w["y"]}
                else: self.win_data[wid]["lx"], self.win_data[wid]["ly"] = w["x"], w["y"]
                w["d"] = self.win_data[wid]; vis.append(w)
            for oid in list(self.win_data.keys()):
                if oid not in seen:
                    wd = self.win_data[oid]
                    for i in range(0, len(wd["pile"]), 3):
                        if wd["pile"][i] > 2.0: self.puff(wd["lx"] + i * self.step, wd["ly"] - wd["pile"][i] * 0.5, 1.3)
                    del self.win_data[oid]
            self.active_windows = vis
        if not self.plow_active and max(self.pile) >= MAX_VLOER: self.plow_active, self.plow_x = True, -160.0
        if self.plow_active:
            self.plow_x += 8.5
            for i in range(self.cols):
                if self.plow_x + 30 <= i * self.step <= self.plow_x + 140 and self.pile[i] > 0.0:
                    if self.pile[i] > 3.0 and random.random() < 0.6: self.puff(self.plow_x + 140, self.floor_y - random.uniform(4, min(30.0, self.pile[i])), 1.5)
                    self.pile[i] = 0.0
            if self.plow_x > self.w + 180: self.plow_active = False
        for idx, w in enumerate(self.active_windows):
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wc = len(wp)
            for i in range(wc):
                if self.covered(w["x"] + i * self.step, w["y"], idx): wp[i] = max(0.0, wp[i] - 3.5)
            if not wd["plow"] and max(wp) >= MAX_VENSTER: wd["plow"], wd["px"] = True, -80.0
            if wd["plow"]:
                wd["px"] += 6.0
                for i in range(wc):
                    if wd["px"] + 20 <= i * self.step <= wd["px"] + 78 and wp[i] > 0.0:
                        if wp[i] > 2.0 and random.random() < 0.5 and not self.covered(w["x"] + wd["px"] + 78, w["y"], idx):
                            self.puff(w["x"] + wd["px"] + 78, w["y"] - random.uniform(2, min(16.0, wp[i])), 1.2)
                        wp[i] = 0.0
                if wd["px"] > w["w"] + 80: wd["plow"] = False
            wd["pile"] = [wp[0]] + [(wp[i-1]+2*wp[i]+wp[i+1])/4.0 for i in range(1, wc-1)] + [wp[-1]] if wc > 2 else wp
        for f in self.flakes:
            py = f["y"]; f["y"] += f["sy"]; f["sw"] += 0.04; f["x"] = (f["x"] + math.sin(f["sw"]) * 0.55 + f["dr"]) % self.w
            landed = False
            for idx, w in enumerate(self.active_windows):
                if not w["ok"]: continue
                if w["x"] <= f["x"] <= w["x"] + w["w"]:
                    wc = max(0, min(len(w["d"]["pile"]) - 1, int((f["x"] - w["x"]) // self.step)))
                    ts = w["y"] - w["d"]["pile"][wc]
                    if py <= ts + 5 and f["y"] >= ts and not self.covered(f["x"], w["y"], idx):
                        self.puff(f["x"], ts, 0.8)
                        if w["d"]["pile"][wc] < MAX_VENSTER + 3:
                            for o in range(-3, 4):
                                if 0 <= wc + o < len(w["d"]["pile"]): w["d"]["pile"][wc + o] += 2.2 * math.exp(-(o**2)/4.0)
                        landed = True; break
            if landed: f["y"], f["x"] = random.uniform(-20, -5), random.uniform(0, self.w); continue
            col = max(0, min(self.cols - 1, int(f["x"] // self.step)))
            gy = self.floor_y - self.pile[col]
            if f["y"] >= gy:
                self.puff(f["x"], gy, 1.0)
                if self.pile[col] < MAX_VLOER + 5:
                    for o in range(-4, 5):
                        if 0 <= col + o < self.cols: self.pile[col + o] += 3.0 * math.exp(-(o**2)/5.0)
                f["y"], f["x"] = random.uniform(-20, -5), random.uniform(0, self.w)
        self.puffs = [dict(p, x=p["x"]+p["vx"], y=p["y"]+p["vy"], vy=p["vy"]+0.2, l=p["l"]-0.07) for p in self.puffs if p["l"] > 0.07]
        for _ in range(2):
            self.pile = [self.pile[0]] + [(self.pile[i-1]+2*self.pile[i]+self.pile[i+1])/4.0 for i in range(1, self.cols-1)] + [self.pile[-1]]
        self.update()
    def draw_plow(self, p, px, py, sc=1.0):
        p.save(); p.translate(px, py); p.scale(sc, sc); p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(235, 130, 10, 255)); p.drawRoundedRect(8, -50, 56, 30, 4, 4)
        p.setBrush(QColor(250, 165, 20, 255)); p.drawRoundedRect(64, -60, 40, 40, 6, 6)
        p.setBrush(QColor(185, 230, 255, 240)); p.drawRoundedRect(77, -54, 21, 18, 3, 3)
        p.setBrush(QColor(40, 45, 55, 255)); p.drawRoundedRect(6, -20, 100, 9, 2, 2)
        for lx, ph in ((72, 0.0), (88, 3.14)):
            gl = int(90 + 165 * (0.5 + 0.5 * math.sin(self.beacon * 1.4 + ph)))
            p.setBrush(QColor(255, 120, 0, 255)); p.drawRoundedRect(lx, -68, 7, 7, 2, 2)
            p.setBrush(QColor(255, 195, 45, gl // 2)); p.drawEllipse(QPointF(lx + 3.5, -64.5), 18, 18)
        for wx in (26, 86):
            p.setBrush(QColor(32, 35, 40, 255)); p.drawEllipse(QPointF(wx, -11), 11, 11)
            p.setBrush(QColor(195, 205, 215, 255)); p.drawEllipse(QPointF(wx, -11), 5.5, 5.5)
        bl = QPainterPath(); bl.moveTo(108, -26); bl.lineTo(126, -42); bl.lineTo(142, 0); bl.lineTo(124, 0); bl.closeSubpath()
        p.setBrush(QColor(225, 50, 22, 255)); p.drawPath(bl); p.restore()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for idx in range(len(self.active_windows) - 1, -1, -1):
            w = self.active_windows[idx]
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wx, wy, ww = w["x"], w["y"], w["w"]
            p.save(); cp = QPainterPath(); cp.addRect(0, 0, self.w, self.h)
            for h_idx in range(idx):
                hw = self.active_windows[h_idx]; m = MAX_VENSTER + 40 if hw["ok"] else 0
                sub = QPainterPath(); sub.addRect(hw["x"], hw["y"] - m, hw["w"], hw["h"] + m); cp = cp.subtracted(sub)
            p.setClipPath(cp); path = QPainterPath(); path.moveTo(wx, wy)
            for i, hv in enumerate(wp): path.lineTo(min(wx + ww, wx + i * self.step), wy - hv)
            path.lineTo(wx + ww, wy); path.closeSubpath(); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(path)
            if wd["plow"]:
                p.save(); p.setClipRect(wx - 20, wy - 60, ww + 40, 65); self.draw_plow(p, wx + wd["px"], wy, 0.58); p.restore()
            p.restore()
        fpath = QPainterPath(); fpath.moveTo(0, self.floor_y); fpath.lineTo(0, self.floor_y - self.pile[0])
        for i in range(1, self.cols - 1):
            mx = (i * self.step + (i + 1) * self.step) / 2.0
            my = self.floor_y - (self.pile[i] + self.pile[i + 1]) / 2.0
            fpath.quadTo(i * self.step, self.floor_y - self.pile[i], mx, my)
        fpath.lineTo(self.w, self.floor_y - self.pile[-1]); fpath.lineTo(self.w, self.floor_y); fpath.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(fpath)
        if self.plow_active: self.draw_plow(p, self.plow_x, self.floor_y, 1.0)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for pf in self.puffs:
            p.setBrush(QColor(255, 255, 255, int(pf["l"] * 190))); p.drawEllipse(QPointF(pf["x"], pf["y"]), pf["r"], pf["r"])
        for f in self.flakes:
            pm = self.sprites[f["sp"]]; p.drawPixmap(int(f["x"] - pm.width() // 2), int(f["y"] - pm.height() // 2), pm)

if __name__ == "__main__":
    app = QApplication(sys.argv); win = MacSnowLite(); sys.exit(app.exec())
