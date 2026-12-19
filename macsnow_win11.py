import sys, os, random, math, ctypes, subprocess
from ctypes import wintypes
from PyQt6.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu,
    QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QSlider, QPushButton
)
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QPixmap, QIcon, QAction, QPainterPath

MAX_VLOER = 60.0
MAX_VENSTER = 24.0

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
        lnk = os.path.join(desktop, "MacSnow.lnk")
        if os.path.exists(lnk):
            return
        ps = f'$s=(New-Object -COM WScript.Shell).CreateShortcut("{lnk}");$s.TargetPath="{exe}";$s.WorkingDirectory="{os.path.dirname(exe)}";$s.Save()'
        subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], creationflags=0x08000000)
    except Exception:
        pass

def get_open_windows(own_hwnd, ctrl_hwnd, floor_y):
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
def draw_shape_sprite(shape, sz, al, dpr):
    dim = int((sz * 2 + 8) * dpr)
    pm = QPixmap(dim, dim)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c = (dim / dpr) / 2.0
    p.translate(c, c)
    if shape == "snow":
        pen = QPen(QColor(255, 255, 255, al), max(1.0, sz * 0.17))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        for _ in range(6):
            p.rotate(60)
            p.drawLine(QPointF(0, 0), QPointF(0, -sz))
            by, bl = -sz * 0.58, sz * 0.34
            p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65))
            p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
    elif shape == "heart":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 115, 160, al))
        s = sz * 0.85
        hp = QPainterPath()
        hp.moveTo(0, s * 0.85)
        hp.cubicTo(-s * 1.1, s * 0.1, -s * 1.1, -s * 0.8, -s * 0.45, -s * 0.8)
        hp.cubicTo(-s * 0.15, -s * 0.8, 0, -s * 0.5, 0, -s * 0.5)
        hp.cubicTo(0, -s * 0.5, s * 0.15, -s * 0.8, s * 0.45, -s * 0.8)
        hp.cubicTo(s * 1.1, -s * 0.8, s * 1.1, s * 0.1, 0, s * 0.85)
        p.drawPath(hp)
    elif shape == "star":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 225, 75, al))
        sp = QPainterPath()
        for i in range(10):
            ang = math.radians(i * 36 - 90)
            rad = sz if i % 2 == 0 else sz * 0.42
            pt = QPointF(math.cos(ang) * rad, math.sin(ang) * rad)
            if i == 0: sp.moveTo(pt)
            else: sp.lineTo(pt)
        sp.closeSubpath()
        p.drawPath(sp)
    elif shape == "blossom":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 185, 215, al))
        for i in range(5):
            p.rotate(72)
            p.drawEllipse(QPointF(0, -sz * 0.52), sz * 0.34, sz * 0.5)
        p.setBrush(QColor(255, 220, 110, al))
        p.drawEllipse(QPointF(0, 0), sz * 0.22, sz * 0.22)
    p.end()
    return pm

def build_sprite_bank(dpr=1.0, scale_mult=1.0):
    sizes = [(s * scale_mult, al) for s, al in ((3.2, 190), (4.3, 210), (5.4, 230), (6.5, 250))]
    return {sh: [draw_shape_sprite(sh, s, al, dpr) for s, al in sizes] for sh in ("snow", "heart", "star", "blossom")}
