"""RepairShopr / Syncro ilhamli 3 sutunlu teknik servis calisma alani."""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QPushButton, QDoubleSpinBox, QLabel, QSpinBox, QFrame, QScrollArea
)
from core.tamir import TamirServisi
from core.musteri import MusteriServisi
from core.urun import UrunServisi
from ui.tema import renk
from ui.yardimcilar import (
    hata_goster, bilgi_goster, onay_sor, form_penceresi,
    alan_izgarasi, Pencere, para_formatla
)


class ServisAdimCubugu(QWidget):
    ADIMLAR = ("Bekliyor", "Tamirde", "Hazır", "Teslim Edildi")
    KISA = ("Kabul", "Tamirde", "Hazır", "Teslim")

    def __init__(self):
        super().__init__()
        self.durum = "Bekliyor"
        self.setFixedHeight(48)

    def durum_ayarla(self, durum):
        self.durum = durum
        self.update()

    def paintEvent(self, _):
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        n = len(self.ADIMLAR)
        sol, sag = 34, self.width() - 34
        aralik = (sag - sol) / (n - 1) if n > 1 else 0
        y = 16
        iptal = self.durum == "İptal"
        aktif = self.ADIMLAR.index(self.durum) if self.durum in self.ADIMLAR else -1

        for i in range(n - 1):
            x1, x2 = sol + i * aralik, sol + (i + 1) * aralik
            dolu = (not iptal) and i < aktif
            c.setPen(QPen(QColor(renk("VURGU" if dolu else "CIZGI")), 2.6))
            c.drawLine(QPointF(x1, y), QPointF(x2, y))

        font = c.font()
        font.setPointSize(8)
        for i, etiket in enumerate(self.KISA):
            x = sol + i * aralik
            gecmis = (not iptal) and i <= aktif
            c.setBrush(QColor(renk("olumsuz" if iptal else "VURGU" if gecmis else "YUZEY")))
            c.setPen(QPen(QColor(renk("olumsuz" if iptal else "VURGU" if gecmis else "KENARLIK")), 2))
            r = 6.5 if (i == aktif and not iptal) else 4.5
            c.drawEllipse(QPointF(x, y), r, r)
            font.setBold(i == aktif and not iptal)
            c.setFont(font)
            c.setPen(QColor(renk("YAZI" if (i == aktif or gecmis) else "SOLUK")))
            c.drawText(int(x - 36), 28, 72, 18, Qt.AlignmentFlag.AlignCenter, etiket)


