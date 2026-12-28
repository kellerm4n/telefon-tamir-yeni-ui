from core.veritabani import Veritabani
import pyodbc

class UrunServisi:
    def __init__(self, db: Veritabani):
        self.db = db

    def listele(self, arama_metni="", kategori="Tumu"):
            # --veritabani korumasi: %, _ ve [ LIKE icinde joker sayiliyor, duz harf yapiyoruz
            arama_metni=arama_metni.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[")
            if kategori == "Tumu":
                urunler = self.db.sorgula("""SELECT u.urun_id, u.sku, u.ad, k.ad AS kategori, m.ad AS marka,
                                    ud.ad AS urun_durumu, u.model_id, u.imei, u.min_stok,
                                    dbo.fn_stok(u.urun_id) AS stok,
                                    dbo.fn_satis_fiyati(u.urun_id) AS satis_fiyati
                                FROM urunler AS u
                                INNER JOIN kategoriler AS k ON k.kategori_id = u.kategori_id
                                INNER JOIN markalar AS m ON m.marka_id = u.marka_id
                                INNER JOIN urun_durumlari AS ud ON ud.urun_durum_id = u.urun_durum_id
                                WHERE u.aktif = 1 AND u.ad LIKE ? ESCAPE '\\'""", (f"%{arama_metni}%",))
            else:
                urunler = self.db.sorgula("""SELECT u.urun_id, u.sku, u.ad, k.ad AS kategori, m.ad AS marka,
                                    ud.ad AS urun_durumu, u.model_id, u.imei, u.min_stok,
                                    dbo.fn_stok(u.urun_id) AS stok,
                                    dbo.fn_satis_fiyati(u.urun_id) AS satis_fiyati
                                FROM urunler AS u
                                INNER JOIN kategoriler AS k ON k.kategori_id = u.kategori_id
                                INNER JOIN markalar AS m ON m.marka_id = u.marka_id
                                INNER JOIN urun_durumlari AS ud ON ud.urun_durum_id = u.urun_durum_id
                                WHERE u.aktif = 1 AND u.ad LIKE ? ESCAPE '\\'""" + " AND k.ad = ?", (f"%{arama_metni}%", kategori))

            for urun in urunler:
                urun["satis_fiyati"] = float(urun["satis_fiyati"])
            return urunler

    def ekle(self, sku, ad, kategori, marka, urun_durumu, model_id, imei, min_stok, maliyet_fiyati, kar_yuzdesi, uyumlu_modeller=()):
        try:
            kategori_id=self._id_bul('kategoriler',kategori)
            marka_id=self._id_bul('markalar',marka)
            urun_durum_id=self._id_bul('urun_durumlari',urun_durumu)
            urun_id=self.db.sorgula("INSERT INTO urunler(sku,ad,kategori_id,marka_id,urun_durum_id,model_id,imei,min_stok,aktif) OUTPUT INSERTED.urun_id VALUES(?,?,?,?,?,?,?,?,?)",(sku,ad,kategori_id,marka_id,urun_durum_id,model_id,imei,min_stok,1))[0]['urun_id']
            self.db.calistir("INSERT INTO urun_fiyatlari(urun_id,maliyet_fiyati,kar_yuzdesi) values(?,?,?)",(urun_id,maliyet_fiyati,kar_yuzdesi))
            for uyumlu_id in uyumlu_modeller:
                self.db.calistir(
                    "INSERT INTO urun_uyumluluk (urun_id, model_id) VALUES (?, ?)",(urun_id, uyumlu_id),)
            self.db.onayla()
            return True
        except pyodbc.IntegrityError as p:
            self.db.geri_al()
            print(f"hata :{p}")
            return False
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"urun eklenemedi hata: {e}")



    def model_listele(self):
        return self.db.sorgula("select model_id,ad from telefon_modelleri order by ad asc")

    def pasif_yap(self, urun_id):
        try:
            kontrol=self.db.calistir("update urunler set aktif=0 where urun_id=?",(urun_id,))
            if kontrol==1:
                self.db.onayla()
                return True
            else:
                self.db.geri_al()
                return False
        except Exception as e :
            self.db.geri_al()
            raise RuntimeError(f"pasif yapılamadi hata : {e}")

    def stok_ayarla(self, urun_id, yeni_stok):
        try:
            stok=self._stok_getir(urun_id)
            if yeni_stok<0 or (yeni_stok>1 and self._imei_var_mi(urun_id)):
                raise ValueError("imei olan telefonun stogu en fazla 1 olabilir")
            yeni_stok_hesapla=yeni_stok - stok
            if  yeni_stok_hesapla>0:
                self.db.calistir("INSERT INTO stok_hareketleri(urun_id,hareket_tur_id,miktar,aciklama) values(?,?,?,?)",(urun_id,self._hareket_id("DUZELTME_ARTI"),abs(yeni_stok_hesapla),'duzeltme'))
                self.db.onayla()
                return True
            elif yeni_stok_hesapla<0:
                self.db.calistir("INSERT INTO stok_hareketleri(urun_id,hareket_tur_id,miktar,aciklama) values(?,?,?,?)",(urun_id,self._hareket_id("DUZELTME_EKSI"),abs(yeni_stok_hesapla),'duzeltme'))
                self.db.onayla()
                return True
            elif yeni_stok_hesapla==0:
                return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"stok ayarlanamadı: {e}")

    def _hareket_id(self, kod):
        return self.db.sorgula("select hareket_tur_id as id from hareket_turleri where kod=?",(kod,))[0]["id"]

    def _imei_var_mi(self, urun_id):
        satirlar=self.db.sorgula("select imei from urunler where urun_id=?",(urun_id,))
        return bool(satirlar and satirlar[0]["imei"])

    def _stok_getir(self, urun_id):
        stok=self.db.sorgula("select dbo.fn_stok(?) as stok",(urun_id,))
        return stok[0]['stok']

    def _id_bul(self, tablo, ad):
        # --veritabani korumasi: tablo adi ? ile verilemiyor, o yuzden sadece bu uc tabloya izin var
        if tablo == "kategoriler":
            sql="select kategori_id as id from kategoriler where ad=?"
        elif tablo == "markalar":
            sql="select marka_id as id from markalar where ad=?"
        elif tablo == "urun_durumlari":
            sql="select urun_durum_id as id from urun_durumlari where ad=?"
        else:
            raise ValueError("geçersiz tablo")
        satirlar=self.db.sorgula(sql,(ad,))
        if not satirlar:
            return None
        
        return satirlar[0]["id"]

    def sku_uret(self, kategori):
        onekler = {
            "Telefon": "TEL",
            "Kılıf": "KLF",
            "Aksesuar": "AKS",
            "Parça": "PRC",
        }
        on_ek = onekler.get(kategori, "URN")
        satirlar = self.db.sorgula("SELECT sku FROM urunler WHERE sku LIKE ?", (f"{on_ek}-%",))
        en_buyuk = 0
        for s in satirlar:
            parcalar = s["sku"].split("-")
            if len(parcalar) == 2 and parcalar[1].isdigit():
                sayi = int(parcalar[1])
                if sayi > en_buyuk:
                    en_buyuk = sayi
        return f"{on_ek}-{en_buyuk + 1:04d}"

    def kategori_listele(self):
        satirlar= self.db.sorgula("select ad from kategoriler ORDER BY kategori_id asc")
        return [s["ad"] for s in satirlar]
    def marka_listele(self):
        satirlar= self.db.sorgula("select ad from markalar ORDER BY marka_id asc")
        return [s["ad"] for s in satirlar]

    def urun_durumu_listele(self):
        satirlar= self.db.sorgula("select ad from urun_durumlari ORDER BY urun_durum_id asc")
        return [s["ad"] for s in satirlar]
    
        
