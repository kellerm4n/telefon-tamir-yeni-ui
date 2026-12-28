from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QSpinBox, QDoubleSpinBox
)
from PyQt6.QtGui import QColor
from core.satis import SatisServisi
from core.musteri import MusteriServisi
from core.finans import FinansServisi
from ui.maliyet import maliyetleri_getir
from ui.yardimcilar import (para_formatla, hata_goster, bilgi_goster, VadeKutusu,
                            kar_orani, yuzde_formatla, kar_metni, kar_rengi, kart)


class SatisEkrani(QWidget):
    def __init__(self,db):
        super().__init__()
        self.db = db
        self.satis_servisi=SatisServisi(db)
        self.satis_servisi.musteri_servisi=MusteriServisi(db)
        self.sepet = []  # sepete eklenen urunlerin listesi

        # --- Ust satir: urun + adet + sepete ekle ---
        self.urun_kutusu = QComboBox()
        self.musteri_kutusu = QComboBox()
        self.listeleri_yenile()

        self.adet_kutusu = QSpinBox()
        self.adet_kutusu.setMinimum(1)
        self.adet_kutusu.setMaximum(1000)

        sepete_ekle_butonu = QPushButton("Sepete Ekle")
        sepete_ekle_butonu.clicked.connect(self.sepete_ekle)

        ust_satir = QHBoxLayout()
        ust_satir.addWidget(QLabel("Müşteri:"))
        ust_satir.addWidget(self.musteri_kutusu)
        ust_satir.addWidget(QLabel("Ürün:"))
        ust_satir.addWidget(self.urun_kutusu)
        ust_satir.addWidget(QLabel("Adet:"))
        ust_satir.addWidget(self.adet_kutusu)
        ust_satir.addWidget(sepete_ekle_butonu)

        # --- Sepet tablosu ---
        self.sepet_tablosu = QTableWidget()
        self.sepet_tablosu.setColumnCount(6)
        self.sepet_tablosu.setHorizontalHeaderLabels(["Ürün", "Adet", "Birim Fiyat", "Ara Toplam", "Kâr / Zarar", "Kâr %"])
        self.sepet_tablosu.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        # --- Alt satir: toplam + odeme + tamamla ---
        self.toplam_etiketi = QLabel("Toplam: " + para_formatla(0))
        self.toplam_etiketi.setObjectName("toplam")
        # secili urunun birim kari ve sepetin toplam kari
        self.urun_kar_etiketi = QLabel()
        self.sepet_kar_etiketi = QLabel()
        self.urun_kutusu.currentIndexChanged.connect(self.urun_kari_yaz)

        self.odeme_kutusu = QComboBox()
        self.odeme_kutusu.addItems(FinansServisi(db).odeme_yontemi_listele())

        self.odenen_kutusu = QDoubleSpinBox(maximum=100_000_000, suffix=" TL")
        self.vade_kutusu = VadeKutusu()

        satisi_tamamla_butonu = QPushButton("Satışı Tamamla")
        satisi_tamamla_butonu.clicked.connect(self.satisi_tamamla_tiklandi)

        alt_satir = QHBoxLayout()
        alt_satir.addStretch()
        alt_satir.addWidget(QLabel("Ödeme Yöntemi:"))
        alt_satir.addWidget(self.odeme_kutusu)
        alt_satir.addWidget(QLabel("Ödenen:"))
        alt_satir.addWidget(self.odenen_kutusu)

        onay_satiri = QHBoxLayout()
        sepetten_cikar_butonu=QPushButton("Sepetten Çıkar")
        sepetten_cikar_butonu.clicked.connect(self.sepetten_cikar)
        onay_satiri.addWidget(sepetten_cikar_butonu)
        onay_satiri.addStretch()
        onay_satiri.addWidget(self.vade_kutusu)
        onay_satiri.addWidget(satisi_tamamla_butonu)

        kar_satiri = QHBoxLayout()
        kar_satiri.addWidget(self.toplam_etiketi)
        kar_satiri.addStretch()
        kar_satiri.addWidget(self.sepet_kar_etiketi)

        for kutu in (self.musteri_kutusu, self.urun_kutusu):  # dar pencerede daralabilsin
            kutu.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            kutu.setMinimumContentsLength(6)
        ust_kart, ust_ic = kart()
        ust_satir.setStretchFactor(self.musteri_kutusu, 1)
        ust_satir.setStretchFactor(self.urun_kutusu, 2)
        ust_ic.addLayout(ust_satir)
        ust_ic.addWidget(self.urun_kar_etiketi)

        alt_kart, alt_ic = kart()
        alt_ic.addLayout(kar_satiri)
        alt_ic.addLayout(alt_satir)
        alt_ic.addLayout(onay_satiri)

        ana_duzen = QVBoxLayout()
        ana_duzen.addWidget(ust_kart)
        ana_duzen.addWidget(self.sepet_tablosu)
        ana_duzen.addWidget(alt_kart)
        self.setLayout(ana_duzen)
        self.urun_kari_yaz()
        self.sepet_kari_yaz()

    def listeleri_yenile(self):
        urun=self.urun_kutusu.currentData()
        secili_urun=urun['urun_id'] if urun else None
        secili_musteri=self.musteri_kutusu.currentData()
        self.urun_kutusu.clear()
        for u in self.satis_servisi.urun_servisi.listele():
            self.urun_kutusu.addItem(f"{u['ad']} - {para_formatla(u['satis_fiyati'])}", u)
        self.musteri_kutusu.clear()
        self.musteri_kutusu.addItem("Peşin (kayıtsız)", -1)
        for m in self.satis_servisi.musteri_servisi.listele():
            if m["ad_soyad"] == "Peşin Müşteri":
                continue
            self.musteri_kutusu.addItem(m["ad_soyad"], m["musteri_id"])
        self.musteri_kutusu.setCurrentIndex(max(self.musteri_kutusu.findData(secili_musteri),0))
        for i in range(self.urun_kutusu.count()):
            if self.urun_kutusu.itemData(i)['urun_id']==secili_urun:
                self.urun_kutusu.setCurrentIndex(i)

    def maliyetler(self):
        return maliyetleri_getir(self.db)

    def urun_kari_yaz(self, *_):
        urun = self.urun_kutusu.currentData()
        if urun is None:
            self.urun_kar_etiketi.clear()
            return
        maliyet = self.maliyetler().get(urun["urun_id"])
        if maliyet is None:
            self.urun_kar_etiketi.setText("Bu ürün için maliyet kaydı yok.")
            self.urun_kar_etiketi.setStyleSheet("")
            return
        fark, oran = kar_orani(urun["satis_fiyati"], maliyet)
        self.urun_kar_etiketi.setText(
            f"<span style='font-size:9pt; font-weight:600'>Adet başı {kar_metni(fark, oran)}</span>"
            f"<br><span style='font-size:9pt; font-weight:600'>Seçili ürünün maliyeti: "
            f"{para_formatla(maliyet)}</span>")
        self.urun_kar_etiketi.setStyleSheet(f"color: {kar_rengi(fark)};")

    def sepet_kari_yaz(self):
        if not self.sepet:
            self.sepet_kar_etiketi.clear()
            return
        maliyet = self.maliyetler()
        satis = sum(s["miktar"] * s["birim_fiyat"] for s in self.sepet)
        gider = sum(s["miktar"] * maliyet.get(s["urun_id"], 0) for s in self.sepet)
        fark, oran = kar_orani(satis, gider)
        self.sepet_kar_etiketi.setText("Sepet " + kar_metni(fark, oran))
        self.sepet_kar_etiketi.setStyleSheet(f"font-size: 16pt; font-weight: 700; color: {kar_rengi(fark)};")

    def tema_yenile(self):
        self.urun_kari_yaz()
        self.sepet_tablosunu_yenile(odenen_sifirla=False)

    def sepete_ekle(self):
        urun = self.urun_kutusu.currentData()
        adet = self.adet_kutusu.value()

        if urun is None:
            return
        sepette = sum(s["miktar"] for s in self.sepet if s["urun_id"] == urun["urun_id"])
        if urun["stok"] < sepette + adet:
            hata_goster(self, f"Yetersiz stok! Mevcut stok: {urun['stok']}")
            return

        self.sepet.append({
            "urun_id": urun["urun_id"], "ad": urun["ad"],
            "miktar": adet, "birim_fiyat": urun["satis_fiyati"],
        })
        self.sepet_tablosunu_yenile()

    def sepetten_cikar(self):
        satir=self.sepet_tablosu.currentRow()
        if not 0 <= satir < len(self.sepet):
            hata_goster(self,"Önce sepetten bir ürün seçin.")
            return
        del self.sepet[satir]
        self.sepet_tablosunu_yenile()

    def sepet_tablosunu_yenile(self, odenen_sifirla=True):
        self.sepet_tablosu.setRowCount(len(self.sepet))
        toplam = 0
        maliyet = self.maliyetler()
        for satir_no, kalem in enumerate(self.sepet):
            ara_toplam = kalem["miktar"] * kalem["birim_fiyat"]
            toplam += ara_toplam
            self.sepet_tablosu.setItem(satir_no, 0, QTableWidgetItem(kalem["ad"]))
            self.sepet_tablosu.setItem(satir_no, 1, QTableWidgetItem(str(kalem["miktar"])))
            self.sepet_tablosu.setItem(satir_no, 2, QTableWidgetItem(para_formatla(kalem["birim_fiyat"])))
            self.sepet_tablosu.setItem(satir_no, 3, QTableWidgetItem(para_formatla(ara_toplam)))
            fark, oran = kar_orani(ara_toplam, kalem["miktar"] * maliyet.get(kalem["urun_id"], 0))
            for sutun, metin in ((4, para_formatla(fark)), (5, yuzde_formatla(oran))):
                hucre = QTableWidgetItem(metin)
                hucre.setForeground(QColor(kar_rengi(fark)))
                self.sepet_tablosu.setItem(satir_no, sutun, hucre)
        if odenen_sifirla:  # tema degisiminde elle girilen tutar korunur
            self.odenen_kutusu.setValue(toplam)
        self.sepet_kari_yaz()
        self.toplam_etiketi.setText("Toplam: " + para_formatla(toplam))

    def satisi_tamamla_tiklandi(self):
        if not self.sepet:
            hata_goster(self, "Sepet boş, önce ürün ekleyin.")
            return

        odeme = self.odeme_kutusu.currentText()
        if self.musteri_kutusu.currentData() is None:
            hata_goster(self, "Müşteri seçin.")
            return
        toplam = sum(s["miktar"] * s["birim_fiyat"] for s in self.sepet)
        if self.odenen_kutusu.value() > toplam + 0.005:
            hata_goster(self, "Ödenen tutar toplamı aşamaz.")
            return
        try:
            if not self.satis_servisi.satisi_tamamla(self.musteri_kutusu.currentData(),self.sepet,odeme,
                           self.odenen_kutusu.value(),self.vade_kutusu.deger()):
                hata_goster(self,"Yetersiz stok, satış yapılmadı.")
                return
        except Exception as e:
            hata_goster(self,str(e))
            return

        bilgi_goster(self, "Satış tamamlandı.")
        self.sepet = []
        self.listeleri_yenile()
        self.sepet_tablosunu_yenile()
        
