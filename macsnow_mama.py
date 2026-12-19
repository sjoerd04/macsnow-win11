import sys, os, random, math, ctypes, subprocess
from ctypes import wintypes
from PyQt6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu
from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QPixmap, QIcon, QAction, QPainterPath, QFont

MAX_VLOER = 52.0
MAX_VENSTER = 20.0

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

def create_desktop_shortcut():
    if not getattr(sys, "frozen", False):
        return
    try:
        exe = sys.executable
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
        lnk = os.path.join(desktop, "Sneeuw voor Mama.lnk")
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
def make_plow_sprite(dpr=1.0):
    w_px, h_px = int(190 * dpr), int(96 * dpr)
    pm = QPixmap(w_px, h_px)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(22, 94)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(115, 72, 36, 255)); p.drawRect(-12, -56, 14, 7)
    for tx, wt, ht in ((-4, 28, 22), (16, 26, 19), (35, 24, 16)):
        tr = QPainterPath()
        tr.moveTo(tx, -53); tr.lineTo(tx + wt, -53 - ht); tr.lineTo(tx + wt, -53 + ht); tr.closeSubpath()
        p.setBrush(QColor(22, 148, 56, 255)); p.drawPath(tr)
    p.setBrush(QColor(255, 220, 35, 255)); p.drawEllipse(QPointF(61, -53), 5.5, 5.5)
    p.setBrush(QColor(245, 145, 15, 255)); p.drawRoundedRect(8, -48, 56, 28, 4, 4)
    bow = QPainterPath()
    bow.moveTo(36, -34); bow.lineTo(9, -47); bow.lineTo(15, -34); bow.lineTo(9, -21); bow.closeSubpath()
    bow.moveTo(36, -34); bow.lineTo(63, -47); bow.lineTo(57, -34); bow.lineTo(63, -21); bow.closeSubpath()
    p.setBrush(QColor(215, 24, 38, 255)); p.drawPath(bow)
    p.drawRoundedRect(14, -44, 44, 20, 5, 5)
    fnt = QFont("Arial", 10, QFont.Weight.Black)
    p.setFont(fnt)
    p.setPen(QColor(95, 8, 16, 200))
    p.drawText(QRectF(15, -43, 44, 20), Qt.AlignmentFlag.AlignCenter, "MAMA")
    p.setPen(QColor(255, 255, 255, 255))
    p.drawText(QRectF(14, -44, 44, 20), Qt.AlignmentFlag.AlignCenter, "MAMA")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(250, 170, 25, 255)); p.drawRoundedRect(64, -58, 38, 38, 6, 6)
    p.setBrush(QColor(190, 230, 255, 240)); p.drawRoundedRect(77, -52, 19, 17, 3, 3)
    p.setBrush(QColor(45, 50, 60, 255)); p.drawRect(8, -20, 98, 8)
    for lx in (72, 88):
        p.setBrush(QColor(255, 130, 0, 255)); p.drawRoundedRect(lx, -67, 6, 6, 2, 2)
    for wx in (26, 86):
        p.setBrush(QColor(40, 44, 48, 255)); p.drawEllipse(QPointF(wx, -11), 11, 11)
        p.setBrush(QColor(190, 200, 210, 255)); p.drawEllipse(QPointF(wx, -11), 5.5, 5.5)
    bl = QPainterPath()
    bl.moveTo(108, -24); bl.lineTo(125, -38); bl.lineTo(140, 0); bl.lineTo(124, 0); bl.closeSubpath()
    p.setBrush(QColor(225, 55, 25, 255)); p.drawPath(bl)
    p.end()
    return pm

