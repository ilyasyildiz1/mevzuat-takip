"""Değişiklik yönetmeliğini madde madde, düz cümlelerle açıklar.

Yalnızca resmî metindeki kalıpları kullanır; yorum üretmez. Tanınmayan bir
değişiklik atlanmaz, resmî cümlesiyle olduğu gibi gösterilir.
Önceki metin, `metinler/` içinde değişiklikten önce alınmış kopya varsa eklenir.
"""
import re

SIRA = r"(?:\s*(?:inci|ıncı|uncu|üncü|nci|ncı|ncu|ncü))?"
NO = r"\d+(?:/[A-ZÇĞİÖŞÜ])?"
BASKA = r"(?i:madde)\s+(" + NO + r")\s*[-–—]"
EN_UZUN = 6000


def _kisalt(s):
    return s if len(s) <= EN_UZUN else s[:EN_UZUN].rsplit(" ", 1)[0] + " … (devamı resmî metinde)"


def _derinlik(s):
    return s.count("“") - s.count("”")


def degistiren_maddeler(metin):
    """[(başlık cümlesi, [tırnaklı bloklar])]; alıntı içindeki MADDE'ler karışmaz."""
    gruplar, sira, derin = [], 0, 0
    for satir in metin.split("\n"):
        m = re.match(r"MADDE (\d+)\s*[-–—]\s*(.*)", satir)
        if m and int(m[1]) == sira + 1 and derin <= 0:
            sira, derin = sira + 1, 0
            gruplar.append([m[2], []])
            derin += _derinlik(m[2])
        elif gruplar and not re.match(r"Ek(?:i|leri) için tıklayınız", satir):
            gruplar[-1][1].append(satir)
            derin += _derinlik(satir)
    sonuc = []
    for bas, govde in gruplar:
        bloklar, biriken, d = [], [], 0
        for satir in govde:
            biriken.append(satir)
            d += _derinlik(satir)
            if d <= 0:
                bloklar.append("\n".join(biriken))
                biriken, d = [], 0
        if biriken:
            bloklar.append("\n".join(biriken))
        sonuc.append((bas, [re.sub(r"^“|”$", "", b.strip()) for b in bloklar]))
    return sonuc


def _madde_adlari(s):
    """Cümlede geçen hedef maddeler: ['MADDE 42/B', 'MADDE 42/C']"""
    m = re.search(r"((?:geçici |ek )?)((?:" + NO + SIRA + r"(?:\s*,\s*|\s+ve\s+|\s+ilâ\s+|\s+))+)madde", s, re.I)
    if not m:
        return []
    on = m[1].strip().replace("i", "İ").upper()
    return [f"{on} MADDE {n}".strip() for n in re.findall(NO, m[2])]


def goster(ad):
    if not ad:
        return "Genel"
    return ad.replace("GEÇİCİ MADDE", "Geçici Madde").replace("EK MADDE", "Ek Madde").replace("MADDE", "Madde")


def _yer(s):
    """'5 inci maddesinin üçüncü fıkrasının (b) bendi' -> 'üçüncü fıkrasının (b) bendi'"""
    s = re.sub(r"^.*?Resm[îi] Gazete[’'](?:de|nin)[^“”]*?yayımlanan ", "", s)
    s = re.sub(r"^[^“”]*?\bmadde(?:sinin|sinde|sine|lerinin|si)\s*", "", s)
    # Aynı cümledeki önceki değişikliğin kalıntısını at, yalnızca yeri bırak.
    s = re.sub(r"^.*(?:değiştirilmiş|eklenmiş|kaldırılmış|şeklinde|şekilde)\b", "", s)
    s = re.sub(r"^[\s,]*(?:ve|ile|ise)?[\s,]*", "", s)
    s = re.sub(r"^aynı (?:madde|fıkra|bend|bent)(?:nin|nın|in|de|da|te|ye|ya|e)?\s*", "", s)
    s = re.sub(r"\s*\b(?:yer alan|ise)$", "", s.strip(" ,"))
    return re.sub(r"n([ae])$", r"nd\1", s)


