"""Kar gosterimi icin urun maliyetleri. Sadece okur.

core'daki urun listesi maliyeti dondurmedigi icin burada sorgulanir.
Siralama dbo.fn_satis_fiyati ile aynidir.
"""


def maliyetleri_getir(db):
    """{urun_id: guncel maliyet}"""
    sonuc = {}
    for s in db.sorgula("SELECT urun_id, maliyet_fiyati FROM urun_fiyatlari "
                        "ORDER BY gecerlilik_baslangic DESC, fiyat_id DESC"):
        sonuc.setdefault(s["urun_id"], float(s["maliyet_fiyati"]))
    return sonuc
