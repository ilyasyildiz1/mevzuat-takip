#!/usr/bin/env python3
"""Resmî Gazete, Mevzuat Bilgi Sistemi ve Sağlık Bakanlığı sayfalarını kontrol eder;
yeni kayıtları docs/veri.json'a yazar ve ntfy ile telefona bildirir. Yalnızca Python standart kütüphanesi kullanır.

  python3 kontrol.py             bugünü ve önceki 3 günü kontrol et
  python3 kontrol.py --deneme    yalnızca deneme bildirimi gönder
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse
from zoneinfo import ZoneInfo

import kaynaklar
from aciklama import acikla, ozet_cumlesi
from ortak import YanlisSayfa, metne_cevir, sade

KOK = Path(__file__).resolve().parent
VERI = KOK / "docs" / "veri.json"
GORULEN = KOK / "gorulen.json"
METINLER = KOK / "metinler"
SITE = "https://www.resmigazete.gov.tr"
ISTANBUL = ZoneInfo("Europe/Istanbul")
GERIYE_GUN = 3          # sonradan çıkan mükerrer sayılar için önceki günlere de bak
BEKLEME = 1.0           # istekler arası saniye
HATA_BILDIRIM_SAATI = 11
METIN_BOLUMLERI = ("yönetmelik", "tebliğ", "kanun", "genelge", "karar")


# ---------- sayfa okuma ----------

def indir(url):
    son = None
    for deneme in range(3):
        try:
            istek = urllib.request.Request(
                url, headers={"User-Agent": "mevzuat-takip/1.0 (kisisel mevzuat bildirimi)"})
            with urllib.request.urlopen(istek, timeout=30) as y:
                ham = y.read()
            time.sleep(BEKLEME)
            try:
                return ham.decode("utf-8")
            except UnicodeDecodeError:
                return ham.decode("cp1254", errors="replace")
        except OSError as e:
            son = e
            # Erişim yasağı geçici değildir; üstelemeyiz.
            if getattr(e, "code", None) in (401, 403, 404):
                break
            time.sleep(3 * (deneme + 1))
    raise son


class Fihrist(HTMLParser):
    """İçindekiler: bölüm başlıkları ve altındaki bağlantılar."""

    def __init__(self):
        super().__init__()
        self.bolum, self.kayitlar = "", []
        self._hedef = None
        self._madde = False
        self._yazi = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        sinif = (a.get("class") or "").split()
        if tag == "div":
            self._madde = "fihrist-item" in sinif
            if "html-subtitle" in sinif or "html-title" in sinif:
                self._hedef, self._yazi = "bolum", ""
        elif tag == "a" and self._madde and a.get("href"):
            self._hedef, self._yazi = a["href"], ""

    def handle_data(self, d):
        if self._hedef:
            self._yazi += d

    def handle_endtag(self, tag):
        if self._hedef == "bolum" and tag == "div":
            self.bolum, self._hedef = " ".join(self._yazi.split()), None
        elif self._hedef and tag == "a":
            baslik = re.sub(r"^[–—\-\s]+", "", " ".join(self._yazi.split()))
            self.kayitlar.append((self.bolum, baslik, urljoin(SITE, self._hedef)))
            self._hedef = None


def fihrist_oku(sayfa, gun):
    """(maddeler, mükerrer adresleri) döndürür. Sayfa o güne ait değilse None.

    Site, yayımlanmamış bir tarih istendiğinde hata vermez, son sayıyı gösterir.
    Bu yüzden bağlantılardaki tarih istenen günle karşılaştırılır.
    """
    p = Fihrist()
    p.feed(sayfa)
    if not p.kayitlar:
        raise YanlisSayfa("içindekiler listesi bulunamadı")
    damga = gun.strftime("%Y%m%d")
    maddeler, mukerrer = [], []
    for bolum, baslik, url in p.kayitlar:
        u = urlparse(url)
        if u.path == "/fihrist":
            q = parse_qs(u.query)
            if q.get("tarih") == [gun.isoformat()] and q.get("mukerrer"):
                mukerrer.append(url)
        elif "/eskiler/" in u.path and Path(u.path).name.startswith(damga):
            maddeler.append((bolum, baslik, url))
    if not maddeler and not mukerrer:
        return None
    return maddeler, mukerrer


# ---------- süzme ve özet ----------

def konulari_bul(baslik, ayar):
    b = sade(baslik)
    if any(sade(h) in b for h in ayar["haric"]):
        return []
    return [k for k, sozler in ayar["konular"].items()
            if any(re.search(r"(?<!\w)" + re.escape(sade(s)), b) for s in sozler)]


def kurum_uygun(metin, ayar):
    """Yayımlayan kurum satırı ('Sağlık Bakanlığından:') metnin en başındadır."""
    bas = sade(metin[:600])
    return any(sade(k) + ":" in bas for k in ayar["kurumlar"])


def tur_bul(baslik):
    b = sade(baslik)
    if "yürürlükten kaldırıl" in b:
        return "Yürürlükten kaldırma"
    if "değişiklik yapıl" in b:
        return "Değişiklik"
    return "Yayım"


def onceki_metin(baslik, gun, izlenen, klasor):
    """Değiştirilen yönetmeliğin, değişiklikten önce saklanmış maddeleri ve başlıkları."""
    for m in (izlenen or {}).get("mevzuat", []):
        dosya = klasor / f"{m['no']}.json"
        if sade(baslik).startswith(sade(m["ad"])) and dosya.exists():
            maddeler, basliklar = kaynaklar.kopya_oku(dosya)
            # Kopya bu değişikliği zaten içeriyorsa "önceki" metin sayılmaz.
            if any(f"RG-{gun.day}/{gun.month}/{gun.year}" in x for x in maddeler.values()):
                return None, basliklar
            return maddeler, basliklar
    return None, None


def ozetle(metin, baslik="", eski=None, basliklar=None):
    """Resmî metinden kalıba uyan bilgileri çıkarır; yorum üretmez."""
    duz = " ".join(metin.split())
    kaldirilan = re.findall(
        r"Resm[îi] Gazete[’'](?:de|nin)[^.“”]{0,60}?yayımlanan ([^.;“”]{5,250}?) yürürlükten kaldırılmıştır", duz)
    yururluk = re.search(
        r"(Bu (?:Yönetmelik|Tebliğ|Karar|Kanun|Genelge)[^.“”]{0,200}?yürürlüğe girer\.)", duz)
    o = {"kaldirilan": list(dict.fromkeys(x.strip() for x in kaldirilan))[:5],
         "yururluk": yururluk.group(1) if yururluk else None}
    if tur_bul(baslik) == "Değişiklik":
        o["maddeler"] = acikla(metin, eski, basliklar)
        o["cumle"] = ozet_cumlesi(o["maddeler"])
    else:
        maddeler, adlar = kaynaklar.bol(metin)
        o["cumle"] = f"Yeni düzenleme, {len(maddeler)} madde." if maddeler else ""
        o["konulari"] = list(dict.fromkeys(adlar.values()))[:80]
    return o


def gunu_isle(gun, ayar, bilinen, oku=indir, izlenen=None, klasor=METINLER):
    """Bir günün ilgili kayıtları. Sayı henüz yayımlanmadıysa None."""
    sonuc = fihrist_oku(oku(f"{SITE}/{gun:%d.%m.%Y}"), gun)
    if sonuc is None:
        return None
    maddeler, mukerrer = sonuc
    for url in dict.fromkeys(mukerrer):
        ek = fihrist_oku(oku(url), gun)
        if ek is None:
            raise YanlisSayfa(f"mükerrer sayı okunamadı: {url}")
        maddeler += ek[0]

    yeni, gorulen = [], set()
    for bolum, baslik, url in maddeler:
        kimlik = Path(urlparse(url).path).stem
        if kimlik in bilinen or kimlik in gorulen:
            continue
        gorulen.add(kimlik)
        konular = konulari_bul(baslik, ayar)
        dis = any(sade(h) in sade(baslik) for h in ayar["haric"])
        okunur = url.endswith(".htm") and any(t in sade(bolum) for t in METIN_BOLUMLERI)
        metin, sorun = None, None
        if okunur and not dis:
            try:
                metin = metne_cevir(oku(url))
            except OSError as e:
                if not konular:
                    raise   # ilgili olup olmadığı bilinmiyor: gün "kontrol edilemedi" sayılır
                sorun = f"Metin indirilemedi ({e})."
        if not konular:
            if not (metin and kurum_uygun(metin, ayar)):
                continue
            konular = ["Diğer sağlık"]
        if url.endswith(".pdf"):
            sorun = "Metin PDF olduğu için ayrıntı çıkarılamadı."
        yeni.append({
            "id": kimlik, "tarih": gun.isoformat(), "kaynak": "Resmî Gazete", "bolum": bolum, "baslik": baslik,
            "url": url, "tur": tur_bul(baslik), "konular": konular,
            "ozet": ozetle(metin, baslik, *onceki_metin(baslik, gun, izlenen, klasor)) if metin else None, "not": sorun, "bildirildi": False,
        })
    return yeni


# ---------- bildirim ----------

def uygulama_adresi():
    depo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in depo:
        return None
    sahip, ad = depo.split("/", 1)
    return f"https://{sahip.lower()}.github.io/{ad}/"


def bildir(baslik, mesaj, tikla=None):
    konu = os.environ.get("NTFY_KONU", "").strip()
    if not konu:
        print("NTFY_KONU tanımlı değil, bildirim gönderilmedi:", baslik)
        return False
    govde = {"topic": konu, "title": baslik, "message": mesaj}
    if tikla:
        govde["click"] = tikla
    istek = urllib.request.Request(
        "https://ntfy.sh/", data=json.dumps(govde).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(istek, timeout=30):
            return True
    except OSError as e:
        print("Bildirim gönderilemedi:", e)
        return False


def kayit_mesaji(k):
    satir = [k["baslik"]]
    o = k.get("ozet") or {}
    if o.get("cumle"):
        satir.append(o["cumle"])
    # Tarih içeren ifade değişikliği varsa bildirimde onu öne al.
    ifadeler = [m for m in o.get("maddeler") or [] if m["tur"] == "ifade"]
    if ifadeler:
        m = next((x for x in ifadeler if re.search(r"\d/\d+/\d{4}”", x["anlatim"])), ifadeler[0])
        satir.append(f"{m['madde']}: {m['anlatim'][:260]}")
    if o.get("kaldirilan"):
        satir.append("Kaldırılan: " + o["kaldirilan"][0][:140])
    if o.get("yururluk"):
        satir.append(o["yururluk"])
    return "\n".join(satir)


# ---------- ana akış ----------

def diger_kaynaklar(simdi, veri, ayar, izlenen, gorulen, klasor, oku):
    """Mevzuat Bilgi Sistemi ve Bakanlık. Biri bozulursa diğerleri sürer."""
    bugun, tamam = simdi.date(), True
    durumlar = veri.setdefault("kaynaklar", {})

    def dene(ad, grup, is_):
        nonlocal tamam
        onceki = durumlar.get(ad, {})
        try:
            is_()
            durumlar[ad] = {"grup": grup, "durum": "tamam", "son": simdi.isoformat(timespec="minutes")}
        except (OSError, YanlisSayfa) as e:
            print(f"{ad}: kontrol edilemedi: {e}")
            durumlar[ad] = {"grup": grup, "durum": "hata", "son": onceki.get("son"), "neden": str(e)[:200],
                            "hataGunu": onceki.get("hataGunu") or bugun.isoformat(),
                            "uyarildi": onceki.get("uyarildi", False)}
            tamam = False

    for m in izlenen["mevzuat"]:
        def is_(m=m):
            kayit, kaydet = kaynaklar.mevzuat_kontrol(m, klasor, oku, bugun)
            if kayit:
                # Aynı gün ikinci değişiklik olursa kimlik çakışmasın.
                ayni = sum(k["id"].startswith(kayit["id"]) for k in veri["kayitlar"])
                if ayni:
                    kayit["id"] += f"-{ayni + 1}"
                # Resmî Gazete kaydı zaten bildirildiyse aynı değişiklik için ikinci kez bildirme.
                yakin = (bugun - dt.timedelta(days=10)).isoformat()
                kayit["bildirildi"] = any(k["kaynak"] == "Resmî Gazete" and k["tarih"] >= yakin and k.get("ozet")
                                          and sade(k["baslik"]).startswith(sade(m["ad"])) for k in veri["kayitlar"])
                veri["kayitlar"].append(kayit)
            if kaydet:
                kaydet()
        dene(m["ad"], "Mevzuat Bilgi Sistemi", is_)

    sinir = (bugun - dt.timedelta(days=30)).isoformat()
    basliklar = {sade(k["baslik"]) for k in veri["kayitlar"] if k["tarih"] >= sinir}
    for t in izlenen["bakanlik"]:
        def is_(t=t):
            yeni, gorulen[t["url"]] = kaynaklar.bakanlik_kontrol(
                t, gorulen.get(t["url"]), oku, bugun, lambda b: konulari_bul(b, ayar),
                izlenen["duyuru_haric"], basliklar)
            veri["kayitlar"] += yeni
        dene("Bakanlık: " + t["ad"], "Sağlık Bakanlığı", is_)
    return tamam


def calistir(simdi, veri, ayar, oku=indir, gonder=bildir, izlenen=None, gorulen=None, klasor=METINLER):
    """veri sözlüğünü yerinde günceller. Kontrol edilemeyen bir şey varsa False döner."""
    bugun = simdi.date()
    bilinen = {k["id"] for k in veri["kayitlar"]}
    tamam = True
    # Program birkaç gün çalışmadıysa arayı da tara (en çok 30 gün).
    eksik = [g for g, x in veri["gunler"].items() if x["durum"] != "tamam"]
    son = max((g for g, x in veri["gunler"].items() if x["durum"] == "tamam"), default=None)
    bas = bugun - dt.timedelta(days=GERIYE_GUN)
    for g in eksik + ([son] if son else []):
        bas = min(bas, dt.date.fromisoformat(g))
    bas = max(bas, bugun - dt.timedelta(days=30))

    gun = bas
    while gun <= bugun:
        try:
            yeni = gunu_isle(gun, ayar, bilinen, oku, izlenen, klasor)
            if yeni is None:
                durum = {"durum": "yayımlanmadı"}
            else:
                veri["kayitlar"] += yeni
                bilinen |= {k["id"] for k in yeni}
                durum = {"durum": "tamam"}
        except (OSError, YanlisSayfa) as e:
            print(f"{gun}: kontrol edilemedi: {e}")
            durum = {"durum": "hata", "neden": str(e)[:200]}
            tamam = False
        eski = veri["gunler"].get(gun.isoformat(), {})
        if eski.get("uyarildi") and durum["durum"] != "tamam":
            durum["uyarildi"] = True
        # Daha önce tamamlanmış bir günü sonraki geçici hata bozmaz.
        if not (eski.get("durum") == "tamam" and durum["durum"] != "tamam"):
            veri["gunler"][gun.isoformat()] = durum
        gun += dt.timedelta(days=1)

    if izlenen:
        tamam = diger_kaynaklar(simdi, veri, ayar, izlenen, gorulen, klasor, oku) and tamam

    veri["kayitlar"].sort(key=lambda k: (k["tarih"], k["id"]), reverse=True)
    adres = uygulama_adresi()
    for k in [k for k in veri["kayitlar"] if not k["bildirildi"]]:
        tikla = f"{adres}#{k['id']}" if adres else k["url"]
        k["bildirildi"] = bool(gonder(f"{k['tur']}: {k['konular'][0]}", kayit_mesaji(k), tikla))

    b = veri["gunler"][bugun.isoformat()]
    if b["durum"] != "tamam" and simdi.hour >= HATA_BILDIRIM_SAATI and not b.get("uyarildi"):
        b["uyarildi"] = bool(gonder(
            "Bugün kontrol edilemedi",
            "Resmî Gazete okunamadı veya bugünkü sayı görünmüyor. Siteye kendiniz bakın.",
            f"{SITE}/{bugun:%d.%m.%Y}"))

    # Diğer kaynaklarda geçici kesinti olağandır; iki gün süren hatayı bir kez bildir.
    esik = (bugun - dt.timedelta(days=2)).isoformat()
    bozuk = {a: d for a, d in veri.get("kaynaklar", {}).items()
             if d["durum"] == "hata" and d["hataGunu"] <= esik and not d["uyarildi"]}
    if bozuk and gonder("Bazı kaynaklar okunamıyor", "İki gündür kontrol edilemiyor: " + ", ".join(bozuk), adres):
        for d in bozuk.values():
            d["uyarildi"] = True

    veri["sonKontrol"] = simdi.isoformat(timespec="minutes")
    veri["gunler"] = dict(sorted(veri["gunler"].items())[-60:])
    return tamam


def main():
    if "--deneme" in sys.argv:
        ok = bildir("Deneme bildirimi", "Bildirimler çalışıyor.", uygulama_adresi())
        sys.exit(0 if ok else 1)
    ayar = json.loads((KOK / "konular.json").read_text("utf-8"))
    veri = json.loads(VERI.read_text("utf-8"))
    izlenen = json.loads((KOK / "izlenenler.json").read_text("utf-8"))
    gorulen = json.loads(GORULEN.read_text("utf-8")) if GORULEN.exists() else {}
    tamam = calistir(dt.datetime.now(ISTANBUL), veri, ayar, izlenen=izlenen, gorulen=gorulen)
    GORULEN.write_text(json.dumps(gorulen, ensure_ascii=False, indent=1) + "\n", "utf-8")
    VERI.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print("Son durum:", list(veri["gunler"].items())[-1], "| kayıt:", len(veri["kayitlar"]))
    sys.exit(0 if tamam else 1)


if __name__ == "__main__":
    main()
