# TLS 1.2 ve 1.3 el sıkışma ölçümü

TLS 1.2 ile TLS 1.3'ün tam el sıkışmasını ve oturum devamını aynı makinede yan yana ölçtük: istemcinin uygulama verisi göndermeden önce sunucuyu kaç kez beklediği (tur sayısı), her uçuşun kaç bayt olduğu, 50 ms RTT'li yerel bir hatta sürenin ne olduğu, sertifika türünün (ECDSA P-256, RSA-2048, RSA-4096) ve OpenSSL 3.5'in varsayılan hibrit post-kuantum anahtar paylaşımının (X25519MLKEM768) etkisi. Ayrıca kendi kurduğumuz kök CA → ara CA → sunucu zinciriyle sık görülen sekiz sertifika hatasını ürettik. Ölçümlerin anlatımı ve yorumları YapayKod'daki makalede:
Makale: MAKALE_URL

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

TLS 1.3'teki son sunucu uçuşu (510 / 255 bayt) `NewSessionTicket` biletleridir, istemciyi bekletmez. ECDSA imzalarının DER uzunluğu değiştiği için her çalıştırmada 1-2 baytlık fark görülebilir (tekrar çalıştırmada 1077 → 1079, 2326 → 2325).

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

| Sertifika | 1.2 tam | 1.2 devam | 1.3 tam | 1.3 devam |
|---|---|---|---|---|
| ECDSA P-256 | 0,43 | 0,06 | 0,65 | 0,41 |
| RSA-2048 | 0,50 | 0,06 | 0,75 | 0,41 |
| RSA-4096 | 1,50 | 0,06 | 1,73 | 0,42 |

Bu tablo gürültülüdür: makine başka işlerle meşgulken yapılan tekrar çalıştırmada (`sonuclar/cpu.txt`) değerler %30-60 daha yüksek çıktı. Sıralama değişmedi (RSA-4096 en pahalı, 1.2 devam en ucuz, 1.3 devam 1.3 tamdan ucuz). Mutlak değerleri değil oranları kullan.

### Hata senaryoları (`hatalar.py`)

| Senaryo | Python istemcisinin sonucu |
|---|---|
| Doğru kurulum | bağlandı (TLSv1.3) |
| Kök CA istemcide yok (sistem deposu) | unable to get local issuer certificate (20) |
| Sunucu ara sertifikayı göndermiyor | unable to get local issuer certificate (20) |
| Yanlış ad | Hostname mismatch (62) |
| SAN yok, CN=localhost | bağlandı (`hostname_checks_common_name` varsayılanı True) |
| Aynısı, CN'ye geri dönüş kapalı | Hostname mismatch (62) |
| Süresi dolmuş | certificate has expired (10) |
| Sürüm uyuşmazlığı | UNSUPPORTED_PROTOCOL |
| Doğrulama kapalı | bağlandı (CERT_NONE), hiçbir uyarı yok |

Python 3.12 + OpenSSL 3.0.16 ve Python 3.14 + OpenSSL 3.5.5'te çıktı aynı.

## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `sertifika.sh` | `sertifikalar/<tur>/` altında kök CA → ara CA → `localhost` zinciri üretir (`ec256`, `rsa2048`, `rsa4096`) |
| `hatali_sertifikalar.sh` | Süresi dolmuş ve SAN'sız iki bozuk sertifika (OpenSSL 3.4+ gerekir) |
| `ucuslar.py` | İstemci ve sunucuyu MemoryBIO ile ağsız çalıştırır, uçuşları ve tur sayısını yazar |
| `ham_sonuclar.py` | Aynı ölçümü uçuş bazında CSV + JSON olarak `sonuclar/` altına yazar |
| `zaman_olcum.py` | Yerel gecikme proxy'si + TLS sunucusu; 1.2/1.3 tam ve devam sürelerini ölçer |
| `cpu_olcum.py` | El sıkışma başına işlemci süresi |
| `klasik_gruplar.cnf` | `OPENSSL_CONF` ile grup listesini X25519 ve P-256'ya daraltır |
| `iz.sh` | `openssl s_server` / `s_client` ile mesaj sırası; `bash iz.sh P-256` HelloRetryRequest üretir |
| `hatalar.py` | Sekiz hata senaryosu |
| `https_sunucu.py`, `https_kontrol.sh` | Sıkılaştırılmış küçük HTTPS sunucusu (127.0.0.1:8443) ve kontrolü |
| `hepsini_calistir.sh` | Hepsini sırayla çalıştırır |

## Çalıştırma

Gerekenler: Linux (WSL de olur), Python 3.10+, OpenSSL 3.4+ komut satırı aracı, `curl`. Ek Python paketi gerekmez.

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
