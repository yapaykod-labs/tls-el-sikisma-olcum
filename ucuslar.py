"""TLS el sıkışmasını ağ olmadan, iki MemoryBIO arasında oynatır.

Her yöndeki "uçuşu" (karşı tarafın cevabını beklemeden gönderilen bayt
grubunu) sayar ve boyutunu yazar. İstemcinin uygulama verisi gönderebilmek
için kaç kez sunucuyu beklediği = el sıkışmanın tur (RTT) maliyeti.
"""
import ssl
import sys

KLASOR = "sertifikalar"


def baglamlar(tur, surum):
    sunucu = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sunucu.load_cert_chain(f"{KLASOR}/{tur}/zincir.crt", f"{KLASOR}/{tur}/sunucu.key")
    istemci = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    istemci.load_verify_locations(f"{KLASOR}/{tur}/kok.crt")
    for ctx in (sunucu, istemci):
        ctx.minimum_version = surum
        ctx.maximum_version = surum
    return sunucu, istemci


def el_sikis(sunucu_ctx, istemci_ctx, oturum=None):
    i_gelen, i_giden = ssl.MemoryBIO(), ssl.MemoryBIO()
    s_gelen, s_giden = ssl.MemoryBIO(), ssl.MemoryBIO()
    istemci = istemci_ctx.wrap_bio(i_gelen, i_giden, server_hostname="localhost",
                                   session=oturum)
    sunucu = sunucu_ctx.wrap_bio(s_gelen, s_giden, server_side=True)

    ucuslar = []          # (yön, bayt)
    istemci_bitti = sunucu_bitti = False
    istemci_hazir_tur = None   # istemci el sıkışmayı bitirdiğinde kaç sunucu uçuşu beklemişti
    for _ in range(20):
        if not istemci_bitti:
            try:
                istemci.do_handshake()
                istemci_bitti = True
                istemci_hazir_tur = sum(1 for y, _ in ucuslar if y == "S->I")
            except ssl.SSLWantReadError:
                pass
        veri = i_giden.read()
        if veri:
            ucuslar.append(("I->S", len(veri)))
            s_gelen.write(veri)
        if not sunucu_bitti:
            try:
                sunucu.do_handshake()
                sunucu_bitti = True
            except ssl.SSLWantReadError:
                pass
        else:
            try:                       # TLS 1.3'te bilet (NewSessionTicket) burada çıkar
                sunucu.read(1)
            except ssl.SSLWantReadError:
                pass
        veri = s_giden.read()
        if veri:
            ucuslar.append(("S->I", len(veri)))
            i_gelen.write(veri)
        if istemci_bitti and sunucu_bitti and not veri:
            break
    # Biletleri işlemesi için istemciye bir okuma şansı ver
    try:
        istemci.read(1)
    except ssl.SSLWantReadError:
        pass
    return {
        "ucuslar": ucuslar,
        "tur": istemci_hazir_tur,
        "surum": istemci.version(),
        "devam": istemci.session_reused,
        "oturum": istemci.session,
        "sifre": istemci.cipher()[0],
    }


def yazdir(baslik, sonuc):
    akis = "  ".join(f"{y}:{b}" for y, b in sonuc["ucuslar"])
    toplam_s = sum(b for y, b in sonuc["ucuslar"] if y == "S->I")
    toplam_i = sum(b for y, b in sonuc["ucuslar"] if y == "I->S")
    print(f"{baslik:<28} {sonuc['surum']}  devam={sonuc['devam']!s:<5} "
          f"tur={sonuc['tur']}  istemci={toplam_i:>5} B  sunucu={toplam_s:>5} B")
    print(f"{'':<28} {akis}")


def main():
    print(sys.version.split()[0], ssl.OPENSSL_VERSION)
    for tur in ("ec256", "rsa2048", "rsa4096"):
        print(f"\n== sertifika: {tur}")
        for ad, surum in (("TLS 1.2", ssl.TLSVersion.TLSv1_2),
                          ("TLS 1.3", ssl.TLSVersion.TLSv1_3)):
            s_ctx, i_ctx = baglamlar(tur, surum)
            ilk = el_sikis(s_ctx, i_ctx)
            yazdir(f"{ad} tam", ilk)
            ikinci = el_sikis(s_ctx, i_ctx, oturum=ilk["oturum"])
            yazdir(f"{ad} oturum devamı", ikinci)


if __name__ == "__main__":
    main()
