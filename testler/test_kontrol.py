import datetime as dt
import json
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import kontrol as k  # noqa: E402

AYAR = json.loads((KOK / "konular.json").read_text("utf-8"))
GUN = dt.date(2026, 12, 29)
E = "https://www.resmigazete.gov.tr/eskiler/2026/12/"


def sayfa(*maddeler, ek=""):
    s = '<div class="card-title html-title"> YÜRÜTME VE İDARE BÖLÜMÜ </div><div class="html-subtitle"> YÖNETMELİKLER </div>'
    for ad, b in maddeler:
        s += f'<div class="fihrist-item mb-1"><a href="{E}{ad}" data-modal="True">–– {b}</a></div>'
    return s + ek


DENETIM = ("20261229-2.htm", "Sağlık Hizmetlerinin Denetimine İlişkin Usul ve Esaslar Hakkında Yönetmelik")
TURIZM = ("20261229-3.htm", "Uluslararası Sağlık Turizmi ve Turistin Sağlığı Hakkında Yönetmelikte Değişiklik Yapılmasına Dair Yönetmelik")
ICRA = ("20261229-1.htm", "İcra ve İflâs Kanunu Uyarınca Elektronik Ortamda Yapılacak Satışların Usulü Hakkında Yönetmelikte Değişiklik Yapılmasına Dair Yönetmelik")
M_TURIZM = """<p>Sağlık Bakanlığından:</p><p>MADDE 1- Aynı Yönetmeliğin geçici 1 inci maddesinin üçüncü fıkrasında yer alan “31/12/2026” ibaresi “1/7/2028” şeklinde değiştirilmiş ve aynı maddeye aşağıdaki fıkralar eklenmiştir.</p><p>MADDE 2- Bu Yönetmelik yayımı tarihinde yürürlüğe girer.</p><p>MADDE 3- Bu Yönetmelik hükümlerini Sağlık Bakanı yürütür.</p>"""
M_DENETIM = """<p>Sağlık Bakanlığından:</p><p>MADDE 40- (1) 17/11/2023 tarihli ve 32372 sayılı Resmî Gazete’de yayımlanan Özel Sağlık Tesislerinin Denetimi Hakkında Yönetmelik yürürlükten kaldırılmıştır.</p><p>MADDE 41- (1) Bu Yönetmelik 1/1/2027 tarihinde yürürlüğe girer.</p><p>MADDE 42- (1) Yürütme</p>"""


class Suzme(unittest.TestCase):
    """Aralık 2026 Resmî Gazete'sinden gerçek başlıklar."""

    def test_ilgili(self):
        for b in [DENETIM[1], TURIZM[1],
                  "Yataklı Tedavi Kurumları İşletme Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik (Karar Sayısı: 12147)",
                  "Beşeri Tıbbi Ürünlerin Fiyatlandırılması Hakkında Tebliğde Değişiklik Yapılmasına Dair Tebliğ",
                  "Sosyal Güvenlik Kurumu Sağlık Uygulama Tebliğinde Değişiklik Yapılmasına Dair Tebliğ",
                  "Sağlık Hizmetleri Fiyatlandırma Komisyonu Kararı",
                  "IV. Ulusal İş Sağlığı ve Güvenliği Politika Belgesi (2027-2031) ile İlgili 2026/17 Sayılı Cumhurbaşkanlığı Genelgesi",
                  "ÖZEL HASTANELER YÖNETMELİĞİ"]:
            self.assertTrue(k.konulari_bul(b, AYAR), b)

    def test_ilgisiz(self):
        for b in [ICRA[1], "2027 Yılı Arabuluculuk Asgari Ücret Tarifesi",
                  "Karadeniz Teknik Üniversitesi Medikal Cihaz Tasarım ve Üretim Uygulama ve Araştırma Merkezi Yönetmeliği",
                  "Düzce Üniversitesi Süs ve Tıbbi Bitkiler Üretim Uygulama ve Araştırma Merkezi Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik",
                  "Ankara İli, Kızılcahamam İlçesinde Bulunan Bazı Alanların Türkiye Sağlık Vadisi Endüstri Bölgesi Olarak İlan Edilmesi Hakkında Karar",
                  "Gemilerden Atık Alınması ve Atıkların Kontrolü Yönetmeliği Uyarınca Atık Alım Hizmetleri Kapsamında Uygulanacak Ücretler ve Esaslar Hakkında Tebliğ",
                  "Sperma Üretimine Dair Tebliğ (No: 2026/4)"]:
            self.assertFalse(k.konulari_bul(b, AYAR), b)


