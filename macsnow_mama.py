import sys, os, random, math, ctypes, subprocess
from ctypes import wintypes
from PyQt6.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu,
    QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QSlider, QPushButton, QLineEdit
)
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

def get_open_windows(own_hwnd, ctrl_hwnd, floor_y=1080):
    wins = []
    def callback(hwnd, _):
        if hwnd in (own_hwnd, ctrl_hwnd) or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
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
def make_plow_sprite(dpr=1.0, label_text='MAMA'):
    w_px, h_px = int(190 * dpr), int(96 * dpr)
    pm = QPixmap(w_px, h_px); pm.setDevicePixelRatio(dpr); pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.translate(22, 94); p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(115, 72, 36, 255)); p.drawRect(-12, -56, 14, 7)
    for tx, wt, ht in ((-4, 28, 22), (16, 26, 19), (35, 24, 16)):
        tr = QPainterPath(); tr.moveTo(tx, -53); tr.lineTo(tx + wt, -53 - ht); tr.lineTo(tx + wt, -53 + ht); tr.closeSubpath()
        p.setBrush(QColor(22, 148, 56, 255)); p.drawPath(tr)
    p.setBrush(QColor(255, 220, 35, 255)); p.drawEllipse(QPointF(61, -53), 5.5, 5.5)
    p.setBrush(QColor(245, 145, 15, 255)); p.drawRoundedRect(8, -48, 56, 28, 4, 4)
    bow = QPainterPath()
    bow.moveTo(36, -34); bow.lineTo(9, -47); bow.lineTo(15, -34); bow.lineTo(9, -21); bow.closeSubpath()
    bow.moveTo(36, -34); bow.lineTo(63, -47); bow.lineTo(57, -34); bow.lineTo(63, -21); bow.closeSubpath()
    p.setBrush(QColor(215, 24, 38, 255)); p.drawPath(bow); p.drawRoundedRect(14, -44, 44, 20, 5, 5)
    p.setFont(QFont("Arial", 10, QFont.Weight.Black))
    p.setPen(QColor(95, 8, 16, 200)); txt = label_text.strip()[:10].upper() or "MAMA"
    p.drawText(QRectF(15, -43, 44, 20), Qt.AlignmentFlag.AlignCenter, txt)
    p.setPen(QColor(255, 255, 255, 255)); p.drawText(QRectF(14, -44, 44, 20), Qt.AlignmentFlag.AlignCenter, txt)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(250, 170, 25, 255)); p.drawRoundedRect(64, -58, 38, 38, 6, 6)
    p.setBrush(QColor(190, 230, 255, 240)); p.drawRoundedRect(77, -52, 19, 17, 3, 3)
    p.setBrush(QColor(45, 50, 60, 255)); p.drawRect(8, -20, 98, 8)
    for lx in (72, 88):
        p.setBrush(QColor(255, 130, 0, 255)); p.drawRoundedRect(lx, -67, 6, 6, 2, 2)
    for wx in (26, 86):
        p.setBrush(QColor(40, 44, 48, 255)); p.drawEllipse(QPointF(wx, -11), 11, 11)
        p.setBrush(QColor(190, 200, 210, 255)); p.drawEllipse(QPointF(wx, -11), 5.5, 5.5)
    bl = QPainterPath(); bl.moveTo(108, -24); bl.lineTo(125, -38); bl.lineTo(140, 0); bl.lineTo(124, 0); bl.closeSubpath()
    p.setBrush(QColor(225, 55, 25, 255)); p.drawPath(bl); p.end(); return pm

