import sys
import traceback
from PyQt6.QtWidgets import QApplication, QMessageBox
from ui.ana_pencere import AnaPencere
from core.veritabani import Veritabani
from core.ayarlar import AyarServisi
from ui.tema import tema_uygula, pencereyi_susle
import os
from dotenv import load_dotenv

def hata_yakala(tur, hata, iz):
    traceback.print_exception(tur, hata, iz)
    QMessageBox.critical(None, "Hata", str(hata))


def main():
    if "--test" in sys.argv:              # python main.py --test
        from core.guvenlik_testi import GuvenlikTestServisi
        sys.exit(0 if GuvenlikTestServisi().calistir() else 1)
    app = QApplication(sys.argv)
    sys.excepthook = hata_yakala          # beklenmeyen hatada uygulama kapanmasin
    try:
        AyarServisi().env_hazirla()       # .env yoksa bilgisayara gore olusturuyor
        load_dotenv()
        db=Veritabani(os.getenv("DB_BAGLANTI"))
        db.baglan()
    except Exception as e:
        QMessageBox.critical(None, "Hata", str(e))
        sys.exit(1)
    tema_uygula(app)
    pencere = AnaPencere(db)
    pencereyi_susle(pencere)
    pencere.showMaximized()  # buyuk acilir; tasinip boyutlandirilabilir
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

