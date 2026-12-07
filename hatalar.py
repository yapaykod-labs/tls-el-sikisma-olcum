"""Sık görülen TLS hatalarını yerelde (ağsız, MemoryBIO ile) üretir ve
istemcinin gerçekte ne dediğini yazdırır."""
import ssl
import sys

K = "sertifikalar/ec256"


def sunucu_ctx(sertifika, minimum=None):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(sertifika, f"{K}/sunucu.key")
    if minimum:
        ctx.minimum_version = minimum
    return ctx


def istemci_ctx(ca=f"{K}/kok.crt", maksimum=None):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if ca == "sistem":
        ctx.load_default_certs()      # işletim sisteminin güvendiği kökler
    elif ca:
        ctx.load_verify_locations(ca)
    if maksimum:
        ctx.maximum_version = maksimum
    return ctx


def hata_metni(e):
    if isinstance(e, ssl.SSLCertVerificationError):
        return f"{type(e).__name__}: {e.verify_message} (kod {e.verify_code})"
    return f"{type(e).__name__}: {e.reason}"


def dene(baslik, s_ctx, i_ctx, ad="localhost"):
    a, b, c, d = ssl.MemoryBIO(), ssl.MemoryBIO(), ssl.MemoryBIO(), ssl.MemoryBIO()
    ist = i_ctx.wrap_bio(a, b, server_hostname=ad)
    sun = s_ctx.wrap_bio(c, d, server_side=True)
    hatalar = {}
    print(f"--- {baslik}")
    for _ in range(10):
        for taraf, adi in ((ist, "istemci"), (sun, "sunucu")):
            if adi in hatalar:
                continue
            try:
                taraf.do_handshake()
            except ssl.SSLWantReadError:
                pass
            except ssl.SSLError as e:      # hatayı hangi uç üretti, ayrı kaydet
                hatalar[adi] = e
            c.write(b.read())               # istemciden sunucuya
            a.write(d.read())               # sunucudan istemciye (uyarılar dahil)
        if (ist.version() and sun.version()) or len(hatalar) == 2:
            break
    if not hatalar:
        print(f"    bağlandı: {ist.version()}, doğrulama modu: {i_ctx.verify_mode.name}")
    for adi in ("istemci", "sunucu"):
        if adi in hatalar:
            print(f"    {adi}: {hata_metni(hatalar[adi])}")


print(sys.version.split()[0], ssl.OPENSSL_VERSION)
zincir = f"{K}/zincir.crt"
dene("1) Doğru kurulum", sunucu_ctx(zincir), istemci_ctx())
dene("2) İstemci kök CA'yı tanımıyor (sistem deposu)",
     sunucu_ctx(zincir), istemci_ctx(ca="sistem"))
dene("3) Sunucu ara sertifikayı göndermiyor",
     sunucu_ctx(f"{K}/sunucu.crt"), istemci_ctx())
dene("4) Yanlış ad ile bağlanma", sunucu_ctx(zincir), istemci_ctx(), ad="api.localhost")
dene("5) SAN alanı olmayan sertifika (CN=localhost)",
     sunucu_ctx(f"{K}/sansiz_zincir.crt"), istemci_ctx())
tarayici_gibi = istemci_ctx()
tarayici_gibi.hostname_checks_common_name = False   # tarayıcılar CN'ye bakmaz
dene("5b) Aynı sertifika, CN'ye geri dönüş kapalı",
     sunucu_ctx(f"{K}/sansiz_zincir.crt"), tarayici_gibi)
dene("6) Süresi dolmuş sertifika", sunucu_ctx(f"{K}/suresi_dolmus_zincir.crt"), istemci_ctx())
dene("7) Sürüm uyuşmazlığı (sunucu en az 1.3, istemci en fazla 1.2)",
     sunucu_ctx(zincir, minimum=ssl.TLSVersion.TLSv1_3),
     istemci_ctx(maksimum=ssl.TLSVersion.TLSv1_2))

kapali = istemci_ctx(ca="sistem")
kapali.check_hostname = False
kapali.verify_mode = ssl.CERT_NONE
dene("8) Doğrulama kapalı + süresi dolmuş sertifika + yanlış ad",
     sunucu_ctx(f"{K}/suresi_dolmus_zincir.crt"), kapali, ad="api.localhost")
