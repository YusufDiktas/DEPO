# Aether GT-1 — Tasarım Sistemi (Design System)

Bu doküman, **Aether GT-1** elektrikli lüks otomobil tanıtım sitesinin görsel kimliğini, erişilebilirlik garantilerini, tipografi hiyerarşisini, bileşen durumlarını, hareket koreografisini ve duyarlı kırılım kurallarını tanımlar. Tek gerçek kaynak (single source of truth) olarak [tokens.css](file:///C:/Users/abdul/.gemini/antigravity/scratch/aether-motors/styles/tokens.css) dosyasındaki CSS özel değişkenleri kullanılır.

---

## 1. Görsel Yönelim

Apple HIG ve keynote sunum estetiğinden ilham alan **sakin, sinematik, karanlık lüks** bir arayüz dili benimsenmiştir:

- **Obsidyen Derinlik Katmanları:** Düz `#000000` yerine zengin `#050507` ana tuval, `#0d0d11` bölüm katmanı ve `#15151b` kart yüzeyi kullanılır. Stüdyo otomobil fotoğrafları sert çerçeve oluşturmadan arka planla organik biçimde bütünleşir.
- **Alabaster & Titanyum Kontrastı:** Metinler yüksek okunabilirliğe sahip alabaster (`#f5f5f7`) ve soğuk titanyum tonlarında (`#b8b8c2`, `#9696a4`) kurgulanır.
- **Ölçülü Cam Efekti (Glassmorphism):** Yapışkan üst çubuk, iç mekân özellik çipleri ve modal panellerinde `backdrop-filter: blur(18px) saturate(160%)` ile yarı saydam katmanlama kullanılır.
- **Disiplinli Negatif Alan:** Her bölümde tek bir ana odak mesajı, sade veri kartları ve cömert dikey boşluk (`--section-py`) bırakılır.
- **Teknolojik Vurgu Rengi:** Elektrikli sürüş ve etkileşimli seçimler için **Buzul Mavisi (`#4da3ff`)** yalnızca aktif durumlarda, odak halkalarında ve bağlantılarda kontrollü biçimde kullanılır.

---

## 2. Renk Paleti ve WCAG AA+ Kontrast Doğrulaması

Tüm metin ve semantik renk çiftleri WCAG 2.1 formülü ile matematiksel olarak doğrulanmıştır (normal metin için minimum hedef **4.5:1**, geniş metin için **3.0:1**).

### Yüzeyler
| Token | Değer | Kullanım |
| --- | --- | --- |
| `--bg-primary` | `#050507` | Ana sayfa tuvali, Hero ve Footer |
| `--bg-elevated` | `#0d0d11` | Alternatif bölüm bantları, modal zemin |
| `--bg-surface` | `#15151b` | Kartlar, konfigüratör paneli, tablo hücreleri |
| `--bg-surface-hover` | `#1d1d26` | Etkileşimli kart / satır hover durumu |
| `--bg-glass` | `rgba(14, 14, 18, 0.72)` | Yapışkan üst navigasyon çubuğu |
| `--bg-glass-strong` | `rgba(10, 10, 14, 0.88)` | Mobil çekmece ve yüksek kontrastlı cam yüzeyler |
| `--bg-glass-chip` | `rgba(24, 24, 32, 0.64)` | İç mekân fotoğrafı üzerindeki özellik etiketleri |
| `--border-subtle` | `rgba(245, 245, 247, 0.10)` | İnce ayırıcılar ve kart kenarlıkları |
| `--border-strong` | `rgba(245, 245, 247, 0.20)` | Aktif olmayan input ve vurgulu ayırıcılar |

### Metin ve Semantik Renkler — Kontrast Oranları
| Token | Değer | `#050507` (Primary) | `#0d0d11` (Elevated) | `#15151b` (Surface) | Seviye |
| --- | --- | ---: | ---: | ---: | --- |
| `--text-primary` | `#f5f5f7` | **18.70:1** | **17.81:1** | **16.70:1** | AAA |
| `--text-secondary` | `#b8b8c2` | **10.35:1** | **9.86:1** | **9.24:1** | AAA |
| `--text-muted` | `#9696a4` | **6.98:1** | **6.65:1** | **6.23:1** | AA+ / AAA |
| `--accent` | `#4da3ff` | **7.76:1** | **7.39:1** | **6.93:1** | AA+ / AAA |
| `--accent-hover` | `#74b9ff` | **9.82:1** | **9.35:1** | **8.77:1** | AAA |
| `--success` | `#34d399` | **10.59:1** | **10.09:1** | **9.46:1** | AAA |
| `--warning` | `#fbbf24` | **12.20:1** | **11.62:1** | **10.89:1** | AAA |
| `--error` | `#f87171` | **7.36:1** | **7.01:1** | **6.57:1** | AA+ / AAA |

### Dolu (Filled) Buton Kontrast Kuralı
> **Önemli:** `--accent` (`#4da3ff`) zemin üzerine beyaz metin kontrastı ~2.4:1 olduğundan **yasaktır**. Dolu butonlarda her zaman koyu mürekkep (`#050507`) kullanılmalıdır.

| Ön Plan | Arka Plan | Kontrast | Seviye |
| --- | --- | ---: | --- |
| `--cta-primary-ink` (`#050507`) | `--cta-primary-bg` (`#f5f5f7`) | **18.70:1** | AAA |
| `--accent-ink` (`#050507`) | `--accent` (`#4da3ff`) | **7.76:1** | AAA |
| `--accent-ink` (`#050507`) | `--accent-hover` (`#74b9ff`) | **9.82:1** | AAA |

### Dış Renk (Paint Swatch) Token'ları
| Token | Değer | Konfigüratör Karşılığı |
| --- | --- | --- |
| `--swatch-obsidian` | `#101116` | Obsidyen Siyah |
| `--swatch-titanium` | `#6e737c` | Titanyum Gri |
| `--swatch-glacier` | `#c8d7e6` | Buzul Beyazı |
| `--swatch-crimson` | `#8f1d2c` | Kızıl Kadife |

---

## 3. Tipografi Hiyerarşisi

Sıfır dış ağ isteği ve sıkı CSP uyumluluğu için yerel sistem öncelikli Apple/Inter yığını kullanılır:
- `--font-display`: `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", "Segoe UI", Roboto, Helvetica, Arial, sans-serif`
- `--font-sans`: `-apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", Roboto, Helvetica, Arial, sans-serif`

| Token | Ölçek (`clamp`) | Yaklaşık Aralık (390px → 1440px) | Önerilen Ağırlık | Satır Yük. / Takip | Kullanım |
| --- | --- | --- | --- | --- | --- |
| `--text-hero` | `clamp(2.75rem, 6.4vw + 0.75rem, 6rem)` | `44px → 96px` | `600–700` | `1.04 / -0.035em` | Hero ana başlık ("Sessizliğin Gücü.") |
| `--text-display` | `clamp(2.125rem, 4vw + 0.65rem, 3.75rem)` | `34px → 60px` | `600` | `1.10 / -0.025em` | Bölüm başlıkları |
| `--text-title` | `clamp(1.375rem, 1.8vw + 0.75rem, 2rem)` | `22px → 32px` | `600` | `1.18 / -0.02em` | Kart / modal / konfigüratör alt başlıkları |
| `--text-lead` | `clamp(1.0625rem, 0.8vw + 0.82rem, 1.375rem)` | `17px → 22px` | `400` | `1.45 / -0.01em` | Hero ve bölüm giriş paragrafları |
| `--text-body` | `clamp(0.9375rem, 0.25vw + 0.88rem, 1.0625rem)` | `15px → 17px` | `400` | `1.55 / 0` | Gövde metni, form alanları, tablo verileri |
| `--text-caption` | `clamp(0.75rem, 0.15vw + 0.71rem, 0.8125rem)` | `12px → 13px` | `500` | `1.4 / 0.02–0.16em` | Eyebrow etiketler, yasal metin, yardımcı notlar |

**Sayısal Hizalama Kuralı:** Performans sayaçları, fiyat (`₺`), menzil (`km`), süre (`sn`) ve şarj grafiği değerlerinde kaymayı önlemek için `font-variant-numeric: tabular-nums` zorunludur.

---

## 4. Bölüm Ritmi ve Bilgi Mimarisi

Sayfa, koyu ve hafif yükseltilmiş yüzeylerin ritmik geçişleriyle tek solukta okunacak bir hikâye akışı sunar:

1. **Yapışkan Üst Çubuk (Header — `64px`):** `AETHER` marka imzası, 5 yumuşak kaydırma bağlantısı, sağda birincil "Test Sürüşü" pill CTA ve mobilde erişilebilir çekmece tetikleyicisi.
2. **Hero (`--bg-primary`):** Tam ekran karanlık stüdyo sahnesi (`assets/hero-obsidian.png`), anıtsal `<h1>`, kısa performans özeti, ikili CTA ve zarif kaydırma işareti.
3. **Tasarım ve Aerodinami (`--bg-elevated`):** Asimetrik editoryal ızgara — `0.19 Cd`, monokok alüminyum/karbon şasi, çerçevesiz akustik cam ve aktif arka difüzör kartları.
4. **Performans Telemetrisi (`--bg-primary`):** 4 sütunlu dev sayısal sayaç bandı (`2.3 sn`, `740 km`, `980 bg`, `12 dk`), görünürlükte `IntersectionObserver` ile animasyonlu artış.
5. **Panoramik İç Mekân (`--bg-elevated`):** Geniş `assets/interior.png` sahnesi üzerinde cam efektli özellik etiketleri (OLED Kokpit, 24-Hoparlör Akustik, Biyometrik İklimlendirme, Seviye 3 Otopilot).
6. **İnteraktif Konfigüratör (`--bg-primary`):** Sol/üstte boya geçişli stüdyo fotoğrafı (`crossfade`), sağ/altta Trim, Boya, Jant ve İç Mekân seçimleri; `POST /api/configure` canlı fiyat/menzil/teslimat özeti ve "Bu Konfigürasyonla Test Sürüşü" CTA'sı.
7. **Menzil ve Şarj Simülatörü (`--bg-elevated`):** Ortam sıcaklığı (`-15°C` → `40°C`) ve seyir hızı (`80` → `150 km/s`) kaydırıcıları, anlık gerçek dünya menzili ve SVG 800V şarj eğrisi (`%10 → %80`).
8. **Teknik Özellikler (`--bg-primary`):** 3 sütunlu karşılaştırma tablosu (Standart / Long Range / Performance); mobilde yatay kaydırılabilir erişilebilir kapsayıcı.
9. **Test Sürüşü Modalı (`--bg-glass-strong` + `--bg-scrim`):** `role="dialog"`, `aria-modal="true"` erişilebilir diyalog; canlı özet (`GET /api/test-drives/summary`), form doğrulaması, onay kodu ekranı ve kod ile rezervasyon sorgulama.
10. **Bülten Şeridi (`--bg-elevated`):** Tek satır e-posta girişi, anlık abonelik / zaten kayıtlı durum bildirimi (`POST /api/newsletter`).
11. **Minimal Footer (`--bg-primary`):** İnce üst çizgi (`--border-subtle`), marka notu, yasal/kurumsal bağlantılar ve telif bilgisi.

---

## 5. Bileşen Durum Matrisi

| Bileşen | Default | Hover | Active / Selected | Focus-Visible | Loading | Empty | Error | Disabled |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Primary Pill CTA** (`#f5f5f7`) | Alabaster zemin, `#050507` metin | `#e2e2e8`, hafif `scale(1.01)` | `scale(0.985)` | `--focus-ring` | Spinner + `aria-busy="true"` | — | — | `%45` opaklık, `cursor: not-allowed` |
| **Accent Pill CTA** (`#4da3ff`) | `#4da3ff` zemin, `#050507` metin | `#74b9ff` | `scale(0.985)` | `--focus-ring` | Metin + döner ikon | — | — | `%45` opaklık |
| **Ghost / Outline CTA** | Şeffaf, `--border-strong` | `rgba(245,245,247,0.08)` | `rgba(245,245,247,0.14)` | `--focus-ring` | Spinner | — | — | `%40` opaklık |
| **Konfigüratör Seçim Kartı / Swatch** | `--bg-surface`, `--border-subtle` | `--bg-surface-hover` | `--border-accent` + `--shadow-glow` | `--focus-ring` | Araç görselinde yumuşak opaklık geçişi | Varsayılan paket seçili | Offline uyarısı (`--warning-soft`) | Seçim kilitli değil; istek sırasında geçici yumuşatma |
| **Form Alanı (`input`, `select`, `textarea`)** | `--bg-surface`, `--border-strong` | Kenarlık parlaklaşır | `--border-accent` | `--focus-ring` | Submit sırasında `disabled` | Yer tutucu `--text-muted` | `--error` kenarlık + `role="alert"` mesaj | `%50` opaklık |
| **Bülten Formu** | Inline input + pill buton | Buton parlaklaşır | — | `--focus-ring` | "Kaydediliyor…" + disabled | E-posta doğrulama uyarısı | `--error-soft` banner | Abone olduktan sonra tekrar gönderimde `already_subscribed` bilgisi |
| **Rezervasyon Sorgulama** | Kod girişi + "Sorgula" | Buton hover | — | `--focus-ring` | "Aranıyor…" | Sonuç alanı gizli | 404 → "Rezervasyon bulunamadı" | Boş kodda gönderim uyarısı |
| **Modal / Mobil Çekmece** | `hidden` / kapalı | Kapat düğmesi hover | Açık (`aria-modal="true"`) | İlk odaklanabilir öğeye focus trap | Submit sırasında kapatma güvenli | — | Üstte `--error-soft` banner | — |

---

## 6. Hareket Koreografisi (Motion Choreography)

Tüm geçişler yalnızca **GPU hızlandırmalı** `transform` ve `opacity` (ve gerektiğinde `backdrop-filter`) özellikleri üzerinde çalışır; `top/left/width/height` animasyonu yapılmaz.

- **Eğriler:**
  - `--ease-apple`: `cubic-bezier(0.22, 1, 0.36, 1)` — Apple keynote tarzı ipeksi yavaşlama (büyük sahne geçişleri, modal girişi, bölüm açılışları).
  - `--ease-out`: `cubic-bezier(0.16, 1, 0.3, 1)` — keskin ve doğrudan tepki veren mikro etkileşimler.
  - `--ease-in-out`: `cubic-bezier(0.65, 0, 0.35, 1)` — boya fotoğrafı `crossfade` geçişleri.
- **Süreler:**
  - `--duration-fast` (`180ms`): hover, focus, pill aktifleşme.
  - `--duration-base` (`320ms`): drawer/modal açılışı, sekme değişimi, kart yükselişi.
  - `--duration-slow` (`620ms`): hero girişi, scroll reveal, konfigüratör fotoğraf çapraz geçişi.
- **Sayaç & Simülatör:** Performans sayaçları `IntersectionObserver` (`threshold: 0.25`) ile yalnızca bir kez canlandırılır. Simülatör SVG şarj eğrisi `stroke-dashoffset` / nokta koordinatlarını akıcı biçimde günceller.
- **Erişilebilirlik (`prefers-reduced-motion: reduce`):** [tokens.css](file:///C:/Users/abdul/.gemini/antigravity/scratch/aether-motors/styles/tokens.css) tüm süre token'larını `0.01ms` değerine çeker, `scroll-behavior: auto` uygular ve animasyon/geçişleri devre dışı bırakır.

---

## 7. Duyarlı Kırılım Noktaları (Responsive Breakpoints)

| Profil | Genişlik | Kapsayıcı & Grid Davranışı |
| --- | --- | --- |
| **Desktop** | `≥ 1200px` (hedef `1440px`) | `--container-max: 1280px`, yatay padding `40px`. Navigasyon bağlantıları tek satır. Konfigüratör 2 sütun (`7fr / 5fr` veya `1.3fr / 1fr`). Performans sayaçları 4 sütun. |
| **Tablet** | `768px – 1199px` (hedef `768px`) | Akışkan padding `28–32px`. Konfigüratör üstte sahne / altta 2x2 seçenek ızgarasına geçer. Performans sayaçları 2x2. Aerodinami bandı sade 2 sütuna iner. |
| **Mobile** | `≤ 767px` (hedef `390px`) | Yatay padding `20px`. Navigasyon bağlantıları hamburger + tam yükseklikli cam çekmeceye taşınır (`aria-expanded`, `Escape` ile kapanır). Hero CTA'ları tam genişlikte dikey yığılır. Teknik özellikler tablosu `overflow-x: auto` ile kaydırılır; **sayfa genelinde sıfır yatay taşma** zorunludur. |

---

## 8. Zorunlu CSS Token Sözleşmesi

`styles/tokens.css` içinde tanımlı ve `styles/main.css` tarafından doğrudan tüketilen temel sözleşme değişkenleri:

- **Renkler:** `--bg-primary`, `--bg-elevated`, `--bg-surface`, `--bg-glass`, `--text-primary`, `--text-secondary`, `--text-muted`, `--accent`, `--accent-hover`, `--border-subtle`, `--success`, `--warning`, `--error`
- **Tipografi:** `--font-display`, `--font-sans`, `--text-hero`, `--text-display`, `--text-title`, `--text-lead`, `--text-body`, `--text-caption`
- **Aralık & Yerleşim:** `--space-xs`, `--space-sm`, `--space-md`, `--space-lg`, `--space-xl`, `--space-2xl`, `--space-3xl`, `--container-max`, `--nav-height`
- **Köşe & Hareket:** `--radius-sm`, `--radius-md`, `--radius-lg`, `--radius-pill`, `--ease-apple`, `--ease-out`, `--duration-fast`, `--duration-base`, `--duration-slow`
- **Yardımcı Ekler:** `--accent-ink`, `--cta-primary-bg`, `--cta-primary-ink`, `--border-strong`, `--border-accent`, `--shadow-sm/md/lg/glow`, `--blur-glass`, `--focus-ring`, `--z-*`
