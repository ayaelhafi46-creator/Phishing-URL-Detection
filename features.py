"""Features calculées à partir du nom d'hôte uniquement (mêmes pour l'entraînement et l'app).
Le schéma, 'www.' et le chemin sont ignorés : dans PhiUSIIL, ils trahissent le label."""
import math
import re
from collections import Counter
from urllib.parse import urlsplit

MOTS = ["login", "secure", "bank", "verify", "account", "update", "signin", "confirm",
        "paypal", "wallet", "support", "free"]
RACCOURCISSEURS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "cutt.ly", "rb.gy"}

def hote(url):
    url = url.strip()
    if "://" not in url:
        url = "http://" + url
    try:
        h = urlsplit(url).hostname or ""
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h

def features(url):
    h = hote(url)
    n = max(len(h), 1)
    parties = h.split(".")
    entropie = -sum(c / n * math.log2(c / n) for c in Counter(h).values())
    return {
        "longueur": len(h),
        "nb_points": h.count("."),
        "nb_tirets": h.count("-"),
        "nb_chiffres": sum(c.isdigit() for c in h),
        "ratio_chiffres": sum(c.isdigit() for c in h) / n,
        "entropie": entropie,
        "long_max_partie": max(len(p) for p in parties),
        "long_tld": len(parties[-1]),
        "est_ip": int(bool(re.fullmatch(r"[\d.]+", h))),
        "punycode": int("xn--" in h),
        "nb_mots_suspects": sum(m in h for m in MOTS),
        "raccourcisseur": int(h in RACCOURCISSEURS),
    }