class Ozet(unittest.TestCase):
    def test_degisen_tarih(self):
        o = k.ozetle(k.metne_cevir(M_TURIZM), TURIZM[1])
        self.assertEqual([(m["madde"], m["tur"]) for m in o["maddeler"]], [("Geçici Madde 1", "ifade")])
        self.assertEqual(o["maddeler"][0]["anlatim"], "Bu maddenin üçüncü fıkrasında “31/12/2026” yazıyordu. Artık “1/7/2028” yazıyor.")
        self.assertEqual(o["yururluk"], "Bu Yönetmelik yayımı tarihinde yürürlüğe girer.")

    def test_kaldirilan(self):
        o = k.ozetle(k.metne_cevir(M_DENETIM), DENETIM[1])
        self.assertEqual(o["kaldirilan"], ["Özel Sağlık Tesislerinin Denetimi Hakkında Yönetmelik"])
        self.assertEqual(o["yururluk"], "Bu Yönetmelik 1/1/2027 tarihinde yürürlüğe girer.")


class Akis(unittest.TestCase):
    def setUp(self):
        self.giden = []
        self.veri = {"kayitlar": [], "gunler": {"2026-12-28": {"durum": "tamam"}}, "sonKontrol": None}
        self.site = {
            k.SITE + "/29.12.2026": sayfa(ICRA, DENETIM, TURIZM),
            E + ICRA[0]: "<p>Adalet Bakanlığından:</p>", E + DENETIM[0]: M_DENETIM, E + TURIZM[0]: M_TURIZM}
        for g in ("26", "27", "28"):
            self.site[f"{k.SITE}/{g}.12.2026"] = sayfa((f"202612{g}-1.pdf", "Atama Kararı"))

    def oku(self, u):
        if u not in self.site:
            raise OSError("erişilemedi " + u)
        return self.site[u]

    def gonder(self, *a):
        self.giden.append(a)
        return True

    def cal(self, saat=12, gun=GUN):
        return k.calistir(dt.datetime(gun.year, gun.month, gun.day, saat, tzinfo=k.ISTANBUL),
                          self.veri, AYAR, self.oku, self.gonder)

    def test_iki_bildirim_ve_tekrar_yok(self):
        self.assertTrue(self.cal())
        self.assertEqual(len(self.giden), 2)
        self.assertTrue(any("1/7/2028" in m for _, m, _ in self.giden))
        self.cal()
        self.assertEqual(len(self.giden), 2)

    def test_gonderilemeyen_yeniden_denenir(self):
        self.gonder = lambda *a: False
        self.cal()
        self.assertFalse(any(x["bildirildi"] for x in self.veri["kayitlar"]))

    def test_yayimlanmamis_gun_son_sayiyi_gosterir(self):
        """Site bugünün yerine dünkü sayıyı verirse 'değişiklik yok' denmemeli."""
        self.site[k.SITE + "/29.12.2026"] = self.site[k.SITE + "/28.12.2026"]
        self.cal(saat=7)
        self.assertEqual(self.veri["gunler"]["2026-12-29"]["durum"], "yayımlanmadı")
        self.assertEqual(self.giden, [])
        self.cal(saat=12)
        self.cal(saat=20)
        self.assertEqual([g[0] for g in self.giden], ["Bugün kontrol edilemedi"])

    def test_erisim_hatasi(self):
        del self.site[k.SITE + "/29.12.2026"]
        self.assertFalse(self.cal())
        self.assertEqual(self.veri["gunler"]["2026-12-29"]["durum"], "hata")
        self.assertEqual([g[0] for g in self.giden], ["Bugün kontrol edilemedi"])

    def test_bozuk_sayfa(self):
        self.site[k.SITE + "/29.12.2026"] = "<html>Bakım çalışması</html>"
        self.assertFalse(self.cal())

    def test_baslikta_saglik_yoksa_kurumdan_yakalar(self):
        self.site[E + ICRA[0]] = "<p>Sağlık Bakanlığından:</p>"
        self.cal()
        self.assertIn("Diğer sağlık", [x["konular"][0] for x in self.veri["kayitlar"]])

    def test_mukerrer_ertesi_gun(self):
        self.cal()
        m = k.SITE + "/fihrist?tarih=2026-12-29&mukerrer=1"
        self.site[k.SITE + "/29.12.2026"] = sayfa(ICRA, DENETIM, TURIZM, ek='<div class="fihrist-item mb-1"><a href="/fihrist?tarih=2026-12-29&mukerrer=1">mükerrer</a></div>')
        self.site[m] = sayfa(("20261229M1-1.htm", "Özel Hastaneler Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik"))
        self.site[E + "20261229M1-1.htm"] = M_TURIZM
        self.site[k.SITE + "/30.12.2026"] = sayfa(("20261230-1.pdf", "Atama Kararı"))
        self.cal(gun=dt.date(2026, 12, 30))
        self.assertEqual(len(self.giden), 3)


if __name__ == "__main__":
    unittest.main()
