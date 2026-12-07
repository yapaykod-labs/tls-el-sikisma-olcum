# TLS 1.2 ve 1.3 el sıkışma ölçümü

TLS 1.2 ile TLS 1.3'ün tam el sıkışmasını ve oturum devamını aynı makinede yan yana ölçtük: istemcinin uygulama verisi göndermeden önce sunucuyu kaç kez beklediği (tur sayısı), her uçuşun kaç bayt olduğu, 50 ms RTT'li yerel bir hatta sürenin ne olduğu, sertifika türünün (ECDSA P-256, RSA-2048, RSA-4096) ve OpenSSL 3.5'in varsayılan hibrit post-kuantum anahtar paylaşımının (X25519MLKEM768) etkisi. Ayrıca kendi kurduğumuz kök CA → ara CA → sunucu zinciriyle sık görülen sekiz sertifika hatasını ürettik. Ölçümlerin anlatımı ve yorumları YapayKod'daki makalede:
Makale: https://yapaykod.com/t/80

Bu depo, makaledeki her sayıyı ve her çıktıyı kendi makinende yeniden üretebilmen için var. Her şey yalnızca 127.0.0.1 üzerinde çalışır; hiçbir dış sunucuya bağlanılmaz.

## Sonuçlar

Ortam: AMD Ryzen 9 7950X, Windows 11 üzerinde WSL2 Ubuntu, Python 3.14.4, OpenSSL 3.5.5. Karşılaştırma için Windows'ta Python 3.12.10 + OpenSSL 3.0.16.

### Gecikmeli hatta süre (her yönde 25 ms, RTT 50 ms, 15 tekrarın medyanı, ECDSA P-256)

| Senaryo | TLS el sıkışması | İlk cevap baytına kadar |
|---|---|---|
| TLS 1.2 tam | 102,6 ms (2,1 RTT) | 153,5 ms (3,1 RTT) |
| TLS 1.2 oturum devamı | 51,5 ms (1,0 RTT) | 102,5 ms (2,0 RTT) |
| TLS 1.3 tam | 51,9 ms (1,0 RTT) | 102,8 ms (2,1 RTT) |
| TLS 1.3 oturum devamı | 51,6 ms (1,0 RTT) | 102,9 ms (2,1 RTT) |

Proxy kullanıcı alanında çalıştığı için TCP'nin kendi el sıkışmasını geciktirmez; gerçek ağda buna bir tur eklenir. Depo klasöründen yaptığımız tekrar çalıştırmada değerler ±0,5 ms içinde kaldı (`sonuclar/zaman.txt`).

### Uçuş baytları (MemoryBIO, ağsız, ECDSA P-256)

| Senaryo | İstemci → sunucu | Sunucu → istemci | Tur |
|---|---|---|---|
| TLS 1.2 tam | 209, 93 | 1077, 242 | 2 |
| TLS 1.2 oturum devamı | 517, 51 | 141 | 1 |
| TLS 1.3 tam | 1478, 80 | 2326, 510 | 1 |
| TLS 1.3 oturum devamı | 1749, 80 | 1329, 255 | 1 |

TLS 1.3'teki son sunucu uçuşu (510 / 255 bayt) `NewSessionTicket` biletleridir, istemciyi bekletmez. ECDSA imzalarının DER uzunluğu değiştiği için her çalıştırmada birkaç baytlık fark görülebilir (temiz klasörden tekrar çalıştırmada 2326 → 2323, klasik gruplarla 1237 → 1235).

### Sertifika türüne göre sunucunun ilk uçuşu

| Zincir (sunucu + ara) | TLS 1.2 | TLS 1.3 |
|---|---|---|
| ECDSA P-256 | 1077 | 2326 |
| RSA-2048 | 2054 | 3301 |
| RSA-4096 | 3334 | 4581 |

### Hibrit post-kuantum grubun etkisi (aynı Python ve OpenSSL, yalnızca `klasik_gruplar.cnf` farkı)

| Gruplar | ClientHello | Sunucu ilk uçuşu (TLS 1.3) |
|---|---|---|
| Varsayılan (X25519MLKEM768 + X25519) | 1478 | 2326 |
| Klasik (X25519, P-256) | 246 | 1237 |

### İşlemci süresi (ağsız, 200 tekrarın medyanı, istemci + sunucu, ms)

