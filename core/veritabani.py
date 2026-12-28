import pyodbc

class Veritabani:
    def __init__(self, baglanti_metni):
        self.baglanti_metni = baglanti_metni
        self.baglanti = None

    def baglan(self):
        try:
            self.baglanti=pyodbc.connect(self.baglanti_metni)
            self.cursor=self.baglanti.cursor()
            return True
        except pyodbc.Error as hata:
            raise ConnectionError(f"veritabanına bağlanılamadı hata:{hata}")

    def kapat(self):
        if self.baglanti is None:
            return True
        self.baglanti.close()
        self.baglanti=None

    # --veritabani korumasi: sql ve degerler ayri gidiyor, degerleri ? yerine pyodbc koyuyor
    # sql metnine f-string veya + ile kullanici degeri eklemiyoruz
    def sorgula(self, sql, parametreler=()):
        kayit=[]
        if parametreler==None:
            self.cursor.execute(sql)
        else:
            self.cursor.execute(sql,parametreler)
        satirlar=self.cursor.fetchall()
        sutunlar=[sutun[0]for sutun in self.cursor.description]
        for satir in satirlar:
            kayit.append(dict(zip(sutunlar,satir)))
        return kayit


    def calistir(self, sql, parametreler=()):
        calis=self.cursor.execute(sql,parametreler)
        return self.cursor.rowcount

    def onayla(self):
        self.cursor.commit()

    def geri_al(self):
        self.cursor.rollback()
