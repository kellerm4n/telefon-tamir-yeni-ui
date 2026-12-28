from core.veritabani import Veritabani
from core.fatura import FaturaServisi


class TamirServisi:
    def __init__(self, db: Veritabani):
        self.db = db
        self.faturaservisi = FaturaServisi(db)

    def listele(self):
        kayitlar = self.db.sorgula("""SELECT t.tamir_id, m.ad_soyad AS musteri, tm.ad AS cihaz,
                                    c.imei, c.renk, t.ariza, t.iscilik_ucreti, d.ad AS durum
                                FROM tamir_kayitlari AS t
                                INNER JOIN musteri_cihazlari AS c ON c.cihaz_id = t.cihaz_id
                                INNER JOIN musteriler AS m ON m.musteri_id = c.musteri_id
                                INNER JOIN telefon_modelleri AS tm ON tm.model_id = c.model_id
                                INNER JOIN tamir_durumlari AS d ON d.tamir_durum_id = t.tamir_durum_id
                                ORDER BY t.tamir_id""")
        for kayit in kayitlar:
            kayit["iscilik_ucreti"] = float(kayit["iscilik_ucreti"])
        return kayitlar

    def kayit_ekle(self, musteri_id, model_id, imei, renk, ariza, iscilik_ucreti):
        try:
            cihaz_id = None
            if imei:
                cihazlar = self.db.sorgula("SELECT cihaz_id FROM musteri_cihazlari WHERE imei = ? AND musteri_id = ? AND model_id = ?", (imei, musteri_id, model_id))   # telefon el degistirmis olabilir
                if cihazlar:
                    cihaz_id = cihazlar[0]["cihaz_id"]
            if cihaz_id is None:
                cihaz_id = self.db.sorgula(
                    "INSERT INTO musteri_cihazlari(musteri_id, model_id, imei, renk) "
                    "OUTPUT INSERTED.cihaz_id VALUES (?, ?, ?, ?)",
                    (musteri_id, model_id, imei, renk))[0]["cihaz_id"]
            tamir_id = self.db.sorgula(
                "INSERT INTO tamir_kayitlari(cihaz_id, tamir_durum_id, ariza, iscilik_ucreti) "
                "OUTPUT INSERTED.tamir_id "
                "VALUES (?, (SELECT tamir_durum_id FROM tamir_durumlari WHERE ad = 'Bekliyor'), ?, ?)",
                (cihaz_id, ariza, iscilik_ucreti))[0]["tamir_id"]
            self.db.calistir(
                "INSERT INTO tamir_durum_gecmisi(tamir_id, tamir_durum_id, aciklama) "
                "VALUES (?, (SELECT tamir_durum_id FROM tamir_durumlari WHERE ad = 'Bekliyor'), 'Cihaz kabul edildi')",
                (tamir_id,))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"tamir kaydi eklenemedi hata: {e}")

    def parca_ekle(self, tamir_id, urun_id, miktar, birim_fiyat):
        if miktar <= 0 or birim_fiyat < 0 or not self._acik_mi(tamir_id):
            return False
        stok = self.db.sorgula("SELECT dbo.fn_stok(?) AS stok", (urun_id,))[0]["stok"]
        if miktar > stok:
            return False
        try:
            guncellenen = self.db.calistir(
                "UPDATE tamir_parcalari SET birim_fiyat = (miktar * birim_fiyat + ? * ?) / (miktar + ?), miktar = miktar + ? "   # ortalama fiyat, eskisi ezilmesin
                
                "WHERE tamir_id = ? AND urun_id = ?",
                (miktar, birim_fiyat, miktar, miktar, tamir_id, urun_id))
            if guncellenen == 0:
                self.db.calistir(
                    "INSERT INTO tamir_parcalari(tamir_id, urun_id, miktar, birim_fiyat) VALUES (?, ?, ?, ?)",
                    (tamir_id, urun_id, miktar, birim_fiyat))
            self.db.calistir(
                "INSERT INTO stok_hareketleri(urun_id, hareket_tur_id, miktar, aciklama, tamir_id) "
                "VALUES (?, (SELECT hareket_tur_id FROM hareket_turleri WHERE kod = 'TAMIR_PARCA'), ?, 'Tamirde kullanildi', ?)",
                (urun_id, miktar, tamir_id))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"parca eklenemedi hata: {e}")

    def _acik_mi(self, tamir_id):
        satirlar=self.db.sorgula(
            "SELECT d.ad AS durum FROM tamir_kayitlari AS t "
            "INNER JOIN tamir_durumlari AS d ON d.tamir_durum_id = t.tamir_durum_id "
            "WHERE t.tamir_id = ?",
            (tamir_id,))
        return bool(satirlar) and satirlar[0]["durum"] not in ("Teslim Edildi","İptal")

    def parca_listele(self, tamir_id):
        return self.db.sorgula(
            "SELECT p.urun_id, u.ad, p.miktar, p.birim_fiyat FROM tamir_parcalari AS p "
            "INNER JOIN urunler AS u ON u.urun_id = p.urun_id WHERE p.tamir_id = ?",
            (tamir_id,))

    def gecmis_listele(self, tamir_id):
        return self.db.sorgula(
            "SELECT d.ad AS durum, g.degisiklik_tarihi, g.aciklama "
            "FROM tamir_durum_gecmisi AS g "
            "INNER JOIN tamir_durumlari AS d ON d.tamir_durum_id = g.tamir_durum_id "
            "WHERE g.tamir_id = ? ORDER BY g.degisiklik_tarihi ASC, g.gecmis_id ASC",
            (tamir_id,))

    def parca_cikar(self, tamir_id, urun_id):
        if not self._acik_mi(tamir_id):
            return False
        try:
            parcalar=self.db.sorgula(
                "SELECT miktar FROM tamir_parcalari WHERE tamir_id = ? AND urun_id = ?",
                (tamir_id, urun_id))
            if not parcalar:
                return False
            self.db.calistir(
                "DELETE FROM tamir_parcalari WHERE tamir_id = ? AND urun_id = ?",
                (tamir_id, urun_id))
            self.db.calistir(
                "INSERT INTO stok_hareketleri(urun_id, hareket_tur_id, miktar, aciklama, tamir_id) "
                "VALUES (?, (SELECT hareket_tur_id FROM hareket_turleri WHERE kod = 'DUZELTME_ARTI'), ?, 'Tamirden parca cikarildi', ?)",
                (urun_id, parcalar[0]["miktar"], tamir_id))
            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"parca cikarilamadi hata: {e}")

    def durum_guncelle(self, tamir_id, yeni_durum):
        kayitlar = self.db.sorgula(
            """SELECT t.tamir_id, c.musteri_id, t.ariza, t.iscilik_ucreti, t.fatura_id,
                    d.ad AS mevcut_durum
               FROM tamir_kayitlari AS t
               INNER JOIN musteri_cihazlari AS c ON c.cihaz_id = t.cihaz_id
               INNER JOIN tamir_durumlari AS d ON d.tamir_durum_id = t.tamir_durum_id
               WHERE t.tamir_id = ?""",
            (tamir_id,))
        if not kayitlar:
            return False
        kayit = kayitlar[0]

        durumlar = self.db.sorgula(
            "SELECT tamir_durum_id FROM tamir_durumlari WHERE ad = ?",
            (yeni_durum,))
        if not durumlar:
            return False
        yeni_durum_id = durumlar[0]["tamir_durum_id"]

        if kayit["mevcut_durum"] in ("Teslim Edildi", "İptal") or kayit["mevcut_durum"] == yeni_durum:
            return False

        try:
            self.db.calistir(
                "UPDATE tamir_kayitlari SET tamir_durum_id = ? WHERE tamir_id = ?",
                (yeni_durum_id, tamir_id))
            self.db.calistir(
                "INSERT INTO tamir_durum_gecmisi(tamir_id, tamir_durum_id, aciklama) VALUES (?, ?, ?)",
                (tamir_id, yeni_durum_id, f"Durum güncellendi: {yeni_durum}"))

            if yeni_durum == "Teslim Edildi":
                self.db.calistir(
                    "UPDATE tamir_kayitlari SET teslim_tarihi = SYSDATETIME() WHERE tamir_id = ?",
                    (tamir_id,))
                if kayit["fatura_id"] is None:
                    parcalar = self.db.sorgula(
                        "SELECT urun_id, miktar, birim_fiyat FROM tamir_parcalari WHERE tamir_id = ?",
                        (tamir_id,))
                    iscilik = float(kayit["iscilik_ucreti"])
                    if iscilik > 0 or parcalar:
                        fatura_no = self.faturaservisi.fatura_no_uret("TMR")
                        fatura_id = self.db.sorgula(
                            "INSERT INTO faturalar(fatura_no, fatura_tur_id, musteri_id) "
                            "OUTPUT INSERTED.fatura_id "
                            "VALUES (?, (SELECT fatura_tur_id FROM fatura_turleri WHERE kod = 'TAMIR'), ?)",
                            (fatura_no, kayit["musteri_id"]))[0]["fatura_id"]
                        if iscilik > 0:
                            aciklama = f"İşçilik - {kayit['ariza']}"[:200]
                            self.db.calistir(
                                "INSERT INTO fatura_satirlari(fatura_id, urun_id, aciklama, miktar, birim_fiyat) "
                                "VALUES (?, NULL, ?, 1, ?)",
                                (fatura_id, aciklama, iscilik))
                        for parca in parcalar:
                            self.db.calistir(
                                "INSERT INTO fatura_satirlari(fatura_id, urun_id, miktar, birim_fiyat) "
                                "VALUES (?, ?, ?, ?)",
                                (fatura_id, parca["urun_id"], parca["miktar"], parca["birim_fiyat"]))
                        self.db.calistir(
                            "UPDATE tamir_kayitlari SET fatura_id = ? WHERE tamir_id = ?",
                            (fatura_id, tamir_id))

            elif yeni_durum == "İptal":
                parcalar = self.db.sorgula(
                    "SELECT urun_id, miktar FROM tamir_parcalari WHERE tamir_id = ?",
                    (tamir_id,))
                for parca in parcalar:
                    self.db.calistir(
                        "INSERT INTO stok_hareketleri(urun_id, hareket_tur_id, miktar, aciklama, tamir_id) "
                        "VALUES (?, (SELECT hareket_tur_id FROM hareket_turleri WHERE kod = 'DUZELTME_ARTI'), ?, ?, ?)",
                        (parca["urun_id"], parca["miktar"], "Tamir iptal edildi - stok iadesi", tamir_id))

            self.db.onayla()
            return True
        except Exception as e:
            self.db.geri_al()
            raise RuntimeError(f"tamir durumu guncellenemedi hata: {e}")

    def durum_listele(self):
        satirlar = self.db.sorgula("SELECT ad FROM tamir_durumlari ORDER BY tamir_durum_id")
        return [s["ad"] for s in satirlar]
