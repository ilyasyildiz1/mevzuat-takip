"""Kalıplar 30/12/2026 Hasta Hakları ve 22-29/12/2026 değişiklik metinlerinden kısaltılmıştır."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import kontrol as k  # noqa: E402
from aciklama import acikla, ozet_cumlesi  # noqa: E402

METIN = """MADDE 1- 1/8/1998 tarihli ve 23420 sayılı Resmî Gazete’de yayımlanan Hasta Hakları Yönetmeliğinin 42/A maddesinin birinci fıkrasının (f) bendinde yer alan “hasta hakları birimine” ibaresi “iletişim birimine” şeklinde değiştirilmiştir.
MADDE 2- Aynı Yönetmeliğin 42/B ve 42/C maddeleri yürürlükten kaldırılmıştır.
MADDE 3- Aynı Yönetmeliğe 42/C maddesinden sonra gelmek üzere aşağıdaki maddeler eklenmiştir.
“Başvuru esasları
Madde 42/Ç- Başvurular birime yapılır.
Birim
Madde 42/D- Birim oluşturulur.
a) Görev.”
MADDE 4- Aynı Yönetmeliğin 43 üncü maddesi aşağıdaki şekilde değiştirilmiştir.
“Madde 43- Yeni hüküm.”
MADDE 5- Aynı Yönetmeliğin 7 nci maddesinin ikinci fıkrası aşağıdaki şekilde ve aynı maddenin dördüncü fıkrasında yer alan “Portala” ibaresi “EKİP üzerinden” şeklinde değiştirilmiştir.
“(2) Yeni ikinci fıkra.”
MADDE 6- Aynı Yönetmeliğin 8 inci maddesinin (b) bendine “sözleşme yapmak” ibaresinden sonra gelmek üzere “veya belge vermek” ibaresi eklenmiştir.
MADDE 7- Aynı Yönetmeliğin 9 uncu maddesinin birinci fıkrasında yer alan “x” ve “y” ibareleri yürürlükten kaldırılmıştır.
MADDE 8- Aynı Yönetmeliğin Ek-1’i ekteki şekilde değiştirilmiştir.
MADDE 9- Bu Yönetmelik yayımı tarihinde yürürlüğe girer.
MADDE 10- Bu Yönetmelik hükümlerini Sağlık Bakanı yürütür.
Ekleri için tıklayınız."""
ESKI = {"MADDE 42/A": "Madde 42/A- Giriş:\nf) Sorun olursa hasta hakları birimine başvurur.", "MADDE 42/B": "Madde 42/B- Eski kurul.",
        "MADDE 43": "Madde 43- Eski hüküm.", "MADDE 7": "MADDE 7- (1) Bir.\n(2) Eski iki.\na) Bent.\n(3) Üç."}


class Aciklama(unittest.TestCase):
    def setUp(self):
        self.r = acikla(METIN, ESKI)

    def bul(self, madde, tur):
        return [x for x in self.r if (x["madde"], x["tur"]) == (madde, tur)]

    def test_ifade_cumlenin_tamamiyla(self):
        x, = self.bul("Madde 42/A", "ifade")
        self.assertEqual(x["anlatim"], "Bu maddenin birinci fıkrasının (f) bendinde “hasta hakları birimine” yazıyordu. Artık “iletişim birimine” yazıyor.")
        self.assertEqual((x["eski"], x["yeni"]), ("f) Sorun olursa hasta hakları birimine başvurur.", "f) Sorun olursa iletişim birimine başvurur."))

    def test_kaldirilan_ve_yeni_maddeler(self):
        self.assertEqual(self.bul("Madde 42/B", "kaldirildi")[0]["eski"], "Madde 42/B- Eski kurul.")
        self.assertIsNone(self.bul("Madde 42/C", "kaldirildi")[0]["eski"])
        a, b = self.bul("Madde 42/Ç", "eklendi")[0], self.bul("Madde 42/D", "eklendi")[0]
        self.assertEqual((a["baslik"], a["yeni"]), ("Başvuru esasları", "Madde 42/Ç- Başvurular birime yapılır."))
        self.assertEqual((b["baslik"], b["yeni"]), ("Birim", "Madde 42/D- Birim oluşturulur.\na) Görev."))

    def test_yeniden_yazilan(self):
        x, = self.bul("Madde 43", "degisti")
        self.assertEqual((x["eski"], x["yeni"]), ("Madde 43- Eski hüküm.", "Madde 43- Yeni hüküm."))
        x, = self.bul("Madde 7", "degisti")
        self.assertEqual((x["eski"], x["yeni"]), ("(2) Eski iki.\na) Bent.", "(2) Yeni ikinci fıkra."))
        self.assertIn("dördüncü fıkrasında “Portala”", self.bul("Madde 7", "ifade")[0]["anlatim"])

    def test_ekleme_cikarma_ve_taninmayan(self):
        self.assertIn("(b) bendinde “sözleşme yapmak” yazıyordu. Artık “sözleşme yapmak veya belge vermek”", self.bul("Madde 8", "ifade")[0]["anlatim"])
        self.assertEqual(len(self.bul("Madde 9", "ifade")), 2)
        self.assertEqual([x["anlatim"] for x in self.r if x["tur"] == "diger"], ["Aynı Yönetmeliğin Ek-1’i ekteki şekilde değiştirilmiştir."])
        self.assertIn("yeni hüküm eklendi", ozet_cumlesi(self.r))

    def test_degisikligi_iceren_kopya_eski_sayilmaz(self):
        izl = {"mevzuat": [{"no": 1, "ad": "Hasta Hakları Yönetmeliği"}]}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "1.json"
            for ek, beklenen in (("", True), (" (Değişik:RG-30/12/2026-33476)", False)):
                f.write_text(json.dumps({"maddeler": {"MADDE 43": "Madde 43- Eski." + ek}}), "utf-8")
                m, _ = k.onceki_metin("Hasta Hakları Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik", dt.date(2026, 12, 30), izl, Path(d))
                self.assertEqual(m is not None, beklenen)


if __name__ == "__main__":
    unittest.main()