def _ibareler(cumle):
    """(yer, eski, yeni) üçlüleri. yeni None ise ibare kaldırılmıştır."""
    sonuc, son, onceki_yer = [], 0, ""
    kalip = re.compile(r"((?:“[^“”]+”(?:, | ve )?)+) ibare(?:si|leri)(?: ise)? yürürlükten kaldırılmış(?:tır)?"
                       r"|“([^“”]+)” ibare(?:si|leri)(?: ise)? “([^“”]*)” (?:şeklinde|olarak)"
                       r"|“([^“”]+)” ibare(?:sinden|lerinden) sonra gelmek üzere “([^“”]+)” ibare(?:si|leri)")
    for m in kalip.finditer(cumle):
        yer = _yer(cumle[son:m.start()]) or onceki_yer
        if m[1]:
            sonuc += [(yer, x, None) for x in re.findall(r"“([^“”]+)”", m[1])]
        else:
            sonuc.append((yer, m[2], m[3]) if m[2] else (yer, m[4], f"{m[4]} {m[5]}"))
        son, onceki_yer = m.end(), yer
    return sonuc


SIRALAR = ["birinci", "ikinci", "üçüncü", "dördüncü", "beşinci", "altıncı", "yedinci", "sekizinci", "dokuzuncu", "onuncu"]


def _fikra(eski_madde, yer):
    """'üçüncü fıkrası' için eski metindeki (3) numaralı fıkra; bulunamazsa None."""
    m = re.fullmatch(r"(\w+) fıkrası", yer)
    if not (eski_madde and m and m[1] in SIRALAR):
        return None
    n = SIRALAR.index(m[1]) + 1
    x = re.search(rf"(?:^|[-–—]\s*)(\({n}\).*?)(?=\n\({n + 1}\)|\Z)", eski_madde, re.S | re.M)
    return x and x[1]


def _paragraf(eski_madde, ibare):
    """İbareyi içeren tek paragraf; belirsizse None."""
    if not eski_madde:
        return None
    p = [x for x in eski_madde.split("\n") if ibare in x]
    return p[0] if len(p) == 1 and p[0].count(ibare) == 1 else None


def _yeni_maddeler(blok):
    """Eklenen blok tam maddelerden oluşuyorsa [(ad, başlık, metin)]"""
    satirlar, sonuc = blok.split("\n"), []
    for i, s in enumerate(satirlar):
        m = re.match(r"“?((?:geçi[cç]i |ek )?)" + BASKA, s, re.I)
        if m:
            onceki = satirlar[i - 1] if i else ""
            baslik = onceki if onceki and len(onceki) < 150 and not re.search(r"[.;:,]$", onceki) else None
            if sonuc and baslik:
                sonuc[-1][2].pop()
            on = "GEÇİCİ " if m[1].lower().startswith("geç") else "EK " if m[1] else ""
            sonuc.append([on + "MADDE " + m[2].upper(), baslik, []])
        if sonuc:
            sonuc[-1][2].append(s)
    return [(a, b, "\n".join(c)) for a, b, c in sonuc]


