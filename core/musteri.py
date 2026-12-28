from core.veritabani import Veritabani


class MusteriServisi:
    def __init__(self, db: Veritabani):
        self.db = db

    def listele(self):
        tabloListele=[]
        tabloListele=self.db.sorgula("SELECT musteri_id,ad_soyad,telefon,eposta,fiyat,dbo.fn_musteri_borc(musteri_id) AS kalan_borc FROM musteriler")
        return tabloListele

    def ekle(self, ad_soyad, telefon=None, eposta=None, fiyat=0.0):
        try:
            self.db.calistir("INSERT INTO musteriler(ad_soyad,telefon,eposta,fiyat) values (?,?,?,?)",(ad_soyad,telefon,eposta,fiyat))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"urun eklenemedi")

    def guncelle(self, musteri_id, ad_soyad, telefon, eposta, fiyat):
        try:
            musterikontrol=self.db.calistir("UPDATE musteriler set ad_soyad=?,telefon=?,eposta=?,fiyat=? where musteri_id=?",(ad_soyad,telefon,eposta,fiyat,musteri_id))
            if musterikontrol==1:
                self.db.onayla()
                return True
            else:
                raise ValueError("müşteri bulunamadı veya kayıt güncellenemedi.")
            
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"urun guncellenemedi{e}")
