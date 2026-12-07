"""Her senaryonun uçuşlarını (yön, bayt) CSV ve JSON olarak sonuclar/ altına yazar."""
import csv
import json
import os
import ssl
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ucuslar import baglamlar, el_sikis

etiket = sys.argv[1] if len(sys.argv) > 1 else "varsayilan"
satirlar = []
for tur in ("ec256", "rsa2048", "rsa4096"):
    for ad, surum in (("1.2", ssl.TLSVersion.TLSv1_2), ("1.3", ssl.TLSVersion.TLSv1_3)):
        s_ctx, i_ctx = baglamlar(tur, surum)
        ilk = el_sikis(s_ctx, i_ctx)
        ikinci = el_sikis(s_ctx, i_ctx, oturum=ilk["oturum"])
        for senaryo, sonuc in (("tam", ilk), ("devam", ikinci)):
            for sira, (yon, bayt) in enumerate(sonuc["ucuslar"], 1):
                satirlar.append({"gruplar": etiket, "sertifika": tur, "tls": ad,
                                 "senaryo": senaryo, "tur": sonuc["tur"],
                                 "ucus": sira, "yon": yon, "bayt": bayt})
os.makedirs("sonuclar", exist_ok=True)
with open(f"sonuclar/ucuslar_{etiket}.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
    w.writeheader()
    w.writerows(satirlar)
with open(f"sonuclar/ucuslar_{etiket}.json", "w", encoding="utf-8") as f:
    json.dump(satirlar, f, ensure_ascii=False, indent=1)
print(f"{len(satirlar)} satır yazıldı: sonuclar/ucuslar_{etiket}.csv / .json")