Varsayılan gruplar (TLS 1.2 X25519, TLS 1.3 X25519MLKEM768 kullanıyor):

| Sertifika | 1.2 tam | 1.2 devam | 1.3 tam | 1.3 devam |
|---|---|---|---|---|
| ECDSA P-256 | 0,45 | 0,06 | 0,67 | 0,41 |
| RSA-2048 | 0,52 | 0,06 | 0,74 | 0,40 |
| RSA-4096 | 1,46 | 0,06 | 1,68 | 0,42 |

Yalnızca klasik gruplar (`klasik_gruplar.cnf`, iki sürümde de X25519):

| Sertifika | 1.2 tam | 1.2 devam | 1.3 tam | 1.3 devam |
|---|---|---|---|---|
| ECDSA P-256 | 0,43 | 0,06 | 0,51 | 0,26 |
| RSA-2048 | 0,51 | 0,06 | 0,58 | 0,26 |
| RSA-4096 | 1,47 | 0,06 | 1,57 | 0,27 |

Bu ölçüm gürültülüdür: `sonuclar/cpu.txt` ve `sonuclar/cpu_klasik.txt`, makine başka işlerle meşgulken temiz klasörden yapılan çalıştırmanın çıktısı ve değerler tablodakinden %30-60 yüksek; sıralama değişmedi. Boşta iki ek çalıştırmada değerler ±0,05 ms içinde kaldı. Mutlak değerleri değil oranları kullan.

### Örnek HTTPS sunucusu (`https_sunucu.py`)

- TLS 1.0 / 1.1: `alert protocol version` ile ret (istemcide `@SECLEVEL=0` ile denendi). `minimum_version` satırı olmadan da ret geldi; OpenSSL 3.x'in varsayılan güvenlik seviyesi bu sürümleri kapatıyor.
- TLS 1.2 CBC takımı `ECDHE-ECDSA-AES128-SHA256`: `set_ciphers` varken ret, satır yokken kabul (`sonuclar/https_kontrol_ayarsiz.txt`).
- El sıkışma `accept()` yerine bağlantının iş parçacığında, 5 sn süre sınırıyla yapılıyor; hiç veri göndermeyen 5 bağlantı açıkken normal istek 2 ms'de cevap aldı (`sonuclar/sessiz_baglanti.txt`).
- HSTS bilerek `max-age=300`: `localhost` için uzun HSTS, tarayıcıdaki bütün yerel portları etkiler.

### Hata senaryoları (`hatalar.py`)

Her satırda hatayı üreten uç yazılı; istemci hatayı fark edince sunucuya uyarı (alert) gönderiyor.

| Senaryo | İstemci | Sunucu |
|---|---|---|
| Doğru kurulum | bağlandı (TLSv1.3) | bağlandı |
| Kök CA istemcide yok (sistem deposu) | unable to get local issuer certificate (20) | TLSV1_ALERT_UNKNOWN_CA |
| Sunucu ara sertifikayı göndermiyor | unable to get local issuer certificate (20) | TLSV1_ALERT_UNKNOWN_CA |
| Yanlış ad | Hostname mismatch (62) | SSLV3_ALERT_BAD_CERTIFICATE |
| SAN yok, CN=localhost | bağlandı (`hostname_checks_common_name` varsayılanı True) | bağlandı |
| Aynısı, CN'ye geri dönüş kapalı | Hostname mismatch (62) | SSLV3_ALERT_BAD_CERTIFICATE |
| Süresi dolmuş | certificate has expired (10) | SSLV3_ALERT_CERTIFICATE_EXPIRED |
| Sürüm uyuşmazlığı (sunucu ≥1.3, istemci ≤1.2) | TLSV1_ALERT_PROTOCOL_VERSION | UNSUPPORTED_PROTOCOL |
| Doğrulama kapalı | bağlandı (CERT_NONE), hiçbir uyarı yok | bağlandı |

Python 3.12 + OpenSSL 3.0.16 ve Python 3.14 + OpenSSL 3.5.5'te çıktı aynı.

### Zamanlayıcı

`uyku_olcum.py`: `asyncio.sleep(0.025)` medyanı Linux'ta (Python 3.14) 25,1 ms, Windows'ta (Python 3.12) 30,9 ms. Windows'ta gecikme deneyi bu yüzden 50 değil yaklaşık 62 ms RTT ile çalışıyor.

## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `sertifika.sh` | `sertifikalar/<tur>/` altında kök CA → ara CA → `localhost` zinciri üretir (`ec256`, `rsa2048`, `rsa4096`); klasör varsa üzerine yazmaz |
| `hatali_sertifikalar.sh` | Süresi dolmuş ve SAN'sız iki bozuk sertifika (OpenSSL 3.4+ gerekir) |
| `ucuslar.py` | İstemci ve sunucuyu MemoryBIO ile ağsız çalıştırır, uçuşları ve tur sayısını yazar |
| `ham_sonuclar.py` | Aynı ölçümü uçuş bazında CSV + JSON olarak `sonuclar/` altına yazar |
| `zaman_olcum.py` | Yerel gecikme proxy'si + TLS sunucusu; 1.2/1.3 tam ve devam sürelerini ölçer |
| `cpu_olcum.py` | El sıkışma başına işlemci süresi |
| `klasik_gruplar.cnf` | `OPENSSL_CONF` ile grup listesini X25519 ve P-256'ya daraltır |
| `iz.sh` | `openssl s_server` / `s_client` ile mesaj sırası; `bash iz.sh P-256` HelloRetryRequest üretir |
| `hatalar.py` | Hata senaryoları; istemci ve sunucu tarafı ayrı |
| `uyku_olcum.py` | `asyncio.sleep` zamanlayıcısının gerçek süresi |
| `https_sunucu.py`, `https_kontrol.sh` | Sıkılaştırılmış küçük HTTPS deneme sunucusu (127.0.0.1:8443) ve kontrolü |
| `sessiz_baglanti_testi.py` | Veri göndermeyen bağlantılar açıkken sunucunun cevap verip vermediği |
| `set_ciphers_yok_sunucu.py` | Karşılaştırma için `minimum_version` ve `set_ciphers` satırları olmayan kopya |
| `hepsini_calistir.sh` | Hepsini sırayla çalıştırır |

## Çalıştırma

Gerekenler: Linux (WSL de olur), bash, Python 3.10+, OpenSSL 3.4+ komut satırı aracı, `curl`, `gawk` (`iz.sh` içindeki `strtonum` için). Ek Python paketi gerekmez. Windows'taki Git Bash'te `sertifika.sh` çalışmaz (yol dönüştürmesi `-subj` değerini bozar, `<( ... )` dosyası açılamaz).

```bash
bash hepsini_calistir.sh
```

Betik sertifikaları `sertifikalar/` altına üretir (bu klasör depoya girmez; özel anahtarlar yalnızca senin makinende kalır), sonuçları `sonuclar/` altına yazar. 44330 ve 8443 portları boş olmalı. Üretilen kök CA'yı sisteminin güven deposuna ekleme; betikler onu istemciye doğrudan verir.

Hibrit grubun etkisini görmek için Python'unun OpenSSL 3.5 veya üstüyle derlenmiş olması gerekir (`python3 -c "import ssl; print(ssl.OPENSSL_VERSION)"`). Daha eski sürümlerde ClientHello zaten küçük çıkar.

`sonuclar/` klasöründeki dosyalar depo klasöründen yaptığımız tekrar çalıştırmanın çıktılarıdır. Sertifikalar yeniden üretildiği için bayt sayıları birkaç bayt, süreler makineye göre değişir. `iz.sh` çıktısında `NewSessionTicket` satırlarının görünüp görünmemesi, istemcinin bağlantıyı ne kadar hızlı kapattığına bağlıdır.

## Sınırlar

- Tek makine, sıfır paket kaybı, yapay ve sabit gecikme. Gerçek ağlarda kayıp ve tıkanıklık süreleri uzatır; tur sayılarını değiştirmez.
- 0-RTT (early data) ölçülmedi; Python'un `ssl` modülünde bunun için arayüz yok.
- İşlemci ölçümü kaba ve gürültülüdür; istemci ve sunucu aynı süreçte, tek çekirdekte çalışır.
- Sertifikalar ve CA tamamen deneme amaçlıdır, gerçek bir kuruma ait değildir.

## Lisans

MIT. Bkz. `LICENSE`.
