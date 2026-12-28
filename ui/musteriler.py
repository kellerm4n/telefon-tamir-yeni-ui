from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QPushButton, QLineEdit, QLabel, QDoubleSpinBox
)
from PyQt6.QtCore import Qt
from ui.yardimcilar import para_formatla, hata_goster, alan_izgarasi, Pencere
from core.musteri import MusteriServisi


class ParaHucresi(QTableWidgetItem):
    def __init__(self, deger):
        super().__init__(para_formatla(deger))
        self.deger=float(deger or 0)

    def __lt__(self, diger):
        return self.deger < diger.deger


class MusteriFormuDialog(Pencere):
    def __init__(self, parent=None):
        super().__init__(parent, "Yeni müşteri")
        self.ad_kutusu = QLineEdit()
        self.telefon_kutusu = QLineEdit()
        self.eposta_kutusu = QLineEdit()

        self.fiyat_kutusu = QDoubleSpinBox(maximum=10_000_000, suffix=" TL")

        self.govde.addLayout(alan_izgarasi([
            ("Ad Soyad", self.ad_kutusu), ("Telefon", self.telefon_kutusu),
            ("E-posta", self.eposta_kutusu), ("Fiyat", self.fiyat_kutusu)], 1))

    def accept(self):
        if not self.ad_kutusu.text().strip():
            hata_goster(self, "Ad Soyad boş bırakılamaz.")
            return
        super().accept()

    def veriyi_al(self):
        return (self.ad_kutusu.text().strip(), self.telefon_kutusu.text().strip(),
                self.eposta_kutusu.text().strip() or None,
                self.fiyat_kutusu.value())


class MusterilerEkrani(QWidget):
    def __init__(self,db):
        super().__init__()

        ekle_butonu = QPushButton("Ekle")
        ekle_butonu.clicked.connect(self.musteri_ekle_tiklandi)

        duzenle_butonu = QPushButton("Düzenle")
        duzenle_butonu.clicked.connect(self.duzenle_tiklandi)

        ust_satir = QHBoxLayout()
        ust_satir.addWidget(QLabel("Müşteriler", objectName="baslik"))
        ust_satir.addStretch()
        ust_satir.addWidget(ekle_butonu)
        ust_satir.addWidget(duzenle_butonu)

        self.tablo = QTableWidget()
        self.tablo.setColumnCount(4)
        self.tablo.setHorizontalHeaderLabels(["Ad Soyad", "Telefon", "Fiyat", "Kalan Borç"])
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tablo.setSortingEnabled(True)

        ana_duzen = QVBoxLayout()
        ana_duzen.addLayout(ust_satir)
        ana_duzen.addWidget(self.tablo)
        self.setLayout(ana_duzen)
        self.servis = MusteriServisi(db)
        self.tabloyu_doldur()

    def tabloyu_doldur(self):
        musteriler = self.servis.listele()
        self.tablo.setSortingEnabled(False)
        self.tablo.setRowCount(len(musteriler))
        for satir_no, m in enumerate(musteriler):
            self.tablo.setItem(satir_no, 0, self.ad_hucresi(m))
            self.tablo.setItem(satir_no, 1, QTableWidgetItem(m["telefon"] or ""))
            self.tablo.setItem(satir_no,2,ParaHucresi(m['fiyat']))
            self.tablo.setItem(satir_no,3,ParaHucresi(m['kalan_borc']))
        self.tablo.setSortingEnabled(True)

    def musteri_ekle_tiklandi(self):
        dialog = MusteriFormuDialog(self)
        if dialog.exec():
            try:
                ad,telefon,eposta,fiyat=dialog.veriyi_al()
                self.servis.ekle(ad,telefon or None,eposta,fiyat)
                self.tabloyu_doldur()
            except Exception as e:
                return hata_goster(self,f"müşteri eklenemedi{e}")

    def ad_hucresi(self, m):
        # ID hucrede saklanir, tablo siralansa da dogru musteri duzenlenir
        hucre = QTableWidgetItem(m["ad_soyad"])
        hucre.setData(Qt.ItemDataRole.UserRole, m["musteri_id"])
        return hucre

    def duzenle_tiklandi(self):
        satir = self.tablo.currentRow()
        if satir < 0:
            hata_goster(self, "Önce bir müşteri seçin.")
            return
        musteri_id = self.tablo.item(satir, 0).data(Qt.ItemDataRole.UserRole)
        m = next(k for k in self.servis.listele() if k["musteri_id"] == musteri_id)
        dialog = MusteriFormuDialog(self)
        dialog.setWindowTitle("Müşteriyi Düzenle")
        dialog.ad_kutusu.setText(m["ad_soyad"])
        dialog.telefon_kutusu.setText(m["telefon"] or "")
        dialog.eposta_kutusu.setText(m["eposta"] or "")
        dialog.fiyat_kutusu.setValue(float(m["fiyat"]))
        if dialog.exec():
            ad, telefon, eposta, fiyat = dialog.veriyi_al()
            try:
                self.servis.guncelle(musteri_id,ad,telefon or None,eposta,fiyat)
            except Exception as e:
                return hata_goster(self,str(e))
            self.tabloyu_doldur()
