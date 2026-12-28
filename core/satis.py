from core.veritabani import Veritabani
from core.urun import UrunServisi
from core.fatura import FaturaServisi
from core.musteri import MusteriServisi
class SatisServisi:
    def __init__(self, db: Veritabani):
        self.db = db
        self.musteri_servisi=MusteriServisi(db)
        self.urun_servisi=UrunServisi(self.db)
        self.faturaservisi=FaturaServisi(self.db)
    def _pesin_musteri_id(self):
        satirlar=self.db.sorgula("select musteri_id from musteriler where ad_soyad=?",("Peşin Müşteri",))
        if satirlar:
            return satirlar[0]["musteri_id"]
        return self.db.sorgula("INSERT INTO musteriler(ad_soyad) OUTPUT INSERTED.musteri_id VALUES(?)",("Peşin Müşteri",))[0]["musteri_id"]

    def satisi_tamamla(self, musteri_id, satirlar, odeme_yontemi, odenen, vade_tarihi=None):
        toplam=round(sum(s["miktar"]*s["birim_fiyat"] for s in satirlar),2)
        if not satirlar or any(s["miktar"]<=0 or s["birim_fiyat"]<0 for s in satirlar):
            raise RuntimeError("sepet hatali")
        if odenen<0 or odenen>toplam+0.005:
            raise RuntimeError("odenen tutar toplami asamaz")
        if musteri_id==-1 and odenen<toplam-0.005:
            raise RuntimeError("kayitsiz musteriye veresiye satis olmaz")
        sayac = {}
        for satir in satirlar:
            urun_id = satir["urun_id"]
            sayac[urun_id] = sayac.get(urun_id, 0) + satir["miktar"]
            if sayac[urun_id] > self.urun_servisi._stok_getir(urun_id):
                return False

        try:
            if vade_tarihi:
                vade_tarihi = vade_tarihi.toPyDate()
            if musteri_id==-1:
                musteri_id=self._pesin_musteri_id()
            fatura_no = self.faturaservisi.fatura_no_uret("SAT")
            fatura_id = self.db.sorgula(
                "INSERT INTO faturalar (fatura_no, fatura_tur_id, musteri_id, vade_tarihi) "
                "OUTPUT INSERTED.fatura_id "
                "VALUES (?, (SELECT fatura_tur_id FROM fatura_turleri WHERE kod = 'SATIS'), ?, ?)",
                (fatura_no, musteri_id, vade_tarihi),
            )[0]["fatura_id"]
            for satir in satirlar:
                satir_id = self.db.sorgula("INSERT INTO fatura_satirlari (fatura_id, urun_id, miktar, birim_fiyat) ""OUTPUT INSERTED.satir_id VALUES (?, ?, ?, ?)",(fatura_id, satir["urun_id"], satir["miktar"], satir["birim_fiyat"]),)[0]["satir_id"]
                self.db.calistir("INSERT INTO stok_hareketleri (urun_id, hareket_tur_id, miktar, aciklama, satir_id) ""VALUES (?, (SELECT hareket_tur_id FROM hareket_turleri WHERE kod = 'SATIS'), ?, ?, ?)",(satir["urun_id"], satir["miktar"], fatura_no, satir_id),)
            if odenen > 0:
                self.db.calistir(
                    "INSERT INTO odemeler (fatura_id, odeme_yontem_id, tutar) "
                    "VALUES (?, (SELECT odeme_yontem_id FROM odeme_yontemleri WHERE ad = ?), ?)",
                    (fatura_id, odeme_yontemi, odenen),
                )

            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"satis yapilamadi hata: {e}")