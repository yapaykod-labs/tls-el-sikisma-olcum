#!/usr/bin/env bash
# Sertifikaları üretir ve bütün ölçümleri çalıştırır; çıktılar sonuclar/ altına.
# Yalnızca 127.0.0.1 kullanılır. 44330 portu ve https_sunucu.py için 8443 portu boş olmalı.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p sonuclar
for t in ec256 rsa2048 rsa4096; do [ -e "sertifikalar/$t/kok.key" ] || bash sertifika.sh "$t" >/dev/null 2>&1; done
bash hatali_sertifikalar.sh >/dev/null 2>&1
python3 -I ucuslar.py                                  | tee sonuclar/ucuslar.txt
OPENSSL_CONF=klasik_gruplar.cnf python3 -I ucuslar.py  | tee sonuclar/ucuslar_klasik.txt
python3 -I ham_sonuclar.py varsayilan
OPENSSL_CONF=klasik_gruplar.cnf python3 -I ham_sonuclar.py klasik
python3 -I zaman_olcum.py                              | tee sonuclar/zaman.txt
python3 -I cpu_olcum.py                                | tee sonuclar/cpu.txt
OPENSSL_CONF=klasik_gruplar.cnf python3 -I cpu_olcum.py | tee sonuclar/cpu_klasik.txt
bash iz.sh                                             | tee sonuclar/iz_varsayilan.txt
bash iz.sh P-256                                       | tee sonuclar/iz_p256.txt
python3 -I hatalar.py                                  | tee sonuclar/hatalar.txt
python3 -I uyku_olcum.py                               | tee sonuclar/uyku.txt
python3 -I https_sunucu.py & SUNUCU=$!
sleep 1
bash https_kontrol.sh 2>&1 | grep -v '^Date:' | tee sonuclar/https_kontrol.txt
python3 -I sessiz_baglanti_testi.py | tee sonuclar/sessiz_baglanti.txt
kill "$SUNUCU"; wait "$SUNUCU" 2>/dev/null || true
# Karşılaştırma: minimum_version ve set_ciphers satırları olmayan kopya
python3 -I set_ciphers_yok_sunucu.py & SUNUCU=$!
sleep 1
bash https_kontrol.sh 2>&1 | sed -n '/## Sürümler/,/## Doğrulama/p' | tee sonuclar/https_kontrol_ayarsiz.txt
kill "$SUNUCU"; wait "$SUNUCU" 2>/dev/null || true
