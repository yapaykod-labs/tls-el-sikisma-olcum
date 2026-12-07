#!/usr/bin/env bash
# Hata denemeleri için iki bozuk sunucu sertifikası üretir (ec256 zincirinin ara CA'sıyla):
#  - suresi_dolmus.crt : 2024'te bitmiş
#  - sansiz.crt        : CN=localhost ama subjectAltName yok
# -not_before / -not_after seçenekleri OpenSSL 3.4 ve sonrasında var.
set -euo pipefail
cd sertifikalar/ec256
openssl req -new -key sunucu.key -subj "/CN=localhost" -out gecici.csr
openssl x509 -req -in gecici.csr -CA ara.crt -CAkey ara.key -CAcreateserial -sha256 \
  -not_before 20240101000000Z -not_after 20240401000000Z -out suresi_dolmus.crt \
  -extfile <(printf "subjectAltName=DNS:localhost,IP:127.0.0.1\n")
openssl x509 -req -in gecici.csr -CA ara.crt -CAkey ara.key -CAcreateserial -sha256 \
  -days 90 -out sansiz.crt
rm -f gecici.csr ./*.srl
cat suresi_dolmus.crt ara.crt > suresi_dolmus_zincir.crt
cat sansiz.crt ara.crt > sansiz_zincir.crt
openssl x509 -in suresi_dolmus.crt -noout -enddate
openssl x509 -in sansiz.crt -noout -ext subjectAltName || echo "sansiz.crt: SAN yok"
