"""Isik Iletisim icin sifirdan tasarlanan arayuz tokenlari ve stilleri."""
import os
import tempfile

from PyQt6 import sip
from PyQt6.QtCore import QDate, QEvent, QLocale, QObject, QPointF, QRectF, QSettings, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QPainter, QPalette, QPen, QPixmap, QTextCharFormat
from PyQt6.QtWidgets import (
    QAbstractItemView, QCalendarWidget, QComboBox, QDateEdit,
    QLabel, QPushButton, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTableWidget
)

TEMALAR = {
    "acik": dict(
        RAIL="#0F1419", RAIL_USTU="#1B232C", RAIL_AKTIF="#1F2B38", RAIL_YAZI="#8A98A8", RAIL_SECILI="#FFFFFF",
        SEC="#EFF2F5", SEC_USTU="#E4E9EE", SEC_KENAR="#CBD3DC", SEC_AKTIF="#0A6C74",
        VURGU="#0A6C74", VURGU_USTU="#08555C", VURGU_YAZI="#FFFFFF",
        ZEMIN="#F2F4F6", YUZEY="#FFFFFF", YAZI="#111820", CIZGI="#E1E6EB",
        SOLUK="#5C6875", SEKME="#5C6875", SEKME_USTU="#E7F2F3", KENARLIK="#C9D2DC",
        DUGME_USTU="#F0F3F6", DUGME_BASILI="#E3E8EE", ALTERNATIF="#F8FAFB", IZGARA="#EBF0F4",
        BASLIK="#EDF1F4", BASLIK_YAZI="#34404D", MENU_YAZI="#34404D", MENU_USTU="#EFF2F5",
        SECILI="#E5F2F3", IPUCU="#82909E", PASIF="#9AA6B2",
        TEHLIKE="#B91C1C", TEHLIKE_KENAR="#F2BFBF", TEHLIKE_ZEMIN="#FEF2F2",
        olumlu="#047857", uyari="#B45309", olumsuz="#B91C1C",
        dusuk_zemin="#FEE2E2", dusuk_yazi="#991B1B", stok_zemin="#B91C1C",
        olumlu_zemin="#E4F6EE", uyari_zemin="#FEF3C7", olumsuz_zemin="#FEE2E2"),
    "koyu": dict(
        RAIL="#080B0E", RAIL_USTU="#131920", RAIL_AKTIF="#1A252F", RAIL_YAZI="#728090", RAIL_SECILI="#FFFFFF",
        SEC="#182028", SEC_USTU="#212B35", SEC_KENAR="#2F3C48", SEC_AKTIF="#2BB5C0",
        VURGU="#239CA6", VURGU_USTU="#31B3BE", VURGU_YAZI="#04181A",
        ZEMIN="#0D1217", YUZEY="#131A22", YAZI="#E8EEF3", CIZGI="#212C37",
        SOLUK="#8B99A7", SEKME="#8B99A7", SEKME_USTU="#1B2530", KENARLIK="#303E4C",
        DUGME_USTU="#1B242E", DUGME_BASILI="#23303C", ALTERNATIF="#161E27", IZGARA="#1D2732",
        BASLIK="#1B242E", BASLIK_YAZI="#C2CDD7", MENU_YAZI="#C2CDD7", MENU_USTU="#1B242E",
        SECILI="#113136", IPUCU="#647382", PASIF="#4A5765",
        TEHLIKE="#F87171", TEHLIKE_KENAR="#6E2D2D", TEHLIKE_ZEMIN="#331A1A",
        olumlu="#34D399", uyari="#FBBF24", olumsuz="#F87171",
        dusuk_zemin="#331A1A", dusuk_yazi="#FCA5A5", stok_zemin="#991B1B",
        olumlu_zemin="#0C2D22", uyari_zemin="#33250B", olumsuz_zemin="#331A1A"),
}
_aktif = "acik"
KENAR = dict(vurgu="#0A6C74")


def renk(ad):
    return TEMALAR[_aktif][ad]


def koyu_mu():
    return _aktif == "koyu"


