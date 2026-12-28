from PyQt6.QtWidgets import (QPushButton, QWidget, QCheckBox, QDateEdit, QHBoxLayout,
                             QDialog,
                             QFrame, QGridLayout, QLabel, QVBoxLayout)
from PyQt6.QtCore import QDate, Qt
from ui.tema import renk


def para_formatla(deger):
    try:
        deger = float(deger)
    except (ValueError, TypeError):
        deger = 0.0
    return f"{deger:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")


def kar_orani(satis, maliyet):
    """(kar/zarar tutari, maliyete gore yuzde). Maliyet yoksa yuzde None."""
    fark = round(satis - maliyet, 2)
    return fark, (fark / maliyet * 100 if maliyet > 0 else None)


def yuzde_formatla(oran):
    if oran is None:
        return "—"
    isaret = "-" if round(oran, 1) < 0 else ""
    return f"{isaret}%{abs(oran):.1f}".replace(".", ",")


def kar_metni(fark, oran):
    durum = "Kâr" if fark > 0 else "Zarar" if fark < 0 else "Başa baş"
    return f"{durum}: {para_formatla(abs(fark))} ({yuzde_formatla(oran)})"


def kar_rengi(fark):
    """Kar yesil, zarar kirmizi, basa bas normal yazi rengi."""
    return renk("olumlu" if fark > 0 else "olumsuz" if fark < 0 else "YAZI")


def kart(baslik=None):
    """Cerceveli bolum; (cerceve, ic duzen) doner."""
    cerceve = QFrame(objectName="kart")
    duzen = QVBoxLayout(cerceve)
    duzen.setContentsMargins(20, 16, 20, 16)
    duzen.setSpacing(12)
    if baslik:
        duzen.addWidget(QLabel(baslik, objectName="bolum"))
    return cerceve, duzen


def alan_izgarasi(alanlar, sutun):
    """[(etiket, widget)] listesini etiketi ustte olacak sekilde sutunlara dizer."""
    izgara = QGridLayout()
    izgara.setHorizontalSpacing(16)
    izgara.setVerticalSpacing(4)
    for i, (etiket, w) in enumerate(alanlar):
        satir, s = divmod(i, sutun)
        izgara.addWidget(QLabel(etiket, objectName="alanAd"), satir * 2, s)
        izgara.addWidget(w, satir * 2 + 1, s)
        izgara.setColumnStretch(s, 1)
    return izgara


class Pencere(QDialog):
    """Programdaki butun acilir pencerelerin ortak gorunumu."""
    def __init__(self, parent, baslik, onay="Kaydet", vazgec="Vazgeç", genislik=420, tur="ana"):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumWidth(genislik)
        cerceve = QFrame(objectName="pencere")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        dis.addWidget(cerceve)
        ic = QVBoxLayout(cerceve)
        ic.setContentsMargins(24, 20, 24, 20)
        ic.setSpacing(16)
        etiket = QLabel(baslik, objectName="pencereBaslik")
        self.setWindowTitle(baslik)
        self.windowTitleChanged.connect(etiket.setText)
        ic.addWidget(etiket)
        self.govde = QVBoxLayout()
        self.govde.setSpacing(8)
        ic.addLayout(self.govde)
        alt = QHBoxLayout()
        alt.addStretch()
        if vazgec:
            iptal = QPushButton(vazgec)
            iptal.setAutoDefault(False)
            iptal.clicked.connect(self.reject)
            alt.addWidget(iptal)
        tamam = QPushButton(onay)
        tamam.setProperty("tur", tur)
        tamam.setDefault(tur == "ana")
        tamam.setAutoDefault(tur == "ana")
        tamam.clicked.connect(self.accept)
        alt.addWidget(tamam)
        ic.addLayout(alt)

    def exec(self):
        """Acikken arkadaki pencereyi karartir."""
        perde = None
        if self.parentWidget():
            ana = self.parentWidget().window()
            perde = QWidget(ana)
            perde.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
            perde.setStyleSheet("background: rgba(0, 0, 0, 110);")
            perde.setGeometry(ana.rect())
            perde.show()
        try:
            return super().exec()
        finally:
            if perde:
                perde.hide()
                perde.deleteLater()


def _mesaj(parent, baslik, mesaj, **ayar):
    d = Pencere(parent, baslik, **ayar)
    yazi = QLabel(mesaj)
    yazi.setWordWrap(True)
    d.govde.addWidget(yazi)
    sonuc = bool(d.exec())
    d.deleteLater()
    return sonuc


def hata_goster(parent, mesaj):
    _mesaj(parent, "Hata", mesaj, onay="Tamam", vazgec=None)


def bilgi_goster(parent, mesaj):
    _mesaj(parent, "Bilgi", mesaj, onay="Tamam", vazgec=None)


def onay_sor(parent, baslik, mesaj, onay="Evet"):
    return _mesaj(parent, baslik, mesaj, onay=onay, tur="tehlike")


class VadeKutusu(QWidget):
    """Isaretlenirse vade tarihi (QDate), isaretlenmezse None."""
    def __init__(self):
        super().__init__()
        self.secim = QCheckBox("Vadeli")
        self.tarih = QDateEdit(QDate.currentDate().addDays(30))
        self.tarih.setCalendarPopup(True)
        self.tarih.setEnabled(False)
        self.secim.toggled.connect(self.tarih.setEnabled)
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.addWidget(self.secim)
        duzen.addWidget(self.tarih)

    def deger(self):
        return self.tarih.date() if self.secim.isChecked() else None


def form_penceresi(parent, baslik, alanlar):
    """alanlar: [(etiket, widget)]. Kaydet denirse True."""
    d = Pencere(parent, baslik)
    d.govde.addLayout(alan_izgarasi(alanlar, 1))
    # cagiran taraf kutulari pencere kapandiktan sonra okur; pencere o ana kadar yasamali
    for _, w in alanlar:
        w._pencere = d
    return bool(d.exec())
