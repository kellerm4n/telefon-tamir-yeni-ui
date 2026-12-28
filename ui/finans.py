from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QDateEdit, QGridLayout
)
from PyQt6.QtCore import QDate
from core.finans import FinansServisi
from ui.grafik import SutunGrafik
from ui.yardimcilar import para_formatla, kar_orani, yuzde_formatla, kar_rengi, kart


class FinansEkrani(QWidget):
    def __init__(self,db):
        super().__init__()
        self.servis = FinansServisi(db)

        self.baslangic_kutusu = QDateEdit()
        self.baslangic_kutusu.setDate(QDate.currentDate().addMonths(-1))
        self.baslangic_kutusu.setCalendarPopup(True)

        self.bitis_kutusu = QDateEdit()
        self.bitis_kutusu.setDate(QDate.currentDate())
        self.bitis_kutusu.setCalendarPopup(True)

        goster_butonu = QPushButton("Göster")
        goster_butonu.clicked.connect(self.ozeti_yenile)

        ust_satir = QHBoxLayout()
        ust_satir.addWidget(QLabel("Başlangıç:"))
        ust_satir.addWidget(self.baslangic_kutusu)
        ust_satir.addWidget(QLabel("Bitiş:"))
        ust_satir.addWidget(self.bitis_kutusu)
        ust_satir.addWidget(goster_butonu)
        ust_satir.addStretch()

        izgara = QGridLayout()
        izgara.setSpacing(14)
        self.adlar, self.degerler = [], []
        # ust sira: gelir, gider, borc; alt sira: net kar/zarar ve orani
        for satir, sutun, genislik in ((0, 0, 2), (0, 2, 2), (1, 0, 3), (1, 3, 3), (0, 4, 2)):
            cerceve, ic = kart()
            ad, deger = QLabel(objectName="kartAd"), QLabel(objectName="kartDeger")
            ic.addWidget(ad)
            ic.addWidget(deger)
            self.adlar.append(ad)
            self.degerler.append(deger)
            izgara.addWidget(cerceve, satir, sutun, 1, genislik)

        ana_duzen = QVBoxLayout()
        ana_duzen.addLayout(ust_satir)
        ana_duzen.addLayout(izgara)
        self.grafik = SutunGrafik()
        ana_duzen.addWidget(QLabel("Toplam kâr / zarar grafiği", objectName="bolum"))
        ana_duzen.addWidget(self.grafik, 1)
        self.setLayout(ana_duzen)

        self.ozeti_yenile()

    def ozeti_yenile(self):
        ozet = self.servis.ozet(self.baslangic_kutusu.date(), self.bitis_kutusu.date())
        fark, oran = kar_orani(ozet["gelir"], ozet["gider"])
        ad = "Zarar" if fark < 0 else "Kâr"
        satirlar = [
            ("Gelir", para_formatla(ozet["gelir"])),
            ("Gider", para_formatla(ozet["gider"])),
            (f"Net {ad}", para_formatla(fark)),
            (f"{ad} Oranı (gidere göre)", yuzde_formatla(oran)),
            ("Müşteri Borçları", para_formatla(ozet["borc"])),
        ]
        for i, (etiket, tutar) in enumerate(satirlar):
            self.adlar[i].setText(etiket)
            self.degerler[i].setText(tutar)
            self.degerler[i].setStyleSheet(f"color: {kar_rengi(fark)};" if i in (2, 3) else "")

        self.grafik.veri_ver([
            ("Toplam Gelir", ozet["gelir"], "VURGU"),
            ("Toplam Gider", ozet["gider"], "SOLUK"),
            (f"Net {ad}", fark, "olumsuz" if fark < 0 else "olumlu"),
        ])

    def tabloyu_doldur(self):  # sekmeye gecince yenilenir
        self.ozeti_yenile()

    def tema_yenile(self):
        self.ozeti_yenile()
