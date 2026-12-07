#!/usr/bin/env bash
# https_sunucu.py çalışırken yerelden kontrol eder.
set -u
K=sertifikalar/ec256
echo "## curl ile istek"
curl -sS --cacert "$K/kok.crt" -D - https://localhost:8443/
echo "## Eski sürümler reddediliyor mu?"
for s in tls1 tls1_1 tls1_2 tls1_3; do
  if echo | openssl s_client -connect 127.0.0.1:8443 -servername localhost -CAfile "$K/kok.crt" -$s >/dev/null 2>&1; then
    echo "$s: kabul"; else echo "$s: ret"; fi
done
echo "## Zayıf bir TLS 1.2 takımı (RSA anahtar değişimi, ileri gizlilik yok)"
echo | openssl s_client -connect 127.0.0.1:8443 -tls1_2 -cipher AES128-GCM-SHA256 -CAfile "$K/kok.crt" 2>&1 | grep -m1 -oE 'handshake failure|no cipher|Cipher is [^ ]+'
echo "## Doğrulama özeti"
echo | openssl s_client -connect 127.0.0.1:8443 -servername localhost -CAfile "$K/kok.crt" 2>/dev/null | grep -E '^(Verification|Protocol|Negotiated TLS1.3 group)|Verify return code' | sort -u