def _oklar(renk_kodu):
    yollar = {}
    for ad, n in (("asagi", (3, 5, 8, 11, 13, 5)), ("yukari", (3, 11, 8, 5, 13, 11)),
                  ("sol", (10, 3, 5, 8, 10, 13)), ("sag", (6, 3, 11, 8, 6, 13))):
        resim = QPixmap(32, 32)
        resim.fill(Qt.GlobalColor.transparent)
        c = QPainter(resim)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        c.scale(2, 2)
        c.setPen(QPen(QColor(renk_kodu), 1.8))
        c.drawPolyline([QPointF(n[i], n[i + 1]) for i in (0, 2, 4)])
        c.end()
        yol = os.path.join(tempfile.gettempdir(), f"isik_{ad}_{renk_kodu[1:]}.png")
        resim.save(yol)
        yollar[ad] = yol.replace("\\", "/")
    return yollar


def qss_uret(r):
    ok = _oklar(r["SOLUK"])
    return f"""
QTabWidget::pane {{ border: none; }}

QFrame#ray {{ background: {r["RAIL"]}; border-right: 1px solid #000000; }}
QFrame#ray QToolButton {{ background: transparent; color: {r["RAIL_YAZI"]}; border: none;
    border-radius: 8px; padding: 4px 2px; font-size: 7.5pt; font-weight: 600; }}
QFrame#ray QToolButton:hover {{ background: {r["RAIL_USTU"]}; color: {r["RAIL_SECILI"]}; }}
QFrame#ray QToolButton:checked {{ background: {r["RAIL_AKTIF"]}; color: {r["RAIL_SECILI"]};
    border-left: 3px solid {r["VURGU"]}; }}

QFrame#ustCubuk {{ background: {r["YUZEY"]}; border-bottom: 1px solid {r["CIZGI"]}; }}
QFrame#ustCubuk QLabel#marka {{ color: {r["YAZI"]}; font-size: 12pt; font-weight: 700; }}
QFrame#ustCubuk QLabel#sayfaAd {{ color: {r["SOLUK"]}; font-size: 10pt; font-weight: 600; }}
QFrame#ustCubuk QLineEdit#globalAra {{ background: {r["ZEMIN"]}; border: 1px solid {r["CIZGI"]};
    border-radius: 8px; padding: 5px 12px; font-size: 9.5pt; min-height: 22px; }}
QFrame#ustCubuk QLineEdit#globalAra:focus {{ border: 1.5px solid {r["VURGU"]}; background: {r["YUZEY"]}; }}

QPushButton {{ background: {r["YUZEY"]}; color: {r["YAZI"]}; border: 1px solid {r["KENARLIK"]};
    border-radius: 7px; padding: 6px 14px; min-height: 20px; font-weight: 600; }}
QPushButton:hover {{ border-color: {r["VURGU"]}; background: {r["DUGME_USTU"]}; }}
QPushButton:pressed {{ background: {r["DUGME_BASILI"]}; }}
QPushButton:disabled {{ color: {r["PASIF"]}; border-color: {r["CIZGI"]}; background: {r["ZEMIN"]}; }}
QPushButton:default, QPushButton[tur="ana"] {{ background: {r["VURGU"]};
    color: {r["VURGU_YAZI"]}; border-color: {r["VURGU"]}; }}
QPushButton:default:hover, QPushButton[tur="ana"]:hover {{ background: {r["VURGU_USTU"]}; }}
QPushButton[tur="tehlike"] {{ color: {r["TEHLIKE"]}; border-color: {r["TEHLIKE_KENAR"]}; }}
QPushButton[tur="tehlike"]:hover {{ background: {r["TEHLIKE_ZEMIN"]}; border-color: {r["TEHLIKE"]}; }}
QPushButton[tur="hap"] {{ background: {r["SEC"]}; border: 1px solid transparent;
    border-radius: 14px; padding: 4px 14px; min-height: 20px; color: {r["SOLUK"]}; font-weight: 600; }}
QPushButton[tur="hap"]:checked {{ background: {r["YAZI"]}; color: {r["YUZEY"]}; }}
QPushButton[tur="posTahsil"] {{ background: {r["VURGU"]}; color: {r["VURGU_YAZI"]};
    border: none; border-radius: 9px; padding: 12px 16px; font-size: 12pt; font-weight: 700; min-height: 44px; }}
QPushButton[tur="posTahsil"]:hover {{ background: {r["VURGU_USTU"]}; }}
QPushButton[tur="posTahsil"]:disabled {{ background: {r["CIZGI"]}; color: {r["PASIF"]}; }}
QPushButton[tur="odeme"] {{ background: {r["ZEMIN"]}; color: {r["YAZI"]};
    border: 1px solid {r["CIZGI"]}; border-radius: 7px; padding: 7px 6px; min-height: 20px; font-size: 9pt; }}
QPushButton[tur="odeme"]:checked {{ background: {r["SECILI"]}; color: {r["VURGU"]};
    border: 1.5px solid {r["VURGU"]}; font-weight: 700; }}

QLineEdit {{ background: {r["YUZEY"]}; border: 1px solid {r["KENARLIK"]};
    border-radius: 7px; padding: 6px 10px; }}
QLineEdit:focus {{ border: 1.5px solid {r["VURGU"]}; }}
QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {{ min-height: 32px; background: {r["SEC"]};
    border: 1px solid {r["SEC_KENAR"]}; border-radius: 7px; padding: 0 28px 0 10px; font-weight: 600; }}
QComboBox:hover, QDateEdit:hover {{ background: {r["SEC_USTU"]}; border-color: {r["SOLUK"]}; }}
QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border: 1.5px solid {r["VURGU"]}; }}
QComboBox:disabled, QDateEdit:disabled {{ color: {r["PASIF"]}; background: {r["ZEMIN"]}; }}
QComboBox::drop-down, QDateEdit::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 26px; border: none; }}
QComboBox::down-arrow, QDateEdit::down-arrow {{ image: url({ok["asagi"]}); width: 11px; height: 11px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 24px; border: none; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 24px; border: none; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url({ok["yukari"]}); width: 9px; height: 9px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url({ok["asagi"]}); width: 9px; height: 9px; }}
QComboBox QAbstractItemView {{ background: {r["YUZEY"]}; border: 1px solid {r["KENARLIK"]};
    border-radius: 7px; padding: 4px; outline: 0; }}
QComboBox QAbstractItemView::item {{ min-height: 32px; padding: 0 10px; border-radius: 5px; color: {r["YAZI"]}; }}
QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected {{
    background: {r["VURGU"]}; color: {r["VURGU_YAZI"]}; }}

QTableWidget {{ background: {r["YUZEY"]}; alternate-background-color: {r["ALTERNATIF"]};
    border: 1px solid {r["CIZGI"]}; border-radius: 8px;
    selection-background-color: {r["SECILI"]}; selection-color: {r["YAZI"]}; }}
QTableWidget::item {{ border-bottom: 1px solid {r["IZGARA"]}; padding: 0 6px; }}
QTableWidget::item:selected {{ background: {r["SECILI"]}; color: {r["YAZI"]}; }}
QHeaderView::section {{ background: {r["ALTERNATIF"]}; color: {r["SOLUK"]}; border: none;
    border-bottom: 1px solid {r["CIZGI"]}; padding: 9px 10px; font-weight: 600; font-size: 8.8pt; }}
QTableWidget QSpinBox {{ min-height: 24px; padding: 0 4px; border-radius: 4px; font-weight: 700; }}
QTableWidget QPushButton {{ padding: 0; min-height: 24px; border-radius: 4px; }}
QSpinBox[durum="uyari"] {{ color: {r["uyari"]}; }}
QSpinBox[durum="olumsuz"] {{ color: {r["olumsuz"]}; }}

QFrame#panel, QFrame#kart {{ background: {r["YUZEY"]}; border: 1px solid {r["CIZGI"]}; border-radius: 10px; }}
QFrame#panel QLabel, QFrame#kart QLabel {{ background: transparent; }}
QFrame#ayrac {{ background: {r["CIZGI"]}; }}
QFrame#pencere {{ background: {r["YUZEY"]}; border: 1px solid {r["KENARLIK"]}; border-radius: 10px; }}

QLabel#baslik {{ font-size: 18pt; font-weight: 700; }}
QLabel#bolum {{ font-size: 10.5pt; font-weight: 700; }}
QLabel#soluk, QLabel#kartAd, QLabel#alanAd {{ color: {r["SOLUK"]}; font-size: 8.8pt; }}
QLabel#kartDeger {{ font-size: 18pt; font-weight: 700; }}
QLabel#toplam {{ font-size: 16pt; font-weight: 700; }}
QLabel#pencereBaslik {{ font-size: 14pt; font-weight: 700; }}
QLabel#bosMesaj {{ color: {r["SOLUK"]}; background: transparent; }}

QPushButton#pencereDugme, QPushButton#kapatDugme {{ background: transparent; color: {r["SOLUK"]};
    border: none; border-radius: 0; padding: 0; min-height: 0; font-size: 11pt; }}
QPushButton#pencereDugme:hover {{ background: {r["SEC"]}; color: {r["YAZI"]}; }}
QPushButton#kapatDugme:hover {{ background: #B91C1C; color: #FFFFFF; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; }}
QScrollBar::handle:vertical {{ background: {r["KENARLIK"]}; border-radius: 4px; min-height: 28px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QCheckBox {{ spacing: 8px; }}
QListWidget {{ background: {r["YUZEY"]}; border: 1px solid {r["CIZGI"]}; border-radius: 7px; padding: 4px; outline: 0; }}
QListWidget#uyumlu::item {{ min-height: 26px; }}
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {r["YUZEY"]}; border-bottom: 1px solid {r["CIZGI"]}; min-height: 40px; }}
QCalendarWidget QToolButton {{ background: transparent; color: {r["YAZI"]}; border: none; border-radius: 6px; padding: 5px 8px; font-weight: 700; }}
QCalendarWidget QToolButton:hover {{ background: {r["SECILI"]}; }}
QCalendarWidget QToolButton::menu-indicator {{ image: none; }}
QCalendarWidget QToolButton#qt_calendar_prevmonth {{ qproperty-icon: url({ok["sol"]}); }}
QCalendarWidget QToolButton#qt_calendar_nextmonth {{ qproperty-icon: url({ok["sag"]}); }}
QCalendarWidget QAbstractItemView {{ background: {r["YUZEY"]}; color: {r["YAZI"]}; border: none; outline: 0;
    selection-background-color: {r["VURGU"]}; selection-color: {r["VURGU_YAZI"]}; }}
"""


