from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QLineEdit,
    QPushButton,QSpinBox,QDoubleSpinBox,QLabel,QFrame
)
from core.alim import AlimServisi
from core.urun import UrunServisi
from core.finans import FinansServisi
from ui.tema import renk
from ui.yardimcilar import (hata_goster, bilgi_goster, VadeKutusu, form_penceresi,
                            para_formatla,kar_orani,yuzde_formatla,kar_rengi,
                            kart, alan_izgarasi)


def hesap_satiri(ad, deger, deger_rengi=None):
    stil=f" style='color:{deger_rengi}'" if deger_rengi else ""
    return (f"<tr><td style='color:{renk('SOLUK')}; padding:4px 0'>{ad}</td>"
            f"<td align='right' style='padding:4px 0; white-space:nowrap'><b{stil}>{deger}</b></td></tr>")


def hesap_tablosu(satirlar):
    return f"<table width='100%' cellspacing='0' style='margin-top:8px'>{satirlar}</table>"


class AlimEkrani(QWidget):
    def __init__(self,db):
        super().__init__()
        self.servis = AlimServisi(db)
        self.urun_servisi = UrunServisi(db)

        self.tedarikci_kutusu = QComboBox()
        self.urun_kutusu = QComboBox()
        self.listeleri_yenile()

        self.adet_kutusu = QSpinBox()
        self.adet_kutusu.setMinimum(1)
        self.adet_kutusu.setMaximum(100000)

        self.maliyet_kutusu = QDoubleSpinBox()
        self.maliyet_kutusu.setMaximum(1_000_000)
        self.maliyet_kutusu.setSuffix(" TL")

        self.odenen_kutusu = QDoubleSpinBox(maximum=100_000_000, suffix=" TL")
        self.odeme_kutusu = QComboBox()
        self.odeme_kutusu.addItems(FinansServisi(db).odeme_yontemi_listele())
        self.vade_kutusu = VadeKutusu()
        tedarikci_butonu = QPushButton("Yeni Tedarikçi")
        tedarikci_butonu.clicked.connect(self.tedarikci_ekle_tiklandi)

        kaydet_butonu = QPushButton("Kaydet")
        kaydet_butonu.clicked.connect(self.kaydet_tiklandi)

        form_karti, form_ic = kart("Yeni alım kaydı")
        form_ic.addLayout(alan_izgarasi([
            ("Tedarikçi", self.tedarikci_kutusu), ("Ürün", self.urun_kutusu),
            ("Adet", self.adet_kutusu), ("Maliyet (birim)", self.maliyet_kutusu),
            ("Ödenen", self.odenen_kutusu), ("Ödeme yöntemi", self.odeme_kutusu),
            ("Vade", self.vade_kutusu)], 2))
        dugmeler = QHBoxLayout()
        dugmeler.addWidget(tedarikci_butonu)
        dugmeler.addStretch()
        dugmeler.addWidget(kaydet_butonu)
        form_ic.addLayout(dugmeler)
        form_ic.addStretch()

        kar_karti,kar_ic=kart("Hesap")
        kar_karti.setMinimumWidth(260)
        self.tutar_etiketi=QLabel()
        self.ayrac=QFrame()
        self.ayrac.setFixedHeight(1)
        self.kar_etiketi = QLabel()
        self.sonuc_etiketi=QLabel()
        for w in (self.tutar_etiketi,self.ayrac,self.kar_etiketi,self.sonuc_etiketi):
            if isinstance(w,QLabel):
                w.setWordWrap(True)
            kar_ic.addWidget(w)
        kar_ic.addStretch()

        satir = QHBoxLayout()
        satir.setSpacing(14)
        satir.addWidget(form_karti, 2)
        satir.addWidget(kar_karti, 1)
        ana_duzen = QVBoxLayout()
        ana_duzen.addLayout(satir)
        ana_duzen.addStretch()
        self.setLayout(ana_duzen)
        self.urun_kutusu.currentIndexChanged.connect(self.kar_yaz)
        self.adet_kutusu.valueChanged.connect(self.kar_yaz)
        self.maliyet_kutusu.valueChanged.connect(self.kar_yaz)
        self.odenen_kutusu.valueChanged.connect(self.kar_yaz)
        self.kar_yaz()

    def listeleri_yenile(self):
        secili_tedarikci=self.tedarikci_kutusu.currentData()
        secili_urun=self.urun_kutusu.currentData()
        self.tedarikci_kutusu.clear()
        for t in self.servis.tedarikci_listele():
            self.tedarikci_kutusu.addItem(t["ad"], t["tedarikci_id"])
        self.urun_kutusu.clear()
        for u in self.urun_servisi.listele():
            self.urun_kutusu.addItem(u["ad"], u["urun_id"])
        for kutu,secili in ((self.tedarikci_kutusu,secili_tedarikci),(self.urun_kutusu,secili_urun)):
            kutu.setCurrentIndex(max(kutu.findData(secili),0))

    def kar_yaz(self, *_):
        """Girilen alis maliyetine gore, guncel satis fiyatindan beklenen kar/zarar."""
        adet,maliyet=self.adet_kutusu.value(),self.maliyet_kutusu.value()
        toplam=round(adet * maliyet,2)
        kalan=round(toplam - self.odenen_kutusu.value(),2)
        soluk=renk("SOLUK")
        kalan_satiri=(hesap_satiri("Kalan borç",para_formatla(kalan)) if kalan >= 0
                        else hesap_satiri("Fazla ödeme",para_formatla(-kalan),renk("olumsuz")))
        self.tutar_etiketi.setText(
            f"<div style='color:{soluk}'>Toplam alım</div>"
            f"<div style='font-size:22pt; font-weight:700; white-space:nowrap'>{para_formatla(toplam)}</div>"
            f"<div style='color:{soluk}'>{adet} adet × {para_formatla(maliyet)}</div>"
            + hesap_tablosu(kalan_satiri))
        self.ayrac.setStyleSheet(f"background: {renk('CIZGI')};")

        secili = self.urun_kutusu.currentData()
        urun = next((u for u in self.urun_servisi.listele() if u["urun_id"] == secili), None)
        self.sonuc_etiketi.hide()
        if urun is None:
            self.kar_etiketi.clear()
            return
        satis=urun['satis_fiyati']
        satirlar=hesap_satiri("Güncel satış fiyatı",para_formatla(satis))
        if maliyet <= 0:
            self.kar_etiketi.setText(
                hesap_tablosu(satirlar)
                + f"<div style='color:{soluk}'>Kârı görmek için birim maliyeti girin.</div>")
            return
        fark,oran=kar_orani(satis,maliyet)
        durum="kâr" if fark > 0 else "zarar" if fark < 0 else "başa baş"
        zemin="olumlu_zemin" if fark > 0 else "olumsuz_zemin" if fark < 0 else "ALTERNATIF"
        satirlar += hesap_satiri(f"Adet başı {durum}",para_formatla(abs(fark)),kar_rengi(fark))
        self.kar_etiketi.setText(hesap_tablosu(satirlar))
        self.sonuc_etiketi.setText(
            f"<div>{adet} adet satılırsa {durum}</div>"
            f"<div style='font-size:18pt; font-weight:700; white-space:nowrap'>{para_formatla(abs(fark * adet))}</div>"
            f"<div>Maliyete göre {yuzde_formatla(abs(oran))}</div>")
        self.sonuc_etiketi.setStyleSheet(
            f"background: {renk(zemin)}; color: {kar_rengi(fark)};"
            "border-radius: 10px; padding: 10px 12px;")
        self.sonuc_etiketi.show()

    def tema_yenile(self):
        self.kar_yaz()

    def kaydet_tiklandi(self):
        if self.urun_kutusu.currentData() is None:
            hata_goster(self, "Önce ürün ekleyin.")
            return
        if self.maliyet_kutusu.value() <= 0:
            hata_goster(self, "Maliyet 0'dan büyük olmalıdır.")
            return
        if self.tedarikci_kutusu.currentData() is None:
            hata_goster(self, "Önce tedarikçi ekleyin.")
            return
        if self.odenen_kutusu.value() > round(self.adet_kutusu.value() * self.maliyet_kutusu.value(),2):
            hata_goster(self, "Ödenen tutar toplamı aşamaz.")
            return
        try:
            self.servis.alim_kaydet(self.tedarikci_kutusu.currentData(),self.urun_kutusu.currentData(),
                        self.adet_kutusu.value(),self.maliyet_kutusu.value(),
                        self.odenen_kutusu.value(),self.odeme_kutusu.currentText(),self.vade_kutusu.deger())
        except Exception as e:
            hata_goster(self,str(e))
            return
        self.odenen_kutusu.setValue(0)
        bilgi_goster(self, "Alım kaydedildi.")
        self.adet_kutusu.setValue(1)
        self.maliyet_kutusu.setValue(0)

    def tedarikci_ekle_tiklandi(self):
        ad, telefon, vergi_no = QLineEdit(), QLineEdit(), QLineEdit()
        ad.setMaxLength(100)
        telefon.setMaxLength(20)
        vergi_no.setMaxLength(20)
        if not form_penceresi(self, "Yeni Tedarikçi",
                              [("Ad", ad), ("Telefon", telefon), ("Vergi No", vergi_no)]):
            return
        if not ad.text().strip():
            hata_goster(self, "Ad boş bırakılamaz.")
            return
        try:
            self.servis.tedarikci_ekle(ad.text().strip(),telefon.text().strip() or None,
                           vergi_no.text().strip() or None)
        except Exception as e:
            hata_goster(self,str(e))
            return
        self.listeleri_yenile()
