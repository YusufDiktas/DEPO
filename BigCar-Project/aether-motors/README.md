# Aether GT-1

Apple Keynote estetiğinden ilham alan, %100 Türkçe kullanıcı arayüzüne sahip lüks elektrikli otomobil vitrin, konfigüratör ve test sürüşü rezervasyon uygulaması.

**Yalnızca Python 3.13 standart kütüphanesi** (`http.server.ThreadingHTTPServer`, `sqlite3`, `unittest`) ile geliştirilmiştir; harici `pip` paketi veya Node/npm bağımlılığı yoktur.

---

## Hızlı Başlangıç

```powershell
cd C:\Users\abdul\.gemini\antigravity\scratch\aether-motors
python server.py
```

Varsayılan adres: `http://127.0.0.1:8080`

Port değiştirme:

```powershell
python server.py --port 9000
# veya
$env:PORT = "9000"; python server.py
```

Veritabanı (`data/aether.db`) ilk çalıştırmada otomatik oluşturulur (SQLite WAL modu).

---

## Öne Çıkan Özellikler

- **Karanlık Lüks Vitrin:** Glassmorphic yapışkan üst menü ve erişilebilir mobil çekmece (`aria-expanded`, odak tuzağı, `Escape`), tam ekran stüdyo hero (`hero-obsidian.png`), aerodinamik bölümü (`0,19 Cd`), animasyonlu telemetri sayaçları (`tabular-nums`) ve panoramik iç mekân vitrini (`interior.png`).
- **İnteraktif Stüdyo Konfigüratörü:** 3 donanım (`standart`, `long-range`, `performance`), 4 boya (`Obsidyen Siyah`, `Titanyum Gri`, `Buzul Beyazı`, `Kızıl Kadife` — gerçek stüdyo görselleriyle crossfade), 3 jant (`aero-19`, `turbine-20`, `forged-21`) ve 3 iç mekân (`obsidian-leather`, `titanium-wool`, `alabaster-nappa`). `POST /api/configure` üzerinden güncel `TRY` fiyat, menzil, 0-100, beygir ve teslimat haftasını hesaplar; sunucu erişilemezse çevrimdışı önizlemeye düşer.
- **Menzil ve 800V Şarj Simülatörü:** Ortam sıcaklığı (`-15°C`..`40°C`) ve sürüş hızı (`80`..`150 km/s`) kaydırıcılarıyla tahmini gerçek dünya menzili ve dinamik SVG şarj eğrisi (`%10 → %80`).
- **Karşılaştırma Tablosu:** Standart / Long Range / Performance için yapışkan ilk sütunlu, mobilde yatay kaydırmalı 3 sütunlu teknik özellikler tablosu.
- **Test Sürüşü Rezervasyonu & Sorgulama:** Erişilebilir modal (`role="dialog"`, odak yönetimi, `Escape`), canlı özet, istemci + sunucu validasyonu, `AET-XXXXXXXX` onay kodu üretimi, kopyalama ve PII sızdırmayan rezervasyon sorgulama.
- **Bülten Aboneliği:** Idempotent e-posta kaydı (`201 subscribed` / `200 already_subscribed`).
- **Güvenlik & Erişilebilirlik:** Katı CSP (`style-src 'self'; font-src 'self' data:; img-src 'self' data:`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, 16 KB gövde sınırı, path-traversal ve symlink engeli, parametreli SQL, sıfır `innerHTML`/`eval`, `prefers-reduced-motion` ve Windows Yüksek Kontrast desteği.

---

## REST API Özeti

Tüm yanıtlar `application/json; charset=utf-8` formatındadır; istek gövdesi üst sınırı **16 KB**'dir ve `POST` uçlarında `Content-Type: application/json` zorunludur.

| Metot & Yol | Açıklama | Başarılı Yanıt |
| :--- | :--- | :--- |
| `GET /api/health` | Servis ve veritabanı sağlık kontrolü | `200` `{ status, service, version, db }` |
| `GET /api/models` | Donanım, boya, jant ve iç mekân kataloğu | `200` `{ brand, model, trims, paints, wheels, interiors }` |
| `POST /api/configure` | Seçili konfigürasyon hesaplama | `200` `{ trimId, paintId, wheelId, interiorId, totalPrice, rangeKm, zeroToHundred, horsepower, deliveryWeeks, imageUrl, currency }` |
| `POST /api/test-drives` | Test sürüşü rezervasyonu oluşturma | `201` `{ confirmationCode, status, city, preferredDate, trimId, createdAt }` |
| `GET /api/test-drives/summary` | PII içermeyen özet istatistik | `200` `{ totalReservations, popularTrim }` |
| `GET /api/test-drives/<code>` | Büyük/küçük harf duyarsız maskeli sorgulama | `200` `{ confirmationCode, city, preferredDate, trimId, status }` (`404` yoksa) |
| `POST /api/newsletter` | Bülten aboneliği (idempotent) | `201` (`subscribed`) / `200` (`already_subscribed`) |

> `server.py`, izole testler için `create_app_server(host, port, db_path=..., static_root=...)` fabrika fonksiyonunu dışa aktarır.

---

## Proje Yapısı

```text
aether-motors/
├── server.py               # ThreadingHTTPServer, SQLite WAL, güvenlik ve REST API
├── index.html              # Semantik Türkçe HTML5 vitrin ve modal yapısı
├── styles/
│   ├── tokens.css          # Renk, tipografi, boşluk, yarıçap ve hareket token'ları
│   └── main.css            # Responsive stil katmanı ve bileşen durumları
├── js/
│   └── app.js              # Konfigüratör, simülatör, modal, erişilebilirlik ve API istemcisi
├── assets/                 # 5 adet 1344x756 stüdyo PNG görseli
│   ├── hero-obsidian.png
│   ├── hero-titanium.png
│   ├── hero-glacier.png
│   ├── hero-crimson.png
│   └── interior.png
├── data/
│   └── .gitkeep            # Çalışma zamanında aether.db burada oluşturulur
├── docs/
│   ├── PLAN.md             # Proje planı, sahiplik matrisi ve sözleşmeler
│   └── DESIGN_SYSTEM.md    # Tasarım sistemi, kontrast ve bileşen rehberi
└── tests/
    ├── test_api.py         # Birim/güvenlik/eşzamanlılık API testleri (10/10)
    └── test_e2e.py         # Canlı sunucu + headless Chrome E2E testleri (5/5)
```

---

## Test Komutları

Backend API testleri:

```powershell
python -m unittest tests/test_api.py -v
```

Uçtan uca (E2E) + headless Chrome testleri:

```powershell
python -m unittest tests/test_e2e.py -v
```

Son doğrulama sonuçları:
- `tests/test_api.py`: **10/10 PASS**
- `tests/test_e2e.py`: **5/5 PASS** (0 JS hatası, 0 konsol hatası, 0 başarısız ağ isteği, 1440×900 masaüstü & 390×844 mobil yatay taşmasız)

---

## Bilinen Sınırlamalar

- **Yerel geliştirme sunucusu:** Python `ThreadingHTTPServer` ve yerel SQLite dosya veritabanı demo/vitrin kullanımı için uygundur; üretim ortamında HTTPS sonlandırmalı ters vekil sunucu (reverse proxy), oran sınırlama (rate limiting) ve yönetilen veritabanı önerilir.
- **E-posta bildirimi yok:** Test sürüşü ve bülten kayıtları SQLite veritabanına yazılır; gerçek SMTP/e-posta gönderimi yapılmaz.
- **Tekil iç mekân görseli:** Konfigüratörde dış boya değişiminde 4 ayrı stüdyo fotoğrafı gösterilir; iç mekân seçeneği fiyat ve teknik metni günceller ancak `assets/interior.png` ortaktır.
- **Küçük parite notu:** `js/app.js` içindeki `isValidEmail()` istemci tarafında `local.length > 64` kontrolünü ayrıca yapmaz; ancak `server.py` bu durumu `400` ile güvenle reddeder.
- **Opsiyonel tipografi notu:** 390px mobilde hero alt başlığında `text-wrap: balance` iyileştirmesi opsiyonel olarak eklenebilir.
- **E2E ortam bağımlılığı:** `tests/test_e2e.py` headless görsel ve DOM doğrulamaları için yerel Google Chrome kurulumu (`C:\Program Files\Google\Chrome\Application\chrome.exe`) bekler.
