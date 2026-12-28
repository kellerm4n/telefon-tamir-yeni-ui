"""Isletim sisteminin ust cubugu yerine gecen parcalar. Sadece gorunum."""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QWidget

from ui.tema import renk


def buyut_kucult(pencere):
    if pencere.isMaximized() or pencere.isFullScreen():
        pencere.showNormal()
    else:
        pencere.showMaximized()


class Surukle(QFrame):
    """Bos yerinden tutulunca pencereyi tasir, cift tiklanca buyutur."""
    def mousePressEvent(self, olay):
        if olay.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, olay):
        if olay.button() == Qt.MouseButton.LeftButton:
            buyut_kucult(self.window())


class PencereDugmesi(QPushButton):
    """Uc simge de ayni 10x10 kareye ayni kalinlikta cizilir."""
    def __init__(self, simge, ad):
        super().__init__(objectName=ad)
        self.simge = simge

    def paintEvent(self, olay):
        super().paintEvent(olay)  # arka plan ve uzerine gelme rengi
        kapat_ustunde = self.simge == "kapat" and self.underMouse()
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        c.setPen(QPen(QColor("#FFFFFF" if kapat_ustunde else renk("YAZI")), 1.3))
        k = QRectF((self.width() - 10) / 2, (self.height() - 10) / 2, 10, 10)
        if self.simge == "kucult":
            y = k.center().y()
            c.drawLine(int(k.left()), int(y), int(k.right()), int(y))
        elif self.simge == "buyut":
            c.drawRect(k)
        else:
            c.drawLine(k.topLeft(), k.bottomRight())
            c.drawLine(k.topRight(), k.bottomLeft())


class UstAlan(Surukle):
    """Sayfayla ayni renkte, sagda pencere dugmeleri olan bos alan."""
    def __init__(self, pencere):
        super().__init__()
        self.setFixedHeight(34)
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.setSpacing(0)
        duzen.addStretch()
        for simge, ipucu, ad, islem in (
                ("kucult", "Küçült", "pencereDugme", pencere.showMinimized),
                ("buyut", "Büyüt / geri al", "pencereDugme", lambda: buyut_kucult(pencere)),
                ("kapat", "Kapat", "kapatDugme", pencere.close)):
            dugme = PencereDugmesi(simge, ad)
            dugme.setToolTip(ipucu)
            dugme.setFixedSize(46, 34)
            dugme.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            dugme.clicked.connect(islem)
            duzen.addWidget(dugme)


class Tutamac(QWidget):
    """Pencere kenarindaki gorunmez boyutlandirma seridi."""
    def __init__(self, pencere, kenarlar, imlec):
        super().__init__(pencere)
        self.kenarlar = kenarlar
        self.setCursor(imlec)

    def mousePressEvent(self, olay):
        if olay.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemResize(self.kenarlar)


def tutamaclar_kur(pencere):
    E, C = Qt.Edge, Qt.CursorShape
    return [Tutamac(pencere, kenar, imlec) for kenar, imlec in (
        (E.LeftEdge, C.SizeHorCursor), (E.RightEdge, C.SizeHorCursor),
        (E.TopEdge, C.SizeVerCursor), (E.BottomEdge, C.SizeVerCursor),
        (E.TopEdge | E.LeftEdge, C.SizeFDiagCursor), (E.BottomEdge | E.RightEdge, C.SizeFDiagCursor),
        (E.TopEdge | E.RightEdge, C.SizeBDiagCursor), (E.BottomEdge | E.LeftEdge, C.SizeBDiagCursor))]


def tutamaclari_yerlestir(pencere, tutamaclar, k=5):
    g, y = pencere.width(), pencere.height()
    yerler = ((0, k, k, y - 2 * k), (g - k, k, k, y - 2 * k),
              (k, 0, g - 2 * k, k), (k, y - k, g - 2 * k, k),
              (0, 0, k, k), (g - k, y - k, k, k), (g - k, 0, k, k), (0, y - k, k, k))
    gorunsun = not (pencere.isMaximized() or pencere.isFullScreen())
    for tutamac, yer in zip(tutamaclar, yerler):
        tutamac.setGeometry(*yer)
        tutamac.setVisible(gorunsun)
        tutamac.raise_()
