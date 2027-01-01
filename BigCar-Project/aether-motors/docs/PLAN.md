# Aether GT-1 — Proje Planı ve Mimari Sözleşme

## 1. Proje Kapsamı ve Hedefler

**Aether GT-1**, Apple Keynote estetiğinden ilham alan, %100 Türkçe kullanıcı arayüzüne sahip lüks elektrikli otomobil vitrin ve konfigürasyon web uygulamasıdır.

- **Proje Kök Dizini:** `C:\Users\abdul\.gemini\antigravity\scratch\aether-motors`
- **Çalışma Zamanı:** Python 3.13 standart kütüphanesi (`http.server.ThreadingHTTPServer`, `sqlite3`, `unittest`) — harici `pip` paketi veya Node/npm **yoktur**.
- **Hedef Deneyim:** Karanlık lüks tema (obsidian/charcoal), cam efektli (glassmorphic) navigasyon, akışkan tipografi, gerçek zamanlı konfigüratör, menzil/şarj simülatörü, test sürüşü rezervasyonu (kalıcı SQLite) ve bülten aboneliği.
- **Güvenlik Önceliği:** Path-traversal koruması, parametreli SQL sorguları, XSS'e karşı güvenli DOM oluşturma (`textContent`), PII sızıntısız sorgulama uçları, istek boyutu sınırı (16 KB) ve katı güvenlik başlıkları.

---

## 2. 6-Rol Sahiplik Matrisi

Çakışmaları önlemek için her rolün yalnızca kendisine atanan dosyaları düzenleme yetkisi vardır.

| Rol | Sorumlu | Kesin Dosya Sahipliği | Temel Sorumluluk |
| :--- | :--- | :--- | :--- |
| **Project Manager** | `@pm` | `docs/PLAN.md`, `README.md` | Plan, sözleşme uyumu takibi, bulgu yönlendirme, final dokümantasyon ve özet rapor. *(Kod/stil/test düzenlemez.)* |
| **UI/UX Designer** | `@ui-ux` | `styles/tokens.css`, `docs/DESIGN_SYSTEM.md` | Renk/tipografi/boşluk/hareket token'ları, WCAG AA+ kontrast doğrulaması, tasarım sistemi belgesi, final görsel inceleme. |
| **Backend Developer** | `@backend` | `server.py`, `data/.gitkeep`, `tests/test_api.py` | Threading HTTP sunucu, güvenli statik dosya servisi, SQLite şeması, REST API uçları ve kapsamlı birim testleri. |
| **Frontend Developer** | `@frontend` | `index.html`, `styles/main.css`, `js/app.js` | Semantik Türkçe HTML, responsive Apple-tarzı stil katmanı, konfigüratör, menzil simülatörü, rezervasyon modalı, bülten ve erişilebilirlik. |
| **QA Engineer** | `@qa` | `tests/test_e2e.py` | Canlı sunucu + API + varlık + semantik/ARIA + headless Chrome masaüstü (1440×900) ve mobil (390×844) ekran görüntüsü doğrulaması. *(Uygulama kodunu düzenlemez.)* |
| **Code Reviewer** | `@reviewer` | *Salt Okunur (dosya değiştirmez)* | Güvenlik, doğruluk, edge-case, performans, SQLite thread-safety ve erişilebilirlik denetimi; final onay. |

> **Kural:** Dış görsel varlıklar (`assets/*.png`) koordinatör tarafından sağlanır. Hiçbir rol başka bir rolün dosyasını düzenlemez; düzeltme talepleri `@pm` ve pano üzerinden ilgili sahibe yönlendirilir.

---

## 3. Paylaşılan API Sözleşmesi

Sunucu varsayılan olarak `127.0.0.1:8080` üzerinde dinler (`--port` CLI argümanı veya `PORT` ortam değişkeniyle yapılandırılabilir). Tüm API yanıtları `application/json; charset=utf-8` döner; istek gövdesi üst sınırı **16 KB**'dir. Hata mesajları açık Türkçe olmalıdır.