_SIMGELER = [
    [("d", 3, 3, 8, 8), ("d", 13, 3, 8, 8), ("d", 3, 13, 8, 8), ("d", 13, 13, 8, 8)],
    [("d", 4, 7, 16, 13), ("c", 4, 7, 7, 3, 17, 3, 20, 7), ("c", 10, 11, 14, 11)],
    [("c", 3, 4, 6, 4, 8, 15, 18, 15, 21, 7, 7, 7), ("e", 8, 18, 3, 3), ("e", 16, 18, 3, 3)],
    [("c", 12, 3, 12, 14), ("c", 7, 9, 12, 14, 17, 9), ("c", 4, 16, 4, 21, 20, 21, 20, 16)],
    [("c", 12, 3, 21, 8, 12, 13, 3, 8, 12, 3), ("c", 3, 12, 12, 17, 21, 12), ("c", 3, 16, 12, 21, 21, 16)],
    [("c", 15, 3, 11, 5, 11, 10, 3, 18, 6, 21, 14, 13, 19, 13, 21, 9, 18, 10, 14, 6, 15, 3)],
    [("e", 8, 3, 8, 8), ("c", 4, 21, 4, 17, 8, 14, 16, 14, 20, 17, 20, 21)],
    [("c", 4, 3, 4, 21, 21, 21), ("c", 9, 17, 9, 12), ("c", 14, 17, 14, 7), ("c", 19, 17, 19, 10)],
    [("d", 3, 6, 18, 13), ("c", 3, 10, 21, 10), ("c", 7, 15, 11, 15)],
]


