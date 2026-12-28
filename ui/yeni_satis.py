"""Square POS ilhamli iki panelli kasa (satis) ekrani."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QPushButton, QLabel, QDoubleSpinBox, QFrame, QScrollArea, QGridLayout
)
from core.satis import SatisServisi
from core.finans import FinansServisi
from ui.maliyet import maliyetleri_getir
from ui.tema import renk
from ui.yardimcilar import (
    para_formatla, hata_goster, bilgi_goster, VadeKutusu,
    kar_orani, yuzde_formatla, kar_rengi
)


class SatisEkrani(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.satis_servisi = SatisServisi(db)
        self.finans_servisi = FinansServisi(db)
        self.sepet = []
        self.secili_kategori = "Tumu"
        self.secili_odeme = ""
        self.kategori_btnleri = {}
        self.odeme_btnleri = {}

        # --- Sol: Kategori haplari + Arama + Urun kart izgarasi ---
        sol = QVBoxLayout()
        sol.setSpacing(12)

        filtre_ust = QHBoxLayout()
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Ürün adı veya SKU ara...")
        self.arama.textChanged.connect(self._katalog_ciz)
        filtre_ust.addWidget(self.arama, 1)
        sol.addLayout(filtre_ust)

        hap_satir = QHBoxLayout()
        hap_satir.setSpacing(6)
        kategoriler = [("Tümü", "Tumu")] + [(k, k) for k in self.satis_servisi.urun_servisi.kategori_listele()]
        for etiket, kod in kategoriler:
            b = QPushButton(etiket)
            b.setProperty("tur", "hap")
            b.setCheckable(True)
            b.setChecked(kod == "Tumu")
            b.clicked.connect(lambda _, k=kod: self._kategori_sec(k))
            self.kategori_btnleri[kod] = b
            hap_satir.addWidget(b)
        hap_satir.addStretch()
        sol.addLayout(hap_satir)

        self.katalog_scroll = QScrollArea()
        self.katalog_scroll.setWidgetResizable(True)
        self.katalog_kapsayici = QWidget()
        self.katalog_kapsayici.setStyleSheet("background: transparent;")
        self.izgara = QGridLayout(self.katalog_kapsayici)
        self.izgara.setContentsMargins(0, 0, 4, 0)
        self.izgara.setSpacing(10)
        self.katalog_scroll.setWidget(self.katalog_kapsayici)
        sol.addWidget(self.katalog_scroll, 1)

        # --- Sag: POS Sepet ve Tahsilat Fisi ---
        fis = QFrame(objectName="panel")
        fis.setFixedWidth(365)
        fis_duzen = QVBoxLayout(fis)
        fis_duzen.setContentsMargins(16, 16, 16, 16)
        fis_duzen.setSpacing(10)

        fis_baslik = QHBoxLayout()
        fis_baslik.addWidget(QLabel("Satış fişi", objectName="bolum"))
        fis_baslik.addStretch()
        temizle_btn = QPushButton("Temizle")
        temizle_btn.clicked.connect(self._sepeti_temizle)
        fis_baslik.addWidget(temizle_btn)
        fis_duzen.addLayout(fis_baslik)

        self.musteri_kutusu = QComboBox()
        fis_duzen.addWidget(self.musteri_kutusu)

        ayrac1 = QFrame(objectName="ayrac")
        ayrac1.setFixedHeight(1)
        fis_duzen.addWidget(ayrac1)

        sepet_scroll = QScrollArea()
        sepet_scroll.setWidgetResizable(True)
        self.sepet_kapsayici = QWidget()
        self.sepet_kapsayici.setStyleSheet("background: transparent;")
        self.sepet_duzen = QVBoxLayout(self.sepet_kapsayici)
        self.sepet_duzen.setContentsMargins(0, 0, 0, 0)
        self.sepet_duzen.setSpacing(6)
        sepet_scroll.setWidget(self.sepet_kapsayici)
        fis_duzen.addWidget(sepet_scroll, 1)

        ayrac2 = QFrame(objectName="ayrac")
        ayrac2.setFixedHeight(1)
        fis_duzen.addWidget(ayrac2)

        self.ozet_etiketi = QLabel()
        fis_duzen.addWidget(self.ozet_etiketi)

        # Odeme yontemi segment butonlari
        odeme_satir = QHBoxLayout()
        odeme_satir.setSpacing(6)
        yontemler = self.finans_servisi.odeme_yontemi_listele()
        for i, ad in enumerate(yontemler):
            b = QPushButton(ad)
            b.setProperty("tur", "odeme")
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.clicked.connect(lambda _, a=ad: self._odeme_sec(a))
            self.odeme_btnleri[ad] = b
            odeme_satir.addWidget(b, 1)
        self.secili_odeme = yontemler[0] if yontemler else "Nakit"
        fis_duzen.addLayout(odeme_satir)

        odenen_satir = QHBoxLayout()
        odenen_satir.addWidget(QLabel("Alınan:", objectName="soluk"))
        self.odenen_kutusu = QDoubleSpinBox(maximum=100_000_000, suffix=" TL")
        odenen_satir.addWidget(self.odenen_kutusu, 1)
        fis_duzen.addLayout(odenen_satir)

        self.vade_kutusu = VadeKutusu()
        fis_duzen.addWidget(self.vade_kutusu)

        self.tahsil_btn = QPushButton("Tahsil et")
        self.tahsil_btn.setProperty("tur", "posTahsil")
        self.tahsil_btn.clicked.connect(self.satisi_tamamla_tiklandi)
        fis_duzen.addWidget(self.tahsil_btn)

        ana = QHBoxLayout(self)
        ana.setSpacing(16)
        ana.addLayout(sol, 1)
        ana.addWidget(fis)

        self.listeleri_yenile()
        self._sepet_ciz()

    def _temizle(self, duzen):
        while duzen.count():
            oge = duzen.takeAt(0)
            w = oge.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _kategori_sec(self, kod):
        self.secili_kategori = kod
        for k, b in self.kategori_btnleri.items():
            b.setChecked(k == kod)
        self._katalog_ciz()

    def _odeme_sec(self, ad):
        self.secili_odeme = ad
        for k, b in self.odeme_btnleri.items():
            b.setChecked(k == ad)

    def listeleri_yenile(self):
        secili_musteri = self.musteri_kutusu.currentData()
        self.musteri_kutusu.clear()
        self.musteri_kutusu.addItem("Peşin müşteri (kayıtsız)", -1)
        for m in self.satis_servisi.musteri_servisi.listele():
            if m["ad_soyad"] == "Peşin Müşteri":
                continue
            self.musteri_kutusu.addItem(m["ad_soyad"], m["musteri_id"])
        self.musteri_kutusu.setCurrentIndex(max(self.musteri_kutusu.findData(secili_musteri), 0))
        self.urunler = self.satis_servisi.urun_servisi.listele()
        self._katalog_ciz()

    def _katalog_ciz(self):
        self._temizle(self.izgara)
        q = self.arama.text().strip().casefold()
        gorunen = [
            u for u in self.urunler
            if (self.secili_kategori == "Tumu" or u["kategori"] == self.secili_kategori)
            and (not q or q in u["ad"].casefold() or q in u["sku"].casefold())
        ]
        sutun_sayisi = 3
        for idx, u in enumerate(gorunen):
            satir, sutun = divmod(idx, sutun_sayisi)
            kart = QFrame()
            stok = u["stok"]
            sepette = sum(s["miktar"] for s in self.sepet if s["urun_id"] == u["urun_id"])
            kalan = stok - sepette
            pasif = kalan <= 0

            kenar = renk("CIZGI") if pasif else (renk("VURGU") if sepette > 0 else renk("CIZGI"))
            zemin = renk("ZEMIN") if pasif else (renk("SECILI") if sepette > 0 else renk("YUZEY"))
            kart.setStyleSheet(
                f"QFrame {{ background: {zemin}; border: 1.5px solid {kenar}; border-radius: 9px; }}"
                + ("" if pasif else f"QFrame:hover {{ border-color: {renk('VURGU')}; }}")
            )
            if not pasif:
                kart.setCursor(Qt.CursorShape.PointingHandCursor)
                kart.mousePressEvent = lambda _, ur=u: self._karta_tiklandi(ur)

            duzen = QVBoxLayout(kart)
            duzen.setContentsMargins(12, 10, 12, 10)
            duzen.setSpacing(4)

            ust = QHBoxLayout()
            sku_lbl = QLabel(u["sku"])
            sku_lbl.setStyleSheet(f"border: none; background: transparent; color: {renk('SOLUK')}; font-family: Consolas; font-size: 8pt;")
            ust.addWidget(sku_lbl)
            ust.addStretch()
            stok_renk = renk("olumsuz" if kalan <= 0 else "uyari" if kalan < u["min_stok"] else "olumlu")
            stok_metin = "Tükendi" if kalan <= 0 else f"{kalan} stok"
            if sepette > 0:
                stok_metin = f"{sepette} sepette · {kalan} kaldı"
            stok_lbl = QLabel(stok_metin)
            stok_lbl.setStyleSheet(f"border: none; background: transparent; color: {stok_renk}; font-size: 8pt; font-weight: 700;")
            ust.addWidget(stok_lbl)
            duzen.addLayout(ust)

            ad_lbl = QLabel(f"<b>{u['ad']}</b>")
            ad_lbl.setWordWrap(True)
            ad_lbl.setStyleSheet(f"border: none; background: transparent; color: {renk('PASIF' if pasif else 'YAZI')}; font-size: 9.5pt;")
            duzen.addWidget(ad_lbl, 1)

            alt = QHBoxLayout()
            kat_lbl = QLabel(u["kategori"])
            kat_lbl.setStyleSheet(f"border: none; background: transparent; color: {renk('SOLUK')}; font-size: 8pt;")
            fiyat_lbl = QLabel(f"<b>{para_formatla(u['satis_fiyati'])}</b>")
            fiyat_lbl.setStyleSheet(f"border: none; background: transparent; color: {renk('PASIF' if pasif else 'VURGU')}; font-size: 11pt;")
            alt.addWidget(kat_lbl)
            alt.addStretch()
            alt.addWidget(fiyat_lbl)
            duzen.addLayout(alt)

            kart.setMinimumHeight(104)
            self.izgara.addWidget(kart, satir, sutun)

        # Bosluk dengelemek icin esnek satir
        for c in range(sutun_sayisi):
            self.izgara.setColumnStretch(c, 1)
        son_satir = (len(gorunen) + sutun_sayisi - 1) // sutun_sayisi
        bos = QWidget()
        bos.setStyleSheet("background: transparent;")
        self.izgara.addWidget(bos, son_satir, 0, 1, sutun_sayisi)
        self.izgara.setRowStretch(son_satir, 1)

    def _karta_tiklandi(self, urun):
        mevcut = next((s for s in self.sepet if s["urun_id"] == urun["urun_id"]), None)
        if mevcut:
            if mevcut["miktar"] >= urun["stok"]:
                hata_goster(self, f"Yetersiz stok. Mevcut: {urun['stok']}")
                return
            mevcut["miktar"] += 1
        else:
            if urun["stok"] <= 0:
                return
            self.sepet.append({
                "urun_id": urun["urun_id"], "ad": urun["ad"],
                "miktar": 1, "birim_fiyat": urun["satis_fiyati"],
                "maks": urun["stok"],
            })
        self._sepet_ciz()
        self._katalog_ciz()

    def _miktar_degistir(self, urun_id, fark):
        kalem = next((s for s in self.sepet if s["urun_id"] == urun_id), None)
        if not kalem:
            return
        yeni = kalem["miktar"] + fark
        if yeni <= 0:
            self.sepet.remove(kalem)
        elif yeni <= kalem.get("maks", 999999):
            kalem["miktar"] = yeni
        self._sepet_ciz()
        self._katalog_ciz()

    def _sepeti_temizle(self):
        self.sepet = []
        self._sepet_ciz()
        self._katalog_ciz()

    def _sepet_ciz(self, odenen_sifirla=True):
        self._temizle(self.sepet_duzen)
        toplam = 0.0
        gider = 0.0
        maliyetler = maliyetleri_getir(self.db)

        if not self.sepet:
            bos = QLabel("Soldaki ürünlere tıklayarak sepete ekleyin.", objectName="soluk")
            bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bos.setWordWrap(True)
            bos.setContentsMargins(16, 40, 16, 40)
            self.sepet_duzen.addWidget(bos)
        else:
            for s in self.sepet:
                ara = s["miktar"] * s["birim_fiyat"]
                toplam += ara
                gider += s["miktar"] * maliyetler.get(s["urun_id"], 0)
                satir = QFrame()
                satir.setStyleSheet(f"QFrame {{ background: {renk('ZEMIN')}; border-radius: 7px; border: 1px solid {renk('CIZGI')}; }}")
                sd = QVBoxLayout(satir)
                sd.setContentsMargins(10, 8, 10, 8)
                sd.setSpacing(4)

                ust = QHBoxLayout()
                ad = QLabel(f"<b>{s['ad']}</b>")
                ad.setWordWrap(True)
                ad.setStyleSheet("border: none; background: transparent;")
                sil = QPushButton("×")
                sil.setFixedSize(22, 22)
                sil.setStyleSheet(f"padding: 0; min-height: 0; border: none; background: transparent; color: {renk('SOLUK')}; font-size: 12pt;")
                sil.clicked.connect(lambda _, uid=s["urun_id"]: self._miktar_degistir(uid, -999999))
                ust.addWidget(ad, 1)
                ust.addWidget(sil)
                sd.addLayout(ust)

                alt = QHBoxLayout()
                az = QPushButton("−")
                ar = QPushButton("+")
                for btn in (az, ar):
                    btn.setFixedSize(26, 24)
                    btn.setStyleSheet("padding: 0; min-height: 0; border-radius: 5px;")
                az.clicked.connect(lambda _, uid=s["urun_id"]: self._miktar_degistir(uid, -1))
                ar.clicked.connect(lambda _, uid=s["urun_id"]: self._miktar_degistir(uid, 1))
                adet_lbl = QLabel(f"<b>{s['miktar']}</b>")
                adet_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                adet_lbl.setFixedWidth(26)
                adet_lbl.setStyleSheet("border: none; background: transparent;")
                tutar_lbl = QLabel(f"<b>{para_formatla(ara)}</b>")
                tutar_lbl.setStyleSheet("border: none; background: transparent;")
                alt.addWidget(az)
                alt.addWidget(adet_lbl)
                alt.addWidget(ar)
                alt.addStretch()
                alt.addWidget(tutar_lbl)
                sd.addLayout(alt)
                self.sepet_duzen.addWidget(satir)
        self.sepet_duzen.addStretch()

        fark, oran = kar_orani(toplam, gider)
        self.ozet_etiketi.setText(
            f"<table width='100%' cellspacing='2'>"
            f"<tr><td style='color:{renk('SOLUK')}'>Tahmini kâr</td>"
            f"<td align='right' style='color:{kar_rengi(fark)}'><b>{para_formatla(fark)} ({yuzde_formatla(oran)})</b></td></tr>"
            f"<tr><td style='font-size:12pt'><b>Toplam</b></td>"
            f"<td align='right' style='font-size:14pt'><b>{para_formatla(toplam)}</b></td></tr></table>"
        )
        if odenen_sifirla:
            self.odenen_kutusu.setValue(toplam)
        self.tahsil_btn.setEnabled(bool(self.sepet))
        self.tahsil_btn.setText(f"Tahsil et  ({para_formatla(toplam)})" if self.sepet else "Sepet boş")

    def satisi_tamamla_tiklandi(self):
        if not self.sepet:
            return
        if self.musteri_kutusu.currentData() is None:
            hata_goster(self, "Müşteri seçin.")
            return
        toplam = sum(s["miktar"] * s["birim_fiyat"] for s in self.sepet)
        if self.odenen_kutusu.value() > toplam + 0.005:
            hata_goster(self, "Alınan tutar toplamı aşamaz.")
            return
        satirlar = [{"urun_id": s["urun_id"], "miktar": s["miktar"], "birim_fiyat": s["birim_fiyat"]} for s in self.sepet]
        try:
            if not self.satis_servisi.satisi_tamamla(
                self.musteri_kutusu.currentData(), satirlar, self.secili_odeme,
                self.odenen_kutusu.value(), self.vade_kutusu.deger()
            ):
                hata_goster(self, "Yetersiz stok, satış yapılmadı.")
                return
        except Exception as e:
            hata_goster(self, str(e))
            return
        bilgi_goster(self, "Satış tamamlandı.")
        self.sepet = []
        self.listeleri_yenile()
        self._sepet_ciz()

    def tema_yenile(self):
        self._katalog_ciz()
        self._sepet_ciz(odenen_sifirla=False)
