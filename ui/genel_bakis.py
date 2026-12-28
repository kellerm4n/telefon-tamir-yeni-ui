from PyQt6.QtCore import QDate, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame
)
from core.tamir import TamirServisi
from core.urun import UrunServisi
from core.finans import FinansServisi
from ui.tema import Rozet, SEVIYE, renk
from ui.yardimcilar import para_formatla


class AlacakBorcCubugu(QWidget):
    """Alacak ve borc oranini tek bir yatay denge cubugu olarak cizer."""

    def __init__(self):
        super().__init__()
        self.alacak = 0.0
        self.borc = 0.0
        self.setFixedHeight(14)

    def veri_ver(self, alacak, borc):
        self.alacak = max(0.0, float(alacak))
        self.borc = max(0.0, float(borc))
        self.update()

    def paintEvent(self, _):
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        alan = QRectF(0, 2, self.width(), 10)
        c.setPen(Qt.PenStyle.NoPen)
        c.setBrush(QColor(renk("SEC")))
        c.drawRoundedRect(alan, 5, 5)
        toplam = self.alacak + self.borc
        if toplam <= 0:
            return
        alacak_en = alan.width() * (self.alacak / toplam)
        if alacak_en > 0:
            c.setBrush(QColor(renk("olumlu")))
            c.drawRoundedRect(QRectF(0, 2, max(alacak_en, 8), 10), 5, 5)
        borc_en = alan.width() - alacak_en
        if borc_en > 0:
            x = alacak_en + (2 if alacak_en > 0 else 0)
            w = max(0, self.width() - x)
            c.setBrush(QColor(renk("olumsuz")))
            c.drawRoundedRect(QRectF(x, 2, w, 10), 5, 5)


