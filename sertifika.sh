#!/usr/bin/env bash
# Kök CA -> ara CA -> sunucu zinciri üretir (yalnızca yerel deneme için).
# Kullanım: ./sertifika.sh <tur>   tur: ec256 | rsa2048 | rsa4096
set -euo pipefail
tur="${1:-ec256}"
case "$tur" in
  ec256|rsa2048|rsa4096) ;;
  *) echo "bilinmeyen tür: $tur (ec256 | rsa2048 | rsa4096)" >&2; exit 1 ;;
esac
klasor="sertifikalar/$tur"
if [ -e "$klasor/kok.key" ]; then
  echo "$klasor zaten var, üzerine yazmıyorum; yeniden üretmek için klasörü elle sil" >&2
  exit 1
fi
mkdir -p "$klasor"
cd "$klasor"

anahtar_uret() {   # $1 = dosya adı
  case "$tur" in
    ec256)   openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$1" ;;
    rsa2048) openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$1" ;;
    rsa4096) openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out "$1" ;;
  esac
}

# 1) Kök CA: kendi kendini imzalar, 10 yıl geçerli
anahtar_uret kok.key
openssl req -x509 -new -key kok.key -sha256 -days 3650 \
  -subj "/CN=YK Deneme Kok CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -out kok.crt

# 2) Ara CA: kök tarafından imzalanır
anahtar_uret ara.key
openssl req -new -key ara.key -subj "/CN=YK Deneme Ara CA" -out ara.csr
openssl x509 -req -in ara.csr -CA kok.crt -CAkey kok.key -CAcreateserial \
  -days 1825 -sha256 -out ara.crt \
  -extfile <(printf "basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n")

# 3) Sunucu sertifikası: ara CA imzalar, SAN alanında localhost ve 127.0.0.1
anahtar_uret sunucu.key
openssl req -new -key sunucu.key -subj "/CN=localhost" -out sunucu.csr
openssl x509 -req -in sunucu.csr -CA ara.crt -CAkey ara.key -CAcreateserial \
  -days 90 -sha256 -out sunucu.crt \
  -extfile <(printf "subjectAltName=DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\nkeyUsage=critical,digitalSignature,keyEncipherment\n")

# Sunucunun göndereceği zincir: önce kendi sertifikası, sonra ara CA
cat sunucu.crt ara.crt > zincir.crt
rm -f sunucu.csr ara.csr kok.srl ara.srl
chmod 600 ./*.key
openssl verify -CAfile kok.crt -untrusted ara.crt sunucu.crt
