import sys
import os
import json
import time
import threading
from datetime import datetime
from PySide6.QtCore import Qt, QTimer, QTime, QDate
from PySide6.QtGui import QFont, QShortcut, QKeySequence, QPainter, QColor, QPen, QBrush
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QMenu, QDialog,
    QSlider, QPushButton, QTimeEdit, QDateEdit, QLineEdit,
    QListWidget, QMessageBox, QCheckBox, QHBoxLayout
)

if sys.platform == "win32":
    import winreg

APP_NAME = "DijitalSaat"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_NAME)
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def load_settings():
    defaults = {
        "size": 1.0, "alarms": [], "x": None, "y": None, "startup": True,
        "morning_enabled": True, "morning_time": "08:00",
        "evening_enabled": True, "evening_time": "17:55",
        "last_morning_date": "", "last_evening_date": ""
    }
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        defaults.update(saved)
    except (OSError, ValueError, TypeError):
        pass
    return defaults


def save_settings(data):
    os.makedirs(APP_DIR, exist_ok=True)
    temp = SETTINGS_FILE + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(temp, SETTINGS_FILE)


def set_startup(enabled):
    if sys.platform != "win32":
        return
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            if getattr(sys, "frozen", False):
                command = '"{}"'.format(sys.executable)
            else:
                command = '"{}" "{}"'.format(sys.executable, os.path.abspath(__file__))
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass


def speak_turkish(message):
    """Speak a Turkish greeting using the speech voice installed in Windows."""
    try:
        import pyttsx3
        engine = pyttsx3.init("sapi5" if sys.platform == "win32" else None)
        engine.setProperty("rate", 155)
        engine.setProperty("volume", 1.0)
        for voice in engine.getProperty("voices"):
            identity = (str(voice.id) + " " + str(voice.name) + " " +
                        " ".join(str(x) for x in getattr(voice, "languages", []))).lower()
            if any(tag in identity for tag in ("turkish", "tr-tr", "tolga", "tr_tr")):
                engine.setProperty("voice", voice.id)
                break
        engine.say(message)
        engine.runAndWait()
        engine.stop()
    except Exception:
        pass


def play_dingdong():
    if sys.platform == "win32":
        try:
            import winsound
            for _ in range(3):
                winsound.Beep(880, 250)
                time.sleep(0.12)
                winsound.Beep(660, 420)
                time.sleep(0.25)
            return
        except Exception:
            pass
    try:
        from PySide6.QtWidgets import QApplication
        QApplication.beep()
    except Exception:
        pass


class ReminderPopup(QWidget):
    def __init__(self, message):
        super().__init__(None, Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setWindowTitle("Hatırlatma")
        self.setFixedSize(340, 220)
        self.setStyleSheet(
            "QWidget{background:#fff2bd;border:2px solid #d6b85d;border-radius:14px;}"
            "QLabel{border:0;color:#45391f;}"
            "QPushButton{background:#80672e;color:white;border:0;border-radius:7px;padding:9px;}"
        )
        layout = QVBoxLayout(self)
        title = QLabel("✎  HATIRLATMA")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        body = QLabel(message or "Hatırlatma zamanı!")
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.setFont(QFont("Segoe UI", 15, QFont.Weight.DemiBold))
        close = QPushButton("Tamam")
        close.clicked.connect(self.close)
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(body)
        layout.addStretch()
        layout.addWidget(close)
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 30, screen.bottom() - self.height() - 70)
        self.show()
        threading.Thread(target=play_dingdong, daemon=True).start()


class AlarmDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle("Alarm ve hatırlatmalar")
        self.resize(520, 410)
        layout = QVBoxLayout(self)
        fields = QHBoxLayout()
        self.date = QDateEdit(QDate.currentDate())
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat("dd.MM.yyyy")
        self.clock = QTimeEdit(QTime.currentTime().addSecs(60))
        self.clock.setDisplayFormat("HH:mm")
        fields.addWidget(QLabel("Tarih"))
        fields.addWidget(self.date)
        fields.addWidget(QLabel("Saat"))
        fields.addWidget(self.clock)
        layout.addLayout(fields)
        self.note = QLineEdit()
        self.note.setPlaceholderText("Hatırlatma notu")
        layout.addWidget(self.note)
        self.daily = QCheckBox("Her gün tekrarla")
        layout.addWidget(self.daily)
        self.list = QListWidget()
        layout.addWidget(self.list)
        actions = QHBoxLayout()
        add = QPushButton("Alarm ekle")
        delete = QPushButton("Seçileni sil")
        add.clicked.connect(self.add_alarm)
        delete.clicked.connect(self.delete_alarm)
        actions.addWidget(add)
        actions.addWidget(delete)
        layout.addLayout(actions)
        done = QPushButton("Kapat")
        done.clicked.connect(self.accept)
        layout.addWidget(done)
        self.refresh()

    def refresh(self):
        self.list.clear()
        for alarm in self.owner.data["alarms"]:
            date_text = "Her gün" if alarm.get("daily") else alarm.get("date", "")
            self.list.addItem("{}  {}  —  {}".format(
                date_text, alarm.get("time", ""), alarm.get("note", "")))

    def add_alarm(self):
        note = self.note.text().strip()
        if not note:
            QMessageBox.information(self, "Eksik bilgi", "Lütfen hatırlatma notunu yaz.")
            return
        self.owner.data["alarms"].append({
            "date": self.date.date().toString("yyyy-MM-dd"),
            "time": self.clock.time().toString("HH:mm"),
            "note": note,
            "daily": self.daily.isChecked(),
            "enabled": True
        })
        self.owner.persist()
        self.refresh()
        self.note.clear()

    def delete_alarm(self):
        index = self.list.currentRow()
        if index >= 0:
            self.owner.data["alarms"].pop(index)
            self.owner.persist()
            self.refresh()


class SettingsDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle("Saat ayarları")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Saat boyutu"))
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(70, 180)
        self.slider.setValue(int(owner.data.get("size", 1.0) * 100))
        layout.addWidget(self.slider)
        self.startup = QCheckBox("Windows açıldığında otomatik başlat")
        self.startup.setChecked(owner.data.get("startup", True))
        layout.addWidget(self.startup)

        layout.addWidget(QLabel("Sabah selamlaması"))
        self.morning_enabled = QCheckBox("Bilgisayar sabah açıldığında 'Günaydın patron' desin")
        self.morning_enabled.setChecked(owner.data.get("morning_enabled", True))
        layout.addWidget(self.morning_enabled)
        self.morning_time = QTimeEdit(QTime.fromString(owner.data.get("morning_time", "08:00"), "HH:mm"))
        self.morning_time.setDisplayFormat("HH:mm")
        morning_row = QHBoxLayout()
        morning_row.addWidget(QLabel("Sabah saati"))
        morning_row.addWidget(self.morning_time)
        layout.addLayout(morning_row)

        layout.addWidget(QLabel("Akşam selamlaması"))
        self.evening_enabled = QCheckBox("Saatinde 'İyi akşamlar patron' desin")
        self.evening_enabled.setChecked(owner.data.get("evening_enabled", True))
        layout.addWidget(self.evening_enabled)
        self.evening_time = QTimeEdit(QTime.fromString(owner.data.get("evening_time", "17:55"), "HH:mm"))
        self.evening_time.setDisplayFormat("HH:mm")
        evening_row = QHBoxLayout()
        evening_row.addWidget(QLabel("Akşam saati"))
        evening_row.addWidget(self.evening_time)
        layout.addLayout(evening_row)

        save = QPushButton("Uygula")
        save.clicked.connect(self.apply)
        layout.addWidget(save)

    def apply(self):
        self.owner.data["size"] = self.slider.value() / 100
        self.owner.data["startup"] = self.startup.isChecked()
        self.owner.data["morning_enabled"] = self.morning_enabled.isChecked()
        self.owner.data["morning_time"] = self.morning_time.time().toString("HH:mm")
        self.owner.data["evening_enabled"] = self.evening_enabled.isChecked()
        self.owner.data["evening_time"] = self.evening_time.time().toString("HH:mm")
        self.owner.resize_clock()
        self.owner.persist()
        try:
            set_startup(self.startup.isChecked())
        except OSError as error:
            QMessageBox.warning(self, "Başlangıç ayarı", str(error))

        # Close only the settings window; keep the desktop clock running.
        self.accept()


