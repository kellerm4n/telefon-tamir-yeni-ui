"""Sema ile ayni isimleri kullanan gecici veri."""
KATEGORILER = ["Telefon", "Kılıf", "Aksesuar", "Parça"]
MARKALAR = ["Apple", "Samsung", "Xiaomi", "Huawei", "Oppo", "Spigen", "Anker", "Baseus", "Genel"]
URUN_DURUMLARI = ["Sıfır", "2. El"]
ODEME_YONTEMLERI = ["Nakit", "Kredi Kartı", "Havale/EFT"]
TAMIR_DURUMLARI = ["Bekliyor", "Tamirde", "Hazır", "Teslim Edildi", "İptal"]
_MODELLER = [dict(model_id=i, ad=a) for i, a in enumerate(
    ["iPhone 15", "iPhone 16", "iPhone 16 Pro", "Galaxy S24", "Galaxy A55", "Redmi Note 13"], 1)]


def _urun(urun_id, sku, ad, kategori, marka, maliyet, kar, stok, min_stok):
    return dict(urun_id=urun_id, sku=sku, ad=ad, kategori=kategori, marka=marka,
                urun_durumu="Sıfır", model_id=None, imei=None, maliyet_fiyati=maliyet,
                kar_yuzdesi=kar, satis_fiyati=round(maliyet * (1 + kar / 100), 2),
                stok=stok, min_stok=min_stok, aktif=True)


_URUNLER = [
    _urun(1, "KLF-IP16-SIL", "iPhone 16 Silikon Kılıf", "Kılıf", "Genel", 80, 100, 12, 5),
    _urun(2, "AKS-SARJ-20W", "Anker 20W Şarj Adaptörü", "Aksesuar", "Anker", 400, 85, 6, 10),
    _urun(3, "PRC-IP15-BAT", "iPhone 15 Batarya", "Parça", "Genel", 900, 80, 3, 2),
]
_MUSTERILER = [dict(musteri_id=1, ad_soyad="Örnek Müşteri", telefon="0500 000 00 01",
                    eposta=None, fiyat=0.0, kalan_borc=0.0)]
_TEDARIKCILER = [dict(tedarikci_id=1, ad="Örnek Tedarikçi")]
_TAMIRLER = []


def _bul(liste, anahtar, deger):
    return next(k for k in liste if k[anahtar] == deger)


def model_listele():
    return _MODELLER


def urun_listele(arama_metni="", kategori="Tumu"):
    return [u for u in _URUNLER if u["aktif"] and kategori in ("Tumu", u["kategori"])
            and arama_metni.casefold() in u["ad"].casefold()]


def urun_ekle(sku, ad, kategori, marka, urun_durumu, model_id, imei,
              min_stok, maliyet_fiyati, kar_yuzdesi, uyumlu_modeller=()):
    if any(u["sku"] == sku or (imei and u["imei"] == imei) for u in _URUNLER):
        return False
    u = _urun(len(_URUNLER) + 1, sku, ad, kategori, marka, maliyet_fiyati, kar_yuzdesi, 0, min_stok)
    u.update(urun_durumu=urun_durumu, model_id=model_id, imei=imei, uyumlu_modeller=list(uyumlu_modeller))
    _URUNLER.append(u)
    return True


def urun_pasif_yap(urun_id):
    _bul(_URUNLER, "urun_id", urun_id)["aktif"] = False


def urun_stok_ayarla(urun_id, yeni_stok):
    _bul(_URUNLER, "urun_id", urun_id)["stok"] = max(0, yeni_stok)


def musteri_listele():
    return _MUSTERILER


def musteri_ekle(ad_soyad, telefon=None, eposta=None, fiyat=0.0):
    _MUSTERILER.append(dict(musteri_id=len(_MUSTERILER) + 1, ad_soyad=ad_soyad,
                            telefon=telefon, eposta=eposta, fiyat=fiyat, kalan_borc=0.0))


def musteri_guncelle(musteri_id, ad_soyad, telefon, eposta, fiyat):
    _bul(_MUSTERILER, "musteri_id", musteri_id).update(
        ad_soyad=ad_soyad, telefon=telefon, eposta=eposta, fiyat=fiyat)


def tedarikci_listele():
    return _TEDARIKCILER


_FATURALAR = []


def _fatura_ekle(on_ek, taraf, toplam, odenen, vade):
    n = len(_FATURALAR) + 1
    _FATURALAR.append(dict(fatura_id=n, fatura_no=f"{on_ek}-{n:04d}", taraf=taraf,
                           toplam=toplam, odenen=odenen, vade_tarihi=vade))


def acik_fatura_listele():
    return [dict(f, kalan=round(f["toplam"] - f["odenen"], 2)) for f in _FATURALAR
            if f["toplam"] - f["odenen"] > 0.005]


def odeme_ekle(fatura_id, tutar, odeme_yontemi):
    _bul(_FATURALAR, "fatura_id", fatura_id)["odenen"] += tutar
    return True


def tedarikci_ekle(ad, telefon=None, vergi_no=None):
    _TEDARIKCILER.append(dict(tedarikci_id=len(_TEDARIKCILER) + 1, ad=ad,
                              telefon=telefon, vergi_no=vergi_no))
    return True


def tamir_parca_ekle(tamir_id, urun_id, miktar, birim_fiyat):
    u = _bul(_URUNLER, "urun_id", urun_id)
    if u["stok"] < miktar:
        return False
    u["stok"] -= miktar
    _bul(_TAMIRLER, "tamir_id", tamir_id).setdefault("parcalar", []).append(
        dict(urun_id=urun_id, miktar=miktar, birim_fiyat=birim_fiyat))
    return True


def satisi_tamamla(musteri_id, satirlar, odeme_yontemi, odenen, vade_tarihi=None):
    _fatura_ekle("SAT", _bul(_MUSTERILER, "musteri_id", musteri_id)["ad_soyad"],
                 sum(s["miktar"] * s["birim_fiyat"] for s in satirlar), odenen, vade_tarihi)
    for s in satirlar:
        _bul(_URUNLER, "urun_id", s["urun_id"])["stok"] -= s["miktar"]
    return True


def alim_kaydet(tedarikci_id, urun_id, miktar, birim_fiyat, odenen=0, odeme_yontemi=None, vade_tarihi=None):
    _fatura_ekle("ALS", _bul(_TEDARIKCILER, "tedarikci_id", tedarikci_id)["ad"],
                 miktar * birim_fiyat, odenen, vade_tarihi)
    _bul(_URUNLER, "urun_id", urun_id)["stok"] += miktar
    return True


def tamir_listele():
    return _TAMIRLER


def tamir_kaydi_ekle(musteri_id, model_id, imei, renk, ariza, iscilik_ucreti):
    _TAMIRLER.append(dict(
        tamir_id=len(_TAMIRLER) + 1,
        musteri=_bul(_MUSTERILER, "musteri_id", musteri_id)["ad_soyad"],
        cihaz=_bul(_MODELLER, "model_id", model_id)["ad"], imei=imei, renk=renk,
        ariza=ariza, iscilik_ucreti=iscilik_ucreti, durum="Bekliyor"))


def tamir_durum_guncelle(tamir_id, yeni_durum):
    _bul(_TAMIRLER, "tamir_id", tamir_id)["durum"] = yeni_durum


def finans_ozeti(baslangic_tarihi, bitis_tarihi):
    return {"gelir": 12500.0, "gider": 4300.0, "borc": 0.0}