def make_flake_sprites(dpr=1.0):
    sprites = []
    for sz, al in ((3.0, 185), (4.1, 210), (5.2, 230), (6.3, 250)):
        dim = int((sz * 2 + 6) * dpr)
        pm = QPixmap(dim, dim)
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = (dim / dpr) / 2.0
        p.translate(c, c)
        pen = QPen(QColor(255, 255, 255, al), max(1.0, sz * 0.17))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        for _ in range(6):
            p.rotate(60)
            p.drawLine(QPointF(0, 0), QPointF(0, -sz))
            by, bl = -sz * 0.58, sz * 0.34
            p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65))
            p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
        p.end()
        sprites.append(pm)
    pm_h = QPixmap(int(18 * dpr), int(18 * dpr))
    pm_h.setDevicePixelRatio(dpr)
    pm_h.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm_h)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 130, 165, 225))
    hp = QPainterPath()
    hp.moveTo(9, 15)
    hp.cubicTo(2, 10, 2, 4, 6, 4)
    hp.cubicTo(8, 4, 9, 6, 9, 6)
    hp.cubicTo(9, 6, 10, 4, 12, 4)
    hp.cubicTo(16, 4, 16, 10, 9, 15)
    p.drawPath(hp)
    p.end()
    sprites.append(pm_h)
    return sprites
