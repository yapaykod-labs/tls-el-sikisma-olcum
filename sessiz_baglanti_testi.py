"""https_sunucu.py çalışırken: hiç veri göndermeyen 5 TCP bağlantısı açıkken normal bir istek cevap alıyor mu?"""
import socket
import ssl
import time

ctx = ssl.create_default_context(cafile="sertifikalar/ec256/kok.crt")


def istek(etiket):
    t0 = time.perf_counter()
    try:
        with socket.create_connection(("127.0.0.1", 8443), timeout=4) as ham:
            with ctx.wrap_socket(ham, server_hostname="localhost") as tls:
                tls.sendall(b"GET / HTTP/1.0\r\nHost: localhost\r\n\r\n")
                ilk_satir = tls.recv(200).split(b"\r\n")[0].decode()
        print(f"{etiket}: {ilk_satir} ({(time.perf_counter() - t0) * 1000:.0f} ms)")
    except OSError as e:
        print(f"{etiket}: {type(e).__name__} ({(time.perf_counter() - t0) * 1000:.0f} ms)")


istek("sessiz bağlantı yokken")
sessizler = [socket.create_connection(("127.0.0.1", 8443)) for _ in range(5)]
time.sleep(0.2)
try:
    istek("5 sessiz bağlantı açıkken")
finally:
    for s in sessizler:
        s.close()
