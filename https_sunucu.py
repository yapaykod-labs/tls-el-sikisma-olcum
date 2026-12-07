"""Yalnızca localhost'ta dinleyen, TLS ayarları elle sıkılaştırılmış küçük HTTPS deneme sunucusu.
Üretimde TLS'i nginx, Caddy gibi bir ters proxy'ye bırak; bu dosya ayarları görmek için."""
import http.server
import ssl
import threading

SERTIFIKA = "sertifikalar/ec256/zincir.crt"   # sunucu + ara CA, bu sırayla
ANAHTAR = "sertifikalar/ec256/sunucu.key"
EL_SIKISMA_SURESI = 5    # saniye: ClientHello göndermeyen bağlantıyı bu kadar bekle
AZAMI_BAGLANTI = 64      # aynı anda işlenecek en fazla bağlantı


class Isleyici(http.server.BaseHTTPRequestHandler):
    timeout = 10         # HTTP isteğini çok yavaş gönderen istemciye de süre sınırı

    def setup(self):
        # El sıkışma ana döngüde değil, bu bağlantının iş parçacığında ve süre sınırıyla yapılır
        self.request.settimeout(EL_SIKISMA_SURESI)
        self.request.do_handshake()
        super().setup()

    def do_GET(self):
        govde = f"merhaba, {self.connection.version()} / {self.connection.cipher()[0]}\n".encode()
        self.send_response(200)
        # Denemede kısa süre: localhost için uzun HSTS, tarayıcıdaki bütün localhost portlarını etkiler
        self.send_header("Strict-Transport-Security", "max-age=300")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *args):
        pass


class Sunucu(http.server.ThreadingHTTPServer):
    sinir = threading.BoundedSemaphore(AZAMI_BAGLANTI)

    def process_request(self, request, client_address):
        if not self.sinir.acquire(blocking=False):   # dolduysa yeni bağlantıyı hemen kapat
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.sinir.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.sinir.release()

    def handle_error(self, request, client_address):
        pass   # yarım kalan el sıkışmalar günlüğü doldurmasın


def baglam():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    # TLS 1.2 için yalnızca ileri gizlilikli (ECDHE) ve AEAD takımlar
    ctx.set_ciphers("ECDHE+AESGCM:ECDHE+CHACHA20")
    ctx.options |= ssl.OP_NO_COMPRESSION | ssl.OP_NO_RENEGOTIATION
    ctx.load_cert_chain(SERTIFIKA, ANAHTAR)
    return ctx


if __name__ == "__main__":
    sunucu = Sunucu(("127.0.0.1", 8443), Isleyici)
    sunucu.socket = baglam().wrap_socket(sunucu.socket, server_side=True,
                                         do_handshake_on_connect=False)
    print("https://localhost:8443 dinleniyor (Ctrl+C ile kapat)")
    try:
        sunucu.serve_forever()
    finally:
        sunucu.server_close()