def draw_shape_sprite(shape, sz, al, dpr):
    dim = int((sz * 2 + 8) * dpr); pm = QPixmap(dim, dim); pm.setDevicePixelRatio(dpr); pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing); c = (dim / dpr) / 2.0; p.translate(c, c)
    if shape == "snow":
        pen = QPen(QColor(255, 255, 255, al), max(1.0, sz * 0.17)); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
        for _ in range(6):
            p.rotate(60); p.drawLine(QPointF(0, 0), QPointF(0, -sz))
            by, bl = -sz * 0.58, sz * 0.34
            p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65)); p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
    elif shape == "heart":
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 115, 160, al)); s = sz * 0.85; hp = QPainterPath(); hp.moveTo(0, s * 0.85)
        hp.cubicTo(-s * 1.1, s * 0.1, -s * 1.1, -s * 0.8, -s * 0.45, -s * 0.8); hp.cubicTo(-s * 0.15, -s * 0.8, 0, -s * 0.5, 0, -s * 0.5)
        hp.cubicTo(0, -s * 0.5, s * 0.15, -s * 0.8, s * 0.45, -s * 0.8); hp.cubicTo(s * 1.1, -s * 0.8, s * 1.1, s * 0.1, 0, s * 0.85); p.drawPath(hp)
    elif shape == "star":
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 225, 75, al)); sp = QPainterPath()
        for i in range(10):
            ang = math.radians(i * 36 - 90); rad = sz if i % 2 == 0 else sz * 0.42
            pt = QPointF(math.cos(ang) * rad, math.sin(ang) * rad); sp.moveTo(pt) if i == 0 else sp.lineTo(pt)
        sp.closeSubpath(); p.drawPath(sp)
    elif shape == "blossom":
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 185, 215, al))
        for _ in range(5): p.rotate(72); p.drawEllipse(QPointF(0, -sz * 0.52), sz * 0.34, sz * 0.5)
        p.setBrush(QColor(255, 220, 110, al)); p.drawEllipse(QPointF(0, 0), sz * 0.22, sz * 0.22)
    p.end(); return pm

def build_sprite_bank(dpr=1.0, scale_mult=1.0):
    sizes = [(s * scale_mult, al) for s, al in ((3.0, 190), (4.1, 210), (5.2, 230), (6.3, 250))]
    return {sh: [draw_shape_sprite(sh, s, al, dpr) for s, al in sizes] for sh in ("snow", "heart", "star", "blossom")}
class ControlWindow(QWidget):
    def __init__(self, snow_win):
        super().__init__()
        self.snow = snow_win
        self.setWindowTitle("Sneeuw voor Mama")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedWidth(300)
        self.setStyleSheet("QWidget{background:#1b2234;color:#f4f7ff;font-family:Arial;font-size:13px;} QComboBox{background:#28324b;border:1px solid #3f4f75;border-radius:6px;padding:6px;} QPushButton{background:#2d3956;border:none;border-radius:7px;padding:8px;font-weight:bold;} QPushButton:hover{background:#3b4b70;}")
        lay = QVBoxLayout(self); lay.setSpacing(10)
        t = QLabel("❄️ Sneeuw voor Mama ❤️")
        t.setStyleSheet("font-size:16px;font-weight:bold;color:#ff9ec2;")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(t)
        lay.addWidget(QLabel("Naam op de sneeuwschuiver:"))
        self.txt_name = QLineEdit(); self.txt_name.setMaxLength(10); self.txt_name.setText("MAMA")
        self.txt_name.textChanged.connect(lambda s: setattr(self.snow, "plow_pm", make_plow_sprite(self.snow.dpr, s)))
        lay.addWidget(self.txt_name)
        lay.addWidget(QLabel("Kies het vormpje:"))
        self.cb_shape = QComboBox()
        self.cb_shape.addItems(["❄️ Sneeuw & Hartjes (Mix)", "❄️ Alleen Sneeuwkristallen", "❤️ Alleen Hartjes", "⭐ Gouden Sterretjes", "🌸 Kersenbloesem"])
        self.cb_shape.currentIndexChanged.connect(lambda i: self.snow.set_mode(["mix", "snow", "heart", "star", "blossom"][i]))
        lay.addWidget(self.cb_shape)
        self.lbl_spd = QLabel("Valsnelheid: 100%"); lay.addWidget(self.lbl_spd)
        self.sl_spd = QSlider(Qt.Orientation.Horizontal); self.sl_spd.setRange(3, 25); self.sl_spd.setValue(10)
        self.sl_spd.valueChanged.connect(self.on_speed); lay.addWidget(self.sl_spd)
        self.lbl_sz = QLabel("Grootte van de vlokjes: 100%"); lay.addWidget(self.lbl_sz)
        self.sl_sz = QSlider(Qt.Orientation.Horizontal); self.sl_sz.setRange(60, 180); self.sl_sz.setValue(100)
        self.sl_sz.valueChanged.connect(self.on_size); lay.addWidget(self.sl_sz)
        row = QHBoxLayout()
        btn_clear = QPushButton("🧹 Sneeuw weg"); btn_clear.clicked.connect(self.snow.clear_snow)
        btn_hide = QPushButton("🙈 Verberg"); btn_hide.clicked.connect(self.hide)
        row.addWidget(btn_clear); row.addWidget(btn_hide); lay.addLayout(row)
        btn_quit = QPushButton("✖ Sneeuw stoppen")
        btn_quit.setStyleSheet("background:#4a2530;color:#ffb3c1;")
        btn_quit.clicked.connect(QApplication.quit); lay.addWidget(btn_quit)

    def on_speed(self, v):
        self.snow.speed_mult = v / 10.0; self.lbl_spd.setText(f"Valsnelheid: {int(v * 10)}%")

    def on_size(self, v):
        self.lbl_sz.setText(f"Grootte van de vlokjes: {v}%"); self.snow.bank = build_sprite_bank(self.snow.dpr, v / 100.0)

    def closeEvent(self, event):
        event.ignore(); self.hide()
