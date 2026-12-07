#!/usr/bin/env bash
# Yerel bir openssl s_server açar, s_client ile bağlanıp el sıkışma mesajlarını listeler.
# Kullanım: ./iz.sh [sunucu_grup_listesi]   örn: ./iz.sh P-256
set -euo pipefail
cd sertifikalar/ec256
port=44330
gruplar="${1:-}"
ek=()
[ -n "$gruplar" ] && ek=(-groups "$gruplar")
openssl s_server -quiet -accept "127.0.0.1:$port" -cert sunucu.crt -key sunucu.key \
  -cert_chain ara.crt "${ek[@]}" -naccept 1 >/dev/null 2>&1 &
sleep 0.5
echo Q | openssl s_client -connect "127.0.0.1:$port" -servername localhost \
  -CAfile kok.crt -verify_return_error -msg 2>/dev/null \
  | awk '/^(<<<|>>>)/ && /Handshake|ChangeCipherSpec|Alert/ {
      yon = ($1 == ">>>") ? "istemci -> sunucu" : "sunucu -> istemci"
      boy = "-"
      if (match($0, /length [0-9a-f]+/)) boy = strtonum("0x" substr($0, RSTART + 7, RLENGTH - 7))
      ad = $NF; if ($0 ~ /ChangeCipherSpec/) ad = "ChangeCipherSpec"
      if ($0 ~ /close_notify/) ad = "Alert(close_notify)"
      printf "%-18s %-20s %s\n", yon, ad, boy }'
wait || true
