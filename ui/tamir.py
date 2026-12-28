from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QPushButton, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QLabel, QSpinBox, QFrame, QStackedWidget,
    QScrollArea
)
from core.tamir import TamirServisi
from core.musteri import MusteriServisi
from core.urun import UrunServisi
from ui.tema import Rozet, SEVIYE, renk
from ui.yardimcilar import (
    hata_goster, bilgi_goster, onay_sor, form_penceresi,
    alan_izgarasi, Pencere, para_formatla
)


class TamirAdimCubugu(QWidget):
    """Bekliyor -> Tamirde -> Hazir -> Teslim Edildi ilerleme cizgisi."""

    ADIMLAR = ("Bekliyor", "Tamirde", "Hazır", "Teslim Edildi")
    KISA = ("Kabul", "Tamirde", "Hazır", "Teslim")

    def __init__(self):
        super().__init__()
        self.durum = "Bekliyor"
        self.setFixedHeight(44)

    def durum_ayarla(self, durum):
        self.durum = durum
        self.update()

    def paintEvent(self, _):
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        n = len(self.ADIMLAR)
        sol, sag = 24, self.width() - 24
        aralik = (sag - sol) / (n - 1) if n > 1 else 0
        y = 14
        iptal = self.durum == "İptal"
        aktif_idx = self.ADIMLAR.index(self.durum) if self.durum in self.ADIMLAR else -1

        for i in range(n - 1):
            x1, x2 = sol + i * aralik, sol + (i + 1) * aralik
            dolu = (not iptal) and i < aktif_idx
            c.setPen(QPen(QColor(renk("VURGU" if dolu else "CIZGI")), 2.5))
            c.drawLine(QPointF(x1, y), QPointF(x2, y))

        font = c.font()
        font.setPointSize(8)
        for i, etiket in enumerate(self.KISA):
            x = sol + i * aralik
            gecmis = (not iptal) and i <= aktif_idx
            vurgu = renk("olumsuz") if iptal else renk("VURGU") if gecmis else renk("YUZEY")
            kenar = renk("olumsuz") if iptal else renk("VURGU") if gecmis else renk("KENARLIK")
            c.setBrush(QColor(vurgu))
            c.setPen(QPen(QColor(kenar), 1.8))
            r = 6 if (i == aktif_idx and not iptal) else 4.5
            c.drawEllipse(QPointF(x, y), r, r)
            font.setBold(i == aktif_idx and not iptal)
            c.setFont(font)
            c.setPen(QColor(renk("YAZI" if (i == aktif_idx or gecmis) else "SOLUK")))
            c.drawText(int(x - 32), 26, 64, 16, Qt.AlignmentFlag.AlignCenter, etiket)


