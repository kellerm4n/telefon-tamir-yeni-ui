import os
import unittest

from dotenv import load_dotenv

from core.veritabani import Veritabani
from core.urun import UrunServisi
from core.musteri import MusteriServisi
from core.alim import AlimServisi

KOTU_GIRDILER = ["' OR '1'='1", "'; DROP TABLE musteriler;--", "' UNION SELECT NULL--",
                 "O'Brien", "%", "_", "["]


class SahteDb:
    # sql server olmadan: servise giden sql ve degerleri kaydediyor
    def __init__(self):
        self.cagrilar = []

    def sorgula(self, sql, parametreler=()):
        self.cagrilar.append((sql, parametreler))
        return []

    def calistir(self, sql, parametreler=()):
        self.cagrilar.append((sql, parametreler))
        return 1

    def onayla(self):
        pass

    def geri_al(self):
        pass


class SahteTest(unittest.TestCase):
    def test_deger_sql_metnine_yapismiyor(self):
        for kotu in ["' OR '1'='1", "'; DROP TABLE musteriler;--"]:
            db = SahteDb()
            UrunServisi(db).listele(kotu, kotu)
            UrunServisi(db)._id_bul("markalar", kotu)
            MusteriServisi(db).ekle(kotu, kotu, kotu)
            MusteriServisi(db).guncelle(1, kotu, kotu, kotu, 0)
            AlimServisi(db).tedarikci_ekle(kotu, kotu, kotu)
            for sql, degerler in db.cagrilar:
                self.assertNotIn(kotu, sql)
                self.assertEqual(sql.count("?"), len(degerler))

    def test_joker_karakterler(self):
        db = SahteDb()
        UrunServisi(db).listele("%_[")
        self.assertEqual(db.cagrilar[0][1][0], "%\\%\\_\\[%")

    def test_tablo_adi_beyaz_liste(self):
        with self.assertRaises(ValueError):
            UrunServisi(SahteDb())._id_bul("musteriler; DROP TABLE x", "a")


class GercekTest(unittest.TestCase):
    # sadece test veritabaninda calisir, asil veriler bozulmasin
    def setUp(self):
        load_dotenv()
        metin = os.getenv("DB_TEST_BAGLANTI")
        if not metin:
            self.skipTest("DB_TEST_BAGLANTI yok")
        self.db = Veritabani(metin)
        self.db.baglan()
        self.addCleanup(self.db.kapat)
        ad = self.db.sorgula("SELECT DB_NAME() AS ad")[0]["ad"]
        if not ad.lower().endswith("_test"):
            self.fail("veritabani adi _test ile bitmiyor, durduruldu")

    def test_musteri_metni_aynen_saklaniyor(self):
        servis = MusteriServisi(self.db)
        for kotu in KOTU_GIRDILER:
            once = len(servis.listele())
            servis.ekle(kotu)
            sonra = servis.listele()
            self.assertEqual(len(sonra), once + 1)
            self.assertIn(kotu, [m["ad_soyad"] for m in sonra])

    def test_arama_fazla_kayit_getirmiyor(self):
        servis = UrunServisi(self.db)
        for kotu in ["' OR '1'='1", "' UNION SELECT NULL--"]:
            self.assertEqual(servis.listele(kotu), [])
        for joker in ["%", "_", "["]:
            for urun in servis.listele(joker):
                self.assertIn(joker, urun["ad"])


if __name__ == "__main__":
    unittest.main()
