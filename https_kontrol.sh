#!/usr/bin/env bash
# https_sunucu.py çalışırken yerelden kontrol eder.
set -u
K=sertifikalar/ec256
baglan() {   # ek openssl s_client seçenekleriyle bağlanmayı dener
  echo | openssl s_client -connect 127.0.0.1:8443 -servername localhost -CAfile "$K/kok.crt" -verify_hostname localhost -verify_return_error "$@" 2>&1
}
echo "## curl ile istek"
curl -sS --cacert "$K/kok.crt" -D - https://localhost:8443/
echo "## Sürümler (istemcide eski sürümlere izin verilerek: @SECLEVEL=0)"
for s in tls1 tls1_1 tls1_2 tls1_3; do
  cikti=$(baglan -$s -cipher 'DEFAULT:@SECLEVEL=0')
  if ! echo "$cikti" | grep -q '^CONNECTED'; then
    echo "$s: bağlanamadı (sunucu çalışıyor mu?)"
  elif echo "$cikti" | grep -q 'Cipher is (NONE)'; then
    echo "$s: ret ($(echo "$cikti" | grep -oE 'alert [a-z ]+[a-z]|verify error:[^:]*' | head -1))"
  elif echo "$cikti" | grep -qE '^ *Protocol *: TLSv' && echo "$cikti" | grep -q '^Verification: OK'; then
    echo "$s: kabul"
  else
    echo "$s: belirsiz, çıktıyı elle incele"
  fi
done
echo "## TLS 1.2 CBC takımı (ECDHE ama AEAD değil)"
baglan -tls1_2 -cipher ECDHE-ECDSA-AES128-SHA256 | grep -oE 'alert [a-z ]+[a-z]|Cipher is [^ ]+' | head -1
echo "## TLS 1.2 AEAD takımı"
baglan -tls1_2 -cipher ECDHE-ECDSA-AES128-GCM-SHA256 | grep -oE 'alert [a-z ]+[a-z]|Cipher is [^ ]+' | head -1
echo "## Doğrulama özeti"
baglan | grep -E '^(Verification|Protocol|Negotiated TLS1.3 group)' | sort -u