class DigitalClock(QWidget):
    def __init__(self):
        super().__init__()
        self.data = load_settings()
        self.reminder_windows = []
        self.fired = set()
        self.drag_position = None
        self.setWindowTitle("Dijital Duvar Saati")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("clockWindow")
        self.settings_dialog = None
        self.alarm_dialog = None
        self.time_label = QLabel()
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.date_label = QLabel()
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.date_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.time_label.setStyleSheet("color:#ffffff;border:0;")
        self.date_label.setStyleSheet("color:#dce8f5;border:0;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 10, 18, 10)
        layout.addWidget(self.time_label)
        layout.addWidget(self.date_label)
        self.resize_clock()
        self.quit_shortcut = QShortcut(QKeySequence("Ctrl+Alt+Q"), self)
        self.quit_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.quit_shortcut.activated.connect(self.close_app)
        if self.data.get("x") is not None and self.data.get("y") is not None:
            self.move(int(self.data["x"]), int(self.data["y"]))
        else:
            self.move_to_corner()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(500)
        self.update_clock()
        self.show()

    def move_to_corner(self):
        area = QApplication.primaryScreen().availableGeometry()
        self.move(area.right() - self.width() - 24, area.top() + 24)

    def resize_clock(self):
        scale = float(self.data.get("size", 1.0))
        self.resize(int(310 * scale), int(112 * scale))
        self.time_label.setFont(QFont("Segoe UI", max(20, int(47 * scale)), QFont.Weight.Light))
        self.date_label.setFont(QFont("Segoe UI", max(10, int(14 * scale))))
        # The frame is styled on the named top-level window in __init__.
        # Keep this method limited to sizing so resizing cannot erase the frame.

    def paintEvent(self, event):
        # Draw the translucent panel and its border directly, independent of QSS.
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        panel = self.rect().adjusted(2, 2, -2, -2)
        painter.setPen(QPen(QColor(255, 255, 255, 245), 3))
        painter.setBrush(QBrush(QColor(17, 25, 39, 185)))
        painter.drawRoundedRect(panel, 16, 16)
        painter.end()

    def persist(self):
        self.data["x"] = self.x()
        self.data["y"] = self.y()
        save_settings(self.data)

    def update_clock(self):
        now = datetime.now()
        self.time_label.setText(now.strftime("%H:%M:%S"))
        weekdays = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
        months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
                  "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
        self.date_label.setText("{}  •  {} {} {}".format(
            weekdays[now.weekday()], now.day, months[now.month - 1], now.year))
        self.check_alarms(now)
        self.check_greetings(now)

    def check_greetings(self, now):
        today = now.strftime("%Y-%m-%d")
        current = now.strftime("%H:%M")
        # On startup after the morning time, greet immediately; never greet after noon.
        if self.data.get("morning_enabled", True):
            morning_time = self.data.get("morning_time", "08:00")
            if current >= morning_time and now.hour < 12 and self.data.get("last_morning_date") != today:
                self.data["last_morning_date"] = today
                self.persist()
                threading.Thread(target=speak_turkish, args=("Günaydın patron",), daemon=True).start()

        if self.data.get("evening_enabled", True):
            evening_time = self.data.get("evening_time", "17:55")
            if current == evening_time and self.data.get("last_evening_date") != today:
                self.data["last_evening_date"] = today
                self.persist()
                threading.Thread(target=speak_turkish, args=("İyi akşamlar patron",), daemon=True).start()

    def check_alarms(self, now):
        minute_key = now.strftime("%Y-%m-%d %H:%M")
        for alarm in self.data.get("alarms", []):
            if not alarm.get("enabled", True) or alarm.get("time") != now.strftime("%H:%M"):
                continue
            if alarm.get("daily") or alarm.get("date") == now.strftime("%Y-%m-%d"):
                key = "{}|{}".format(minute_key, id(alarm))
                if key not in self.fired:
                    self.fired.add(key)
                    popup = ReminderPopup(alarm.get("note", "Hatırlatma zamanı!"))
                    self.reminder_windows.append(popup)
                    popup.destroyed.connect(lambda: self.reminder_windows.clear())

    def show_clock_menu(self, global_position):
        menu = QMenu(self)
        settings = menu.addAction("⚙  Ayarlar")
        alarms = menu.addAction("◷  Alarm / Hatırlatma")
        menu.addSeparator()
        corner = menu.addAction("Sağ üst köşeye taşı")
        exit_action = menu.addAction("✕  Kapat")
        chosen = menu.exec(global_position)

        if chosen == settings:
            self.open_settings()
        elif chosen == alarms:
            self.open_alarms()
        elif chosen == corner:
            self.move_to_corner()
            self.persist()
        elif chosen == exit_action:
            self.close_app()

    def open_settings(self):
        # Modeless dialog: closing settings must never close the desktop clock.
        if self.settings_dialog is None:
            self.settings_dialog = SettingsDialog(self)
            self.settings_dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
            self.settings_dialog.destroyed.connect(lambda: setattr(self, "settings_dialog", None))
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def open_alarms(self):
        # Modeless dialog: alarm management is independent from the clock window.
        if self.alarm_dialog is None:
            self.alarm_dialog = AlarmDialog(self)
            self.alarm_dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
            self.alarm_dialog.destroyed.connect(lambda: setattr(self, "alarm_dialog", None))
        self.alarm_dialog.refresh()
        self.alarm_dialog.show()
        self.alarm_dialog.raise_()
        self.alarm_dialog.activateWindow()

    def close_app(self):
        """Stop the clock and terminate the application cleanly."""
        self.persist()
        self.timer.stop()
        self.hide()
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def contextMenuEvent(self, event):
        self.show_clock_menu(event.globalPos())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.show_clock_menu(event.globalPosition().toPoint())
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return

    def mouseMoveEvent(self, event):
        if self.drag_position is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_position = None
        self.persist()
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_app()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        self.persist()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Dijital Duvar Saati")
    # Closing a settings/alarm dialog must never quit the desktop clock.
    app.setQuitOnLastWindowClosed(False)
    clock = DigitalClock()
    if sys.platform == "win32" and clock.data.get("startup", True):
        try:
            set_startup(True)
        except OSError:
            pass
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