def _ciz(sekiller, renk_kodu):
    resim = QPixmap(40, 40)
    resim.setDevicePixelRatio(2)
    resim.fill(Qt.GlobalColor.transparent)
    c = QPainter(resim)
    c.setRenderHint(QPainter.RenderHint.Antialiasing)
    c.scale(20 / 24, 20 / 24)
    kalem = QPen(QColor(renk_kodu), 1.8)
    kalem.setCapStyle(Qt.PenCapStyle.RoundCap)
    kalem.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    c.setPen(kalem)
    for tur, *n in sekiller:
        if tur == "d":
            c.drawRoundedRect(QRectF(*n), 2, 2)
        elif tur == "e":
            c.drawEllipse(QRectF(*n))
        else:
            c.drawPolyline([QPointF(x, y) for x, y in zip(n[::2], n[1::2])])
    c.end()
    return resim


def ray_simgesi(sira):
    simge = QIcon(_ciz(_SIMGELER[sira], renk("RAIL_YAZI")))
    simge.addPixmap(_ciz(_SIMGELER[sira], renk("RAIL_SECILI")), QIcon.Mode.Active)
    simge.addPixmap(_ciz(_SIMGELER[sira], renk("RAIL_SECILI")), QIcon.Mode.Selected)
    return simge


def menu_simgesi(sira):
    return ray_simgesi(sira)