class TamirEkrani(QWidget):
    def __init__(self, db):
        super().__init__()
        self.servis = TamirServisi(db)
        self.musteri_servisi = MusteriServisi(db)
        self.urun_servisi = UrunServisi(db)
        self.kayitlar = []
        self.gorunen_kayitlar = []
        self.secili_tamir_id = None

        # --- Ust kontrol cubugu ---
        ust_satir = QHBoxLayout()
        self.liste_butonu = QPushButton("Liste")
        self.pano_butonu = QPushButton("Pano (Kanban)")
        for b, mod in ((self.liste_butonu, 0), (self.pano_butonu, 1)):
            b.setCheckable(True)
            b.clicked.connect(lambda _, m=mod: self.gorunum_degistir(m))
        self.liste_butonu.setChecked(True)

        self.durum_filtresi = QComboBox()
        self.durum_filtresi.addItems(["Açık Kayıtlar", "Tümü"] + self.servis.durum_listele())
        self.durum_filtresi.currentTextChanged.connect(self.gorunumu_yenile)

        kabul_butonu = QPushButton("+ Yeni Tamir Kabulü")
        kabul_butonu.setProperty("tur", "ana")
        kabul_butonu.clicked.connect(self.kabul_penceresi_ac)

        ust_satir.addWidget(self.liste_butonu)
        ust_satir.addWidget(self.pano_butonu)
        ust_satir.addSpacing(12)
        ust_satir.addWidget(QLabel("Filtre:"))
        ust_satir.addWidget(self.durum_filtresi)
        ust_satir.addStretch()
        ust_satir.addWidget(kabul_butonu)

        # --- Sol: Liste ve Pano gorunumleri ---
        self.yigin = QStackedWidget()

        self.tablo = QTableWidget(0, 5)
        self.tablo.setHorizontalHeaderLabels(["Müşteri", "Cihaz", "IMEI", "Arıza", "Durum"])
        self.tablo.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tablo.setItemDelegateForColumn(4, Rozet(self.tablo))
        self.tablo.setColumnWidth(0, 120)
        self.tablo.setColumnWidth(1, 105)
        self.tablo.setColumnWidth(2, 138)
        self.tablo.setColumnWidth(4, 130)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.itemSelectionChanged.connect(self.tablo_secimi_degisti)
        self.yigin.addWidget(self.tablo)

        self.pano_widget = QWidget()
        self.pano_widget.setAutoFillBackground(True)
        self.pano_duzen = QHBoxLayout(self.pano_widget)
        self.pano_duzen.setContentsMargins(0, 0, 0, 0)
        self.pano_duzen.setSpacing(12)
        self.yigin.addWidget(self.pano_widget)

        # --- Sag: Detay, Masraf ve Zaman Cizelgesi Paneli ---
        self.detay_karti = QFrame(objectName="kart")
        self.detay_karti.setFixedWidth(360)
        detay_dis = QVBoxLayout(self.detay_karti)
        detay_dis.setContentsMargins(18, 16, 18, 16)
        detay_dis.setSpacing(10)

        self.detay_bos = QLabel("Detayları, parça masrafını ve durum geçmişini görmek için bir tamir kaydı seçin.", objectName="soluk")
        self.detay_bos.setWordWrap(True)
        self.detay_bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
        detay_dis.addWidget(self.detay_bos)

        self.detay_icerik = QWidget()
        ic = QVBoxLayout(self.detay_icerik)
        ic.setContentsMargins(0, 0, 0, 0)
        ic.setSpacing(10)

        self.detay_baslik = QLabel(objectName="bolum")
        self.detay_baslik.setWordWrap(True)
        self.detay_alt = QLabel(objectName="soluk")
        self.detay_alt.setWordWrap(True)
        self.adim_cubugu = TamirAdimCubugu()
        self.detay_ariza = QLabel()
        self.detay_ariza.setWordWrap(True)
        ic.addWidget(self.detay_baslik)
        ic.addWidget(self.detay_alt)
        ic.addWidget(self.adim_cubugu)
        ic.addWidget(self.detay_ariza)

        # Durum aksiyon butonlari
        ic.addWidget(QLabel("Durum İşlemleri", objectName="alanAd"))
        self.durum_buton_alani = QHBoxLayout()
        self.durum_buton_alani.setSpacing(6)
        ic.addLayout(self.durum_buton_alani)

        # Parca ve masraf
        parca_baslik = QHBoxLayout()
        parca_baslik.addWidget(QLabel("Parçalar ve Masraf", objectName="alanAd"))
        parca_baslik.addStretch()
        self.parca_ekle_btn = QPushButton("+ Parça")
        self.parca_ekle_btn.clicked.connect(self.parca_ekle_tiklandi)
        self.parca_cikar_btn = QPushButton("Çıkar")
        self.parca_cikar_btn.clicked.connect(self.parca_cikar_tiklandi)
        parca_baslik.addWidget(self.parca_ekle_btn)
        parca_baslik.addWidget(self.parca_cikar_btn)
        ic.addLayout(parca_baslik)

        self.masraf_etiketi = QLabel()
        self.masraf_etiketi.setWordWrap(True)
        ic.addWidget(self.masraf_etiketi)

        # Zaman cizelgesi
        ic.addWidget(QLabel("Durum Geçmişi", objectName="alanAd"))
        gecmis_scroll = QScrollArea()
        gecmis_scroll.setWidgetResizable(True)
        gecmis_scroll.setFrameShape(QFrame.Shape.NoFrame)
        gecmis_scroll.setStyleSheet("QScrollArea { background: transparent; }")
        self.gecmis_kapsayici = QWidget()
        self.gecmis_kapsayici.setStyleSheet("background: transparent;")
        self.gecmis_duzen = QVBoxLayout(self.gecmis_kapsayici)
        self.gecmis_duzen.setContentsMargins(0, 0, 0, 0)
        self.gecmis_duzen.setSpacing(6)
        gecmis_scroll.setWidget(self.gecmis_kapsayici)
        ic.addWidget(gecmis_scroll, 1)

        detay_dis.addWidget(self.detay_icerik, 1)
        self.detay_icerik.hide()

        govde = QHBoxLayout()
        govde.setSpacing(14)
        govde.addWidget(self.yigin, 1)
        govde.addWidget(self.detay_karti)

        ana_duzen = QVBoxLayout(self)
        ana_duzen.addLayout(ust_satir)
        ana_duzen.addLayout(govde, 1)

        self.tabloyu_doldur()

    def gorunum_degistir(self, mod):
        self.yigin.setCurrentIndex(mod)
        self.liste_butonu.setChecked(mod == 0)
        self.pano_butonu.setChecked(mod == 1)
        self.durum_filtresi.setEnabled(mod == 0)

    def tabloyu_doldur(self):
        self.kayitlar = self.servis.listele()
        self.gorunumu_yenile()

    def gorunumu_yenile(self):
        filtre = self.durum_filtresi.currentText()
        if filtre == "Açık Kayıtlar":
            self.gorunen_kayitlar = [k for k in self.kayitlar if k["durum"] not in ("Teslim Edildi", "İptal")]
        elif filtre == "Tümü":
            self.gorunen_kayitlar = list(self.kayitlar)
        else:
            self.gorunen_kayitlar = [k for k in self.kayitlar if k["durum"] == filtre]

        self._tabloyu_ciz()
        self._panoyu_ciz()

        if self.secili_tamir_id and any(k["tamir_id"] == self.secili_tamir_id for k in self.kayitlar):
            self._detay_goster(self.secili_tamir_id)
        elif self.gorunen_kayitlar:
            self._detay_goster(self.gorunen_kayitlar[0]["tamir_id"])
        else:
            self.secili_tamir_id = None
            self.detay_icerik.hide()
            self.detay_bos.show()

    def _tabloyu_ciz(self):
        self.tablo.blockSignals(True)
        self.tablo.setRowCount(len(self.gorunen_kayitlar))
        secilecek_satir = -1
        for satir_no, k in enumerate(self.gorunen_kayitlar):
            self.tablo.setItem(satir_no, 0, QTableWidgetItem(k["musteri"]))
            self.tablo.setItem(satir_no, 1, QTableWidgetItem(k["cihaz"]))
            self.tablo.setItem(satir_no, 2, QTableWidgetItem(k["imei"] or ""))
            self.tablo.setItem(satir_no, 3, QTableWidgetItem(k["ariza"]))
            self.durum_yaz(satir_no, k["durum"])
            if k["tamir_id"] == self.secili_tamir_id:
                secilecek_satir = satir_no
        if secilecek_satir >= 0:
            self.tablo.selectRow(secilecek_satir)
        self.tablo.blockSignals(False)

    def _temizle(self, duzen):
        while duzen.count():
            oge = duzen.takeAt(0)
            w = oge.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _panoyu_ciz(self):
        self._temizle(self.pano_duzen)

        sutunlar = [("Bekliyor", "VURGU"), ("Tamirde", "uyari"), ("Hazır", "olumlu")]
        for durum_ad, renk_ad in sutunlar:
            kolon = QFrame(objectName="kart")
            kolon_ic = QVBoxLayout(kolon)
            kolon_ic.setContentsMargins(12, 12, 12, 12)
            kolon_ic.setSpacing(8)

            ilgili = [k for k in self.kayitlar if k["durum"] == durum_ad]
            baslik = QLabel(f"{durum_ad}  ({len(ilgili)})", objectName="bolum")
            baslik.setStyleSheet(f"color: {renk(renk_ad)};")
            kolon_ic.addWidget(baslik)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setStyleSheet("QScrollArea { background: transparent; }")
            liste_w = QWidget()
            liste_w.setStyleSheet("background: transparent;")
            liste_duzen = QVBoxLayout(liste_w)
            liste_duzen.setContentsMargins(0, 0, 0, 0)
            liste_duzen.setSpacing(8)

            for k in ilgili:
                kart_frame = QFrame()
                kart_frame.setCursor(Qt.CursorShape.PointingHandCursor)
                secili_mi = (k["tamir_id"] == self.secili_tamir_id)
                kenar_renk = renk("VURGU") if secili_mi else renk("CIZGI")
                zemin_renk = renk("SECILI") if secili_mi else renk("YUZEY")
                kart_frame.setStyleSheet(
                    f"QFrame {{ background: {zemin_renk}; border: 1px solid {kenar_renk}; border-radius: 6px; }}")
                kf_duzen = QVBoxLayout(kart_frame)
                kf_duzen.setContentsMargins(10, 8, 10, 8)
                kf_duzen.setSpacing(3)
                alt_bilgi = k["cihaz"] + (f" · {k['renk']}" if k.get("renk") else "")
                l1 = QLabel(f"<b>{k['musteri']}</b>")
                l2 = QLabel(alt_bilgi, objectName="soluk")
                l3 = QLabel(k["ariza"])
                l3.setWordWrap(True)
                l4 = QLabel(f"İşçilik: {para_formatla(k['iscilik_ucreti'])}", objectName="soluk")
                for lbl in (l1, l2, l3, l4):
                    lbl.setStyleSheet("border: none; background: transparent;")
                    kf_duzen.addWidget(lbl)
                kart_frame.mousePressEvent = lambda _, tid=k["tamir_id"]: self._kayit_sec(tid)
                liste_duzen.addWidget(kart_frame)

            if not ilgili:
                bos = QLabel("Kayıt yok", objectName="soluk")
                bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
                liste_duzen.addWidget(bos)
            liste_duzen.addStretch()
            scroll.setWidget(liste_w)
            kolon_ic.addWidget(scroll, 1)
            self.pano_duzen.addWidget(kolon, 1)

    def _kayit_sec(self, tamir_id):
        self.secili_tamir_id = tamir_id
        self._detay_goster(tamir_id)
        self._panoyu_ciz()

    def tablo_secimi_degisti(self):
        satir = self.tablo.currentRow()
        if 0 <= satir < len(self.gorunen_kayitlar):
            self.secili_tamir_id = self.gorunen_kayitlar[satir]["tamir_id"]
            self._detay_goster(self.secili_tamir_id)
            self._panoyu_ciz()

    def _detay_goster(self, tamir_id):
        k = next((x for x in self.kayitlar if x["tamir_id"] == tamir_id), None)
        if not k:
            return
        self.detay_bos.hide()
        self.detay_icerik.show()

        self.detay_baslik.setText(f"{k['musteri']} ({k['cihaz']})")
        bilgiler = [f"Durum: {k['durum']}"]
        if k.get("imei"):
            bilgiler.append(f"IMEI {k['imei']}")
        if k.get("renk"):
            bilgiler.append(f"Renk: {k['renk']}")
        self.detay_alt.setText(",  ".join(bilgiler))
        self.adim_cubugu.durum_ayarla(k["durum"])
        self.detay_ariza.setText(f"Arıza: {k['ariza']}")

        # Durum butonlarini guncelle
        self._temizle(self.durum_buton_alani)

        acik_mi = k["durum"] not in ("Teslim Edildi", "İptal")
        self.parca_ekle_btn.setEnabled(acik_mi)
        self.parca_cikar_btn.setEnabled(acik_mi)

        if acik_mi:
            hedefler = [d for d in ("Tamirde", "Hazır", "Teslim Edildi", "İptal") if d != k["durum"]]
            for d in hedefler:
                btn = QPushButton("Teslim Et" if d == "Teslim Edildi" else d)
                if d == "Teslim Edildi":
                    btn.setProperty("tur", "ana")
                elif d == "İptal":
                    btn.setProperty("tur", "tehlike")
                btn.clicked.connect(lambda _, yd=d: self.hizli_durum_guncelle(yd))
                self.durum_buton_alani.addWidget(btn)
        else:
            kapali_lbl = QLabel(f"Bu kayıt '{k['durum']}' olarak kapatılmış.", objectName="soluk")
            self.durum_buton_alani.addWidget(kapali_lbl)

        # Masraf ve parcalar
        parcalar = self.servis.parca_listele(tamir_id)
        parca_toplam = sum(p["miktar"] * float(p["birim_fiyat"]) for p in parcalar)
        toplam = k["iscilik_ucreti"] + parca_toplam
        soluk = renk("SOLUK")
        satirlar_html = (
            f"<tr><td style='color:{soluk}'>İşçilik</td>"
            f"<td align='right'><b>{para_formatla(k['iscilik_ucreti'])}</b></td></tr>"
        )
        for p in parcalar:
            tutar = p["miktar"] * float(p["birim_fiyat"])
            satirlar_html += (
                f"<tr><td style='color:{soluk}'>{p['ad']} ({p['miktar']} adet)</td>"
                f"<td align='right'>{para_formatla(tutar)}</td></tr>"
            )
        satirlar_html += (
            f"<tr><td style='padding-top:6px; border-top:1px solid {renk('CIZGI')}'><b>Toplam Tutar</b></td>"
            f"<td align='right' style='padding-top:6px; border-top:1px solid {renk('CIZGI')}'><b>{para_formatla(toplam)}</b></td></tr>"
        )
        self.masraf_etiketi.setText(f"<table width='100%' cellspacing='2'>{satirlar_html}</table>")

        # Zaman cizelgesi
        self._temizle(self.gecmis_duzen)

        gecmis = self.servis.gecmis_listele(tamir_id)
        for g in gecmis:
            tarih = g["degisiklik_tarihi"].strftime("%d.%m.%Y %H:%M") if g["degisiklik_tarihi"] else ""
            satir = QLabel(f"● <b>{g['durum']}</b> <span style='color:{soluk}'>({tarih})</span>"
                           + (f"<br><span style='color:{soluk}'>&nbsp;&nbsp;&nbsp;{g['aciklama']}</span>" if g["aciklama"] else ""))
            satir.setWordWrap(True)
            self.gecmis_duzen.addWidget(satir)
        self.gecmis_duzen.addStretch()

    def durum_yaz(self, satir_no, durum):
        seviyeler = {
            "Bekliyor": "bilgi",
            "Tamirde": "uyari",
            "Hazır": "olumlu",
            "Teslim Edildi": "notr",
            "İptal": "olumsuz",
        }
        hucre = QTableWidgetItem(durum)
        hucre.setData(SEVIYE, seviyeler.get(durum, "notr"))
        self.tablo.setItem(satir_no, 4, hucre)

    def tema_yenile(self):
        self.gorunumu_yenile()

    def kabul_penceresi_ac(self):
        d = Pencere(self, "Yeni Tamir Kabulü", onay="Kabul Et", genislik=540)
        musteri = QComboBox()
        for m in self.musteri_servisi.listele():
            musteri.addItem(m["ad_soyad"], m["musteri_id"])
        cihaz = QComboBox()
        for m in self.urun_servisi.model_listele():
            cihaz.addItem(m["ad"], m["model_id"])
        imei = QLineEdit()
        imei.setMaxLength(15)
        renk_kutu = QLineEdit()
        ariza = QLineEdit()
        ariza.setMaxLength(500)
        ucret = QDoubleSpinBox(maximum=1_000_000, suffix=" TL")
        d.govde.addLayout(alan_izgarasi([
            ("Müşteri", musteri), ("Cihaz", cihaz),
            ("IMEI", imei), ("Renk", renk_kutu),
            ("Arıza", ariza), ("İşçilik", ucret)], 2))
        if not d.exec():
            return
        if musteri.currentData() is None or not ariza.text().strip():
            hata_goster(self, "Müşteri ve Arıza alanları boş bırakılamaz.")
            return
        try:
            self.servis.kayit_ekle(
                musteri.currentData(), cihaz.currentData(),
                imei.text().strip() or None, renk_kutu.text().strip() or None,
                ariza.text().strip(), ucret.value())
        except Exception as e:
            hata_goster(self, str(e))
            return
        bilgi_goster(self, "Tamir kaydı oluşturuldu.")
        if self.durum_filtresi.currentText() not in ("Açık Kayıtlar", "Tümü", "Bekliyor"):
            self.durum_filtresi.setCurrentText("Açık Kayıtlar")
        self.tabloyu_doldur()
        if self.kayitlar:
            self.secili_tamir_id = self.kayitlar[-1]["tamir_id"]
            self.gorunumu_yenile()

    def hizli_durum_guncelle(self, yeni_durum):
        if not self.secili_tamir_id:
            return
        if yeni_durum == "İptal" and not onay_sor(
            self, "Tamiri İptal Et",
            "Kayıt iptal edilip kullanılan parçalar stoğa geri eklensin mi?", "İptal Et"
        ):
            return
        try:
            if not self.servis.durum_guncelle(self.secili_tamir_id, yeni_durum):
                hata_goster(self, "Durum güncellenemedi.")
        except Exception as e:
            hata_goster(self, str(e))
        self.tabloyu_doldur()

    def parca_cikar_tiklandi(self):
        if not self.secili_tamir_id:
            hata_goster(self, "Lütfen bir tamir kaydı seçin.")
            return
        parca = QComboBox()
        for p in self.servis.parca_listele(self.secili_tamir_id):
            parca.addItem(f"{p['ad']} ({p['miktar']} adet)", p["urun_id"])
        if parca.count() == 0:
            hata_goster(self, "Bu kayıtta parça yok.")
            return
        if not form_penceresi(self, "Parça Çıkar", [("Parça", parca)]):
            return
        try:
            if not self.servis.parca_cikar(self.secili_tamir_id, parca.currentData()):
                hata_goster(self, "Parça çıkarılamadı (kayıt kapanmış olabilir).")
        except Exception as e:
            hata_goster(self, str(e))
        self.tabloyu_doldur()

    def parca_ekle_tiklandi(self):
        if not self.secili_tamir_id:
            hata_goster(self, "Lütfen bir tamir kaydı seçin.")
            return
        parcalar = self.urun_servisi.listele(kategori="Parça")
        parca = QComboBox()
        for u in parcalar:
            parca.addItem(f"{u['ad']} (stok: {u['stok']})", u["urun_id"])
        miktar = QSpinBox(minimum=1, maximum=1000)
        fiyat = QDoubleSpinBox(maximum=1_000_000, suffix=" TL")

        def fiyat_getir(i):
            if i >= 0:
                fiyat.setValue(parcalar[i]["satis_fiyati"])

        parca.currentIndexChanged.connect(fiyat_getir)
        fiyat_getir(parca.currentIndex())
        if not form_penceresi(self, "Parça Ekle",
                              [("Parça", parca), ("Miktar", miktar), ("Birim Fiyat", fiyat)]):
            return
        if parca.currentData() is None:
            hata_goster(self, "Önce parça ürünü ekleyin.")
            return
        try:
            eklendi = self.servis.parca_ekle(
                self.secili_tamir_id, parca.currentData(), miktar.value(), fiyat.value())
        except Exception as e:
            hata_goster(self, str(e))
            return
        if not eklendi:
            hata_goster(self, "Parça eklenemedi (stok yetersiz olabilir).")
        else:
            bilgi_goster(self, "Parça eklendi.")
            self.tabloyu_doldur()
