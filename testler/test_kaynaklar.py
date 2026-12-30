import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import kaynaklar as s  # noqa: E402
import kontrol as k  # noqa: E402
from ortak import YanlisSayfa  # noqa: E402
from test_kontrol import AYAR, E, sayfa  # noqa: E402

M = {"no": 42376, "tur": 7, "ad": "Uluslararası Sağlık Turizmi ve Turistin Sağlığı Hakkında Yönetmelik", "konu": "Sağlık turizmi"}
T = {"ad": "Genelgeler", "url": "https://shgm.saglik.gov.tr/TR-9982/genelgeler.html", "tur": "Genelge", "butun_sayfalar": True}


def metin(tarih="31/12/2026", ek=""):
    return f"""<html><body><p>ULUSLARARASI SAĞLIK TURİZMİ VE TURİSTİN SAĞLIĞI HAKKINDA YÖNETMELİK</p>
<p>Amaç</p><p><b>MADDE 1-</b>&nbsp;(1) Amaç cümlesi.</p><p>Kapsam</p><p>MADDE 2- (1) Kapsam cümlesi.</p>
<p>Mevcut sağlık tesisi ve aracı kuruluşların uyumu</p><p>GEÇİCİ MADDE 1- (1) Birinci fıkra.</p>
<p>(3) Sağlık tesisi yükümlülüğü {tarih} tarihine kadar sağlar.</p>{ek}<p>Yürürlük</p><p>MADDE 22- (1) Yürürlük.</p></body></html>"""


def liste(*maddeler, sayfalar=""):
    a = "".join(f'<a href="/TR-{n}/x.html">{b}</a>' for n, b in maddeler)
    return f'<nav><a href="/TR-1/menu.html">Menü</a></nav><main id="main-content"><a href="/?_Dil=1">Anasayfa</a><a href="/TR-53581/m.html">Mevzuat</a><a href="/TR-9982/g.html">Genelgeler</a>{a}{sayfalar}</main><footer><a href="/TR-2/f.html">Alt</a></footer>'