class YuvarlakListe(QObject):
    def eventFilter(self, nesne, olay):
        if olay.type() == QEvent.Type.Polish and isinstance(nesne, QComboBox):
            kutu = nesne.view().window()
            kutu.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
            kutu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        return False


def tema_uygula(app):
    app.setStyle("Fusion")
    app.installEventFilter(YuvarlakListe(app))
    font = app.font()
    font.setPointSize(9)
    app.setFont(font)
    secim = _ayarlar().value("tema")
    if secim not in TEMALAR:
        secim = "acik"
    _boya(app, secim)


def tema_degistir():
    _boya(QGuiApplication.instance(), "acik" if koyu_mu() else "koyu")
    _ayarlar().setValue("tema", _aktif)


def _ayarlar():
    return QSettings("IsikIletisim_POS", "Arayuz")


def _boya(app, ad):
    global _aktif
    _aktif = ad
    r = TEMALAR[ad]
    ipuclari = app.styleHints()
    if hasattr(ipuclari, "setColorScheme"):
        ipuclari.setColorScheme(Qt.ColorScheme.Dark if koyu_mu() else Qt.ColorScheme.Light)
    p = QPalette()
    R = QPalette.ColorRole
    for rol, anahtar in ((R.Window, "ZEMIN"), (R.WindowText, "YAZI"), (R.Base, "YUZEY"),
                         (R.AlternateBase, "ALTERNATIF"), (R.Text, "YAZI"), (R.Button, "YUZEY"),
                         (R.ButtonText, "YAZI"), (R.Highlight, "VURGU"),
                         (R.HighlightedText, "VURGU_YAZI"), (R.PlaceholderText, "IPUCU"),
                         (R.ToolTipBase, "YUZEY"), (R.ToolTipText, "YAZI")):
        p.setColor(rol, QColor(r[anahtar]))
    app.setPalette(p)
    app.setStyleSheet(qss_uret(r))
    for w in app.allWidgets():
        if isinstance(w, QCalendarWidget):
            takvim_boya(w)


def telefon_logosu(boyut=64):
    resim = QPixmap(boyut * 2, boyut * 2)
    resim.setDevicePixelRatio(2)
    resim.fill(Qt.GlobalColor.transparent)
    c = QPainter(resim)
    c.setRenderHint(QPainter.RenderHint.Antialiasing)
    c.scale(boyut / 32, boyut / 32)
    c.setPen(Qt.PenStyle.NoPen)
    c.setBrush(QColor("#0A6C74"))
    c.drawRoundedRect(QRectF(0, 0, 32, 32), 8, 8)
    c.setPen(QPen(QColor("#FFFFFF"), 1.9))
    c.setBrush(Qt.BrushStyle.NoBrush)
    c.drawRoundedRect(QRectF(10, 5.5, 12, 21), 2.5, 2.5)
    c.drawLine(QPointF(14, 22.5), QPointF(18, 22.5))
    c.setPen(Qt.PenStyle.NoPen)
    c.setBrush(QColor("#7CE8F0"))
    c.drawEllipse(QRectF(14.3, 10.5, 3.4, 3.4))
    c.end()
    return resim


def logo_simgesi():
    return QIcon(telefon_logosu(64))


def takvim_boya(takvim):
    baslik, gun = QTextCharFormat(), QTextCharFormat()
    baslik.setForeground(QColor(renk("SOLUK")))
    baslik.setBackground(QColor(renk("YUZEY")))
    takvim.setHeaderTextFormat(baslik)
    gun.setForeground(QColor(renk("YAZI")))
    for g in Qt.DayOfWeek:
        takvim.setWeekdayTextFormat(g, baslik if g in (Qt.DayOfWeek.Saturday, Qt.DayOfWeek.Sunday) else gun)


def takvim_hazirla(kutu):
    turkce = QLocale(QLocale.Language.Turkish)
    kutu.setLocale(turkce)
    kutu.setDisplayFormat("d MMMM yyyy")
    takvim = kutu.calendarWidget()
    takvim.setLocale(turkce)
    takvim.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
    takvim.setGridVisible(False)
    takvim.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
    takvim.setMinimumSize(300, 260)
    takvim_boya(takvim)