def acikla(metin, eski=None, basliklar=None):
    """[{madde, baslik, tur, anlatim, eski, yeni}]

    eski: değişiklikten önceki {madde adı: metin}; bilinmiyorsa None.
    tur: ifade, degisti, eklendi, kaldirildi, diger
    """
    sonuc, basliklar = [], basliklar or {}

    def ekle(ad, tur, anlatim, onceki=None, yeni=None, baslik=None):
        sonuc.append({"madde": goster(ad), "baslik": baslik or basliklar.get(ad), "tur": tur, "anlatim": anlatim,
                      "eski": _kisalt(onceki) if onceki else None, "yeni": _kisalt(yeni) if yeni else None})

    for cumle, bloklar in degistiren_maddeler(metin):
        if re.search(r"yürürlüğe girer\.?$|hükümlerini .*yürütür\.?$", cumle) and not bloklar:
            continue
        adlar = _madde_adlari(cumle)
        ad = adlar[0] if adlar else None
        once = (eski or {}).get(ad)
        bulundu = eksik = False

        for yer, a, b in _ibareler(cumle):
            if "“" in yer or not ad:   # yeri güvenle ayrılamadı: resmî cümle gösterilecek
                eksik = True
                continue
            bulundu = True
            nerede = f"Bu maddenin {yer}" if yer else "Bu maddede"
            if not re.search(r"(?:nda|nde|da|de|ında|inde)$", nerede):
                nerede += " içinde"
            p = _paragraf(once, a)
            if b is None:
                ekle(ad, "ifade", f"{nerede} “{a}” yazıyordu. Bu ifade çıkarıldı.", p, p and " ".join(p.replace(a, "").split()))
            else:
                ekle(ad, "ifade", f"{nerede} “{a}” yazıyordu. Artık “{b}” yazıyor.", p, p and p.replace(a, b))

        # Tırnaklı blokla verilen değişiklik ve eklemeler
        govde = re.sub(r"“[^“”]*”", "“”", cumle)
        degisen = re.search(r"([^“”]*?)aşağıdaki şekilde (?:değiştiril|ve )", govde)
        eklenen = re.search(r"aşağıdaki (?:[^“”]{0,40}?)eklen", govde)
        if bloklar and (degisen or eklenen):
            bulundu = True
            tam = _yeni_maddeler("\n".join(bloklar))
            if eklenen and not degisen:
                if tam:
                    for yad, baslik, m in tam:
                        ekle(yad, "eklendi", "Bu madde yeni eklendi. Yönetmelikte önceden böyle bir madde yoktu.", None, m, baslik)
                else:
                    ne = re.search(r"aşağıdaki ([a-zçğıöşü]+)", govde)
                    tekil = {"fıkra": "yeni bir fıkra", "fıkralar": "yeni fıkralar", "bent": "yeni bir bent", "bentler": "yeni bentler",
                             "cümle": "yeni bir cümle", "cümleler": "yeni cümleler"}.get(ne and ne[1], "yeni bir bölüm")
                    ekle(ad, "eklendi", f"Bu maddeye {tekil} eklendi. Önceden böyle bir hüküm yoktu.", None, "\n".join(bloklar))
            else:
                yer = _yer(degisen[1])
                butun = not re.search(r"fıkra|ben[td]|cümle|başlı", yer)
                onceki = once
                if butun:
                    anlatim = "Bu madde baştan yazıldı."
                else:
                    anlatim = f"Bu maddenin {yer} yeniden yazıldı."
                    fikra = _fikra(once, yer)
                    if once and not fikra:
                        anlatim += " Önceki metin olarak maddenin tamamı gösteriliyor."
                    onceki = fikra or once
                if eklenen:
                    anlatim += " Ayrıca maddeye yeni hüküm eklendi."
                ekle(ad, "degisti", anlatim, onceki, "\n".join(bloklar))

        # Bütünüyle kaldırılanlar
        k = re.search(r"([^“”]*?)yürürlükten kaldırıl", govde)
        if k and ad and not re.search(r"ibare(?:si|leri)\s*$", k[1]):
            bulundu = True
            yer = _yer(k[1])
            if "ibare" in yer:
                eksik = True
            elif re.search(r"fıkra|ben[td]|cümle|satır|bölüm", yer):
                ekle(ad, "kaldirildi", f"Bu maddenin {yer} kaldırıldı." +
                     (" Önceki metin olarak maddenin tamamı gösteriliyor." if once else ""), once)
            else:
                for x in _madde_adlari(k[1]) or adlar:
                    ekle(x, "kaldirildi", "Bu madde kaldırıldı, artık geçerli değil.", (eski or {}).get(x))

        if not bulundu or eksik:
            ekle(ad, "diger", re.sub(r"^[\d/]+ tarihli ve \d+ sayılı Resm[îi] Gazete[’']de yayımlanan ", "", cumle), None,
                 None if bulundu else "\n".join(bloklar) or None)
    return sonuc


def ozet_cumlesi(maddeler):
    """'2 maddede ifade değişti, 1 madde yeniden yazıldı, 8 yeni hüküm eklendi.'"""
    def say(t):
        return len({m["madde"] for m in maddeler if m["tur"] == t})
    p = []
    for t, ad in (("ifade", "maddede ifade değişti"), ("degisti", "madde yeniden yazıldı"),
                  ("kaldirildi", "hüküm kaldırıldı"), ("diger", "başka değişiklik yapıldı")):
        if say(t):
            p.append(f"{say(t)} {ad}")
    n = sum(m["tur"] == "eklendi" for m in maddeler)
    if n:
        p.insert(min(2, len(p)), f"{n} yeni hüküm eklendi")
    return ", ".join(p) + "." if p else ""
