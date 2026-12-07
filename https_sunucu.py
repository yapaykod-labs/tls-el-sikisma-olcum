"""Yalnızca localhost'ta dinleyen, TLS ayarları elle sıkılaştırılmış küçük HTTPS sunucusu."""
import http.server
import ssl

SERTIFIKA = "sertifikalar/ec256/zincir.crt"   # sunucu + ara CA, bu sırayla
ANAHTAR = "sertifikalar/ec256/sunucu.key"


class Isleyici(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        govde = f"merhaba, {self.connection.version()} / {self.connection.cipher()[0]}\n".encode()
        self.send_response(200)
        # Tarayıcıya: bu ada iki yıl boyunca yalnızca HTTPS ile gel
        self.send_header("Strict-Transport-Security", "max-age=63072000; includeSubDomains")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *args):
        pass


def baglam():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    # TLS 1.2 için yalnızca ileri gizlilikli (ECDHE) ve AEAD takımlar
    ctx.set_ciphers("ECDHE+AESGCM:ECDHE+CHACHA20")
    ctx.options |= ssl.OP_NO_COMPRESSION | ssl.OP_NO_RENEGOTIATION
    ctx.load_cert_chain(SERTIFIKA, ANAHTAR)
    return ctx


if __name__ == "__main__":
    sunucu = http.server.ThreadingHTTPServer(("127.0.0.1", 8443), Isleyici)
    sunucu.socket = baglam().wrap_socket(sunucu.socket, server_side=True)
    print("https://localhost:8443 dinleniyor (Ctrl+C ile kapat)")
    try:
        sunucu.serve_forever()
    finally:
        sunucu.server_close()
