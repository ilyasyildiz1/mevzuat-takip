"""Kaynakların ortak kullandığı küçük işlevler."""
import html
import re


class YanlisSayfa(Exception):
    """Site beklenen içindekiler sayfasını vermedi."""


def sade(s):
    """Türkçeye uygun küçük harf, şapkasız, tek boşluk."""
    s = s.replace("İ", "i").replace("I", "ı").lower()
    s = s.translate(str.maketrans("âîû", "aiu")).replace("’", "'")
    return re.sub(r"\s+", " ", s).strip()


def metne_cevir(sayfa):
    s = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", sayfa)
    s = re.sub(r"(?i)</(p|div|tr|h\d)>|<br\s*/?>", "\0", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    satirlar = (" ".join(x.split()) for x in s.split("\0"))
    return "\n".join(x for x in satirlar if x)
