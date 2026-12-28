"""RepairDesk ilhamli kontrol paneli (Genel Bakis)."""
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


class DengeCubugu(QWidget):
    def __init__(self):
        super().__init__()
        self.alacak = 0.0
        self.borc = 0.0
        self.setFixedHeight(12)

    def veri_ver(self, alacak, borc):
        self.alacak = max(0.0, float(alacak))
        self.borc = max(0.0, float(borc))
        self.update()

    def paintEvent(self, _):
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        c.setPen(Qt.PenStyle.NoPen)
        c.setBrush(QColor(renk("SEC")))
        c.drawRoundedRect(QRectF(0, 1, self.width(), 10), 5, 5)
        toplam = self.alacak + self.borc
        if toplam <= 0:
            return
        en = self.width() * (self.alacak / toplam)
        c.setBrush(QColor(renk("olumlu")))
        c.drawRoundedRect(QRectF(0, 1, max(en, 8), 10), 5, 5)
        if self.width() - en > 2:
            c.setBrush(QColor(renk("olumsuz")))
            c.drawRoundedRect(QRectF(en + 2, 1, self.width() - en - 2, 10), 5, 5)


class GenelBakisEkrani(QWidget):
    def __init__(self, db, sayfa_sec=None):
        super().__init__()
        self.sayfa_sec = sayfa_sec
        self.tamir_servisi = TamirServisi(db)
        self.urun_servisi = UrunServisi(db)
        self.finans_servisi = FinansServisi(db)

        ana = QVBoxLayout(self)
        ana.setSpacing(14)

        # Ust 5 metrik seridi (gercek aylik finans + servis/stok)
        serit = QFrame(objectName="panel")
        sd = QHBoxLayout(serit)
        sd.setContentsMargins(0, 14, 0, 14)
        sd.setSpacing(0)
        self.metrikler = []
        adlar = ("Son 30 gün gelir", "Son 30 gün net kâr", "Açık servis", "Teslime hazır", "Kritik stok")
        for i, ad in enumerate(adlar):
            hucre = QVBoxLayout()
            hucre.setContentsMargins(18, 0, 18, 0)
            hucre.setSpacing(3)
            lbl = QLabel(ad, objectName="soluk")
            val = QLabel("0", objectName="kartDeger")
            hucre.addWidget(lbl)
            hucre.addWidget(val)
            self.metrikler.append(val)
            sd.addLayout(hucre, 1)
            if i < len(adlar) - 1:
                c = QFrame(objectName="ayrac")
                c.setFixedWidth(1)
                sd.addWidget(c)
        ana.addWidget(serit)

        govde = QHBoxLayout()
        govde.setSpacing(14)

        # Sol: Servis + Stok
        sol = QVBoxLayout()
        sol.setSpacing(12)

        t_panel = QFrame(objectName="panel")
        td = QVBoxLayout(t_panel)
        td.setContentsMargins(16, 14, 16, 14)
        td.setSpacing(10)
        t_ust = QHBoxLayout()
        t_ust.addWidget(QLabel("Servis kuyruğu", objectName="bolum"))
        t_ust.addStretch()
        t_git = QPushButton("Tüm kayıtlar")
        t_git.clicked.connect(lambda: self.git(5))
        t_ust.addWidget(t_git)
        td.addLayout(t_ust)

        self.tamir_tablo = QTableWidget(0, 4)
        self.tamir_tablo.setHorizontalHeaderLabels(["Müşteri", "Cihaz", "Arıza", "Durum"])
        self.tamir_tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tamir_tablo.setItemDelegateForColumn(3, Rozet(self.tamir_tablo))
        self.tamir_tablo.setColumnWidth(3, 125)
        self.tamir_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tamir_tablo.cellDoubleClicked.connect(lambda *_: self.git(5))
        td.addWidget(self.tamir_tablo)
        sol.addWidget(t_panel, 3)

        s_panel = QFrame(objectName="panel")
        stk = QVBoxLayout(s_panel)
        stk.setContentsMargins(16, 14, 16, 14)
        stk.setSpacing(10)
        s_ust = QHBoxLayout()
        s_ust.addWidget(QLabel("Stok uyarıları", objectName="bolum"))
        s_ust.addStretch()
        s_git = QPushButton("Ürünler")
        s_git.clicked.connect(lambda: self.git(1))
        s_ust.addWidget(s_git)
        stk.addLayout(s_ust)

        self.stok_tablo = QTableWidget(0, 4)
        self.stok_tablo.setHorizontalHeaderLabels(["SKU", "Ürün", "Stok", "Durum"])
        self.stok_tablo.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.stok_tablo.setItemDelegateForColumn(3, Rozet(self.stok_tablo))
        self.stok_tablo.setColumnWidth(0, 120)
        self.stok_tablo.setColumnWidth(2, 65)
        self.stok_tablo.setColumnWidth(3, 105)
        self.stok_tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.stok_tablo.cellDoubleClicked.connect(lambda *_: self.git(1))
        stk.addWidget(self.stok_tablo)
        sol.addWidget(s_panel, 2)

        # Sag: Kasa + Acik faturalar + Buyuk hizli aksiyonlar
        sag = QFrame(objectName="panel")
        sag.setFixedWidth(360)
        sgd = QVBoxLayout(sag)
        sgd.setContentsMargins(18, 16, 18, 16)
        sgd.setSpacing(12)

        sgd.addWidget(QLabel("Alacak ve borç dengesi", objectName="bolum"))
        self.cubuk = DengeCubugu()
        sgd.addWidget(self.cubuk)
        dr = QHBoxLayout()
        self.alacak_lbl = QLabel()
        self.borc_lbl = QLabel()
        dr.addWidget(self.alacak_lbl)
        dr.addStretch()
        dr.addWidget(self.borc_lbl)
        sgd.addLayout(dr)

        ayr = QFrame(objectName="ayrac")
        ayr.setFixedHeight(1)
        sgd.addWidget(ayr)

        sgd.addWidget(QLabel("Açık faturalar", objectName="bolum"))
        self.fatura_duzen = QVBoxLayout()
        self.fatura_duzen.setSpacing(8)
        sgd.addLayout(self.fatura_duzen)
        sgd.addStretch()

        ayr2 = QFrame(objectName="ayrac")
        ayr2.setFixedHeight(1)
        sgd.addWidget(ayr2)

        b_kasa = QPushButton("Satış kasasını aç")
        b_kasa.setProperty("tur", "posTahsil")
        b_kasa.clicked.connect(lambda: self.git(2))
        sgd.addWidget(b_kasa)

        alt_btn = QHBoxLayout()
        b_tamir = QPushButton("Tamir kabul")
        b_tamir.clicked.connect(lambda: self.git(5))
        b_borc = QPushButton("Ödeme al")
        b_borc.clicked.connect(lambda: self.git(8))
        alt_btn.addWidget(b_tamir)
        alt_btn.addWidget(b_borc)
        sgd.addLayout(alt_btn)

        govde.addLayout(sol, 1)
        govde.addWidget(sag)
        ana.addLayout(govde, 1)

        self.tabloyu_doldur()

    def git(self, idx):
        if self.sayfa_sec:
            self.sayfa_sec(idx)

    def _temizle(self, duzen):
        while duzen.count():
            oge = duzen.takeAt(0)
            w = oge.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def tabloyu_doldur(self):
        bugun = QDate.currentDate()
        ozet = self.finans_servisi.ozet(bugun.addDays(-30), bugun)
        net = ozet["gelir"] - ozet["gider"]

        tamirler = self.tamir_servisi.listele()
        acik = [t for t in tamirler if t["durum"] not in ("Teslim Edildi", "İptal")]
        hazir = sum(1 for t in acik if t["durum"] == "Hazır")
        uyarilar = [u for u in self.urun_servisi.listele() if u["stok"] <= 0 or u["stok"] < u["min_stok"]]

        self.metrikler[0].setText(para_formatla(ozet["gelir"]))
        self.metrikler[1].setText(para_formatla(net))
        self.metrikler[1].setStyleSheet(f"color: {renk('olumlu' if net >= 0 else 'olumsuz')};")
        self.metrikler[2].setText(str(len(acik)))
        self.metrikler[3].setText(str(hazir))
        self.metrikler[3].setStyleSheet(f"color: {renk('olumlu')};" if hazir else "")
        self.metrikler[4].setText(str(len(uyarilar)))
        self.metrikler[4].setStyleSheet(f"color: {renk('uyari')};" if uyarilar else "")

        sev = {"Bekliyor": "bilgi", "Tamirde": "uyari", "Hazır": "olumlu"}
        self.tamir_tablo.setRowCount(len(acik))
        for i, t in enumerate(acik):
            self.tamir_tablo.setItem(i, 0, QTableWidgetItem(t["musteri"]))
            self.tamir_tablo.setItem(i, 1, QTableWidgetItem(t["cihaz"]))
            self.tamir_tablo.setItem(i, 2, QTableWidgetItem(t["ariza"]))
            h = QTableWidgetItem(t["durum"])
            h.setData(SEVIYE, sev.get(t["durum"], "notr"))
            self.tamir_tablo.setItem(i, 3, h)

        self.stok_tablo.setRowCount(len(uyarilar))
        for i, u in enumerate(uyarilar):
            self.stok_tablo.setItem(i, 0, QTableWidgetItem(u["sku"]))
            self.stok_tablo.setItem(i, 1, QTableWidgetItem(u["ad"]))
            self.stok_tablo.setItem(i, 2, QTableWidgetItem(str(u["stok"])))
            h = QTableWidgetItem("Tükendi" if u["stok"] <= 0 else "Kritik")
            h.setData(SEVIYE, "olumsuz" if u["stok"] <= 0 else "uyari")
            self.stok_tablo.setItem(i, 3, h)

        faturalar = self.finans_servisi.acik_fatura_listele()
        alacak = sum(f["kalan"] for f in faturalar if f["tur"] == "Alacak")
        borc = sum(f["kalan"] for f in faturalar if f["tur"] == "Borç")
        self.cubuk.veri_ver(alacak, borc)
        self.alacak_lbl.setText(f"<span style='color:{renk('SOLUK')}'>Alacak</span><br><b style='color:{renk('olumlu')}'>{para_formatla(alacak)}</b>")
        self.borc_lbl.setText(f"<div align='right'><span style='color:{renk('SOLUK')}'>Borç</span><br><b style='color:{renk('olumsuz')}'>{para_formatla(borc)}</b></div>")

        self._temizle(self.fatura_duzen)
        for f in faturalar[:5]:
            tr = renk("olumlu" if f["tur"] == "Alacak" else "olumsuz")
            vade = ""
            if f["vade_tarihi"]:
                gun = f["vade_tarihi"].daysTo(bugun)
                vade = f"<span style='color:{renk('olumsuz')}'>{gun} gün gecikti</span>" if gun > 0 else f"<span style='color:{renk('SOLUK')}'>{f['vade_tarihi'].toString('dd.MM.yyyy')}</span>"
            self.fatura_duzen.addWidget(QLabel(
                f"<table width='100%' cellspacing='0'><tr><td><b>{f['taraf']}</b></td><td align='right'><b style='color:{tr}'>{para_formatla(f['kalan'])}</b></td></tr>"
                f"<tr><td style='font-family:Consolas; font-size:8pt; color:{renk('SOLUK')}'>{f['fatura_no']}</td><td align='right' style='font-size:8pt'>{vade}</td></tr></table>"
            ))
        if not faturalar:
            self.fatura_duzen.addWidget(QLabel("Açık fatura yok.", objectName="soluk"))

    def tema_yenile(self):
        self.tabloyu_doldur()
