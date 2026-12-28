from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QSpinBox,
    QDoubleSpinBox, QListWidget, QListWidgetItem, QFrame
)
from PyQt6.QtCore import Qt, QTimer
from ui.yardimcilar import hata_goster, onay_sor, alan_izgarasi, Pencere
from ui.yardimcilar import para_formatla, kar_orani, kar_metni, kar_rengi
from ui.tema import Rozet, SEVIYE, stok_seviyesi
from core.urun import UrunServisi

class UrunlerEkrani(QWidget):
    def __init__(self,db,):
        super().__init__()
        
        self.servis = UrunServisi(db)
        self.arama_kutusu = QLineEdit()
        self.arama_kutusu.setPlaceholderText("Ürün adında ara...")
        self.arama_kutusu.textChanged.connect(self.tabloyu_doldur)

        self.kategori_filtresi = QComboBox()
        self.kategori_filtresi.addItems(["Tümü"] + self.servis.kategori_listele())
        self.kategori_filtresi.currentTextChanged.connect(self.tabloyu_doldur)

        self.durum_filtresi = QComboBox()
        self.durum_filtresi.addItems(["Tümü", "Normal", "Kritik", "Tükendi"])
        self.durum_filtresi.currentTextChanged.connect(self.tabloyu_doldur)

        ekle_butonu = QPushButton("+ Ürün Ekle")
        ekle_butonu.setProperty("tur", "ana")
        sil_butonu = QPushButton("Sil")
        ekle_butonu.clicked.connect(self.ekle_tiklandi)
        sil_butonu.clicked.connect(self.sil_tiklandi)

        ust_satir = QHBoxLayout()
        ust_satir.addWidget(QLabel("Ara:"))
        ust_satir.addWidget(self.arama_kutusu)
        ust_satir.addWidget(QLabel("Kategori:"))
        ust_satir.addWidget(self.kategori_filtresi)
        ust_satir.addWidget(QLabel("Durum:"))
        ust_satir.addWidget(self.durum_filtresi)
        ust_satir.setStretchFactor(self.arama_kutusu, 1)

        baslik_satiri = QHBoxLayout()
        baslik_satiri.addWidget(QLabel("Ürünler", objectName="baslik"))
        baslik_satiri.addStretch()
        baslik_satiri.addWidget(sil_butonu)
        baslik_satiri.addWidget(ekle_butonu)

        kart_satiri = QHBoxLayout()
        kart_satiri.setSpacing(12)
        self.kartlar = []
        for ad in ("Ürün çeşidi", "Toplam stok", "Kritik stok", "Tükenen ürün"):
            kart = QFrame(objectName="kart")
            ic = QVBoxLayout(kart)
            ic.setContentsMargins(18, 14, 18, 14)
            ic.addWidget(QLabel(ad, objectName="kartAd"))
            deger = QLabel("0", objectName="kartDeger")
            ic.addWidget(deger)
            self.kartlar.append(deger)
            kart_satiri.addWidget(kart)

        self.tablo = QTableWidget()
        self.tablo.setColumnCount(5)
        self.tablo.setHorizontalHeaderLabels(["Ürün Adı", "Kategori", "Stok", "Kritik Eşik", "Durum"])
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.tablo.setColumnWidth(2, 170)
        self.tablo.setItemDelegateForColumn(4, Rozet(self.tablo))
        self.tablo.setColumnWidth(4, 130)

        ana_duzen = QVBoxLayout()
        ana_duzen.addLayout(baslik_satiri)
        ana_duzen.addLayout(kart_satiri)
        ana_duzen.addLayout(ust_satir)
        ana_duzen.addWidget(self.tablo)
        self.setLayout(ana_duzen)

        self.tabloyu_doldur()

    def tabloyu_doldur(self):
        arama = self.arama_kutusu.text()
        kategori = self.kategori_filtresi.currentText()
        if kategori == "Tümü":
            kategori = "Tumu"
        urunler = self.servis.listele(arama_metni=arama, kategori=kategori)

        durum = self.durum_filtresi.currentText()
        if durum != "Tümü":
            urunler = [u for u in urunler if self.durum_bul(u) == durum]
        self.urunler = urunler
        self.ozet_guncelle()
        self.tablo.setRowCount(len(urunler))
        for satir_no, urun in enumerate(urunler):
            self.tablo.setItem(satir_no, 0, QTableWidgetItem(urun["ad"]))
            self.tablo.setItem(satir_no, 1, QTableWidgetItem(urun["kategori"]))

            self.tablo.setCellWidget(satir_no, 2, self.stok_widget_olustur(urun))
            self.tablo.setItem(satir_no, 3, QTableWidgetItem(str(urun["min_stok"])))
            self.durum_yaz(satir_no, urun)

    def tema_yenile(self):
        for satir_no, urun in enumerate(self.urunler):
            self.durum_yaz(satir_no, urun)

    def durum_bul(self, urun):
        if urun["stok"] <= 0:
            return "Tükendi"
        return "Kritik" if urun["stok"] < urun["min_stok"] else "Normal"

    def durum_yaz(self, satir_no, urun):
        durum = self.durum_bul(urun)
        hucre = QTableWidgetItem(durum)
        anahtar = {"Normal": "olumlu", "Kritik": "uyari", "Tükendi": "olumsuz"}[durum]
        hucre.setData(SEVIYE, anahtar)
        self.tablo.setItem(satir_no, 4, hucre)

    def ozet_guncelle(self):
        tumu = self.servis.listele()
        degerler = (len(tumu), sum(u["stok"] for u in tumu),
                    sum(self.durum_bul(u) == "Kritik" for u in tumu),
                    sum(self.durum_bul(u) == "Tükendi" for u in tumu))
        for etiket, deger in zip(self.kartlar, degerler):
            etiket.setText(str(deger))

    def sil_tiklandi(self):
        satir = self.tablo.currentRow()
        if not 0 <= satir < len(self.urunler):
            hata_goster(self, "Önce bir ürün seçin.")
            return
        if not onay_sor(self, "Ürünü sil",
                        f"{self.urunler[satir]['ad']} listeden kaldırılsın mı?", "Sil"):
            return
        try:
            self.servis.pasif_yap(self.urunler[satir]["urun_id"])
            self.tabloyu_doldur()
            return True
        except Exception as e:
            hata_goster(self,str(e))

    def ekle_tiklandi(self):
        d = Pencere(self, "Yeni ürün", genislik=620)
        sku, ad, imei = QLineEdit(), QLineEdit(), QLineEdit()
        imei.setMaxLength(15)
        kategori, marka, durum, model = QComboBox(), QComboBox(), QComboBox(), QComboBox()
        kategori.addItems(self.servis.kategori_listele())
        marka.addItems(self.servis.marka_listele())
        durum.addItems(self.servis.urun_durumu_listele())
        sku.setPlaceholderText("Boş bırakılırsa otomatik üretilir")
        son_otomatik = {"deger": ""}

        def sku_guncelle(*_):
            if not sku.text().strip() or sku.text().strip() == son_otomatik["deger"]:
                yeni_sku = self.servis.sku_uret(kategori.currentText())
                son_otomatik["deger"] = yeni_sku
                sku.setText(yeni_sku)

        kategori.currentTextChanged.connect(sku_guncelle)
        sku_guncelle()
        model.addItem("(telefon degil)", None)
        for m in self.servis.model_listele():
            model.addItem(m["ad"], m["model_id"])
        uyumlu = QListWidget(objectName="uyumlu")
        uyumlu.setFixedHeight(130)
        for m in self.servis.model_listele():
            oge = QListWidgetItem(m["ad"], uyumlu)
            oge.setData(Qt.ItemDataRole.UserRole, m["model_id"])
            oge.setCheckState(Qt.CheckState.Unchecked)
        min_stok = QSpinBox(maximum=100000)
        maliyet = QDoubleSpinBox(maximum=1_000_000)
        kar = QDoubleSpinBox(maximum=9999)
        d.govde.addLayout(alan_izgarasi([
            ("SKU (Stok Kodu)", sku), ("Ad", ad), ("Kategori", kategori), ("Marka", marka),
            ("Durum", durum), ("Model", model), ("IMEI", imei), ("Min. stok", min_stok),
            ("Maliyet", maliyet), ("Kâr %", kar)], 2))
        kar_etiketi = QLabel()

        def kar_yaz(*_):
            satis = round(maliyet.value() * (1 + kar.value() / 100), 2)
            if maliyet.value() <= 0:
                kar_etiketi.setText("Kârı görmek için maliyet girin.")
                kar_etiketi.setStyleSheet("")
                return
            fark, oran = kar_orani(satis, maliyet.value())
            kar_etiketi.setText(f"Satış fiyatı: {para_formatla(satis)}     "
                                f"Adet başı {kar_metni(fark, oran)}")
            kar_etiketi.setStyleSheet(f"font-weight: 600; color: {kar_rengi(fark)};")

        maliyet.valueChanged.connect(kar_yaz)
        kar.valueChanged.connect(kar_yaz)
        kar_yaz()
        d.govde.addWidget(kar_etiketi)
        d.govde.addWidget(QLabel("Uyumlu modeller", objectName="alanAd"))
        d.govde.addWidget(uyumlu)
        if not d.exec():
            return
        if not ad.text().strip():
            hata_goster(self, "Ad boş bırakılamaz.")
            return
        sku_degeri = sku.text().strip() or self.servis.sku_uret(kategori.currentText())
        try:
            eklendi=self.servis.ekle(sku_degeri,ad.text().strip(),kategori.currentText(),
                           marka.currentText(), durum.currentText(), model.currentData(),
                           imei.text().strip() or None, min_stok.value(),
                           maliyet.value(), kar.value(),
                           [uyumlu.item(i).data(Qt.ItemDataRole.UserRole) for i in range(uyumlu.count())
                            if uyumlu.item(i).checkState()==Qt.CheckState.Checked])
        except Exception as e:
            hata_goster(self,str(e))
            return
        if not eklendi:
            hata_goster(self, "Bu SKU veya IMEI zaten kayıtlı.")
        self.tabloyu_doldur()

    def stok_widget_olustur(self, urun):
        azalt = QPushButton("-")
        artir = QPushButton("+")
        for buton in (azalt, artir):
            buton.setFixedWidth(28)

        kutu = QSpinBox()
        kutu.setRange(0, 1000000)
        kutu.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        kutu.setAlignment(Qt.AlignmentFlag.AlignCenter)
        kutu.setFixedWidth(56)
        kutu.setKeyboardTracking(False)  # yazarken degil, Enter/odak kaybinda kaydet
        kutu.setValue(urun["stok"])
        kutu.setToolTip(f"Minimum stok: {urun['min_stok']}")
        kutu.setProperty("min_stok", urun["min_stok"])
        self.stok_rengini_ayarla(kutu)

        azalt.clicked.connect(lambda: kutu.setValue(kutu.value() - 1))
        artir.clicked.connect(lambda: kutu.setValue(kutu.value() + 1))
        kutu.valueChanged.connect(lambda deger, u=urun, k=kutu: self.stok_degisti(u, k, deger))

        duzen = QHBoxLayout()
        duzen.setContentsMargins(2, 0, 2, 0)
        duzen.addWidget(azalt)
        duzen.addWidget(kutu)
        duzen.addWidget(artir)
        duzen.addStretch()

        kapsayici = QWidget()
        kapsayici.setLayout(duzen)
        return kapsayici

    def stok_degisti(self, urun, kutu, deger):
        try:
            self.servis.stok_ayarla(urun["urun_id"], deger)
            self.stok_rengini_ayarla(kutu)
            urun["stok"] = deger
            for satir_no, u in enumerate(self.urunler):
                if u["urun_id"] == urun["urun_id"]:
                    self.durum_yaz(satir_no, u)
            self.ozet_guncelle()
            return True
        except Exception as e:
            hata_goster(self,str(e))
            QTimer.singleShot(0, self.tabloyu_doldur)   # kutu eski degerine donsun

    def stok_rengini_ayarla(self, kutu):
        kutu.setProperty("durum", stok_seviyesi(kutu.value(), kutu.property("min_stok")))
        kutu.style().unpolish(kutu)
        kutu.style().polish(kutu)