class GenelBakisEkrani(QWidget):
    """Kutu yigini olmayan, iki bolgeli gunluk tezgah gorunumu."""

    def __init__(self, db, sayfa_sec=None):
        super().__init__()
        self.db = db
        self.sayfa_sec = sayfa_sec
        self.tamir_servisi = TamirServisi(db)
        self.urun_servisi = UrunServisi(db)
        self.finans_servisi = FinansServisi(db)

        # --- Sol Ana Calisma Alani ---
        sol = QVBoxLayout()
        sol.setSpacing(14)

        baslik_satiri = QHBoxLayout()
        baslik_kutu = QVBoxLayout()
        baslik_kutu.setSpacing(2)
        baslik_kutu.addWidget(QLabel("Serviste bugün", objectName="baslik"))
        baslik_kutu.addWidget(QLabel("Açık cihazlar, kritik stoklar ve bekleyen ödemeler tek ekranda.", objectName="soluk"))
        baslik_satiri.addLayout(baslik_kutu)
        baslik_satiri.addStretch()
        yeni_satis = QPushButton("Yeni satış")
        yeni_satis.setProperty("tur", "ana")
        yeni_satis.clicked.connect(lambda: self.git(2))
        baslik_satiri.addWidget(yeni_satis)
        sol.addLayout(baslik_satiri)

        # Tek parca yatay ozet seridi (5 ayri kart yerine 1px dikey ayrac)
        serit = QFrame(objectName="serit")
        serit_duzen = QHBoxLayout(serit)
        serit_duzen.setContentsMargins(0, 12, 0, 12)
        serit_duzen.setSpacing(0)
        self.metrikler = []
        etiketler = ("Açık tamir", "Teslime hazır", "Kritik veya tükenen", "Geciken fatura")
        for i, ad in enumerate(etiketler):
            hucre = QVBoxLayout()
            hucre.setContentsMargins(18, 0, 18, 0)
            hucre.setSpacing(2)
            deger = QLabel("0", objectName="metrikSayi")
            lbl = QLabel(ad, objectName="metrikEtiket")
            hucre.addWidget(deger)
            hucre.addWidget(lbl)
            self.metrikler.append(deger)
            serit_duzen.addLayout(hucre, 1)
            if i < len(etiketler) - 1:
                cizgi = QFrame(objectName="ayracDikey")
                cizgi.setFixedWidth(1)
                serit_duzen.addWidget(cizgi)
        sol.addWidget(serit)

        # Servisteki cihazlar (dogrudan duzlem ustunde)
        tamir_baslik = QHBoxLayout()
        tamir_baslik.addWidget(QLabel("Servisteki cihazlar", objectName="bolum"))
        tamir_baslik.addStretch()
        tamir_link = QPushButton("Tamir ekranını aç")
        tamir_link.clicked.connect(lambda: self.git(5))
        tamir_baslik.addWidget(tamir_link)
        sol.addLayout(tamir_baslik)

        self.tamir_tablo = QTableWidget(0, 4)
        self.tamir_tablo.setHorizontalHeaderLabels(["Müşteri", "Cihaz", "Arıza", "Durum"])
        self.tamir_tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tamir_tablo.setItemDelegateForColumn(3, Rozet(self.tamir_tablo))
        self.tamir_tablo.setColumnWidth(0, 130)
        self.tamir_tablo.setColumnWidth(1, 120)
        self.tamir_tablo.setColumnWidth(3, 125)
        self.tamir_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tamir_tablo.cellDoubleClicked.connect(lambda *_: self.git(5))
        sol.addWidget(self.tamir_tablo, 3)

        # Stok uyarilari
        stok_baslik = QHBoxLayout()
        stok_baslik.addWidget(QLabel("Stok uyarıları", objectName="bolum"))
        stok_baslik.addStretch()
        stok_link = QPushButton("Ürünlere git")
        stok_link.clicked.connect(lambda: self.git(1))
        stok_baslik.addWidget(stok_link)
        sol.addLayout(stok_baslik)

        self.stok_tablo = QTableWidget(0, 4)
        self.stok_tablo.setHorizontalHeaderLabels(["SKU", "Ürün", "Stok", "Durum"])
        self.stok_tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.stok_tablo.setItemDelegateForColumn(3, Rozet(self.stok_tablo))
        self.stok_tablo.setColumnWidth(0, 120)
        self.stok_tablo.setColumnWidth(2, 65)
        self.stok_tablo.setColumnWidth(3, 110)
        self.stok_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.stok_tablo.cellDoubleClicked.connect(lambda *_: self.git(1))
        sol.addWidget(self.stok_tablo, 2)

        # --- Sag Yan Sutun: Kasa dengesi + Bekleyen odemeler + Hizli islemler ---
        yan = QFrame(objectName="yanSutun")
        yan.setFixedWidth(340)
        yan_duzen = QVBoxLayout(yan)
        yan_duzen.setContentsMargins(20, 18, 20, 18)
        yan_duzen.setSpacing(12)

        yan_duzen.addWidget(QLabel("Kasa dengesi", objectName="bolum"))
        self.denge_cubugu = AlacakBorcCubugu()
        yan_duzen.addWidget(self.denge_cubugu)

        self.alacak_lbl = QLabel()
        self.borc_lbl = QLabel()
        denge_satir = QHBoxLayout()
        denge_satir.addWidget(self.alacak_lbl)
        denge_satir.addStretch()
        denge_satir.addWidget(self.borc_lbl)
        yan_duzen.addLayout(denge_satir)

        a1 = QFrame(objectName="ayracYatay")
        a1.setFixedHeight(1)
        yan_duzen.addWidget(a1)

        yan_duzen.addWidget(QLabel("Bekleyen ödemeler", objectName="bolum"))
        self.fatura_listesi_duzen = QVBoxLayout()
        self.fatura_listesi_duzen.setSpacing(10)
        yan_duzen.addLayout(self.fatura_listesi_duzen)

        yan_duzen.addStretch()

        a2 = QFrame(objectName="ayracYatay")
        a2.setFixedHeight(1)
        yan_duzen.addWidget(a2)

        yan_duzen.addWidget(QLabel("Hızlı işlemler", objectName="bolum"))
        for metin, hedef in (
            ("Tamir kaydı oluştur", 5),
            ("Alım faturası gir", 3),
            ("Stok durumunu incele", 4),
            ("Tahsilat veya ödeme ekle", 8),
        ):
            btn = QPushButton(metin)
            btn.setStyleSheet("text-align: left; padding: 8px 12px;")
            btn.clicked.connect(lambda _, i=hedef: self.git(i))
            yan_duzen.addWidget(btn)

        ana = QHBoxLayout(self)
        ana.setSpacing(18)
        ana.addLayout(sol, 1)
        ana.addWidget(yan)

        self.tabloyu_doldur()

    def git(self, indeks):
        if self.sayfa_sec:
            self.sayfa_sec(indeks)

    def _temizle(self, duzen):
        while duzen.count():
            oge = duzen.takeAt(0)
            w = oge.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def tabloyu_doldur(self):
        tamirler = self.tamir_servisi.listele()
        acik_tamirler = [t for t in tamirler if t["durum"] not in ("Teslim Edildi", "İptal")]
        hazir_sayisi = sum(1 for t in acik_tamirler if t["durum"] == "Hazır")

        urunler = self.urun_servisi.listele()
        uyarilar = [u for u in urunler if u["stok"] <= 0 or u["stok"] < u["min_stok"]]

        faturalar = self.finans_servisi.acik_fatura_listele()
        alacak = sum(f["kalan"] for f in faturalar if f["tur"] == "Alacak")
        borc = sum(f["kalan"] for f in faturalar if f["tur"] == "Borç")
        bugun = QDate.currentDate()
        geciken_sayisi = sum(1 for f in faturalar if f["vade_tarihi"] and f["vade_tarihi"].daysTo(bugun) > 0)

        self.metrikler[0].setText(str(len(acik_tamirler)))
        self.metrikler[1].setText(str(hazir_sayisi))
        self.metrikler[1].setStyleSheet(f"color: {renk('olumlu')};" if hazir_sayisi else "")
        self.metrikler[2].setText(str(len(uyarilar)))
        self.metrikler[2].setStyleSheet(f"color: {renk('uyari')};" if uyarilar else "")
        self.metrikler[3].setText(str(geciken_sayisi))
        self.metrikler[3].setStyleSheet(f"color: {renk('olumsuz')};" if geciken_sayisi else "")

        self.denge_cubugu.veri_ver(alacak, borc)
        self.alacak_lbl.setText(f"<span style='color:{renk('SOLUK')}'>Alacak</span><br><b style='color:{renk('olumlu')}'>{para_formatla(alacak)}</b>")
        self.borc_lbl.setText(f"<div align='right'><span style='color:{renk('SOLUK')}'>Borç</span><br><b style='color:{renk('olumsuz')}'>{para_formatla(borc)}</b></div>")

        seviyeler = {"Bekliyor": "bilgi", "Tamirde": "uyari", "Hazır": "olumlu"}
        self.tamir_tablo.setRowCount(len(acik_tamirler))
        for i, t in enumerate(acik_tamirler):
            self.tamir_tablo.setItem(i, 0, QTableWidgetItem(t["musteri"]))
            self.tamir_tablo.setItem(i, 1, QTableWidgetItem(t["cihaz"]))
            self.tamir_tablo.setItem(i, 2, QTableWidgetItem(t["ariza"]))
            h = QTableWidgetItem(t["durum"])
            h.setData(SEVIYE, seviyeler.get(t["durum"], "notr"))
            self.tamir_tablo.setItem(i, 3, h)

        self.stok_tablo.setRowCount(len(uyarilar))
        for i, u in enumerate(uyarilar):
            self.stok_tablo.setItem(i, 0, QTableWidgetItem(u["sku"]))
            self.stok_tablo.setItem(i, 1, QTableWidgetItem(u["ad"]))
            self.stok_tablo.setItem(i, 2, QTableWidgetItem(str(u["stok"])))
            h = QTableWidgetItem("Tükendi" if u["stok"] <= 0 else "Kritik")
            h.setData(SEVIYE, "olumsuz" if u["stok"] <= 0 else "uyari")
            self.stok_tablo.setItem(i, 3, h)

        self._temizle(self.fatura_listesi_duzen)
        if not faturalar:
            self.fatura_listesi_duzen.addWidget(QLabel("Açık fatura bulunmuyor.", objectName="soluk"))
        for f in faturalar[:5]:
            tutar_renk = renk("olumlu" if f["tur"] == "Alacak" else "olumsuz")
            vade_html = ""
            if f["vade_tarihi"]:
                gun = f["vade_tarihi"].daysTo(bugun)
                if gun > 0:
                    vade_html = f"<span style='color:{renk('olumsuz')}'>{gun} gün gecikti</span>"
                else:
                    vade_html = f"<span style='color:{renk('SOLUK')}'>Vade: {f['vade_tarihi'].toString('dd.MM.yyyy')}</span>"
            satir = QLabel(
                f"<table width='100%' cellspacing='0'>"
                f"<tr><td><b>{f['taraf']}</b></td><td align='right'><b style='color:{tutar_renk}'>{para_formatla(f['kalan'])}</b></td></tr>"
                f"<tr><td style='color:{renk('SOLUK')}; font-size:8.5pt'>{f['fatura_no']}</td>"
                f"<td align='right' style='font-size:8.5pt'>{vade_html}</td></tr></table>"
            )
            self.fatura_listesi_duzen.addWidget(satir)

    def tema_yenile(self):
        self.tabloyu_doldur()
