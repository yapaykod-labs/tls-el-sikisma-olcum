"""Karşılaştırma: https_sunucu.py ile aynı, ama set_ciphers ve minimum_version satırları yok."""
import os
import ssl
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import https_sunucu as hs


def baglam():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.options |= ssl.OP_NO_COMPRESSION | ssl.OP_NO_RENEGOTIATION
    ctx.load_cert_chain(hs.SERTIFIKA, hs.ANAHTAR)
    return ctx


sunucu = hs.Sunucu(("127.0.0.1", 8443), hs.Isleyici)
sunucu.socket = baglam().wrap_socket(sunucu.socket, server_side=True, do_handshake_on_connect=False)
try:
    sunucu.serve_forever()
finally:
    sunucu.server_close()