class Mevzuat(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.k = Path(self.d.name)
        self.addCleanup(self.d.cleanup)

    def al(self, m, gun=29):
        kayit, kaydet = s.mevzuat_kontrol(M, self.k, lambda u: m, dt.date(2026, 12, gun))
        if kaydet:
            kaydet()
        return kayit

    def test_eski_yeni(self):
        self.assertIsNone(self.al(metin()))
        self.assertIsNone(self.al(metin()))
        r = self.al(metin("1/7/2028", "<p>(4) (Ek:RG-29/12/2026-33475) Yeni fıkra.</p>"))
        f = r["ozet"]["maddeler"]
        self.assertEqual({x["madde"] for x in f}, {"Geçici Madde 1"})
        self.assertIn("31/12/2026", f[0]["eski"])
        self.assertIn("1/7/2028", f[0]["yeni"])
        self.assertIn("Yeni fıkra", " ".join(x["yeni"] or "" for x in f))
        self.assertIsNone(self.al(metin("1/7/2028", "<p>(4) (Ek:RG-29/12/2026-33475) Yeni fıkra.</p>")))

    def test_madde_basligi_onceki_maddeye_karismaz(self):
        b = s.maddelere_bol(k.metne_cevir(metin()))
        self.assertEqual(b["MADDE 1"], "MADDE 1- (1) Amaç cümlesi.")

    def test_mulga_ve_dipnot(self):
        eski = s.maddelere_bol("Madde 1- Eski kurul oluşturulur.\nGEÇİÇİ MADDE 1- Uyum süresi.\nMadde 2- Yürütme.\n(2)")
        yeni = s.maddelere_bol("Madde 1- (Mülga:RG-30/12/2026-33476)\nGEÇİÇİ MADDE 1- Uyum süresi.\nMadde 2- Yürütme.")
        self.assertIn("GEÇİCİ MADDE 1", eski)
        f = [s.farki_anlat(x, None) for x in s.karsilastir(eski, yeni)]
        self.assertEqual([(x["madde"], x["tur"], x["yeni"]) for x in f], [("Madde 1", "kaldirildi", None)])

    def test_yanlis_sayfa_kaydi_bozmaz(self):
        self.al(metin())
        with self.assertRaises(YanlisSayfa):
            self.al("<body>T.C. CUMHURBAŞKANLIĞI MEVZUAT BİLGİ SİSTEMİ Mevzuat Türü</body>")
        self.assertIsNone(self.al(metin()))


class Bakanlik(unittest.TestCase):
    def al(self, gorulen, siteler, t=T, basliklar=None):
        return s.bakanlik_kontrol(t, gorulen, lambda u: siteler[u], dt.date(2026, 12, 29),
                                  lambda b: k.konulari_bul(b, AYAR), ["sertifikalı eğitim"], basliklar if basliklar is not None else set())

    def test_ilk_sessiz_sonra_yeni(self):
        s1 = 'http://shgm.saglik.gov.tr/TR-9982/genelgeler.html?Sayfa=2'
        site = {T["url"]: liste((10, "2026/2 Genelge"), sayfalar=f'<a href="{s1}">2</a>'),
                T["url"] + "?Sayfa=2": liste((11, "2021/2 Genelge"))}
        yeni, g = self.al(None, site)
        self.assertEqual(yeni, [])
        self.assertIn("TR-11", g)
        self.assertNotIn("TR-1", g)
        site[T["url"] + "?Sayfa=2"] = liste((11, "2021/2 Genelge"), (12, "2026/3 Yoğun Bakım Genelgesi"))
        yeni, g = self.al(g, site)
        self.assertEqual([(y["baslik"], y["konular"]) for y in yeni], [("2026/3 Yoğun Bakım Genelgesi", ["Klinik hizmetler"])])
        self.assertEqual(self.al(g, site)[0], [])

    def test_duyuru_suzgeci_ve_tekrar(self):
        t = {**T, "tur": "Duyuru", "butun_sayfalar": False}
        yeni, _ = self.al(["TR-53581", "TR-9982"], {T["url"]: liste((20, "Mezoterapi Sertifikalı Eğitim Programı"), (21, "Yeni Rehber"), (22, "Zaten Bildirildi"))},
                          t, {"zaten bildirildi"})
        self.assertEqual([y["baslik"] for y in yeni], ["Yeni Rehber"])

    def test_bos_liste_hata(self):
        with self.assertRaises(YanlisSayfa):
            self.al([], {T["url"]: "<html>Ulaşmak istediğiniz sayfa bulunamadı</html>"})


class Birlikte(unittest.TestCase):
    def test_bir_kaynak_bozulunca_digerleri_surer(self):
        with tempfile.TemporaryDirectory() as d:
            site = {f"{k.SITE}/{g}.12.2026": sayfa((f"202612{g}-1.pdf", "Atama Kararı")) for g in range(24, 32)}
            site[T["url"]] = liste((10, "2026/2 Genelge"))

            def oku(u):
                if u not in site:
                    raise OSError("kapalı")
                return site[u]
            giden, g = [], {}
            veri = {"kayitlar": [], "gunler": {"2026-12-28": {"durum": "tamam"}}, "sonKontrol": None}
            izl = {"mevzuat": [M], "bakanlik": [T], "duyuru_haric": []}
            for gun in (29, 30, 31, 31):
                self.assertFalse(k.calistir(dt.datetime(2026, 12, gun, 12, tzinfo=k.ISTANBUL), veri, AYAR, oku,
                                            lambda *a: giden.append(a) or True, izl, g, Path(d)))
            self.assertEqual(veri["kaynaklar"]["Bakanlık: Genelgeler"]["durum"], "tamam")
            self.assertEqual([x[0] for x in giden], ["Bazı kaynaklar okunamıyor"])


if __name__ == "__main__":
    unittest.main()
