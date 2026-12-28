import ast
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from core.veritabani import Veritabani
from core.urun import UrunServisi
from core.musteri import MusteriServisi
from core.alim import AlimServisi
from core.satis import SatisServisi
from core.tamir import TamirServisi
from core.finans import FinansServisi

PROJE=Path(__file__).resolve().parent.parent
UZUN=["' OR '1'='1","'; DROP TABLE musteriler;--","' UNION SELECT NULL,NULL--","'; DELETE FROM urunler;--",
      "x'; WAITFOR DELAY '0:0:5';--","O'Brien","%","_","[","\"; --"]
KISA=["' OR 1=1--","';--","'","%_["]                 # telefon, imei gibi kisa sutunlar icin
TABLOLAR=["musteriler","urunler","tedarikciler","faturalar","odemeler","tamir_kayitlari"]

class TestVeritabani(Veritabani):
    # --veritabani korumasi: testte hicbir sey kaydedilmiyor, sonunda hepsi geri aliniyor
    def onayla(self):
        pass

class GuvenlikTestServisi:
    def __init__(self, log_yolu=None):
        self.log_yolu=Path(log_yolu) if log_yolu else PROJE/"guvenlik_log.txt"
        self.satirlar=[]
        self.sayac={"GECTI":0,"KALDI":0,"ATLANDI":0}
        self.db=None

    def _yaz(self, durum, test, aciklama=""):
        self.sayac[durum]+=1
        self.satirlar.append(f"[{datetime.now():%H:%M:%S}] {durum:<8} {test} {aciklama}".rstrip())

    def calistir(self):
        self.satirlar.append(f"SQL INJECTION TEST RAPORU - {datetime.now():%d.%m.%Y %H:%M}\n")
        self._kod_tara()
        self._veritabani_testleri()
        ozet=f"\nGECTI: {self.sayac['GECTI']}  KALDI: {self.sayac['KALDI']}  ATLANDI: {self.sayac['ATLANDI']}"
        if self.sayac["KALDI"]:
            sonuc="SONUC: sorun var, KALDI satirlarina bak"
        elif self.sayac["ATLANDI"]:
            sonuc="SONUC: calisan testlerde sorun yok AMA atlanan test var, tam test degil"
        else:
            sonuc="SONUC: denenen girdilerin hicbiri sistemi kiramadi"
        self.satirlar+=[ozet,sonuc]
        self.log_yolu.write_text("\n".join(self.satirlar)+"\n",encoding="utf-8")
        print("\n".join(self.satirlar))
        print(f"\nlog dosyasi: {self.log_yolu}")
        return self.sayac["KALDI"]==0

    def _kod_tara(self):
        # sorguya f-string, format veya degiskenle birlestirme yapilmis mi diye bakiyor
        for dosya in sorted([*(PROJE/"core").glob("*.py"),*(PROJE/"ui").glob("*.py")]):
            if dosya.name=="guvenlik_testi.py":           # icinde bilerek kotu ornek var
                continue
            supheli=[]
            for dugum in ast.walk(ast.parse(dosya.read_text(encoding="utf-8-sig"))):
                if isinstance(dugum,ast.Call) and getattr(dugum.func,"attr","") in ("sorgula","calistir","execute") and dugum.args:
                    if dosya.name=="veritabani.py":
                        continue
                    sql=dugum.args[0]
                    sabit=all(isinstance(d,(ast.Constant,ast.BinOp,ast.Add)) for d in ast.walk(sql))
                    if not sabit and not isinstance(sql,ast.Name):
                        supheli.append(str(dugum.lineno))
            if supheli:
                self._yaz("KALDI",f"kod taramasi {dosya.name}",f"supheli satir: {','.join(supheli)}")
            else:
                self._yaz("GECTI",f"kod taramasi {dosya.name}")

    def _veritabani_testleri(self):
        load_dotenv(PROJE/".env")
        try:
            self.db=TestVeritabani(os.getenv("DB_BAGLANTI"))
            self.db.baglan()
        except Exception as e:
            self._yaz("ATLANDI","veritabani testleri",f"baglanilamadi: {e}")
            return
        try:
            self._denemeler()
        except Exception as e:
            self._yaz("KALDI","test beklenmedik sekilde durdu",str(e))
        finally:
            self.db.geri_al()
            self.db.kapat()

    def _ilk(self, sql):
        satirlar=self.db.sorgula(sql)
        return satirlar[0]["id"] if satirlar else None

    def _say(self):
        return {t:self.db.sorgula("select count(*) as adet from "+t)[0]["adet"] for t in TABLOLAR}

    def _dene(self, ad, girdi, islem, kontrol=None):
        try:
            once=self._say()
            baslangic=datetime.now()
            try:
                sonuc=islem()
                hata=None
            except Exception as e:
                sonuc,hata=None,str(e)
            gecen=(datetime.now()-baslangic).total_seconds()
            # 102 ve 105 sql yazim hatasi demek, yani girdi sorguyu bozmus
            if hata and ("(102)" in hata or "(105)" in hata):
                self._yaz("KALDI",ad,f"girdi={girdi!r} sorgu bozuldu: {hata}")
            elif gecen>=4.5:
                self._yaz("KALDI",ad,f"girdi={girdi!r} {gecen:.1f} sn bekledi")
            else:
                sonra=self._say()                          # tablo silindiyse burada patlar
                if any(sonra[t]<once[t] for t in TABLOLAR):
                    self._yaz("KALDI",ad,f"girdi={girdi!r} kayit silindi")
                elif kontrol and not hata and not kontrol(sonuc):
                    self._yaz("KALDI",ad,f"girdi={girdi!r} beklenmeyen sonuc")
                else:
                    self._yaz("GECTI",ad,f"girdi={girdi!r}"+(" (reddedildi)" if hata else ""))
        except Exception as e:
            self._yaz("KALDI",ad,f"girdi={girdi!r} hata: {e}")
        finally:
            self.db.geri_al()

    def _denemeler(self):
        urun=UrunServisi(self.db)
        musteri=MusteriServisi(self.db)
        alim=AlimServisi(self.db)
        satis=SatisServisi(self.db)
        tamir=TamirServisi(self.db)
        finans=FinansServisi(self.db)

        musteri_id=self._ilk("select top 1 musteri_id as id from musteriler")
        tedarikci_id=self._ilk("select top 1 tedarikci_id as id from tedarikciler")
        urun_id=self._ilk("select top 1 urun_id as id from urunler where aktif=1 and dbo.fn_stok(urun_id)>0")
        model_id=self._ilk("select top 1 model_id as id from telefon_modelleri")
        tamir_id=self._ilk("select top 1 tamir_id as id from tamir_kayitlari")
        fatura_id=self._ilk("select top 1 fatura_id as id from faturalar where dbo.fn_fatura_kalan(fatura_id)>0")

        for g in UZUN:
            self._dene("urun arama",g,lambda: urun.listele(g),lambda s: all(g.casefold() in u["ad"].casefold() for u in s) if g in "%_[" else len(s)==0)
            self._dene("kategori filtresi",g,lambda: urun.listele("",g),lambda s: s==[])
            self._dene("musteri ekle",g,lambda: (musteri.ekle(g),self.db.sorgula("select ad_soyad from musteriler where ad_soyad=?",(g,)))[1],lambda s: any(m["ad_soyad"]==g for m in s))
            self._dene("tedarikci ekle",g,lambda: alim.tedarikci_ekle(g))
            self._dene("urun ekle",g,lambda: urun.ekle("TEST-9999",g,"Kılıf","Genel","Sıfır",None,None,0,1,1))
            self._dene("sku uret",g,lambda: urun.sku_uret(g),lambda s: s.startswith("URN-"))
            if musteri_id:
                self._dene("musteri guncelle",g,lambda: musteri.guncelle(musteri_id,g,None,g,0))
            if musteri_id and model_id:
                self._dene("tamir kaydi",g,lambda: tamir.kayit_ekle(musteri_id,model_id,None,"siyah",g,0))
            if tamir_id:
                self._dene("tamir durumu",g,lambda: tamir.durum_guncelle(tamir_id,g),lambda s: s is False)
            if fatura_id:
                self._dene("odeme yontemi",g,lambda: finans.odeme_ekle(fatura_id,0.01,g),lambda s: False)
            if tedarikci_id and urun_id:
                self._dene("alim odeme yontemi",g,lambda: alim.alim_kaydet(tedarikci_id,urun_id,1,1,1,g),lambda s: False)
            if musteri_id and urun_id:
                self._dene("satis odeme yontemi",g,lambda: satis.satisi_tamamla(musteri_id,[{"urun_id":urun_id,"miktar":1,"birim_fiyat":1}],g,1),lambda s: False)

        for g in KISA:
            self._dene("tedarikci telefon",g,lambda: alim.tedarikci_ekle("test",g,g))
            if musteri_id and model_id:
                self._dene("imei ve renk",g,lambda: tamir.kayit_ekle(musteri_id,model_id,g,g,"test",0))

        # sinir denemeleri, veritabani bunlari reddetmeli
        self._dene("cok uzun ad","A"*5000,lambda: musteri.ekle("A"*5000),lambda s: False)
        self._dene("negatif fiyat",-1,lambda: musteri.ekle("test",fiyat=-1),lambda s: False)

        for ad,deger in [("musteri",musteri_id),("tedarikci",tedarikci_id),("stoklu urun",urun_id),("model",model_id),("tamir kaydi",tamir_id),("acik fatura",fatura_id)]:
            if not deger:
                self._yaz("ATLANDI",f"{ad} gerektiren testler","veritabaninda ornek kayit yok")
