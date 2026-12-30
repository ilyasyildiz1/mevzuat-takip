"""Resmî Gazete dışındaki kaynaklar: Mevzuat Bilgi Sistemi ve Sağlık Bakanlığı.

Mevzuat: izlenen yönetmeliklerin güncel metni maddelere bölünüp saklanır;
metin değişince eski ve yeni hâl karşılaştırılır.
Bakanlık: genelge, yönerge vb. listelerine yeni eklenen başlıklar bulunur.
Her iki kaynakta da ilk çalışma sessizdir, yalnızca başlangıç kaydı alınır.
"""
import difflib
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

from aciklama import goster, ozet_cumlesi
from ortak import YanlisSayfa, metne_cevir, sade

MADDE = re.compile(r"^((?:EK |GE[ÇC][İi][CÇ][İi] )?MADDE \d+(?:/[A-ZÇĞİÖŞÜ])?)\s*[-–—]", re.I)
EN_UZUN = 6000


# ---------- Mevzuat Bilgi Sistemi ----------

def bol(metin):
    """({madde adı: metin}, {madde adı: başlık})"""
    maddeler, basliklar, ad, onceki = {}, {}, None, ""
    for satir in metin.split("\n"):
        m = MADDE.match(satir)
        if m:
            ad = re.sub(r"\s+", " ", m.group(1).replace("i", "İ").upper()).replace("GEÇİÇİ", "GEÇİCİ")
            taban, n = ad, 2
            while ad in maddeler:
                ad, n = f"{taban} ({n})", n + 1
            maddeler[ad] = []
            if _baslik_mi(onceki):
                basliklar[ad] = onceki
        if ad:
            maddeler[ad].append(satir)
        onceki = satir
    # Sonraki maddenin başlığı bu maddenin sonuna düşer; onu ayıkla.
    for satirlar in maddeler.values():
        while len(satirlar) > 1 and _baslik_mi(satirlar[-1]):
            satirlar.pop()
    return {a: "\n".join(s) for a, s in maddeler.items()}, basliklar


def _baslik_mi(s):
    return bool(s) and len(s) < 150 and not re.search(r"[.;:,”)]$|^\(|^[a-zçğıöşü]{1,2}\)", s)


def maddelere_bol(metin):
    return bol(metin)[0]


def kopya_oku(dosya):
    """Saklanan metin. Bölme kuralı sonradan değişmiş olabilir, bu yüzden yeniden bölünür."""
    v = json.loads(dosya.read_text("utf-8"))
    return maddelere_bol("\n".join(v["maddeler"].values())), v.get("basliklar")


def _kisalt(satirlar):
    s = "\n".join(satirlar)
    return s if len(s) <= EN_UZUN else s[:EN_UZUN].rsplit(" ", 1)[0] + " …"


def karsilastir(eski, yeni):
    farklar = []
    for ad in list(dict.fromkeys([*yeni, *eski])):
        a, b = eski.get(ad, ""), yeni.get(ad, "")
        if " ".join(a.split()) == " ".join(b.split()):
            continue
        x, y = a.split("\n") if a else [], b.split("\n") if b else []
        for islem, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            # Dipnot numarası gibi içeriksiz farkları gösterme.
            if islem != "equal" and re.search(r"[^\W\d_]{2}", " ".join(x[i1:i2] + y[j1:j2])):
                farklar.append({"madde": ad, "eski": _kisalt(x[i1:i2]), "yeni": _kisalt(y[j1:j2]),
                                "butun": not a or not b})
    return farklar


def farki_anlat(f, baslik):
    if not f["eski"]:
        tur, anlatim = "eklendi", ("Bu madde yeni eklendi. Yönetmelikte önceden böyle bir madde yoktu." if f["butun"]
                                   else "Bu maddeye yeni bir bölüm eklendi. Önceden böyle bir hüküm yoktu.")
    elif re.search(r"\(Mülga:RG", f["yeni"]) and not re.search(r"\(Mülga:RG", f["eski"]) and re.match(MADDE, f["yeni"]):
        return {"madde": goster(f["madde"]), "baslik": baslik, "tur": "kaldirildi", "eski": f["eski"], "yeni": None,
                "anlatim": "Bu madde kaldırıldı, artık geçerli değil."}
    elif not f["yeni"]:
        tur, anlatim = "kaldirildi", ("Bu madde kaldırıldı, artık geçerli değil." if f["butun"]
                                      else "Bu maddenin aşağıdaki bölümü çıkarıldı.")
    else:
        tur, anlatim = "degisti", "Bu maddenin aşağıdaki bölümü değişti."
    return {"madde": goster(f["madde"]), "baslik": baslik, "tur": tur, "anlatim": anlatim,
            "eski": f["eski"] or None, "yeni": f["yeni"] or None}


