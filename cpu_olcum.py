"""Ağ yokken (MemoryBIO) bir el sıkışmanın işlemci maliyetini ölçer.

Hem istemci hem sunucu aynı süreçte çalışır; süre iki tarafın toplamıdır.
"""
import os
import ssl
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ucuslar import baglamlar, el_sikis

TEKRAR = 200


def olc(tur, surum, devam):
    s_ctx, i_ctx = baglamlar(tur, surum)
    oturum = el_sikis(s_ctx, i_ctx)["oturum"]
    sureler = []
    for _ in range(TEKRAR):
        t0 = time.perf_counter()
        sonuc = el_sikis(s_ctx, i_ctx, oturum=oturum if devam else None)
        sureler.append((time.perf_counter() - t0) * 1000)
        assert sonuc["devam"] == devam
    return statistics.median(sureler)


def main():
    print(sys.version.split()[0], ssl.OPENSSL_VERSION, f"| {TEKRAR} tekrar, medyan, ms")
    print(f"{'sertifika':<10}{'1.2 tam':>10}{'1.2 devam':>11}{'1.3 tam':>10}{'1.3 devam':>11}")
    for tur in ("ec256", "rsa2048", "rsa4096"):
        satir = [olc(tur, ssl.TLSVersion.TLSv1_2, False), olc(tur, ssl.TLSVersion.TLSv1_2, True),
                 olc(tur, ssl.TLSVersion.TLSv1_3, False), olc(tur, ssl.TLSVersion.TLSv1_3, True)]
        print(f"{tur:<10}" + "".join(f"{d:>10.2f} " for d in satir))


if __name__ == "__main__":
    main()
