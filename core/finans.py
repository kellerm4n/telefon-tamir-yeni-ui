from core.veritabani import Veritabani
from PyQt6.QtCore import QDate
from datetime import date, timedelta

class FinansServisi:
    def __init__(self, db: Veritabani):
        self.db = db
    def ozet(self, baslangic_tarihi, bitis_tarihi):
        baslangic=baslangic_tarihi.toPyDate()
        bitis=bitis_tarihi.toPyDate()+timedelta(days=1)
        gelir=self.db.sorgula("select isnull(sum(s.miktar*s.birim_fiyat),0) as toplam from fatura_satirlari as s inner join faturalar as f on f.fatura_id=s.fatura_id inner join fatura_turleri as t on t.fatura_tur_id=f.fatura_tur_id where t.kod in ('SATIS','TAMIR') and f.fatura_tarihi>=? and f.fatura_tarihi<?",(baslangic,bitis))[0]['toplam']
        gider=self.db.sorgula("select isnull(sum(s.miktar*u.maliyet_fiyati),0) as toplam from fatura_satirlari as s inner join faturalar as f on f.fatura_id=s.fatura_id inner join fatura_turleri as t on t.fatura_tur_id=f.fatura_tur_id outer apply (select top 1 maliyet_fiyati from urun_fiyatlari as p where p.urun_id=s.urun_id order by case when p.gecerlilik_baslangic<=f.fatura_tarihi then 0 else 1 end, p.gecerlilik_baslangic desc, p.fiyat_id desc) as u where t.kod in ('SATIS','TAMIR') and f.fatura_tarihi>=? and f.fatura_tarihi<?",(baslangic,bitis))[0]['toplam']
        borc=self.db.sorgula("select isnull(sum(dbo.fn_musteri_borc(musteri_id)),0) as toplam from musteriler")[0]['toplam']
        return {'gelir':float(gelir),'gider':float(gider),'borc':float(borc)}
    def acik_fatura_listele(self):
        listele=self.db.sorgula("select f.fatura_id,f.fatura_no,f.vade_tarihi,coalesce(m.ad_soyad,t.ad) as taraf,case when f.musteri_id is null then 'Borç' else 'Alacak' end as tur,dbo.fn_fatura_toplam(f.fatura_id)as toplam,dbo.fn_fatura_kalan(f.fatura_id) as kalan from faturalar as f left join tedarikciler as t on t.tedarikci_id=f.tedarikci_id left join musteriler as m on m.musteri_id=f.musteri_id where dbo.fn_fatura_kalan(f.fatura_id) > 0")
        for liste in listele:
            liste['toplam']=float(liste['toplam'])
            liste['kalan']=float(liste['kalan'])
            liste['odenen']=liste['toplam']-liste['kalan']
            if liste['vade_tarihi']:
                liste['vade_tarihi']=QDate(liste['vade_tarihi'].year,liste['vade_tarihi'].month,liste['vade_tarihi'].day)
        return listele

    def odeme_ekle(self, fatura_id, tutar, odeme_yontemi):
        kalan=self.db.sorgula("select dbo.fn_fatura_kalan(?) as kalan",(fatura_id,))[0]['kalan']
        if kalan is None:
            return False
        kalan=float(kalan)

        if tutar <=0 or tutar>kalan:
            return False
        try:
            self.db.calistir("INSERT INTO odemeler(fatura_id,odeme_yontem_id,tutar)VALUES(?,(select odeme_yontem_id from odeme_yontemleri where ad=?),?)",(fatura_id,odeme_yontemi,tutar))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise AttributeError(f"ödeme yapılalamdı hata: {e}")

    def odeme_yontemi_listele(self):
        return [s['ad'] for s in self.db.sorgula("select odeme_yontem_id,ad from odeme_yontemleri order by odeme_yontem_id asc")]
