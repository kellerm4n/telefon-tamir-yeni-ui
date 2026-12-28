from core.veritabani import Veritabani
class FaturaServisi:
    def __init__(self,db:Veritabani):
          self.db=db
    def fatura_no_uret(self, on_ek):
            sql="select MAX(TRY_CAST(SUBSTRING(fatura_no,?,20) AS INT)) as sayi from faturalar WHERE fatura_no LIKE ?"   # sayi olarak bakiyor
            sayi=self.db.sorgula(sql,(len(on_ek)+2,f"{on_ek}-%"))[0]["sayi"] or 0
            return f"{on_ek}-{sayi+1:04d}"
