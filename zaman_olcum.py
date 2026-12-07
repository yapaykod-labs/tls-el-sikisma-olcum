"""Yerelde gecikmeli bir hat kurup TLS bağlantı süresini ölçer.

Düzen:  istemci -> gecikme proxy'si -> TLS sunucusu (ikisi de 127.0.0.1, boş port)
Proxy her yönde her veri parçasını GECIKME_MS kadar bekletir, yani gidiş-dönüş
süresi (RTT) yaklaşık 2 * GECIKME_MS olur. Her şey bu makinede çalışır.
"""
import asyncio
import socket
import ssl
import statistics
import sys
import threading
import time

GECIKME_MS = 25               # tek yön; RTT ~ 50 ms
TEKRAR = 15
KLASOR = "sertifikalar/ec256"
CEVAP = (b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n"
         b"Connection: close\r\n\r\nok")


# ---------- TLS sunucusu (her bağlantıya kısa bir HTTP cevabı) ----------
def sunucu_baslat(surum):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(f"{KLASOR}/zincir.crt", f"{KLASOR}/sunucu.key")
    ctx.minimum_version = ctx.maximum_version = surum
    dinleyici = socket.create_server(("127.0.0.1", 0))   # 0: işletim sistemi boş port seçer

    def dongu():
        while True:
            try:
                ham, _ = dinleyici.accept()
            except OSError:
                return
            try:
                with ctx.wrap_socket(ham, server_side=True) as tls:
                    tls.recv(4096)
                    tls.sendall(CEVAP)
            except (ssl.SSLError, OSError):
                pass

    threading.Thread(target=dongu, daemon=True).start()
    return dinleyici.getsockname()[1]


# ---------- Gecikme ekleyen TCP proxy'si ----------
async def aktar(okuyucu, yazici, gecikme):
    kuyruk = asyncio.Queue()
    dongu = asyncio.get_running_loop()

    async def gonderici():
        while True:
            zaman, parca = await kuyruk.get()
            bekle = zaman - dongu.time()
            if bekle > 0:
                await asyncio.sleep(bekle)
            if parca is None:
                yazici.close()
                return
            yazici.write(parca)
            await yazici.drain()

    gorev = asyncio.create_task(gonderici())
    try:
        while parca := await okuyucu.read(65536):
            kuyruk.put_nowait((dongu.time() + gecikme, parca))
    finally:
        kuyruk.put_nowait((dongu.time() + gecikme, None))
        await gorev


async def proxy_baglanti(i_okur, i_yazar, hedef_port):
    s_okur, s_yazar = await asyncio.open_connection("127.0.0.1", hedef_port)
    g = GECIKME_MS / 1000
    try:
        await asyncio.gather(aktar(i_okur, s_yazar, g), aktar(s_okur, i_yazar, g))
    except (ConnectionError, OSError):
        pass


def proxy_baslat(hedef_port):
    hazir = threading.Event()
    port = []

    def calistir():
        async def ana():
            sunucu = await asyncio.start_server(
                lambda r, w: proxy_baglanti(r, w, hedef_port), "127.0.0.1", 0)
            port.append(sunucu.sockets[0].getsockname()[1])
            hazir.set()
            async with sunucu:
                await sunucu.serve_forever()
        asyncio.run(ana())

    threading.Thread(target=calistir, daemon=True).start()
    hazir.wait()
    return port[0]


# ---------- İstemci ölçümü ----------
def bir_istek(ctx, port, oturum=None):
    t0 = time.perf_counter()
    ham = socket.create_connection(("127.0.0.1", port))
    t_tcp = time.perf_counter()
    tls = ctx.wrap_socket(ham, server_hostname="localhost", session=oturum)
    t_tls = time.perf_counter()
    tls.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
    cevap = tls.recv(4096)
    t_ilk_bayt = time.perf_counter()
    assert cevap.startswith(b"HTTP/1.1 200"), cevap
    yeni_oturum, devam = tls.session, tls.session_reused
    tls.close()
    ms = lambda a, b: (b - a) * 1000
    return ms(t0, t_tcp), ms(t_tcp, t_tls), ms(t0, t_ilk_bayt), yeni_oturum, devam


def senaryo(ad, surum, port, devam_et):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(f"{KLASOR}/kok.crt")
    ctx.minimum_version = ctx.maximum_version = surum
    tcp, tls_, toplam = [], [], []
    _, _, _, oturum, _ = bir_istek(ctx, port)    # ısınma + ilk oturum
    for _ in range(TEKRAR):
        a, b, c, yeni, devam = bir_istek(ctx, port, oturum if devam_et else None)
        assert devam == devam_et, "oturum devamı beklendiği gibi değil"
        if devam_et and yeni is not None:
            oturum = yeni
        tcp.append(a); tls_.append(b); toplam.append(c)
    rtt = 2 * GECIKME_MS
    med = statistics.median
    print(f"{ad:<24} TCP {med(tcp):6.1f} ms | TLS {med(tls_):6.1f} ms "
          f"({med(tls_)/rtt:.1f} RTT) | ilk bayta kadar {med(toplam):6.1f} ms "
          f"({med(toplam)/rtt:.1f} RTT)")


def main():
    print(sys.version.split()[0], ssl.OPENSSL_VERSION,
          f"| tek yön gecikme {GECIKME_MS} ms, RTT {2*GECIKME_MS} ms, {TEKRAR} tekrar, medyan")
    for ad, surum in (("TLS 1.2", ssl.TLSVersion.TLSv1_2), ("TLS 1.3", ssl.TLSVersion.TLSv1_3)):
        proxy_port = proxy_baslat(sunucu_baslat(surum))
        senaryo(f"{ad} tam", surum, proxy_port, devam_et=False)
        senaryo(f"{ad} oturum devamı", surum, proxy_port, devam_et=True)


if __name__ == "__main__":
    main()