def mevzuat_kontrol(m, klasor, oku, bugun):
    """Değişiklik varsa (kayıt, kaydet) döndürür; yoksa (None, kaydet)."""
    q = f"MevzuatNo={m['no']}&MevzuatTur={m['tur']}&MevzuatTertip=5"
    metin = metne_cevir(oku(f"https://www.mevzuat.gov.tr/anasayfa/MevzuatFihristDetayIframe?{q}"))
    yeni, basliklar = bol(metin)
    # Yanlış numarada site hata vermez, genel sayfasını gösterir.
    if sade(m["ad"]) not in sade(metin[:1500]) or len(yeni) < 3:
        raise YanlisSayfa(f"{m['ad']}: beklenen metin gelmedi")
    dosya = klasor / f"{m['no']}.json"

    def kaydet():
        dosya.write_text(json.dumps({"ad": m["ad"], "alindi": bugun.isoformat(), "maddeler": yeni, "basliklar": basliklar},
                                    ensure_ascii=False, indent=1) + "\n", "utf-8")
    if not dosya.exists():
        return None, kaydet
    eski, eski_basliklar = kopya_oku(dosya)
    if len(yeni) < len(eski) / 2:
        raise YanlisSayfa(f"{m['ad']}: metin eksik göründü ({len(yeni)}/{len(eski)} madde)")
    farklar = karsilastir(eski, yeni)
    if not farklar:
        return None, kaydet if eski_basliklar is None else None
    maddeler = [farki_anlat(f, basliklar.get(f["madde"]) or (eski_basliklar or {}).get(f["madde"])) for f in farklar[:80]]
    return {
        "id": f"mbs-{m['no']}-{bugun:%Y%m%d}", "tarih": bugun.isoformat(), "kaynak": "Mevzuat Bilgi Sistemi",
        "bolum": "", "baslik": m["ad"], "url": f"https://www.mevzuat.gov.tr/mevzuat?{q}",
        "tur": "Metin güncellendi", "konular": [m["konu"]],
        "ozet": {"cumle": ozet_cumlesi(maddeler), "maddeler": maddeler, "toplam": len(farklar)}, "not": None, "bildirildi": False,
    }, kaydet


# ---------- Sağlık Bakanlığı ----------

class AnaBaglantilar(HTMLParser):
    """<main> içindeki bağlantılar."""

    def __init__(self):
        super().__init__()
        self.icerde, self.sonuc = False, []
        self._href, self._yazi = None, ""

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.icerde = True
        elif tag == "a" and self.icerde:
            self._href, self._yazi = dict(attrs).get("href"), ""

    def handle_data(self, d):
        if self._href:
            self._yazi += d

    def handle_endtag(self, tag):
        if tag == "main":
            self.icerde = False
        elif tag == "a" and self._href:
            y = " ".join(self._yazi.split())
            if y:
                self.sonuc.append((self._href, y))
            self._href = None


def liste_oku(tanim, oku):
    """{kimlik: (başlık, adres)}. Liste boşsa hata verir."""
    sayfa, son, kayitlar = 1, 1, {}
    while sayfa <= son:
        url = tanim["url"] + (f"?Sayfa={sayfa}" if sayfa > 1 else "")
        p = AnaBaglantilar()
        p.feed(oku(url))
        bulunan = 0
        for href, yazi in p.sonuc:
            s = re.search(r"[?&]Sayfa=(\d+)", href)
            if s:
                if tanim["butun_sayfalar"]:
                    son = min(max(son, int(s.group(1))), 15)
                continue
            if "_Dil=" in href or href.startswith(("#", "javascript")):
                continue
            tam = urljoin(tanim["url"], href)
            tr = re.search(r"/TR[-,](\d+)", tam)
            kayitlar.setdefault("TR-" + tr.group(1) if tr else tam.split("?")[0], (yazi, tam))
            bulunan += 1
        # Üst gezinti bağlantıları (en çok 2) tek başına liste sayılmaz.
        if bulunan <= 2:
            raise YanlisSayfa(f"{tanim['ad']}: liste boş geldi")
        sayfa += 1
    return kayitlar


def bakanlik_kontrol(tanim, gorulen, oku, bugun, konu_bul, haric, son_basliklar):
    """(yeni kayıtlar, güncel görülenler). gorulen None ise ilk çalışmadır."""
    liste = liste_oku(tanim, oku)
    if gorulen is None:
        return [], sorted(liste)
    yeni = []
    for kimlik, (baslik, url) in liste.items():
        if kimlik in gorulen or sade(baslik) in son_basliklar:
            continue
        if tanim["tur"] == "Duyuru" and any(sade(h) in sade(baslik) for h in haric):
            continue
        son_basliklar.add(sade(baslik))
        yeni.append({
            "id": "sb-" + re.sub(r"\W+", "-", kimlik)[-60:], "tarih": bugun.isoformat(), "kaynak": "Sağlık Bakanlığı",
            "bolum": tanim["ad"], "baslik": baslik, "url": url, "tur": tanim["tur"],
            "konular": konu_bul(baslik) or ["Bakanlık"], "ozet": None,
            "not": "Tarih, listede ilk görüldüğü gündür.", "bildirildi": False,
        })
    return yeni, sorted(set(gorulen) | set(liste))