SEVIYE = Qt.ItemDataRole.UserRole + 1


def stok_seviyesi(stok, min_stok):
    if stok <= 0:
        return "olumsuz"
    return "uyari" if stok < min_stok else "olumlu"


class Rozet(QStyledItemDelegate):
    def paint(self, c, secenek, indeks):
        s = QStyleOptionViewItem(secenek)
        self.initStyleOption(s, indeks)
        metin, s.text = s.text, ""
        s.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem, s, c, s.widget)
        seviye = indeks.data(SEVIYE)
        if not seviye:
            return
        zm = {"olumlu": "olumlu_zemin", "uyari": "uyari_zemin", "olumsuz": "olumsuz_zemin", "bilgi": "SECILI", "notr": "SEC"}
        yz = {"olumlu": "olumlu", "uyari": "uyari", "olumsuz": "olumsuz", "bilgi": "VURGU", "notr": "SOLUK"}
        c.save()
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = s.font
        font.setPointSize(8)
        font.setBold(True)
        c.setFont(font)
        en = max(62, c.fontMetrics().horizontalAdvance(metin) + 18)
        alan = QRectF(s.rect.x() + 8, s.rect.center().y() - 10, en, 20)
        c.setBrush(QColor(renk(zm.get(seviye, "SEC"))))
        c.setPen(QPen(QColor(renk(yz.get(seviye, "SOLUK"))), 0.8))
        c.drawRoundedRect(alan, 10, 10)
        c.setPen(QColor(renk(yz.get(seviye, "SOLUK"))))
        c.drawText(alan, Qt.AlignmentFlag.AlignCenter, metin)
        c.restore()


class KodHizala(QStyledItemDelegate):
    def initStyleOption(self, secenek, indeks):
        super().initStyleOption(secenek, indeks)
        secenek.font.setFamily("Consolas")
        secenek.font.setPointSize(9)


class SagaHizala(QStyledItemDelegate):
    def initStyleOption(self, secenek, indeks):
        super().initStyleOption(secenek, indeks)
        secenek.displayAlignment = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


class BosTabloMesaji(QObject):
    def __init__(self, tablo):
        super().__init__(tablo)
        self.tablo = tablo
        self.etiket = QLabel("Gösterilecek kayıt yok", tablo.viewport())
        self.etiket.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.etiket.setObjectName("bosMesaj")
        self.etiket.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        tablo.viewport().installEventFilter(self)
        for sinyal in (tablo.model().rowsInserted, tablo.model().rowsRemoved, tablo.model().modelReset):
            sinyal.connect(self.guncelle)
        self.guncelle()

    def guncelle(self, *_):
        if sip.isdeleted(self.tablo):
            return
        self.etiket.resize(self.tablo.viewport().size())
        self.etiket.setVisible(self.tablo.rowCount() == 0)

    def eventFilter(self, nesne, olay):
        if olay.type() == QEvent.Type.Resize:
            self.guncelle()
        return False


SAYI_BASLIKLARI = {"Fiyat", "Kalan Borç", "Toplam", "Ödenen", "Kalan", "Tutar", "Adet",
                   "Birim Fiyat", "Ara Toplam", "Kâr / Zarar", "Kâr %", "Kritik Eşik"}
KOD_BASLIKLARI = {"Fatura No", "IMEI", "SKU"}


def pencereyi_susle(pencere):
    for t in pencere.findChildren(QTableWidget):
        t.setAlternatingRowColors(True)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.verticalHeader().setVisible(False)
        t.verticalHeader().setDefaultSectionSize(38)
        t.setShowGrid(False)
        BosTabloMesaji(t)
        for sutun in range(t.columnCount()):
            baslik = t.horizontalHeaderItem(sutun)
            if not baslik:
                continue
            metin = baslik.text()
            sayi = metin in SAYI_BASLIKLARI
            baslik.setTextAlignment((Qt.AlignmentFlag.AlignRight if sayi else Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter)
            if sayi:
                t.setItemDelegateForColumn(sutun, SagaHizala(t))
            elif metin in KOD_BASLIKLARI:
                t.setItemDelegateForColumn(sutun, KodHizala(t))
    for kutu in pencere.findChildren(QDateEdit):
        if kutu.calendarPopup():
            takvim_hazirla(kutu)