class MacSnowMama(QWidget):
    def __init__(self):
        super().__init__()
        create_desktop_shortcut()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)

        screen = QApplication.primaryScreen()
        dpr = screen.devicePixelRatio()
        full = screen.geometry()
        avail = screen.availableGeometry()
        self.setGeometry(full)
        self.w, self.h = full.width(), full.height()
        self.floor_y = avail.bottom() + 1 if avail.bottom() < full.bottom() else self.h - 48

        self.sprites = make_flake_sprites(dpr)
        self.plow_pm = make_plow_sprite(dpr)
        self.setup_tray()
        self.step = 6
        self.cols = (self.w // self.step) + 2
        self.pile = [0.0] * self.cols
        self.puffs = []
        self.win_data = {}
        self.active_windows = []
        self.tick = 0
        self.banner_alpha = 255
        self.plow_active = False
        self.plow_x = -165.0
        self.beacon = 0.0

        self.flakes = []
        for idx_f in range(85):
            sp_idx = 4 if idx_f % 14 == 0 else random.randint(0, 3)
            self.flakes.append({
                "x": random.uniform(0, self.w), "y": random.uniform(-self.h, self.floor_y),
                "sp": sp_idx, "sy": 0.9 + min(3, sp_idx) * 0.45, "dr": random.uniform(-0.25, 0.25),
                "sw": random.uniform(0, 6.28)
            })

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(16)
        self.show()

    def setup_tray(self):
        self.tray = QSystemTrayIcon(QIcon(self.sprites[4]), self)
        self.tray.setToolTip("Sneeuw voor Mama - Klik rechts om te stoppen")
        menu = QMenu()
        quit_act = QAction("Sneeuw stoppen", self)
        quit_act.triggered.connect(QApplication.quit)
        menu.addAction(quit_act)
        self.tray.setContextMenu(menu)
        self.tray.show()

    def puff(self, x, y, boost=1.0):
        for _ in range(2):
            ang = random.uniform(-2.67, -0.47)
            spd = random.uniform(0.5, 1.3) * boost
            self.puffs.append({
                "x": x, "y": y - 1, "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd, "r": random.uniform(1.1, 2.0), "l": 1.0
            })

    def update_windows(self):
        raw = get_open_windows(int(self.winId()), self.floor_y)
        vis, seen = [], set()
        for w in raw:
            if not w["ok"]:
                vis.append(w); continue
            wid = w["id"]
            seen.add(wid)
            cols = (w["w"] // self.step) + 1
            if wid not in self.win_data or len(self.win_data[wid]["pile"]) != cols:
                self.win_data[wid] = {"pile": [0.0] * cols, "plow": False, "px": -90.0, "lx": w["x"], "ly": w["y"], "lw": w["w"]}
            else:
                self.win_data[wid]["lx"], self.win_data[wid]["ly"], self.win_data[wid]["lw"] = w["x"], w["y"], w["w"]
            w["d"] = self.win_data[wid]
            vis.append(w)
        for oid in list(self.win_data.keys()):
            if oid not in seen:
                wd = self.win_data[oid]
                for i in range(0, len(wd["pile"]), 3):
                    if wd["pile"][i] > 2.0:
                        self.puff(wd["lx"] + i * self.step, wd["ly"] - wd["pile"][i] * 0.5, 1.3)
                del self.win_data[oid]
        self.active_windows = vis

    def covered(self, px, py, idx):
        for i in range(idx):
            w = self.active_windows[i]
            m = MAX_VENSTER + 10 if w["ok"] else 0
            if w["x"] - 4 <= px <= w["x"] + w["w"] + 4 and w["y"] - m <= py <= w["y"] + w["h"]:
                return True
        return False

    def on_tick(self):
        self.tick += 1
        self.beacon += 0.22
        if self.tick > 320 and self.banner_alpha > 0:
            self.banner_alpha = max(0, self.banner_alpha - 3)
        if self.tick % 24 == 0:
            self.update_windows()
        if not self.plow_active and max(self.pile) >= MAX_VLOER:
            self.plow_active = True; self.plow_x = -165.0
        if self.plow_active:
            self.plow_x += 3.0
            bf, bb = self.plow_x + 142, self.plow_x + 55
            for i in range(self.cols):
                cx = i * self.step
                if bb <= cx <= bf and self.pile[i] > 0.0:
                    if self.pile[i] > 3.0 and random.random() < 0.4:
                        self.puff(bf, self.floor_y - random.uniform(4, min(30.0, self.pile[i])), 1.4)
                    self.pile[i] = 0.0
            if self.plow_x > self.w + 185:
                self.plow_active = False

        for idx, w in enumerate(self.active_windows):
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wc = len(wp)
            for i in range(wc):
                if self.covered(w["x"] + i * self.step, w["y"], idx):
                    wp[i] = max(0.0, wp[i] - 2.0)
            if not wd["plow"] and max(wp) >= MAX_VENSTER:
                wd["plow"] = True; wd["px"] = -80.0
            if wd["plow"]:
                wd["px"] += 2.2
                bf, bb = wd["px"] + 80, wd["px"] + 30
                for i in range(wc):
                    cx = i * self.step
                    if bb <= cx <= bf and wp[i] > 0.0:
                        if wp[i] > 2.0 and random.random() < 0.35 and not self.covered(w["x"] + bf, w["y"], idx):
                            self.puff(w["x"] + bf, w["y"] - random.uniform(2, min(16.0, wp[i])), 1.1)
                        wp[i] = 0.0
                if wd["px"] > w["w"] + 80:
                    wd["plow"] = False
            np = wp[:]
            for i in range(1, wc - 1): np[i] = (wp[i-1] + 2*wp[i] + wp[i+1]) / 4.0
            wd["pile"] = np

        for f in self.flakes:
            py = f["y"]; f["y"] += f["sy"]; f["sw"] += 0.02; f["x"] += math.sin(f["sw"]) * 0.3 + f["dr"]
            if f["x"] > self.w: f["x"] = 0
            elif f["x"] < 0: f["x"] = self.w
            landed = False
            for idx, w in enumerate(self.active_windows):
                if not w["ok"]: continue
                if w["x"] <= f["x"] <= w["x"] + w["w"]:
                    wc = max(0, min(len(w["d"]["pile"]) - 1, int((f["x"] - w["x"]) // self.step)))
                    ts = w["y"] - w["d"]["pile"][wc]
                    if py <= ts + 4 and f["y"] >= ts and not self.covered(f["x"], w["y"], idx):
                        self.puff(f["x"], ts, 0.8)
                        if w["d"]["pile"][wc] < MAX_VENSTER + 3:
                            for o in range(-3, 4):
                                ci = wc + o
                                if 0 <= ci < len(w["d"]["pile"]): w["d"]["pile"][ci] += 2.2 * math.exp(-(o**2)/4.0)
                        landed = True; break
            if landed:
                f["y"] = random.uniform(-20, -5); f["x"] = random.uniform(0, self.w); continue
            col = max(0, min(self.cols - 1, int(f["x"] // self.step)))
            gy = self.floor_y - self.pile[col]
            if f["y"] >= gy:
                self.puff(f["x"], gy, 1.0)
                if self.pile[col] < MAX_VLOER + 5:
                    for o in range(-4, 5):
                        idx = col + o
                        if 0 <= idx < self.cols: self.pile[idx] += 3.0 * math.exp(-(o**2)/5.0)
                f["y"] = random.uniform(-20, -5); f["x"] = random.uniform(0, self.w)

        ap = []
        for p in self.puffs:
            p["x"] += p["vx"]; p["y"] += p["vy"]; p["vy"] += 0.11; p["l"] -= 0.045
            if p["l"] > 0: ap.append(p)
        self.puffs = ap
        np = self.pile[:]
        for i in range(1, self.cols - 1): np[i] = (self.pile[i-1] + 2*self.pile[i] + self.pile[i+1]) / 4.0
        self.pile = np
        self.update()
    def draw_plow(self, p, px, py, sc=1.0):
        p.save(); p.translate(px, py); p.scale(sc, sc)
        p.drawPixmap(-22, -94, self.plow_pm)
        p.setPen(Qt.PenStyle.NoPen)
        pts = ((10, -56, 255, 45, 70, 0.0), (22, -49, 255, 230, 40, 1.5), (31, -59, 50, 190, 255, 3.0), (42, -50, 255, 85, 215, 4.5), (51, -56, 100, 255, 100, 2.2))
        for lx, ly, r, g, b, ph in pts:
            if (0.5 + 0.5 * math.sin(self.beacon * 1.6 + ph)) > 0.35:
                p.setBrush(QColor(r, g, b, 130)); p.drawEllipse(QPointF(lx, ly), 6.5, 6.5)
                p.setBrush(QColor(r, g, b, 255)); p.drawEllipse(QPointF(lx, ly), 3.0, 3.0)
        for lx, ph in ((75, 0.0), (91, 3.14)):
            gl = int(90 + 165 * (0.5 + 0.5 * math.sin(self.beacon * 1.4 + ph)))
            p.setBrush(QColor(255, 190, 40, gl // 2)); p.drawEllipse(QPointF(lx, -64), 15, 15)
        p.restore()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for idx in range(len(self.active_windows) - 1, -1, -1):
            w = self.active_windows[idx]
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wx, wy, ww = w["x"], w["y"], w["w"]
            p.save()
            clip_path = QPainterPath()
            clip_path.addRect(0, 0, self.w, self.h)
            for h_idx in range(idx):
                hw = self.active_windows[h_idx]
                m = MAX_VENSTER + 40 if hw["ok"] else 0
                sub = QPainterPath()
                sub.addRect(hw["x"], hw["y"] - m, hw["w"], hw["h"] + m)
                clip_path = clip_path.subtracted(sub)
            p.setClipPath(clip_path)
            path = QPainterPath()
            path.moveTo(wx, wy)
            for i, hv in enumerate(wp): path.lineTo(min(wx + ww, wx + i * self.step), wy - hv)
            path.lineTo(wx + ww, wy); path.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(path)
            if wd["plow"]:
                p.save(); p.setClipRect(wx - 20, wy - 60, ww + 40, 65)
                self.draw_plow(p, wx + wd["px"], wy, 0.58); p.restore()
            p.restore()

        fpath = QPainterPath()
        fpath.moveTo(0, self.floor_y)
        for i in range(self.cols): fpath.lineTo(i * self.step, self.floor_y - self.pile[i])
        fpath.lineTo(self.w, self.floor_y); fpath.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(fpath)
        if self.plow_active: self.draw_plow(p, self.plow_x, self.floor_y, 1.0)
        if self.banner_alpha > 0:
            bw, bh = 420, 48
            bx = (self.w - bw) / 2.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(25, 32, 48, int(self.banner_alpha * 0.85)))
            p.drawRoundedRect(QRectF(bx, 24, bw, bh), 14, 14)
            p.setPen(QColor(255, 240, 248, self.banner_alpha))
            p.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            p.drawText(QRectF(bx, 24, bw, bh), Qt.AlignmentFlag.AlignCenter, "Speciaal voor mama ❄️ Made with ❤️ by Sjoerd")
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.setPen(Qt.PenStyle.NoPen)
        for pf in self.puffs:
            p.setBrush(QColor(255, 255, 255, int(pf["l"] * 190)))
            p.drawEllipse(QPointF(pf["x"], pf["y"]), pf["r"], pf["r"])
        for f in self.flakes:
            pm = self.sprites[f["sp"]]
            p.drawPixmap(int(f["x"] - pm.width() // 2), int(f["y"] - pm.height() // 2), pm)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MacSnowMama()
    sys.exit(app.exec())
