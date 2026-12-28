"""Toplam gelir, gider ve kar/zarar icin eksenli, sade muhasebe grafigi."""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from ui.tema import renk
from ui.yardimcilar import para_formatla


class SutunGrafik(QWidget):
    def __init__(self):
        super().__init__()
        self.veriler = []  # (etiket, tutar, tema renk adi)
        self.setMinimumHeight(240)

    def veri_ver(self, veriler):
        self.veriler = veriler
        self.update()

    def paintEvent(self, _):
        if not self.veriler:
            return
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        c.setPen(QColor(renk("CIZGI")))
        c.setBrush(QColor(renk("YUZEY")))
        c.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)

        sol_bosluk, sag_bosluk, ust, alt = 28, 28, 38, 42
        cizim_en = max(1, self.width() - sol_bosluk - sag_bosluk)
        en_buyuk = max(max(0, t) for _, t, _ in self.veriler)
        en_kucuk = min(min(0, t) for _, t, _ in self.veriler)
        aralik = (en_buyuk - en_kucuk) or 1
        alan_boy = max(1, self.height() - ust - alt)
        sifir_y = ust + (en_buyuk / aralik) * alan_boy

        izgara_kalem = QPen(QColor(renk("IZGARA")), 1)
        c.setPen(izgara_kalem)
        for i in range(5):
            y = ust + (alan_boy / 4) * i
            c.drawLine(int(sol_bosluk), int(y), int(self.width() - sag_bosluk), int(y))

        c.setPen(QPen(QColor(renk("KENARLIK")), 1.2))
        c.drawLine(int(sol_bosluk), int(sifir_y), int(self.width() - sag_bosluk), int(sifir_y))

        bolum = cizim_en / len(self.veriler)
        font = c.font()
        deger_font = c.font()
        deger_font.setBold(True)
        for i, (etiket, tutar, ad) in enumerate(self.veriler):
            boy = (abs(tutar) / aralik) * alan_boy
            en = min(96, bolum * 0.44)
            x = sol_bosluk + i * bolum + (bolum - en) / 2
            y = sifir_y - boy if tutar >= 0 else sifir_y
            c.setPen(Qt.PenStyle.NoPen)
            c.setBrush(QColor(renk(ad)))
            c.drawRoundedRect(QRectF(x, y, en, max(boy, 2 if tutar != 0 else 0)), 3, 3)

            c.setFont(deger_font)
            c.setPen(QColor(renk("YAZI")))
            deger_y = y - 24 if tutar >= 0 else y + boy + 4
            c.drawText(QRectF(sol_bosluk + i * bolum, deger_y, bolum, 20),
                       Qt.AlignmentFlag.AlignCenter, para_formatla(tutar))

            c.setFont(font)
            c.setPen(QColor(renk("SOLUK")))
            c.drawText(QRectF(sol_bosluk + i * bolum, self.height() - 30, bolum, 22),
                       Qt.AlignmentFlag.AlignCenter, etiket)
