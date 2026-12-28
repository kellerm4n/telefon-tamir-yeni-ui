from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView
from core.urun import UrunServisi
from ui.tema import Rozet, SEVIYE, stok_seviyesi


class StokEkrani(QWidget):
    def __init__(self,db):
        super().__init__()
        
        self.tablo = QTableWidget()
        self.tablo.setColumnCount(3)
        self.tablo.setHorizontalHeaderLabels(["Ürün Adı", "Kategori", "Stok"])
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        self.tablo.setItemDelegateForColumn(2, Rozet(self.tablo))
        self.tablo.setColumnWidth(2, 140)

        duzen = QVBoxLayout()
        duzen.addWidget(self.tablo)
        self.setLayout(duzen)
        self.servis=UrunServisi(db)
        self.tabloyu_doldur()

    def tabloyu_doldur(self):
        urunler = self.servis.listele()
        self.tablo.setRowCount(len(urunler))

        for satir_no, urun in enumerate(urunler):
            self.tablo.setItem(satir_no, 0, QTableWidgetItem(urun["ad"]))
            self.tablo.setItem(satir_no, 1, QTableWidgetItem(urun["kategori"]))

            stok_hucresi = QTableWidgetItem(f"{urun['stok']} adet")
            stok_hucresi.setData(SEVIYE, stok_seviyesi(urun["stok"], urun["min_stok"]))
            self.tablo.setItem(satir_no, 2, stok_hucresi)