class TamirEkrani(QWidget):
    def __init__(self, db):
        super().__init__()
        self.servis = TamirServisi(db)
        self.musteri_servisi = MusteriServisi(db)
        self.urun_servisi = UrunServisi(db)
        self.kayitlar = []
        self.secili_tamir_id = None

        # --- Sutun 1: Kuyruk (Tickets Queue) ---
        kuyruk_panel = QFrame(objectName="panel")
        kuyruk_panel.setFixedWidth(288)
        kd = QVBoxLayout(kuyruk_panel)
        kd.setContentsMargins(12, 12, 12, 12)
        kd.setSpacing(8)

        kuyruk_ust = QHBoxLayout()
        kuyruk_ust.addWidget(QLabel("Servis kuyruğu", objectName="bolum"))
        kuyruk_ust.addStretch()
        kabul_btn = QPushButton("+ Kabul")
        kabul_btn.setProperty("tur", "ana")
        kabul_btn.clicked.connect(self.kabul_penceresi_ac)
        kuyruk_ust.addWidget(kabul_btn)
        kd.addLayout(kuyruk_ust)

        self.ara = QLineEdit()
        self.ara.setPlaceholderText("Müşteri, cihaz veya arıza...")
        self.ara.textChanged.connect(self._kuyruk_ciz)
        kd.addWidget(self.ara)

        self.durum_filtresi = QComboBox()
        self.durum_filtresi.addItems(["Tümü", "Açık Kayıtlar"] + self.servis.durum_listele())
        self.durum_filtresi.currentTextChanged.connect(self._kuyruk_ciz)
        kd.addWidget(self.durum_filtresi)

        kuyruk_scroll = QScrollArea()
        kuyruk_scroll.setWidgetResizable(True)
        self.kuyruk_kapsayici = QWidget()
        self.kuyruk_kapsayici.setStyleSheet("background: transparent;")
        self.kuyruk_duzen = QVBoxLayout(self.kuyruk_kapsayici)
        self.kuyruk_duzen.setContentsMargins(0, 0, 0, 0)
        self.kuyruk_duzen.setSpacing(6)
        kuyruk_scroll.setWidget(self.kuyruk_kapsayici)
        kd.addWidget(kuyruk_scroll, 1)

        # --- Sutun 2: Ana Bilet ve Aktivite Akisi ---
        orta_panel = QFrame(objectName="panel")
        od = QVBoxLayout(orta_panel)
        od.setContentsMargins(20, 18, 20, 18)
        od.setSpacing(12)

        self.bilet_ust = QLabel("Bir servis kaydı seçin", objectName="bolum")
        self.bilet_alt = QLabel(objectName="soluk")
        self.bilet_alt.setWordWrap(True)
        self.adim_cubugu = ServisAdimCubugu()
        self.ariza_kutusu = QLabel()
        self.ariza_kutusu.setWordWrap(True)
        od.addWidget(self.bilet_ust)
        od.addWidget(self.bilet_alt)
        od.addWidget(self.adim_cubugu)
        od.addWidget(self.ariza_kutusu)

        self.aksiyon_alani = QHBoxLayout()
        self.aksiyon_alani.setSpacing(8)
        od.addLayout(self.aksiyon_alani)

        ayr = QFrame(objectName="ayrac")
        ayr.setFixedHeight(1)
        od.addWidget(ayr)

        od.addWidget(QLabel("İşlem ve durum geçmişi", objectName="bolum"))
        gecmis_scroll = QScrollArea()
        gecmis_scroll.setWidgetResizable(True)
        self.gecmis_kapsayici = QWidget()
        self.gecmis_kapsayici.setStyleSheet("background: transparent;")
        self.gecmis_duzen = QVBoxLayout(self.gecmis_kapsayici)
        self.gecmis_duzen.setContentsMargins(0, 0, 0, 0)
        self.gecmis_duzen.setSpacing(8)
        gecmis_scroll.setWidget(self.gecmis_kapsayici)
        od.addWidget(gecmis_scroll, 1)

        # --- Sutun 3: Cihaz Bilgisi, Parcalar ve Fatura Fisi ---
        sag_panel = QFrame(objectName="panel")
        sag_panel.setFixedWidth(292)
        sd = QVBoxLayout(sag_panel)
        sd.setContentsMargins(16, 16, 16, 16)
        sd.setSpacing(10)

        sd.addWidget(QLabel("Cihaz bilgileri", objectName="bolum"))
        self.cihaz_bilgi = QLabel(objectName="soluk")
        self.cihaz_bilgi.setWordWrap(True)
        sd.addWidget(self.cihaz_bilgi)

        ayr2 = QFrame(objectName="ayrac")
        ayr2.setFixedHeight(1)
        sd.addWidget(ayr2)

        parca_ust = QHBoxLayout()
        parca_ust.addWidget(QLabel("Parçalar", objectName="bolum"))
        parca_ust.addStretch()
        self.parca_ekle_btn = QPushButton("+ Ekle")
        self.parca_ekle_btn.clicked.connect(self.parca_ekle_tiklandi)
        self.parca_cikar_btn = QPushButton("Çıkar")
        self.parca_cikar_btn.clicked.connect(self.parca_cikar_tiklandi)
        parca_ust.addWidget(self.parca_ekle_btn)
        parca_ust.addWidget(self.parca_cikar_btn)
        sd.addLayout(parca_ust)

        self.parca_scroll = QScrollArea()
        self.parca_scroll.setWidgetResizable(True)
        self.parca_kapsayici = QWidget()
        self.parca_kapsayici.setStyleSheet("background: transparent;")
        self.parca_duzen = QVBoxLayout(self.parca_kapsayici)
        self.parca_duzen.setContentsMargins(0, 0, 0, 0)
        self.parca_duzen.setSpacing(6)
        self.parca_scroll.setWidget(self.parca_kapsayici)
        sd.addWidget(self.parca_scroll, 1)

        ayr3 = QFrame(objectName="ayrac")
        ayr3.setFixedHeight(1)
        sd.addWidget(ayr3)

        self.toplam_etiketi = QLabel()
        sd.addWidget(self.toplam_etiketi)

        ana = QHBoxLayout(self)
        ana.setSpacing(12)
        ana.addWidget(kuyruk_panel)
        ana.addWidget(orta_panel, 1)
        ana.addWidget(sag_panel)

        self.tabloyu_doldur()

    def _temizle(self, duzen):
        while duzen.count():
            oge = duzen.takeAt(0)
            w = oge.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _durum_renk(self, durum):
        return renk({
            "Bekliyor": "VURGU",
            "Tamirde": "uyari",
            "Hazır": "olumlu",
            "Teslim Edildi": "SOLUK",
            "İptal": "olumsuz",
        }.get(durum, "SOLUK"))

    def tabloyu_doldur(self):
        self.kayitlar = self.servis.listele()
        self._kuyruk_ciz()
        if self.secili_tamir_id and any(k["tamir_id"] == self.secili_tamir_id for k in self.kayitlar):
            self._detay_ciz(self.secili_tamir_id)
        elif self.kayitlar:
            acik = next((k for k in self.kayitlar if k["durum"] not in ("Teslim Edildi", "İptal")), self.kayitlar[0])
            self.secili_tamir_id = acik["tamir_id"]
            self._kuyruk_ciz()
            self._detay_ciz(self.secili_tamir_id)

    def _kuyruk_ciz(self):
        self._temizle(self.kuyruk_duzen)
        filtre = self.durum_filtresi.currentText()
        q = self.ara.text().strip().casefold()
        for k in self.kayitlar:
            if filtre == "Açık Kayıtlar" and k["durum"] in ("Teslim Edildi", "İptal"):
                continue
            elif filtre not in ("Tümü", "Açık Kayıtlar") and k["durum"] != filtre:
                continue
            if q and not (q in k["musteri"].casefold() or q in k["cihaz"].casefold() or q in k["ariza"].casefold()):
                continue

            secili = k["tamir_id"] == self.secili_tamir_id
            kart = QFrame()
            kart.setCursor(Qt.CursorShape.PointingHandCursor)
            kart.setStyleSheet(
                f"QFrame {{ background: {renk('SECILI') if secili else renk('ZEMIN')}; "
                f"border: 1px solid {renk('VURGU') if secili else renk('CIZGI')}; border-radius: 7px; }}"
            )
            kd = QVBoxLayout(kart)
            kd.setContentsMargins(10, 8, 10, 8)
            kd.setSpacing(2)
            ust = QHBoxLayout()
            l_id = QLabel(f"<span style='font-family:Consolas; color:{renk('SOLUK')}; font-size:8pt'>#TMR-{k['tamir_id']}</span>")
            l_dr = QLabel(f"<b style='color:{self._durum_renk(k['durum'])}; font-size:8pt'>● {k['durum']}</b>")
            l_id.setStyleSheet("border:none; background:transparent;")
            l_dr.setStyleSheet("border:none; background:transparent;")
            ust.addWidget(l_id)
            ust.addStretch()
            ust.addWidget(l_dr)
            kd.addLayout(ust)

            l1 = QLabel(f"<b>{k['musteri']}</b>")
            l2 = QLabel(f"{k['cihaz']}  ·  {k['ariza'][:36]}")
            for l in (l1, l2):
                l.setStyleSheet(f"border:none; background:transparent; color:{renk('YAZI' if l is l1 else 'SOLUK')}; font-size:{'9pt' if l is l1 else '8.3pt'};")
                kd.addWidget(l)
            kart.mousePressEvent = lambda _, tid=k["tamir_id"]: self._sec(tid)
            self.kuyruk_duzen.addWidget(kart)
        self.kuyruk_duzen.addStretch()

    def _sec(self, tamir_id):
        self.secili_tamir_id = tamir_id
        self._kuyruk_ciz()
        self._detay_ciz(tamir_id)

    def _detay_ciz(self, tamir_id):
        k = next((x for x in self.kayitlar if x["tamir_id"] == tamir_id), None)
        if not k:
            return
        self.bilet_ust.setText(f"#TMR-{k['tamir_id']}   {k['musteri']}")
        self.bilet_alt.setText(f"{k['cihaz']}  ·  Durum: {k['durum']}")
        self.adim_cubugu.durum_ayarla(k["durum"])
        self.ariza_kutusu.setText(f"<b>Arıza bildirimi:</b> {k['ariza']}")

        self.cihaz_bilgi.setText(
            f"<table width='100%' cellspacing='2'>"
            f"<tr><td style='color:{renk('SOLUK')}'>Model</td><td align='right'><b>{k['cihaz']}</b></td></tr>"
            f"<tr><td style='color:{renk('SOLUK')}'>IMEI</td><td align='right' style='font-family:Consolas'>{k.get('imei') or '—'}</td></tr>"
            f"<tr><td style='color:{renk('SOLUK')}'>Renk</td><td align='right'>{k.get('renk') or '—'}</td></tr>"
            f"</table>"
        )

        self._temizle(self.aksiyon_alani)
        acik = k["durum"] not in ("Teslim Edildi", "İptal")
        self.parca_ekle_btn.setEnabled(acik)
        self.parca_cikar_btn.setEnabled(acik)
        if acik:
            sonraki = {"Bekliyor": "Tamirde", "Tamirde": "Hazır", "Hazır": "Teslim Edildi"}.get(k["durum"])
            for d in ("Tamirde", "Hazır", "Teslim Edildi", "İptal"):
                if d == k["durum"]:
                    continue
                b = QPushButton("Teslim et" if d == "Teslim Edildi" else d)
                if d == sonraki:
                    b.setProperty("tur", "ana")
                elif d == "İptal":
                    b.setProperty("tur", "tehlike")
                b.clicked.connect(lambda _, yd=d: self.hizli_durum_guncelle(yd))
                self.aksiyon_alani.addWidget(b)
            self.aksiyon_alani.addStretch()
        else:
            self.aksiyon_alani.addWidget(QLabel(f"Kayıt '{k['durum']}' olarak kapatılmış.", objectName="soluk"))

        # Aktivite akisi
        self._temizle(self.gecmis_duzen)
        for g in self.servis.gecmis_listele(tamir_id):
            tarih = g["degisiklik_tarihi"].strftime("%d.%m.%Y %H:%M") if g["degisiklik_tarihi"] else ""
            balon = QFrame()
            balon.setStyleSheet(f"QFrame {{ background: {renk('ZEMIN')}; border-left: 3px solid {self._durum_renk(g['durum'])}; border-radius: 5px; }}")
            bd = QVBoxLayout(balon)
            bd.setContentsMargins(10, 7, 10, 7)
            bd.setSpacing(2)
            l1 = QLabel(f"<b>{g['durum']}</b>  <span style='color:{renk('SOLUK')}; font-size:8pt'>{tarih}</span>")
            l1.setStyleSheet("border:none; background:transparent;")
            bd.addWidget(l1)
            if g["aciklama"]:
                l2 = QLabel(g["aciklama"])
                l2.setWordWrap(True)
                l2.setStyleSheet(f"border:none; background:transparent; color:{renk('SOLUK')};")
                bd.addWidget(l2)
            self.gecmis_duzen.addWidget(balon)
        self.gecmis_duzen.addStretch()

        # Parcalar + maliyet fisi
        self._temizle(self.parca_duzen)
        parcalar = self.servis.parca_listele(tamir_id)
        parca_toplam = 0.0
        if not parcalar:
            self.parca_duzen.addWidget(QLabel("Henüz parça eklenmedi.", objectName="soluk"))
        for p in parcalar:
            tutar = p["miktar"] * float(p["birim_fiyat"])
            parca_toplam += tutar
            row = QFrame()
            row.setStyleSheet(f"QFrame {{ background: {renk('ZEMIN')}; border-radius: 6px; border: 1px solid {renk('CIZGI')}; }}")
            rd = QHBoxLayout(row)
            rd.setContentsMargins(8, 6, 8, 6)
            la = QLabel(f"<b>{p['ad']}</b><br><span style='color:{renk('SOLUK')}; font-size:8pt'>{p['miktar']} × {para_formatla(p['birim_fiyat'])}</span>")
            la.setStyleSheet("border:none; background:transparent;")
            lb = QLabel(f"<b>{para_formatla(tutar)}</b>")
            lb.setStyleSheet("border:none; background:transparent;")
            rd.addWidget(la, 1)
            rd.addWidget(lb)
            self.parca_duzen.addWidget(row)
        self.parca_duzen.addStretch()

        genel = k["iscilik_ucreti"] + parca_toplam
        self.toplam_etiketi.setText(
            f"<table width='100%' cellspacing='2'>"
            f"<tr><td style='color:{renk('SOLUK')}'>İşçilik</td><td align='right'>{para_formatla(k['iscilik_ucreti'])}</td></tr>"
            f"<tr><td style='color:{renk('SOLUK')}'>Parçalar</td><td align='right'>{para_formatla(parca_toplam)}</td></tr>"
            f"<tr><td style='padding-top:6px; font-size:10.5pt'><b>Toplam</b></td>"
            f"<td align='right' style='padding-top:6px; font-size:12pt; color:{renk('VURGU')}'><b>{para_formatla(genel)}</b></td></tr></table>"
        )

    def tema_yenile(self):
        self._kuyruk_ciz()
        if self.secili_tamir_id:
            self._detay_ciz(self.secili_tamir_id)

    def kabul_penceresi_ac(self):
        d = Pencere(self, "Yeni tamir kabulü", onay="Kabul et", genislik=540)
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
            hata_goster(self, "Müşteri ve arıza alanları boş bırakılamaz.")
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
        self.durum_filtresi.setCurrentText("Tümü")
        self.kayitlar = self.servis.listele()
        if self.kayitlar:
            self.secili_tamir_id = self.kayitlar[-1]["tamir_id"]
        self._kuyruk_ciz()
        if self.secili_tamir_id:
            self._detay_ciz(self.secili_tamir_id)

    def hizli_durum_guncelle(self, yeni_durum):
        if not self.secili_tamir_id:
            return
        if yeni_durum == "İptal" and not onay_sor(
            self, "Tamiri iptal et",
            "Kayıt iptal edilip kullanılan parçalar stoğa geri eklensin mi?", "İptal et"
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
            return
        parca = QComboBox()
        for p in self.servis.parca_listele(self.secili_tamir_id):
            parca.addItem(f"{p['ad']} ({p['miktar']} adet)", p["urun_id"])
        if parca.count() == 0:
            hata_goster(self, "Bu kayıtta parça yok.")
            return
        if not form_penceresi(self, "Parça çıkar", [("Parça", parca)]):
            return
        try:
            if not self.servis.parca_cikar(self.secili_tamir_id, parca.currentData()):
                hata_goster(self, "Parça çıkarılamadı.")
        except Exception as e:
            hata_goster(self, str(e))
        self.tabloyu_doldur()

    def parca_ekle_tiklandi(self):
        if not self.secili_tamir_id:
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
        if not form_penceresi(self, "Parça ekle", [("Parça", parca), ("Miktar", miktar), ("Birim fiyat", fiyat)]):
            return
        if parca.currentData() is None:
            return
        try:
            eklendi = self.servis.parca_ekle(self.secili_tamir_id, parca.currentData(), miktar.value(), fiyat.value())
        except Exception as e:
            hata_goster(self, str(e))
            return
        if not eklendi:
            hata_goster(self, "Parça eklenemedi (stok yetersiz olabilir).")
        else:
            bilgi_goster(self, "Parça eklendi.")
            self.tabloyu_doldur()
