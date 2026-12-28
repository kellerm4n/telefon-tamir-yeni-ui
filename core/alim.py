from core.veritabani import Veritabani
from core.fatura import FaturaServisi
from core.urun import UrunServisi

class AlimServisi:
    def __init__(self, db: Veritabani):
        self.db = db
        self.faturaservisi=FaturaServisi(db)
    def tedarikci_listele(self):
        try:
            tedarikci_liste=self.db.sorgula("SELECT tedarikci_id, ad FROM tedarikciler ORDER BY ad asc")
            return tedarikci_liste
        except:
            raise

    def tedarikci_ekle(self, ad, telefon=None, vergi_no=None):
        try:
            self.db.calistir("INSERT INTO tedarikciler(ad,telefon,vergi_no) VALUES(?,?,?)",(ad,telefon,vergi_no))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"tedarikci eklenemedi hata : {e}")

    def alim_kaydet(self, tedarikci_id, urun_id, miktar, birim_fiyat, odenen=0, odeme_yontemi=None, vade_tarihi=None):
        if miktar<=0 or birim_fiyat<=0 or odenen<0 or odenen>round(miktar*birim_fiyat,2):
            raise RuntimeError("miktar, fiyat veya odenen tutar hatali")
        urun_servisi=UrunServisi(self.db)
        if urun_servisi._imei_var_mi(urun_id) and urun_servisi._stok_getir(urun_id)+miktar>1:
            raise RuntimeError("imei olan telefondan sadece 1 tane olabilir")
        try:
            if vade_tarihi:                             # tarih geldiyse
                vade_tarihi = vade_tarihi.toPyDate()
            fatura_id=self.db.sorgula("INSERT INTO faturalar(fatura_no,fatura_tur_id,tedarikci_id,vade_tarihi) OUTPUT INSERTED.fatura_id VALUES(?,(SELECT fatura_tur_id FROM fatura_turleri WHERE kod = 'ALIS'),?,?)",(self.faturaservisi.fatura_no_uret('ALS'),tedarikci_id,vade_tarihi))[0]['fatura_id']
            fatura_satir_id=self.db.sorgula("INSERT INTO fatura_satirlari(fatura_id,urun_id,miktar,birim_fiyat) OUTPUT INSERTED.satir_id VALUES(?,?,?,?)",(fatura_id,urun_id,miktar,birim_fiyat))[0]['satir_id']
            self.db.calistir("INSERT INTO stok_hareketleri(urun_id,hareket_tur_id,miktar,aciklama,satir_id) VALUES(?,(SELECT hareket_tur_id FROM hareket_turleri WHERE kod='ALIS'),?,(select fatura_no from faturalar where fatura_id=?),?)",(urun_id,miktar,fatura_id,fatura_satir_id))
            fiyat_eklendi = self.db.calistir("INSERT INTO urun_fiyatlari(urun_id,maliyet_fiyati,kar_yuzdesi) SELECT TOP 1 f.urun_id,?,f.kar_yuzdesi FROM urun_fiyatlari as f WHERE f.urun_id=? ORDER BY f.gecerlilik_baslangic DESC,f.fiyat_id DESC",(birim_fiyat,urun_id))
            if fiyat_eklendi == 0:
                self.db.calistir("INSERT INTO urun_fiyatlari(urun_id,maliyet_fiyati,kar_yuzdesi) VALUES(?,?,0)",(urun_id,birim_fiyat))
            if odenen >0:
                self.db.calistir("INSERT INTO odemeler(fatura_id,odeme_yontem_id,tutar) VALUES(?,(SELECT odeme_yontem_id FROM odeme_yontemleri WHERE ad = ?),?)",(fatura_id,odeme_yontemi,odenen))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"alim yapilamadi hata:{e}")