class MacSnowMama(QWidget):
    def __init__(self):
        super().__init__()
        create_desktop_shortcut()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        sc = QApplication.primaryScreen(); self.dpr = sc.devicePixelRatio(); full, avail = sc.geometry(), sc.availableGeometry()
        self.setGeometry(full); self.w, self.h = full.width(), full.height()
        self.floor_y = avail.bottom() + 1 if avail.bottom() < full.bottom() - 5 else self.h - 48
        self.speed_mult = 1.0
        self.bank = build_sprite_bank(self.dpr, 1.0)
        self.plow_pm = make_plow_sprite(self.dpr)
        self.step = 6; self.cols = (self.w // self.step) + 2; self.pile = [0.0] * self.cols
        self.puffs, self.win_data, self.active_windows = [], {}, []
        self.tick, self.banner_alpha, self.plow_active, self.plow_x, self.beacon = 0, 255, False, -165.0, 0.0
        self.flakes = [{"x": random.uniform(0, self.w), "y": random.uniform(-self.h, self.floor_y), "sh": "heart" if i % 10 == 0 else "snow", "sp": i % 4, "sy": 0.9 + (i % 4) * 0.45, "dr": random.uniform(-0.25, 0.25), "sw": random.uniform(0, 6.28)} for i in range(85)]
        self.ctrl = ControlWindow(self)
        self.setup_tray()
        self.timer = QTimer(self); self.timer.timeout.connect(self.on_tick); self.timer.start(16); self.show(); self.ctrl.show()

    def setup_tray(self):
        self.tray = QSystemTrayIcon(QIcon(self.bank["heart"][3]), self)
        menu = QMenu()
        a1 = QAction("Instellingen openen", self); a1.triggered.connect(self.ctrl.show)
        a2 = QAction("Sneeuw stoppen", self); a2.triggered.connect(QApplication.quit)
        menu.addAction(a1); menu.addAction(a2); self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.ctrl.show() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    def set_mode(self, mode):
        for i, f in enumerate(self.flakes): f["sh"] = ("heart" if i % 8 == 0 else "snow") if mode == "mix" else mode

    def clear_snow(self):
        self.pile = [0.0] * self.cols
        for wd in self.win_data.values(): wd["pile"] = [0.0] * len(wd["pile"])

    def puff(self, x, y, boost=1.0):
        for _ in range(2):
            ang = random.uniform(-2.67, -0.47); spd = random.uniform(0.5, 1.3) * boost
            self.puffs.append({"x": x, "y": y - 1, "vx": math.cos(ang)*spd, "vy": math.sin(ang)*spd, "r": random.uniform(1.1, 2.0), "l": 1.0})

    def covered(self, px, py, idx):
        for i in range(idx):
            w = self.active_windows[i]; m = MAX_VENSTER + 25 if w["ok"] else 10
            if w["x"] - 4 <= px <= w["x"] + w["w"] + 4 and w["y"] - m <= py <= w["y"] + w["h"]: return True
        return False
    def on_tick(self):
        self.tick += 1; self.beacon += 0.22
        if self.tick > 320 and self.banner_alpha > 0: self.banner_alpha = max(0, self.banner_alpha - 3)
        if self.tick % 24 == 0:
            raw = get_open_windows(int(self.winId()), int(self.ctrl.winId()), self.floor_y); vis, seen = [], set()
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
        if not self.plow_active and max(self.pile) >= MAX_VLOER: self.plow_active, self.plow_x = True, -165.0
        if self.plow_active:
            self.plow_x += 3.0
            for i in range(self.cols):
                if self.plow_x + 30 <= i * self.step <= self.plow_x + 142 and self.pile[i] > 0.0:
                    if self.pile[i] > 3.0 and random.random() < 0.45: self.puff(self.plow_x + 142, self.floor_y - random.uniform(4, min(30.0, self.pile[i])), 1.4)
                    self.pile[i] = 0.0
            if self.plow_x > self.w + 185: self.plow_active = False
        for idx, w in enumerate(self.active_windows):
            if not w["ok"]: vis.append(w); continue
            wd = w["d"]; wp = wd["pile"]; wc = len(wp)
            for i in range(wc):
                if self.covered(w["x"] + i * self.step, w["y"], idx): wp[i] = 0.0
            if not wd["plow"] and max(wp) >= MAX_VENSTER: wd["plow"], wd["px"] = True, -80.0
            if wd["plow"]:
                wd["px"] += 2.2
                for i in range(wc):
                    if wd["px"] + 20 <= i * self.step <= wd["px"] + 80 and wp[i] > 0.0:
                        if wp[i] > 2.0 and random.random() < 0.35 and not self.covered(w["x"] + wd["px"] + 80, w["y"], idx):
                            self.puff(w["x"] + wd["px"] + 80, w["y"] - random.uniform(2, min(16.0, wp[i])), 1.1)
                        wp[i] = 0.0
                if wd["px"] > w["w"] + 80: wd["plow"] = False
            wd["pile"] = [wp[0]] + [(wp[i-1]+2*wp[i]+wp[i+1])/4.0 for i in range(1, wc-1)] + [wp[-1]] if wc > 2 else wp
        for f in self.flakes:
            py = f["y"]; f["y"] += f["sy"] * self.speed_mult; f["sw"] += 0.02; f["x"] = (f["x"] + math.sin(f["sw"]) * 0.3 + f["dr"]) % self.w
            landed = False
            for idx, w in enumerate(self.active_windows):
                if not w["ok"]: vis.append(w); continue
                if w["x"] <= f["x"] <= w["x"] + w["w"]:
                    wc = max(0, min(len(w["d"]["pile"]) - 1, int((f["x"] - w["x"]) // self.step)))
                    ts = w["y"] - w["d"]["pile"][wc]
                    if py <= ts + 4 and f["y"] >= ts and not self.covered(f["x"], w["y"], idx):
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
        self.puffs = [dict(p, x=p["x"]+p["vx"], y=p["y"]+p["vy"], vy=p["vy"]+0.11, l=p["l"]-0.045) for p in self.puffs if p["l"] > 0.05]
        for _ in range(2):
            self.pile = [self.pile[0]] + [(self.pile[i-1]+2*self.pile[i]+self.pile[i+1])/4.0 for i in range(1, self.cols-1)] + [self.pile[-1]]
        self.update()
    def draw_plow(self, p, px, py, sc=1.0):
        p.save(); p.translate(px, py); p.scale(sc, sc); p.drawPixmap(-22, -94, self.plow_pm); p.setPen(Qt.PenStyle.NoPen)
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
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for idx in range(len(self.active_windows) - 1, -1, -1):
            w = self.active_windows[idx]
            if not w["ok"]: vis.append(w); continue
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
        if self.banner_alpha > 0:
            bw, bh = 420, 48; bx = (self.w - bw) / 2.0; p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(25, 32, 48, int(self.banner_alpha * 0.85))); p.drawRoundedRect(QRectF(bx, 24, bw, bh), 14, 14)
            p.setPen(QColor(255, 240, 248, self.banner_alpha)); p.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            p.drawText(QRectF(bx, 24, bw, bh), Qt.AlignmentFlag.AlignCenter, "Speciaal voor mama ❄️ Made with ❤️ by Sjoerd")
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for pf in self.puffs:
            p.setBrush(QColor(255, 255, 255, int(pf["l"] * 190))); p.drawEllipse(QPointF(pf["x"], pf["y"]), pf["r"], pf["r"])
        for f in self.flakes:
            pm = self.bank[f["sh"]][f["sp"]]; p.drawPixmap(int(f["x"] - (pm.width() / self.dpr) / 2), int(f["y"] - (pm.height() / self.dpr) / 2), pm)

if __name__ == "__main__":
    app = QApplication(sys.argv); win = MacSnowMama(); sys.exit(app.exec())
