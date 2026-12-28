import shutil
import pyodbc
from pathlib import Path
from dotenv import dotenv_values

class AyarServisi:
    def __init__(self, klasor=None):
        self.klasor=Path(klasor) if klasor else Path(__file__).resolve().parent.parent
        self.env=self.klasor/".env"
        self.veritabani="tamir_dukkani"

    def env_hazirla(self):
        eski=None
        if self.env.exists():
            eski=dotenv_values(self.env,encoding="utf-8-sig").get("DB_BAGLANTI")
        if eski and self._baglanabiliyor_mu(eski):      # calisiyorsa dokunma
            return eski

        if eski and not self._yerel_mi(eski):           # uzak sunucuyu sessizce degistirmiyoruz
            raise RuntimeError("uzak sunucuya baglanilamadi, .env dosyasini ve agi kontrol et")

        surucu=self._surucu_bul()
        sunucular=self._sunucu_listele()
        for sunucu in sunucular:
            baglanti_metni=self._baglanti_metni_uret(surucu,sunucu,self.veritabani)
            if self._baglanabiliyor_mu(baglanti_metni):
                self._env_yaz(baglanti_metni)
                return baglanti_metni

        for sunucu in sunucular:                        # sunucu var mi diye master ile bakiyoruz
            if self._baglanabiliyor_mu(self._baglanti_metni_uret(surucu,sunucu,"master")):
                raise RuntimeError(f"{sunucu} bulundu ama {self.veritabani} yok, db/ scriptlerini sirayla calistir")
        raise RuntimeError("sql server bulunamadi, servis calisiyor mu bak")

    def _yerel_mi(self, baglanti_metni):
        for parca in baglanti_metni.split(";"):
            ad,_,deger=parca.partition("=")
            if ad.strip().lower()=="server":
                sunucu=deger.strip().lower().split("\\")[0].split(",")[0]
                return sunucu in ("localhost",".","(local)","127.0.0.1")
        return True                                     # server yazmiyorsa bozuk metin, yenisini uretebiliriz

    def _surucu_bul(self):
        kurulu=pyodbc.drivers()
        for surucu in ["ODBC Driver 18 for SQL Server","ODBC Driver 17 for SQL Server"]:
            if surucu in kurulu:
                return surucu
        raise RuntimeError("odbc driver 17 veya 18 kurulu degil")

    def _sunucu_listele(self):
        sunucular=["localhost","localhost\\SQLEXPRESS"]
        try:
            import winreg                               # sadece windowsta var
            anahtar=winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL",0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY)
            for i in range(winreg.QueryInfoKey(anahtar)[1]):
                ad=winreg.EnumValue(anahtar,i)[0]
                sunucu="localhost" if ad=="MSSQLSERVER" else f"localhost\\{ad}"
                if sunucu not in sunucular:
                    sunucular.append(sunucu)
        except (ImportError,OSError):
            pass                                        # bulamazsa ustteki ikisini dener
        return sunucular

    def _baglanti_metni_uret(self, surucu, sunucu, veritabani):
        # --veritabani korumasi: sifre yazmiyoruz, windows hesabiyla giriyor
        metin=f"DRIVER={{{surucu}}};SERVER={sunucu};DATABASE={veritabani};Trusted_Connection=yes;"
        if "18" in surucu:                              # 18 sertifika istiyor, kendi pc oldugu icin guveniyoruz
            metin+="Encrypt=yes;TrustServerCertificate=yes;"
        return metin

    def _baglanabiliyor_mu(self, baglanti_metni):
        try:
            pyodbc.connect(baglanti_metni,timeout=3).close()
            return True
        except pyodbc.Error:
            return False

    def _env_yaz(self, baglanti_metni):
        try:
            satirlar=[]
            if self.env.exists():
                shutil.copy(self.env,self.klasor/".env.yedek")     # eskisi kaybolmasin
                satirlar=self.env.read_text(encoding="utf-8-sig").splitlines()
            satirlar=[s for s in satirlar if not s.strip().startswith("DB_BAGLANTI")]
            satirlar.append(f"DB_BAGLANTI={baglanti_metni}")
            self.env.write_text("\n".join(satirlar)+"\n",encoding="utf-8")
        except OSError as e:
            raise RuntimeError(f".env yazilamadi hata: {e}")
