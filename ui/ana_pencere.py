"""Isik Iletisim icin sifirdan yazilan ikon rayli + ust komut cubuklu ana pencere."""
from PyQt6.QtCore import QPointF, QSize, Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QPushButton, QStackedWidget, QToolButton, QVBoxLayout, QWidget
)
from core.urun import UrunServisi
from core.musteri import MusteriServisi
from ui.animasyon import durdur, sayfa_gecisi, tema_gecisi
from ui.cerceve import Surukle, UstAlan, tutamaclar_kur, tutamaclari_yerlestir
from ui.tema import koyu_mu, logo_simgesi, ray_simgesi, tema_degistir, telefon_logosu
from ui.yardimcilar import Pencere
from ui.yeni_genel_bakis import GenelBakisEkrani
from ui.yeni_satis import SatisEkrani
from ui.yeni_tamir import TamirEkrani
from ui.urunler import UrunlerEkrani
from ui.alim import AlimEkrani
from ui.stok import StokEkrani
from ui.musteriler import MusterilerEkrani
from ui.finans import FinansEkrani
from ui.borclar import BorclarEkrani


class AnaPencere(QMainWindow):
    SAYFALAR = [
        ("Özet", "Genel bakış"),
        ("Ürünler", "Ürün kataloğu"),
        ("Kasa", "Satış kasası"),
        ("Alım", "Mal alımı"),
        ("Stok", "Stok durumu"),
        ("Tamir", "Teknik servis"),
        ("Müşteri", "Müşteriler"),
        ("Finans", "Finans özeti"),
        ("Borçlar", "Açık faturalar"),
    ]

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.gecis = None
        self.urun_servisi = UrunServisi(db)
        self.musteri_servisi = MusteriServisi(db)

        self.setWindowTitle("Işık İletişim")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowMinMaxButtonsHint)
        self.setWindowIcon(logo_simgesi())
        self.resize(1360, 820)
        self.setMinimumSize(1020, 620)

        self.sekmeler = QStackedWidget()
        ekranlar = [
            GenelBakisEkrani(db, self.sayfaya_gec),
            UrunlerEkrani(db),
            SatisEkrani(db),
            AlimEkrani(db),
            StokEkrani(db),
            TamirEkrani(db),
            MusterilerEkrani(db),
            FinansEkrani(db),
            BorclarEkrani(db),
        ]
        for w in ekranlar:
            duzen = w.layout()
            if duzen:
                duzen.setContentsMargins(20, 16, 20, 18)
                duzen.setSpacing(12)
            self.sekmeler.addWidget(w)

        # --- Sol ince ikon rayi ---
        ray = Surukle(objectName="ray")
        ray.setAutoFillBackground(True)
        ray.setFixedWidth(74)
        ray_duzen = QVBoxLayout(ray)
        ray_duzen.setContentsMargins(6, 12, 6, 12)
        ray_duzen.setSpacing(4)

        logo = QLabel()
        logo.setPixmap(telefon_logosu(34))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("background: transparent;")
        ray_duzen.addWidget(logo)
        ray_duzen.addSpacing(12)

        self.ray_butonlari = []
        for i, (kisa, uzun) in enumerate(self.SAYFALAR):
            tb = QToolButton()
            tb.setText(kisa)
            tb.setToolTip(uzun)
            tb.setCheckable(True)
            tb.setChecked(i == 0)
            tb.setIcon(ray_simgesi(i))
            tb.setIconSize(QSize(20, 20))
            tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            tb.setFixedSize(62, 54)
            tb.setCursor(Qt.CursorShape.PointingHandCursor)
            tb.clicked.connect(lambda _, idx=i: self.sayfaya_gec(idx))
            self.ray_butonlari.append(tb)
            ray_duzen.addWidget(tb)
        ray_duzen.addStretch()

        # --- Ust kalici komut cubugu ---
        ust = Surukle(objectName="ustCubuk")
        ust.setFixedHeight(56)
        ust_duzen = QHBoxLayout(ust)
        ust_duzen.setContentsMargins(20, 0, 0, 0)
        ust_duzen.setSpacing(10)

        marka = QLabel("Işık İletişim", objectName="marka")
        self.sayfa_etiketi = QLabel(self.SAYFALAR[0][1], objectName="sayfaAd")
        ust_duzen.addWidget(marka)
        ust_duzen.addWidget(QLabel("/", objectName="soluk"))
        ust_duzen.addWidget(self.sayfa_etiketi)
        ust_duzen.addSpacing(16)

        self.global_ara = QLineEdit(objectName="globalAra")
        self.global_ara.setPlaceholderText("Ürün, SKU, müşteri veya ekran ara... (Ctrl+K)")
        self.global_ara.setMaximumWidth(390)
        self.global_ara.returnPressed.connect(lambda: self.hizli_arama_ac(self.global_ara.text()))
        ust_duzen.addWidget(self.global_ara, 1)
        ust_duzen.addStretch()

        h_satis = QPushButton("+ Satış")
        h_satis.setProperty("tur", "ana")
        h_satis.clicked.connect(lambda: self.sayfaya_gec(2))
        h_tamir = QPushButton("+ Tamir")
        h_tamir.clicked.connect(self._hizli_tamir)
        self.tema_dugmesi = QPushButton()
        self.tema_dugmesi.clicked.connect(self.tema_degistir_tiklandi)
        self.tema_dugmesi_yaz()

        ust_duzen.addWidget(h_satis)
        ust_duzen.addWidget(h_tamir)
        ust_duzen.addWidget(self.tema_dugmesi)
        ust_duzen.addWidget(UstAlan(self))

        QShortcut(QKeySequence("F11"), self, self.tam_ekran_degistir)
        QShortcut(QKeySequence("Ctrl+K"), self, lambda: self.hizli_arama_ac(""))

        sag = QVBoxLayout()
        sag.setContentsMargins(0, 0, 0, 0)
        sag.setSpacing(0)
        sag.addWidget(ust)
        sag.addWidget(self.sekmeler, 1)

        govde = QWidget()
        yatay = QHBoxLayout(govde)
        yatay.setContentsMargins(0, 0, 0, 0)
        yatay.setSpacing(0)
        yatay.addWidget(ray)
        yatay.addLayout(sag, 1)
        self.setCentralWidget(govde)
        self.tutamaclar = tutamaclar_kur(self)
        self.sekmeler.currentChanged.connect(self.sekme_degisti)

    def _hizli_tamir(self):
        self.sayfaya_gec(5)
        w = self.sekmeler.widget(5)
        if hasattr(w, "kabul_penceresi_ac"):
            w.kabul_penceresi_ac()

    def tam_ekran_degistir(self):
        self.showMaximized() if self.isFullScreen() else self.showFullScreen()

    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        durdur(self.gecis)
        if hasattr(self, "tutamaclar"):
            tutamaclari_yerlestir(self, self.tutamaclar)

    def sayfaya_gec(self, i):
        onceki = self.sekmeler.currentIndex()
        for idx, b in enumerate(self.ray_butonlari):
            b.setChecked(idx == i)
        self.sayfa_etiketi.setText(self.SAYFALAR[i][1])
        if i == onceki:
            return
        durdur(self.gecis)
        if not self.isVisible():
            self.sekmeler.setCurrentIndex(i)
            return
        eski = self.sekmeler.grab()
        self.sekmeler.setCurrentIndex(i)
        yeni = self.sekmeler.grab()
        self.gecis = sayfa_gecisi(self.sekmeler, eski, yeni, 1 if i > onceki else -1)

    def tema_dugmesi_yaz(self):
        self.tema_dugmesi.setText("☀ Açık" if koyu_mu() else "☾ Koyu")

    def tema_degistir_tiklandi(self):
        durdur(self.gecis)
        govde = self.centralWidget()
        eski = govde.grab()
        merkez = QPointF(self.tema_dugmesi.mapTo(govde, self.tema_dugmesi.rect().center()))
        tema_degistir()
        self.tema_dugmesi_yaz()
        for i, b in enumerate(self.ray_butonlari):
            b.setIcon(ray_simgesi(i))
        for i in range(self.sekmeler.count()):
            ekran = self.sekmeler.widget(i)
            if hasattr(ekran, "tema_yenile"):
                ekran.tema_yenile()
        if self.isVisible():
            self.gecis = tema_gecisi(govde, eski, merkez)

    def hizli_arama_ac(self, baslangic=""):
        d = Pencere(self, "Hızlı arama", onay="Git", genislik=460)
        arama = QLineEdit()
        arama.setPlaceholderText("Ekran, ürün, SKU veya müşteri...")
        arama.setText(baslangic)
        liste = QListWidget()
        liste.setMinimumHeight(250)
        d.govde.addWidget(arama)
        d.govde.addWidget(liste)

        kayitlar = [(f"Ekran  ·  {uzun}", i) for i, (_, uzun) in enumerate(self.SAYFALAR)]
        for u in self.urun_servisi.listele():
            kayitlar.append((f"Ürün  ·  {u['ad']} ({u['sku']}) — {u['stok']} stok", 1))
        for m in self.musteri_servisi.listele():
            if m["ad_soyad"] != "Peşin Müşteri":
                kayitlar.append((f"Müşteri  ·  {m['ad_soyad']}", 6))

        def doldur(metin=""):
            liste.clear()
            q = metin.strip().casefold()
            for etiket, sekme in kayitlar:
                if not q or q in etiket.casefold():
                    oge = QListWidgetItem(etiket, liste)
                    oge.setData(Qt.ItemDataRole.UserRole, sekme)
            if liste.count() > 0:
                liste.setCurrentRow(0)

        arama.textChanged.connect(doldur)
        liste.itemDoubleClicked.connect(lambda *_: d.accept())
        doldur(baslangic)
        arama.setFocus()
        if d.exec() and liste.currentItem():
            self.sayfaya_gec(liste.currentItem().data(Qt.ItemDataRole.UserRole))
        self.global_ara.clear()

    def sekme_degisti(self, i):
        ekran = self.sekmeler.widget(i)
        for ad in ("listeleri_yenile", "tabloyu_doldur"):
            if hasattr(ekran, ad):
                getattr(ekran, ad)()
