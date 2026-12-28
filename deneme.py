import os
from dotenv import load_dotenv
from core.veritabani import Veritabani
load_dotenv()
db=Veritabani(os.getenv("DB_BAGLANTI"))
db.baglan()
print(db.sorgula("select * from musteriler"))
db.kapat()