class ControlWindow(QWidget):
    def __init__(self, snow_win):
        super().__init__()
        self.snow = snow_win
        self.setWindowTitle("MacSnow Control Panel")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedWidth(310)
        self.setStyleSheet("""
            QWidget { background-color: #161d2e; color: #f4f7ff; font-family: Arial; font-size: 13px; }
            QLabel#title { font-size: 16px; font-weight: bold; color: #7cc4ff; }
            QComboBox { background: #232d45; border: 1px solid #3a4a70; border-radius: 6px; padding: 6px; }
            QPushButton { background: #283552; border: none; border-radius: 7px; padding: 8px; font-weight: bold; }
            QPushButton:hover { background: #36476d; }
            QPushButton#plowBtn { background: #e07a16; color: white; }
            QPushButton#plowBtn:hover { background: #f28c28; }
            QPushButton#quitBtn { background: #4a2530; color: #ffb3c1; }
        """)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        t = QLabel("❄️ MacSnow Instellingen")
        t.setObjectName("title")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(t)

        lay.addWidget(QLabel("Kies het vormpje:"))
        self.cb_shape = QComboBox()
        self.cb_shape.addItems([
            "❄️ Sneeuwkristallen",
            "❤️ Hartjes",
            "⭐ Gouden Sterretjes",
            "🌸 Kersenbloesem",
            "🎉 Feestmix (Alles)"
        ])
        self.cb_shape.currentIndexChanged.connect(self.on_shape_change)
        lay.addWidget(self.cb_shape)

        self.lbl_spd = QLabel("Valsnelheid: 100%")
        lay.addWidget(self.lbl_spd)
        self.sl_spd = QSlider(Qt.Orientation.Horizontal)
        self.sl_spd.setRange(3, 25)
        self.sl_spd.setValue(10)
        self.sl_spd.valueChanged.connect(self.on_speed_change)
        lay.addWidget(self.sl_spd)

        self.lbl_sz = QLabel("Grootte van de vlokjes: 100%")
        lay.addWidget(self.lbl_sz)
        self.sl_sz = QSlider(Qt.Orientation.Horizontal)
        self.sl_sz.setRange(60, 180)
        self.sl_sz.setValue(100)
        self.sl_sz.valueChanged.connect(self.on_size_change)
        lay.addWidget(self.sl_sz)

        btn_plow = QPushButton("🚜 Sneeuwschuiver nu sturen")
        btn_plow.setObjectName("plowBtn")
        btn_plow.clicked.connect(self.snow.trigger_plow)
        lay.addWidget(btn_plow)

        row = QHBoxLayout()
        btn_clear = QPushButton("🧹 Sneeuw weg")
        btn_clear.clicked.connect(self.snow.clear_snow)
        btn_hide = QPushButton("🙈 Verberg venster")
        btn_hide.clicked.connect(self.hide)
        row.addWidget(btn_clear)
        row.addWidget(btn_hide)
        lay.addLayout(row)

        btn_quit = QPushButton("✖ MacSnow afsluiten")
        btn_quit.setObjectName("quitBtn")
        btn_quit.clicked.connect(QApplication.quit)
        lay.addWidget(btn_quit)

    def on_shape_change(self, idx):
        modes = ["snow", "heart", "star", "blossom", "mix"]
        self.snow.set_mode(modes[idx])

    def on_speed_change(self, val):
        self.snow.speed_mult = val / 10.0
        self.lbl_spd.setText(f"Valsnelheid: {int(val * 10)}%")

    def on_size_change(self, val):
        self.lbl_sz.setText(f"Grootte van de vlokjes: {val}%")
        self.snow.set_size_mult(val / 100.0)

    def closeEvent(self, event):
        event.ignore()
        self.hide()
            p.setBrush(QColor(255, 130, 0, 255))
            p.drawRoundedRect(lx, -67, 6, 6, 2, 2)
            p.setBrush(QColor(255, 190, 40, gl // 2))
            p.drawEllipse(QPointF(lx + 3, -64), 16, 16)
        for wx in (27, 84):
            p.setBrush(QColor(40, 44, 48, 255))
            p.drawEllipse(QPointF(wx, -11), 11, 11)
            p.setBrush(QColor(190, 200, 210, 255))
            p.drawEllipse(QPointF(wx, -11), 5.5, 5.5)
        blade = QPainterPath()
        blade.moveTo(106, -24)
        blade.lineTo(123, -38)
        blade.lineTo(138, 0)
        blade.lineTo(122, 0)
        blade.closeSubpath()
        p.setBrush(QColor(225, 55, 25, 250))
        p.drawPath(blade)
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
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.setPen(Qt.PenStyle.NoPen)
        for pf in self.puffs:
            p.setBrush(QColor(255, 255, 255, int(pf["l"] * 190)))
            p.drawEllipse(QPointF(pf["x"], pf["y"]), pf["r"], pf["r"])
        for f in self.flakes:
            pm = self.bank[f["sh"]][f["sp"]]
            p.drawPixmap(int(f["x"] - (pm.width() / self.dpr) / 2), int(f["y"] - (pm.height() / self.dpr) / 2), pm)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MacSnowWin11()
    sys.exit(app.exec())
