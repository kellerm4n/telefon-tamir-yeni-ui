"""Gecis animasyonlari. Sadece gorunum."""
from PyQt6 import sip
from PyQt6.QtCore import (QEasingCurve, QPointF, QPropertyAnimation, QRect, QRectF, Qt,
                          QVariantAnimation)
from PyQt6.QtGui import QColor, QPainter, QPainterPath
from PyQt6.QtWidgets import QWidget

from ui.tema import KENAR, renk

SAYFA_SURESI = 320  # milisaniye
TEMA_SURESI = 550


class Gecis(QWidget):
    """Hedefin ustunde kisa sure cizim yapan, tiklamalari engellemeyen katman."""

    def __init__(self, hedef, cizici, sure, egri):
        super().__init__(hedef)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.cizici, self.t = cizici, 0.0
        self.setGeometry(hedef.rect())
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(sure)
        self.anim.setEasingCurve(egri)
        self.anim.valueChanged.connect(self.ilerle)
        self.anim.finished.connect(self.bitir)
        self.show()
        self.raise_()
        self.anim.start()

    def ilerle(self, t):
        self.t = t
        self.update()

    def bitir(self):
        self.anim.stop()
        self.hide()
        self.deleteLater()

    def paintEvent(self, _):
        cizim = QPainter(self)
        cizim.setRenderHint(QPainter.RenderHint.Antialiasing)
        cizim.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.cizici(cizim, self.t, QRectF(self.rect()))


def durdur(gecis):
    """Suren bir gecis varsa hemen kapatir (yeni goruntu almadan once)."""
    if gecis is not None and not sip.isdeleted(gecis):
        gecis.bitir()


def sayfa_gecisi(hedef, eski, yeni, yon):
    """Eski sayfa solarken yenisi kayarak belirir. yon: +1 asagidan, -1 yukaridan."""
    def ciz(c, t, alan):
        c.fillRect(alan, QColor(renk("ZEMIN")))
        c.setOpacity(max(0.0, 1 - t * 2.2))
        c.drawPixmap(QPointF(0, -yon * 28 * t), eski)
        c.setOpacity(min(1.0, t * 1.4))
        c.drawPixmap(QPointF(0, yon * 56 * (1 - t)), yeni)
    return Gecis(hedef, ciz, SAYFA_SURESI, QEasingCurve.Type.OutCubic)


def tema_gecisi(hedef, eski, merkez):
    """Yeni tema, merkez noktasindan buyuyen bir daireyle acilir."""
    def ciz(c, t, alan):
        uzaklik = max((QPointF(k) - merkez).manhattanLength()
                      for k in (alan.topLeft(), alan.topRight(),
                                alan.bottomLeft(), alan.bottomRight()))
        yaricap = uzaklik * t
        disari = QPainterPath()
        disari.addRect(alan)
        daire = QPainterPath()
        daire.addEllipse(merkez, yaricap, yaricap)
        c.save()
        c.setClipPath(disari.subtracted(daire))
        c.drawPixmap(0, 0, eski)
        c.restore()
        halka = QColor(KENAR["vurgu"])
        halka.setAlphaF(max(0.0, 0.7 * (1 - t)))
        c.setPen(halka)
        c.drawEllipse(merkez, yaricap, yaricap)
    return Gecis(hedef, ciz, TEMA_SURESI, QEasingCurve.Type.InOutCubic)


class MenuCizgisi(QWidget):
    """Yan menude secili ogeye kayan ince cizgi."""

    def __init__(self, menu):
        super().__init__(menu.viewport())
        self.menu = menu
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(f"background: {KENAR['vurgu']}; border-radius: 1px;")
        self.anim = QPropertyAnimation(self, b"geometry", self)
        self.anim.setDuration(SAYFA_SURESI)
        self.anim.setEasingCurve(QEasingCurve.Type.OutBack)
        menu.currentRowChanged.connect(lambda _: self.yerles(canli=True))

    def yerles(self, canli=False):
        oge = self.menu.currentItem()
        if oge is None:
            return
        r = self.menu.visualItemRect(oge)
        hedef = QRect(0, r.y() + 10, 3, r.height() - 20)
        self.anim.stop()
        if canli and self.isVisible():
            self.anim.setStartValue(self.geometry())
            self.anim.setEndValue(hedef)
            self.anim.start()
        else:
            self.setGeometry(hedef)