### 3.1 Güvenlik Başlıkları ve Statik Erişim Kuralları
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Content-Security-Policy` (same-origin script/style/img/font politikası)
- `Cache-Control` (API için `no-store`, statik varlıklar için uygun önbellekleme)
- **Engellenen statik yollar:** `server.py`, `data/`, `tests/`, `docs/`, nokta dosyaları (`.git*` vb.) ve kök dışına çıkan tüm `..` geçişleri (`403`/`404`).

### 3.2 REST Uç Noktaları

| Metot & Yol | İstek Gövdesi | Başarılı Yanıt | Hata Kodları |
| :--- | :--- | :--- | :--- |
| `GET /api/health` | — | `200` `{ status: "ok", service: "aether-motors", version: "1.0.0", db: "connected" }` | `500` |
| `GET /api/models` | — | `200` `{ brand: "AETHER", model: "GT-1", trims, paints, wheels, interiors }` | `500` |
| `POST /api/configure` | `{ trimId, paintId, wheelId, interiorId }` | `200` `{ trimId, paintId, wheelId, interiorId, totalPrice, rangeKm, zeroToHundred, horsepower, deliveryWeeks, imageUrl, currency: "TRY" }` | `400`, `413` |
| `POST /api/test-drives` | `{ fullName, email, phone, city, preferredDate, trimId, notes? }` | `201` `{ confirmationCode, status: "confirmed", city, preferredDate, trimId, createdAt }` | `400`, `413` |
| `GET /api/test-drives/summary` | — | `200` `{ totalReservations, popularTrim }` *(PII içermez)* | `500` |
| `GET /api/test-drives/<confirmationCode>` | — | `200` `{ confirmationCode, city, preferredDate, trimId, status }` *(PII içermez)* | `400`, `404` |
| `POST /api/newsletter` | `{ email }` | `201` `{ status: "subscribed", email }` veya `200` `{ status: "already_subscribed", email }` | `400`, `413` |

### 3.3 Katalog Sabitleri (Tek Doğruluk Kaynağı)

- **Donanım (`trims`):**
  - `standart` — `3.850.000 ₺`, `560 km`, `4.1 sn`, `480 bg`
  - `long-range` — `4.490.000 ₺`, `740 km`, `3.4 sn`, `640 bg`
  - `performance` — `5.290.000 ₺`, `680 km`, `2.3 sn`, `980 bg`
- **Boya (`paints`):**
  - `obsidian` (`0 ₺`, `assets/hero-obsidian.png`)
  - `titanium` (`85.000 ₺`, `assets/hero-titanium.png`)
  - `glacier` (`65.000 ₺`, `assets/hero-glacier.png`)
  - `crimson` (`110.000 ₺`, `assets/hero-crimson.png`)
- **Jant (`wheels`):**
  - `aero-19` (`0 ₺`)
  - `turbine-20` (`95.000 ₺`)
  - `forged-21` (`165.000 ₺`)
- **İç Mekân (`interiors`):**
  - `obsidian-leather` (`0 ₺`)
  - `titanium-wool` (`75.000 ₺`)
  - `alabaster-nappa` (`120.000 ₺`)

### 3.4 Test Edilebilirlik Şartı
`server.py`, `tests/test_api.py` ve `tests/test_e2e.py` dosyalarının izole geçici SQLite veritabanları ve ephemeral (`0`) port ile sunucu ayağa kaldırabilmesi için bir `create_app_server` fabrika fonksiyonu sunmalıdır.

---

## 4. Paylaşılan CSS Token Sözleşmesi

`styles/tokens.css`, `@frontend` (`styles/main.css`) tarafından doğrudan tüketilecek aşağıdaki **zorunlu** CSS özel değişkenlerini tanımlamalıdır:

| Kategori | Zorunlu Değişkenler |
| :--- | :--- |
| **Yüzeyler** | `--bg-primary`, `--bg-elevated`, `--bg-surface`, `--bg-glass` |
| **Metin** | `--text-primary`, `--text-secondary`, `--text-muted` |
| **Vurgu & Durum** | `--accent`, `--accent-hover`, `--border-subtle`, `--success`, `--warning`, `--error` |
| **Tipografi** | `--font-display`, `--font-sans`, `--text-hero`, `--text-display`, `--text-title`, `--text-lead`, `--text-body`, `--text-caption` |
| **Boşluk & Düzen** | `--space-xs`, `--space-sm`, `--space-md`, `--space-lg`, `--space-xl`, `--space-2xl`, `--space-3xl`, `--container-max`, `--nav-height` |
| **Köşe Yarıçapı** | `--radius-sm`, `--radius-md`, `--radius-lg`, `--radius-pill` |
| **Hareket** | `--ease-apple`, `--ease-out`, `--duration-fast`, `--duration-base`, `--duration-slow` |

Ayrıca `prefers-reduced-motion: reduce` ortam sorgusu altında tüm süre ve geçiş token'ları güvenli biçimde indirgenmelidir.

---

## 5. Görsel Varlık (Assets) Sözleşmesi

- `assets/hero-obsidian.png`
- `assets/hero-titanium.png`
- `assets/hero-glacier.png`
- `assets/hero-crimson.png`
- `assets/interior.png`

Tüm yerel görseller anlamlı Türkçe `alt` metnine sahip olmalı; katlama çizgisi (above the fold) altındaki görsellerde `loading="lazy"` kullanılmalıdır.

---

## 6. Kabul Kriterleri

1. **Fonksiyonel Tamlık:**
   - Hero, Tasarım & Aerodinamik (`0.19 Cd`), Performans Telemetrisi (tabular-num animasyonlu sayaçlar), Panoramik İç Mekân, İnteraktif Konfigüratör, Menzil & Şarj Simülatörü (SVG eğri), Teknik Özellikler Karşılaştırma Tablosu, Test Sürüşü Modalı (+ Rezervasyon Sorgulama), Bülten Şeridi ve Minimal Footer eksiksiz çalışır.
   - Konfigüratör `POST /api/configure` sonucunu `tr-TR` para formatıyla gösterir; boya değişiminde gerçek stüdyo görseli yumuşak geçişle güncellenir; çevrimdışı fallback yalnızca sunucu erişilemezse gösterilir.
   - Test sürüşü formu `POST /api/test-drives` sonrası onay kodunu gösterir; `GET /api/test-drives/summary` ve `GET /api/test-drives/<code>` PII sızdırmadan çalışır.
2. **Güvenlik:**
   - `tests/test_api.py` içinde SQL enjeksiyonu, path traversal (`/../server.py`, `/data/aether.db`), aşırı büyük gövde (413), geçersiz payload (400) ve bülten idempotency senaryoları geçer.
   - Frontend'de kullanıcı girdileri için ham `innerHTML` kullanılmaz (`textContent` / güvenli DOM API).
   - Tüm HTTP yanıtlarında zorunlu güvenlik başlıkları bulunur.
3. **Erişilebilirlik & Responsive:**
   - `lang="tr"`, tekil anlamlı `<h1>`, `viewport` meta, `role="dialog"` + `aria-modal="true"` + odak yönetimi + `Escape` ile kapatma, mobil çekmece menüde `aria-expanded`.
   - Desktop (`1440×900`), tablet (`768px`) ve mobil (`390×844`) görünümde sıfır yatay taşma.
   - `prefers-reduced-motion: reduce` desteği ve WCAG AA+ metin kontrastı.
4. **Kalite Kapıları:**
   - `python -m unittest tests/test_api.py -v` %100 geçer.
   - `tests/test_e2e.py` canlı sunucu, varlık kontrolü, uçtan uca API akışı ve headless Chrome ekran görüntüleriyle doğrulanır.
   - `@reviewer` kod denetimi **Onayla** kararı verir (Blocker/Critical bulgu kalmaz).
   - `@ui-ux` görsel/UX inceleme onayı alınır.

---

## 7. Faz Kilometre Taşları

| Faz | Açıklama | Sorumlu Roller | Çıkış Kriteri |
| :--- | :--- | :--- | :--- |
| **Faz 1 — Plan & Paralel İnşa** | `docs/PLAN.md`, `styles/tokens.css` + `docs/DESIGN_SYSTEM.md`, `server.py` + `tests/test_api.py`, `index.html` + `styles/main.css` + `js/app.js` paralel üretilir. | `@pm`, `@ui-ux`, `@backend`, `@frontend` | Tüm sahipli dosyalar diskte, `tests/test_api.py` yeşil, sözleşme uyumu onaylı. |
| **Faz 2 — QA & İnceleme** | E2E test paketi, headless Chrome masaüstü/mobil ekran görüntüleri, UX incelemesi ve salt-okunur güvenlik/kalite kod incelemesi. | `@qa`, `@reviewer`, `@ui-ux` | Tüm bulgular önem derecesiyle panoda raporlanmış. |
| **Faz 3 — Düzeltme & Yeniden Doğrulama** | Kritik/Yüksek/Orta ve uygulanabilir Düşük bulguların ilgili sahiplere yönlendirilmesi, düzeltilmesi, testlerin yeniden koşulması ve yeniden onay. | `@backend`, `@frontend`, `@ui-ux`, `@qa`, `@reviewer`, `@pm` | Blocker/Critical = 0, tüm testler güncel ve yeşil, `@ui-ux` + `@qa` + `@reviewer` onayı tamam. |
| **Faz 4 — Teslim Dokümantasyonu** | `README.md` yazımı ve `@coordinator` için final özet raporu. | `@pm` | `README.md` tamamlandı ve final rapor panoya gönderildi. |
