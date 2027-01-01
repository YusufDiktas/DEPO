/* ============================================================================
   Aether GT-1 — Interactive Frontend Application
   Pure vanilla ES6+, safe DOM builders (no innerHTML with dynamic data).
   ============================================================================ */

(() => {
  'use strict';

  const FALLBACK_CATALOG = {
    brand: 'AETHER',
    model: 'GT-1',
    trims: [
      {
        id: 'standart',
        name: 'Standart',
        subtitle: 'Arkadan İtiş (RWD)',
        basePrice: 3850000,
        rangeKm: 560,
        zeroToHundred: 4.1,
        horsepower: 480,
        deliveryWeeks: 10,
        batteryKwh: 82,
      },
      {
        id: 'long-range',
        name: 'Long Range',
        subtitle: 'Dört Çeker (AWD)',
        basePrice: 4490000,
        rangeKm: 740,
        zeroToHundred: 3.4,
        horsepower: 640,
        deliveryWeeks: 12,
        batteryKwh: 108,
      },
      {
        id: 'performance',
        name: 'Performance',
        subtitle: 'Çift Motorlu Performans AWD',
        basePrice: 5290000,
        rangeKm: 680,
        zeroToHundred: 2.3,
        horsepower: 980,
        deliveryWeeks: 14,
        batteryKwh: 108,
      },
    ],
    paints: [
      { id: 'obsidian', name: 'Obsidyen Siyah', price: 0, imageUrl: 'assets/hero-obsidian.png', swatchClass: 'swatch-obsidian' },
      { id: 'titanium', name: 'Titanyum Gri', price: 85000, imageUrl: 'assets/hero-titanium.png', swatchClass: 'swatch-titanium' },
      { id: 'glacier', name: 'Buzul Beyazı', price: 65000, imageUrl: 'assets/hero-glacier.png', swatchClass: 'swatch-glacier' },
      { id: 'crimson', name: 'Kızıl Kadife', price: 110000, imageUrl: 'assets/hero-crimson.png', swatchClass: 'swatch-crimson' },
    ],
    wheels: [
      { id: 'aero-19', name: '19" Aero Akış', price: 0, rangeDeltaKm: 0, deliveryWeeksDelta: 0 },
      { id: 'turbine-20', name: '20" Türbin Siyah', price: 95000, rangeDeltaKm: -15, deliveryWeeksDelta: 1 },
      { id: 'forged-21', name: '21" Dövme Karbon', price: 165000, rangeDeltaKm: -30, deliveryWeeksDelta: 2 },
    ],
    interiors: [
      { id: 'obsidian-leather', name: 'Obsidyen Deri', price: 0, swatchClass: 'swatch-leather-obsidian', deliveryWeeksDelta: 0 },
      { id: 'titanium-wool', name: 'Titanyum Yün Dokuma', price: 75000, swatchClass: 'swatch-wool-titanium', deliveryWeeksDelta: 1 },
      { id: 'alabaster-nappa', name: 'Alabaster Nappa', price: 120000, swatchClass: 'swatch-nappa-alabaster', deliveryWeeksDelta: 2 },
    ],
  };

  const PAINT_LABELS_TR = {
    obsidian: 'Obsidyen Siyah',
    titanium: 'Titanyum Gri',
    glacier: 'Buzul Beyazı',
    crimson: 'Kızıl Kadife',
  };

  const WHEEL_LABELS_TR = {
    'aero-19': '19" Aero Akış',
    'turbine-20': '20" Türbin Siyah',
    'forged-21': '21" Dövme Karbon',
  };

  const INTERIOR_LABELS_TR = {
    'obsidian-leather': 'Obsidyen Deri',
    'titanium-wool': 'Titanyum Yün Dokuma',
    'alabaster-nappa': 'Alabaster Nappa',
  };

  const TRIM_LABELS_TR = {
    standart: 'Standart',
    'long-range': 'Long Range',
    performance: 'Performance',
  };

  const PAINT_SWATCH_MAP = {
    obsidian: 'swatch-obsidian',
    titanium: 'swatch-titanium',
    glacier: 'swatch-glacier',
    crimson: 'swatch-crimson',
  };

  const INTERIOR_SWATCH_MAP = {
    'obsidian-leather': 'swatch-leather-obsidian',
    'titanium-wool': 'swatch-wool-titanium',
    'alabaster-nappa': 'swatch-nappa-alabaster',
  };

  const STATUS_LABELS_TR = {
    confirmed: 'Onaylandı',
    pending: 'Beklemede',
    cancelled: 'İptal Edildi',
  };

  const currencyFmt = new Intl.NumberFormat('tr-TR', {
    style: 'currency',
    currency: 'TRY',
    maximumFractionDigits: 0,
  });

  const numberFmt = new Intl.NumberFormat('tr-TR');
  const decimalFmt = new Intl.NumberFormat('tr-TR', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const state = {
    catalog: FALLBACK_CATALOG,
    selection: {
      trimId: 'long-range',
      paintId: 'obsidian',
      wheelId: 'aero-19',
      interiorId: 'obsidian-leather',
    },
    currentRangeKm: 740,
    activeImgSlot: 'a',
    imgSwapSeq: 0,
    configureSeq: 0,
    defaultDateStr: '',
    lastFocusedElement: null,
    offlineMode: false,
  };

  const EMAIL_REGEX = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.[a-zA-Z]{2,}$/;
  const PHONE_ALLOWED_REGEX = /^[+\d\s().-]+$/;

  function isValidEmail(email) {
    if (!email || email.length > 254) return false;
    if (email.includes('..')) return false;
    const parts = email.split('@');
    if (parts.length !== 2) return false;
    const [local, domain] = parts;
    if (!local || !domain || local.startsWith('.') || local.endsWith('.')) return false;
    if (domain.startsWith('-') || domain.endsWith('-') || domain.startsWith('.')) return false;
    return EMAIL_REGEX.test(email);
  }

  function isValidPhone(phone) {
    if (!phone || !PHONE_ALLOWED_REGEX.test(phone)) return false;
    const digits = phone.replace(/\D/g, '');
    return digits.length >= 10 && digits.length <= 15;
  }

  // Safe DOM helpers
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clearNode(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function formatTRY(value) {
    return currencyFmt.format(Math.round(Number(value) || 0));
  }

  function formatDeltaTRY(value) {
    const n = Number(value) || 0;
    if (n === 0) return 'Standart';
    return `+${formatTRY(n)}`;
  }

  function findById(list, id) {
    return (list || []).find((item) => item.id === id) || (list || [])[0];
  }

  function getPaintName(paint) {
    return PAINT_LABELS_TR[paint.id] || paint.name || paint.id;
  }

  function getWheelName(wheel) {
    return WHEEL_LABELS_TR[wheel.id] || wheel.name || wheel.id;
  }

  function getInteriorName(interior) {
    return INTERIOR_LABELS_TR[interior.id] || interior.name || interior.id;
  }

  function getTrimName(trimId) {
    const found = findById(state.catalog.trims, trimId);
    return TRIM_LABELS_TR[trimId] || (found && found.name) || trimId;
  }

  // Merge backend catalog payload gracefully with Turkish display labels/defaults
  function normalizeCatalog(apiData) {
    if (!apiData || !Array.isArray(apiData.trims) || !apiData.trims.length) {
      return FALLBACK_CATALOG;
    }
    const trims = apiData.trims.map((t) => {
      const fb = findById(FALLBACK_CATALOG.trims, t.id) || {};
      return {
        id: t.id,
        name: t.name || fb.name || t.id,
        subtitle: t.subtitle || fb.subtitle || '',
        basePrice: Number(t.basePrice ?? t.price ?? fb.basePrice ?? 0),
        rangeKm: Number(t.rangeKm ?? fb.rangeKm ?? 0),
        zeroToHundred: Number(t.zeroToHundred ?? fb.zeroToHundred ?? 0),
        horsepower: Number(t.horsepower ?? fb.horsepower ?? 0),
        deliveryWeeks: Number(t.deliveryWeeks ?? fb.deliveryWeeks ?? 8),
        batteryKwh: Number(t.batteryKwh ?? fb.batteryKwh ?? 108),
      };
    });
    const paints = (apiData.paints || FALLBACK_CATALOG.paints).map((p) => {
      const fb = findById(FALLBACK_CATALOG.paints, p.id) || {};
      return {
        id: p.id,
        name: PAINT_LABELS_TR[p.id] || p.name || fb.name || p.id,
        price: Number(p.price ?? fb.price ?? 0),
        imageUrl: p.imageUrl || fb.imageUrl || 'assets/hero-obsidian.png',
        swatchClass: PAINT_SWATCH_MAP[p.id] || 'swatch-obsidian',
      };
    });
    const wheels = (apiData.wheels || FALLBACK_CATALOG.wheels).map((w) => {
      const fb = findById(FALLBACK_CATALOG.wheels, w.id) || {};
      return {
        id: w.id,
        name: WHEEL_LABELS_TR[w.id] || w.name || fb.name || w.id,
        price: Number(w.price ?? fb.price ?? 0),
        rangeDeltaKm: Number(w.rangeDeltaKm ?? w.rangeDelta ?? fb.rangeDeltaKm ?? 0),
        deliveryWeeksDelta: Number(w.deliveryWeeksDelta ?? fb.deliveryWeeksDelta ?? 0),
      };
    });
    const interiors = (apiData.interiors || FALLBACK_CATALOG.interiors).map((i) => {
      const fb = findById(FALLBACK_CATALOG.interiors, i.id) || {};
      return {
        id: i.id,
        name: INTERIOR_LABELS_TR[i.id] || i.name || fb.name || i.id,
        price: Number(i.price ?? fb.price ?? 0),
        swatchClass: INTERIOR_SWATCH_MAP[i.id] || 'swatch-leather-obsidian',
        deliveryWeeksDelta: Number(i.deliveryWeeksDelta ?? fb.deliveryWeeksDelta ?? 0),
      };
    });
    return { brand: apiData.brand || 'AETHER', model: apiData.model || 'GT-1', trims, paints, wheels, interiors };
  }

  // API helper with JSON safety and timeout
  async function apiRequest(url, options = {}) {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 8000);
    try {
      const headers = Object.assign({ Accept: 'application/json' }, options.headers || {});
      if (options.body && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
      }
      const res = await fetch(url, {
        ...options,
        headers,
        signal: controller.signal,
      });
      let data = null;
      const contentType = res.headers.get('content-type') || '';
      if (contentType.includes('application/json')) {
        data = await res.json();
      }
      return { ok: res.ok, status: res.status, data };
    } finally {
      window.clearTimeout(timer);
    }
  }

  // Header scroll state
  function initHeader() {
    const header = document.getElementById('site-header');
    if (!header) return;
    const onScroll = () => {
      header.classList.toggle('is-scrolled', window.scrollY > 24);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  // Mobile Drawer
  let drawerOpener = null;
  function initMobileDrawer() {
    const toggle = document.getElementById('menu-toggle');
    const drawer = document.getElementById('mobile-drawer');
    const closeBtn = document.getElementById('drawer-close');
    if (!toggle || !drawer) return;

    function openDrawer() {
      drawerOpener = document.activeElement;
      drawer.hidden = false;
      toggle.setAttribute('aria-expanded', 'true');
      toggle.setAttribute('aria-label', 'Menüyü kapat');
      document.body.classList.add('modal-open');
      if (closeBtn) closeBtn.focus();
    }

    function closeDrawer(restoreFocus = true) {
      if (drawer.hidden) return;
      drawer.hidden = true;
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'Menüyü aç');
      const modal = document.getElementById('test-drive-modal');
      if (!modal || modal.hidden) {
        document.body.classList.remove('modal-open');
      }
      if (restoreFocus && drawerOpener && typeof drawerOpener.focus === 'function') {
        drawerOpener.focus();
      }
    }

    toggle.addEventListener('click', () => {
      if (drawer.hidden) openDrawer();
      else closeDrawer();
    });

    if (closeBtn) closeBtn.addEventListener('click', () => closeDrawer());

    drawer.querySelectorAll('[data-close-drawer]').forEach((node) => {
      node.addEventListener('click', () => closeDrawer(false));
    });

    document.addEventListener('keydown', (e) => {
      if (drawer.hidden) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        closeDrawer();
        return;
      }
      if (e.key === 'Tab') {
        const focusables = getFocusableElements(drawer);
        if (!focusables.length) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    });
  }

  // Reveal animations & Telemetry counters
  function initScrollEffects() {
    const reveals = document.querySelectorAll('.reveal');
    if (prefersReducedMotion || !('IntersectionObserver' in window)) {
      reveals.forEach((node) => node.classList.add('is-visible'));
    } else {
      const revealObs = new IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible');
              obs.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.14, rootMargin: '0px 0px -40px 0px' }
      );
      reveals.forEach((node) => revealObs.observe(node));
    }

    const telemetryGrid = document.getElementById('telemetry-grid');
    if (!telemetryGrid) return;

    const counters = telemetryGrid.querySelectorAll('[data-count-to]');
    const formatCounter = (val, decimals) =>
      decimals > 0 ? decimalFmt.format(val) : numberFmt.format(Math.round(val));

    if (prefersReducedMotion || !('IntersectionObserver' in window)) {
      counters.forEach((node) => {
        const target = parseFloat(node.dataset.countTo || '0');
        const decimals = parseInt(node.dataset.decimals || '0', 10);
        node.textContent = formatCounter(target, decimals);
      });
      return;
    }

    let animated = false;
    const countObs = new IntersectionObserver(
      (entries, obs) => {
        if (animated) return;
        if (entries.some((e) => e.isIntersecting)) {
          animated = true;
          obs.disconnect();
          counters.forEach((node) => animateCounter(node, formatCounter));
        }
      },
      { threshold: 0.3 }
    );
    countObs.observe(telemetryGrid);
  }

  function animateCounter(node, formatter) {
    const target = parseFloat(node.dataset.countTo || '0');
    const decimals = parseInt(node.dataset.decimals || '0', 10);
    const duration = 1200;
    const start = performance.now();

    function frame(now) {
      const t = Math.min(1, (now - start) / duration);
      // easeOutExpo-inspired smooth deceleration
      const eased = t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
      node.textContent = formatter(target * eased, decimals);
      if (t < 1) {
        window.requestAnimationFrame(frame);
      }
    }
    window.requestAnimationFrame(frame);
  }

  // Configurator rendering
  function renderConfiguratorOptions() {
    const trimBox = document.getElementById('trim-options');
    const paintBox = document.getElementById('paint-options');
    const wheelBox = document.getElementById('wheel-options');
    const interiorBox = document.getElementById('interior-options');
    if (!trimBox || !paintBox || !wheelBox || !interiorBox) return;

    function enableRovingRadioGroup(container) {
      if (!container || container.dataset.rovingInit) return;
      container.dataset.rovingInit = '1';
      container.addEventListener('keydown', (e) => {
        const keys = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp', 'Home', 'End'];
        if (!keys.includes(e.key)) return;
        const radios = Array.from(container.querySelectorAll('[role="radio"]'));
        if (!radios.length) return;
        const idx = radios.indexOf(document.activeElement);
        if (idx === -1) return;
        e.preventDefault();
        let nextIdx = idx;
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') nextIdx = (idx + 1) % radios.length;
        else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') nextIdx = (idx - 1 + radios.length) % radios.length;
        else if (e.key === 'Home') nextIdx = 0;
        else if (e.key === 'End') nextIdx = radios.length - 1;
        const target = radios[nextIdx];
        target.click();
        target.focus();
      });
    }

    enableRovingRadioGroup(trimBox);
    enableRovingRadioGroup(paintBox);
    enableRovingRadioGroup(wheelBox);
    enableRovingRadioGroup(interiorBox);

    clearNode(trimBox);
    state.catalog.trims.forEach((trim) => {
      const btn = el('button', 'option-card');
      btn.type = 'button';
      btn.setAttribute('role', 'radio');
      btn.dataset.trimId = trim.id;
      const isSelected = state.selection.trimId === trim.id;
      btn.classList.toggle('is-selected', isSelected);
      btn.setAttribute('aria-checked', String(isSelected));
      btn.tabIndex = isSelected ? 0 : -1;

      const main = el('div', 'option-card-main');
      main.appendChild(el('span', 'option-name', trim.name));
      const metaText = `${numberFmt.format(trim.rangeKm)} km · ${decimalFmt.format(trim.zeroToHundred)} sn · ${trim.horsepower} bg`;
      main.appendChild(el('span', 'option-meta tabular-nums', metaText));

      const price = el('span', 'option-price tabular-nums', formatTRY(trim.basePrice));
      btn.append(main, price);
      btn.addEventListener('click', () => {
        state.selection.trimId = trim.id;
        syncConfiguratorSelection();
      });
      trimBox.appendChild(btn);
    });

    clearNode(paintBox);
    state.catalog.paints.forEach((paint) => {
      const btn = el('button', 'swatch-btn');
      btn.type = 'button';
      btn.setAttribute('role', 'radio');
      btn.dataset.paintId = paint.id;
      const isSelected = state.selection.paintId === paint.id;
      btn.classList.toggle('is-selected', isSelected);
      btn.setAttribute('aria-checked', String(isSelected));
      btn.tabIndex = isSelected ? 0 : -1;

      const dot = el('span', `swatch-dot ${paint.swatchClass}`);
      dot.setAttribute('aria-hidden', 'true');

      const main = el('div', 'option-card-main');
      main.appendChild(el('span', 'option-name', getPaintName(paint)));
      main.appendChild(el('span', 'option-meta tabular-nums', formatDeltaTRY(paint.price)));
      btn.append(dot, main);
      btn.addEventListener('click', () => {
        state.selection.paintId = paint.id;
        syncConfiguratorSelection();
      });
      paintBox.appendChild(btn);
    });

    clearNode(wheelBox);
    state.catalog.wheels.forEach((wheel) => {
      const btn = el('button', 'compact-option-btn');
      btn.type = 'button';
      btn.setAttribute('role', 'radio');
      btn.dataset.wheelId = wheel.id;
      const isSelected = state.selection.wheelId === wheel.id;
      btn.classList.toggle('is-selected', isSelected);
      btn.setAttribute('aria-checked', String(isSelected));
      btn.tabIndex = isSelected ? 0 : -1;

      btn.appendChild(createWheelIcon(wheel.id));
      btn.appendChild(el('span', 'compact-option-name', getWheelName(wheel)));
      btn.appendChild(el('span', 'compact-option-price tabular-nums', formatDeltaTRY(wheel.price)));
      btn.addEventListener('click', () => {
        state.selection.wheelId = wheel.id;
        syncConfiguratorSelection();
      });
      wheelBox.appendChild(btn);
    });

    clearNode(interiorBox);
    state.catalog.interiors.forEach((interior) => {
      const btn = el('button', 'compact-option-btn');
      btn.type = 'button';
      btn.setAttribute('role', 'radio');
      btn.dataset.interiorId = interior.id;
      const isSelected = state.selection.interiorId === interior.id;
      btn.classList.toggle('is-selected', isSelected);
      btn.setAttribute('aria-checked', String(isSelected));
      btn.tabIndex = isSelected ? 0 : -1;

      const dot = el('span', `swatch-dot ${interior.swatchClass}`);
      dot.setAttribute('aria-hidden', 'true');
      btn.appendChild(dot);
      btn.appendChild(el('span', 'compact-option-name', getInteriorName(interior)));
      btn.appendChild(el('span', 'compact-option-price tabular-nums', formatDeltaTRY(interior.price)));
      btn.addEventListener('click', () => {
        state.selection.interiorId = interior.id;
        syncConfiguratorSelection();
      });
      interiorBox.appendChild(btn);
    });
  }

  function createWheelIcon(wheelId) {
    const svgNS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('width', '28');
    svg.setAttribute('height', '28');
    svg.setAttribute('viewBox', '0 0 28 28');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('aria-hidden', 'true');

    const outer = document.createElementNS(svgNS, 'circle');
    outer.setAttribute('cx', '14');
    outer.setAttribute('cy', '14');
    outer.setAttribute('r', '11');
    outer.setAttribute('stroke', 'currentColor');
    outer.setAttribute('stroke-width', '1.6');
    svg.appendChild(outer);

    const hub = document.createElementNS(svgNS, 'circle');
    hub.setAttribute('cx', '14');
    hub.setAttribute('cy', '14');
    hub.setAttribute('r', '2.5');
    hub.setAttribute('fill', 'currentColor');
    svg.appendChild(hub);

    const spokeCount = wheelId === 'aero-19' ? 5 : wheelId === 'turbine-20' ? 7 : 10;
    for (let i = 0; i < spokeCount; i++) {
      const angle = (i * 2 * Math.PI) / spokeCount;
      const line = document.createElementNS(svgNS, 'line');
      line.setAttribute('x1', String(14 + Math.cos(angle) * 3));
      line.setAttribute('y1', String(14 + Math.sin(angle) * 3));
      line.setAttribute('x2', String(14 + Math.cos(angle) * 10.5));
      line.setAttribute('y2', String(14 + Math.sin(angle) * 10.5));
      line.setAttribute('stroke', 'currentColor');
      line.setAttribute('stroke-width', spokeCount > 7 ? '1.1' : '1.4');
      svg.appendChild(line);
    }
    return svg;
  }

  function crossfadeStudioImage(imageUrl, altText) {
    const imgA = document.getElementById('config-img-a');
    const imgB = document.getElementById('config-img-b');
    if (!imgA || !imgB) return;

    const seq = ++state.imgSwapSeq;
    const currentEl = state.activeImgSlot === 'a' ? imgA : imgB;
    const nextEl = state.activeImgSlot === 'a' ? imgB : imgA;

    // Cancel any in-flight swap handler so stale loads cannot overwrite current selection
    nextEl.onload = null;
    nextEl.onerror = null;

    if (currentEl.getAttribute('src') === imageUrl) {
      currentEl.alt = altText;
      return;
    }

    const activate = () => {
      if (seq !== state.imgSwapSeq) return;
      nextEl.alt = altText;
      nextEl.removeAttribute('aria-hidden');
      nextEl.classList.add('is-active');
      currentEl.classList.remove('is-active');
      currentEl.setAttribute('aria-hidden', 'true');
      state.activeImgSlot = state.activeImgSlot === 'a' ? 'b' : 'a';
    };

    nextEl.onload = activate;
    nextEl.onerror = () => {
      if (seq === state.imgSwapSeq) nextEl.onload = null;
    };
    nextEl.src = imageUrl;
    if (nextEl.complete && nextEl.naturalWidth > 0) {
      nextEl.onload = null;
      activate();
    }
  }

  function computeLocalConfiguration(sel) {
    const trim = findById(state.catalog.trims, sel.trimId);
    const paint = findById(state.catalog.paints, sel.paintId);
    const wheel = findById(state.catalog.wheels, sel.wheelId);
    const interior = findById(state.catalog.interiors, sel.interiorId);
    const wheelPenalty = wheel.rangeDeltaKm !== undefined ? wheel.rangeDeltaKm : wheel.id === 'turbine-20' ? -15 : wheel.id === 'forged-21' ? -30 : 0;
    const deliveryWeeks =
      trim.deliveryWeeks + Number(wheel.deliveryWeeksDelta || 0) + Number(interior.deliveryWeeksDelta || 0);
    return {
      trimId: trim.id,
      paintId: paint.id,
      wheelId: wheel.id,
      interiorId: interior.id,
      totalPrice: trim.basePrice + paint.price + wheel.price + interior.price,
      rangeKm: Math.max(400, trim.rangeKm + wheelPenalty),
      zeroToHundred: trim.zeroToHundred,
      horsepower: trim.horsepower,
      deliveryWeeks,
      imageUrl: paint.imageUrl || 'assets/hero-obsidian.png',
    };
  }

  function applyConfigurationToUI(cfg, isOffline) {
    const trim = findById(state.catalog.trims, cfg.trimId);
    const paint = findById(state.catalog.paints, cfg.paintId);
    const wheel = findById(state.catalog.wheels, cfg.wheelId);
    const interior = findById(state.catalog.interiors, cfg.interiorId);

    state.currentRangeKm = Number(cfg.rangeKm) || trim.rangeKm;

    const priceEl = document.getElementById('cfg-price');
    const rangeEl = document.getElementById('cfg-range');
    const zeroEl = document.getElementById('cfg-zero');
    const hpEl = document.getElementById('cfg-hp');
    const delivEl = document.getElementById('cfg-delivery');
    const badgeEl = document.getElementById('config-badge-text');
    const offlineEl = document.getElementById('config-offline-note');

    if (priceEl) priceEl.textContent = formatTRY(cfg.totalPrice);
    if (rangeEl) rangeEl.textContent = `${numberFmt.format(cfg.rangeKm)} km`;
    if (zeroEl) zeroEl.textContent = `${decimalFmt.format(cfg.zeroToHundred)} sn`;
    if (hpEl) hpEl.textContent = `${numberFmt.format(cfg.horsepower)} bg`;
    if (delivEl) delivEl.textContent = `~${cfg.deliveryWeeks} hafta`;
    if (badgeEl) badgeEl.textContent = `${trim.name} · ${getPaintName(paint)}`;
    if (offlineEl) offlineEl.hidden = !isOffline;

    const trimLabel = document.getElementById('selected-trim-label');
    const paintLabel = document.getElementById('selected-paint-label');
    const wheelLabel = document.getElementById('selected-wheel-label');
    const intLabel = document.getElementById('selected-interior-label');
    if (trimLabel) trimLabel.textContent = trim.name;
    if (paintLabel) paintLabel.textContent = getPaintName(paint);
    if (wheelLabel) wheelLabel.textContent = getWheelName(wheel);
    if (intLabel) intLabel.textContent = getInteriorName(interior);

    const imgUrl = cfg.imageUrl || paint.imageUrl || 'assets/hero-obsidian.png';
    crossfadeStudioImage(imgUrl, `${getPaintName(paint)} Aether GT-1 ${trim.name} stüdyo görünümü`);

    updateSimulator();
  }

  function updateOptionSelectionStates() {
    document.querySelectorAll('#trim-options .option-card').forEach((btn) => {
      const sel = btn.dataset.trimId === state.selection.trimId;
      btn.classList.toggle('is-selected', sel);
      btn.setAttribute('aria-checked', String(sel));
      btn.tabIndex = sel ? 0 : -1;
    });
    document.querySelectorAll('#paint-options .swatch-btn').forEach((btn) => {
      const sel = btn.dataset.paintId === state.selection.paintId;
      btn.classList.toggle('is-selected', sel);
      btn.setAttribute('aria-checked', String(sel));
      btn.tabIndex = sel ? 0 : -1;
    });
    document.querySelectorAll('#wheel-options .compact-option-btn').forEach((btn) => {
      const sel = btn.dataset.wheelId === state.selection.wheelId;
      btn.classList.toggle('is-selected', sel);
      btn.setAttribute('aria-checked', String(sel));
      btn.tabIndex = sel ? 0 : -1;
    });
    document.querySelectorAll('#interior-options .compact-option-btn').forEach((btn) => {
      const sel = btn.dataset.interiorId === state.selection.interiorId;
      btn.classList.toggle('is-selected', sel);
      btn.setAttribute('aria-checked', String(sel));
      btn.tabIndex = sel ? 0 : -1;
    });
  }

  async function syncConfiguratorSelection() {
    updateOptionSelectionStates();
    const seq = ++state.configureSeq;
    const localCfg = computeLocalConfiguration(state.selection);

    // Apply immediately for ultra-responsive feel
    applyConfigurationToUI(localCfg, state.offlineMode);

    try {
      const res = await apiRequest('/api/configure', {
        method: 'POST',
        body: JSON.stringify(state.selection),
      });
      if (seq !== state.configureSeq) return;
      if (res.ok && res.data && typeof res.data.totalPrice === 'number') {
        state.offlineMode = false;
        applyConfigurationToUI(res.data, false);
      } else if (res.status >= 500) {
        state.offlineMode = true;
        applyConfigurationToUI(localCfg, true);
      } else {
        // 4xx client/validation response: server is online, do not show offline banner
        state.offlineMode = false;
        applyConfigurationToUI(localCfg, false);
      }
    } catch {
      if (seq !== state.configureSeq) return;
      state.offlineMode = true;
      applyConfigurationToUI(localCfg, true);
    }
  }

  async function initConfigurator() {
    renderConfiguratorOptions();
    applyConfigurationToUI(computeLocalConfiguration(state.selection), false);

    // Buttons across table & footer that preselect trim and jump to configurator
    document.querySelectorAll('[data-select-trim]').forEach((node) => {
      node.addEventListener('click', (e) => {
        const trimId = node.dataset.selectTrim;
        if (!trimId) return;
        state.selection.trimId = trimId;
        syncConfiguratorSelection();
        if (node.tagName === 'BUTTON') {
          const target = document.getElementById('konfigurator');
          if (target) target.scrollIntoView({ behavior: prefersReducedMotion ? 'auto' : 'smooth' });
        } else {
          e.preventDefault();
          const target = document.getElementById('konfigurator');
          if (target) target.scrollIntoView({ behavior: prefersReducedMotion ? 'auto' : 'smooth' });
        }
      });
    });

    const cfgCta = document.getElementById('btn-config-test-drive');
    if (cfgCta) {
      cfgCta.addEventListener('click', () => {
        openModal('book', state.selection.trimId);
      });
    }

    // Fetch live model catalog from backend
    try {
      const res = await apiRequest('/api/models');
      if (res.ok && res.data && Array.isArray(res.data.trims)) {
        state.offlineMode = false;
        state.catalog = normalizeCatalog(res.data);
        renderConfiguratorOptions();
        await syncConfiguratorSelection();
      } else {
        state.offlineMode = true;
        applyConfigurationToUI(computeLocalConfiguration(state.selection), true);
      }
    } catch {
      state.offlineMode = true;
      applyConfigurationToUI(computeLocalConfiguration(state.selection), true);
    }
  }

  // Range & Charging Simulator
  function updateSimulator() {
    const tempInput = document.getElementById('sim-temp');
    const speedInput = document.getElementById('sim-speed');
    if (!tempInput || !speedInput) return;

    const temp = Number(tempInput.value);
    const speed = Number(speedInput.value);

    const tempOut = document.getElementById('sim-temp-out');
    const speedOut = document.getElementById('sim-speed-out');
    if (tempOut) tempOut.textContent = `${temp}°C`;
    if (speedOut) speedOut.textContent = `${speed} km/s`;

    // Temperature efficiency factor (peak ~20-24°C)
    let tempFactor = 1.0;
    if (temp < 20) {
      tempFactor = Math.max(0.66, 1 - (20 - temp) * 0.0085);
    } else if (temp > 24) {
      tempFactor = Math.max(0.84, 1 - (temp - 24) * 0.0055);
    }

    // Aerodynamic speed efficiency factor (ref ~95 km/s)
    const speedFactor = Math.max(0.62, Math.min(1.08, 1 - (speed - 95) * 0.0058));

    const combinedFactor = Math.max(0.5, Math.min(1.05, tempFactor * speedFactor));
    const baseRange = state.currentRangeKm || 740;
    const estRange = Math.round(baseRange * combinedFactor);
    const efficiencyPct = Math.round(combinedFactor * 100);

    const selectedTrim = findById(state.catalog.trims, state.selection.trimId);
    const batteryKwh = Number(selectedTrim && selectedTrim.batteryKwh) || (state.selection.trimId === 'standart' ? 82 : 108);
    const consumption = Math.max(11.5, Math.min(34, (batteryKwh * 100) / Math.max(1, estRange)));

    const trimPill = document.getElementById('sim-trim-pill');
    const rangeVal = document.getElementById('sim-range-val');
    const effVal = document.getElementById('sim-efficiency');
    const consVal = document.getElementById('sim-consumption');

    if (trimPill) trimPill.textContent = getTrimName(state.selection.trimId);
    if (rangeVal) rangeVal.textContent = numberFmt.format(estRange);
    if (effVal) effVal.textContent = `%${efficiencyPct}`;
    if (consVal) consVal.textContent = `${decimalFmt.format(consumption)} kWh/100 km`;

    // Charging curve adjusts slightly in freezing weather
    const coldPenalty = temp < 5 ? (5 - temp) * 0.015 : 0;
    const peakKw = Math.round(Math.max(240, (state.selection.trimId === 'standart' ? 310 : 350) * (1 - coldPenalty)));
    const baseTime = state.selection.trimId === 'standart' ? 16 : 12;
    const chargeMin = Math.round(baseTime + (temp < 5 ? (5 - temp) * 0.25 : 0));
    const gainKm = Math.round((estRange * 0.7) * Math.min(1, 10 / chargeMin));

    const timeEl = document.getElementById('charge-time-val');
    const peakEl = document.getElementById('charge-peak-val');
    const gainEl = document.getElementById('charge-gain-val');
    const precondEl = document.getElementById('charge-precond-val');
    if (timeEl) timeEl.textContent = `${chargeMin} dk`;
    if (peakEl) peakEl.textContent = `${peakKw} kW`;
    if (gainEl) gainEl.textContent = `+${numberFmt.format(gainKm)} km`;
    if (precondEl) precondEl.textContent = temp < 5 ? 'Ön ısıtma önerilir' : 'Hazır';

    drawChargingCurve(peakKw);
  }

  function drawChargingCurve(peakKw) {
    const line = document.getElementById('charge-line');
    const area = document.getElementById('charge-area');
    const dot = document.getElementById('charge-peak-dot');
    const label = document.getElementById('charge-peak-label');
    if (!line || !area) return;

    const x0 = 48;
    const x1 = 438;
    const yBottom = 192;
    const mapY = (kw) => {
      const clamped = Math.max(80, Math.min(360, kw));
      return yBottom - ((clamped - 70) / (360 - 70)) * (yBottom - 24);
    };

    const p1 = { x: x0, y: mapY(peakKw * 0.84) };
    const p2 = { x: x0 + (x1 - x0) * 0.14, y: mapY(peakKw) };
    const p3 = { x: x0 + (x1 - x0) * 0.48, y: mapY(peakKw * 0.92) };
    const p4 = { x: x0 + (x1 - x0) * 0.74, y: mapY(peakKw * 0.68) };
    const p5 = { x: x1, y: mapY(peakKw * 0.42) };

    const pathD = [
      `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`,
      `C ${(p1.x + 18).toFixed(1)} ${p1.y.toFixed(1)}, ${(p2.x - 16).toFixed(1)} ${p2.y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`,
      `C ${(p2.x + 56).toFixed(1)} ${p2.y.toFixed(1)}, ${(p3.x - 42).toFixed(1)} ${p3.y.toFixed(1)}, ${p3.x.toFixed(1)} ${p3.y.toFixed(1)}`,
      `C ${(p3.x + 52).toFixed(1)} ${(p3.y + 8).toFixed(1)}, ${(p4.x - 36).toFixed(1)} ${(p4.y - 14).toFixed(1)}, ${p4.x.toFixed(1)} ${p4.y.toFixed(1)}`,
      `C ${(p4.x + 42).toFixed(1)} ${(p4.y + 18).toFixed(1)}, ${(p5.x - 28).toFixed(1)} ${(p5.y - 4).toFixed(1)}, ${p5.x.toFixed(1)} ${p5.y.toFixed(1)}`,
    ].join(' ');

    const areaD = `${pathD} L ${x1} ${yBottom} L ${x0} ${yBottom} Z`;

    line.setAttribute('d', pathD);
    area.setAttribute('d', areaD);
    if (dot) {
      dot.setAttribute('cx', p2.x.toFixed(1));
      dot.setAttribute('cy', p2.y.toFixed(1));
    }
    if (label) {
      label.setAttribute('x', (p2.x + 12).toFixed(1));
      label.setAttribute('y', Math.max(18, p2.y - 2).toFixed(1));
      label.textContent = `${peakKw} kW tepe`;
    }
  }

  function initSimulator() {
    const tempInput = document.getElementById('sim-temp');
    const speedInput = document.getElementById('sim-speed');
    if (!tempInput || !speedInput) return;

    const presets = document.querySelectorAll('.preset-chip');
    const clearPresetActive = () => presets.forEach((p) => p.classList.remove('is-active'));

    tempInput.addEventListener('input', () => {
      clearPresetActive();
      updateSimulator();
    });
    speedInput.addEventListener('input', () => {
      clearPresetActive();
      updateSimulator();
    });

    presets.forEach((btn) => {
      btn.addEventListener('click', () => {
        tempInput.value = btn.dataset.temp || '20';
        speedInput.value = btn.dataset.speed || '110';
        clearPresetActive();
        btn.classList.add('is-active');
        updateSimulator();
      });
    });

    updateSimulator();
  }

  // Test Drive Modal & Lookup
  function getFocusableElements(container) {
    return Array.from(
      container.querySelectorAll('a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])')
    ).filter((node) => !node.hidden && node.offsetParent !== null);
  }

  function setActiveModalTab(tabName) {
    const tabBook = document.getElementById('tab-book');
    const tabLookup = document.getElementById('tab-lookup');
    const panelBook = document.getElementById('panel-book');
    const panelLookup = document.getElementById('panel-lookup');
    const title = document.getElementById('modal-title');
    if (!tabBook || !tabLookup || !panelBook || !panelLookup) return;

    const isBook = tabName !== 'lookup';
    tabBook.classList.toggle('is-active', isBook);
    tabBook.setAttribute('aria-selected', String(isBook));
    tabBook.tabIndex = isBook ? 0 : -1;
    tabLookup.classList.toggle('is-active', !isBook);
    tabLookup.setAttribute('aria-selected', String(!isBook));
    tabLookup.tabIndex = isBook ? -1 : 0;
    panelBook.hidden = !isBook;
    panelLookup.hidden = isBook;
    if (title) title.textContent = isBook ? 'Test Sürüşü Planla' : 'Rezervasyon Sorgula';
  }

  async function refreshReservationSummary() {
    const pill = document.getElementById('modal-summary-pill');
    const text = document.getElementById('modal-summary-text');
    if (!pill || !text) return;

    try {
      const res = await apiRequest('/api/test-drives/summary');
      if (res.ok && res.data && typeof res.data.totalReservations === 'number') {
        const count = res.data.totalReservations;
        const popular = res.data.popularTrim ? getTrimName(res.data.popularTrim) : 'Long Range';
        text.textContent =
          count > 0
            ? `${numberFmt.format(count)} rezervasyon alındı · En popüler: ${popular}`
            : `İlk test sürüşü rezervasyonunuzu oluşturun · Popüler: ${popular}`;
        pill.hidden = false;
      } else {
        pill.hidden = true;
      }
    } catch {
      pill.hidden = true;
    }
  }

  function openModal(initialTab = 'book', preselectTrimId = null) {
    const modal = document.getElementById('test-drive-modal');
    if (!modal) return;

    state.lastFocusedElement = document.activeElement;
    modal.hidden = false;
    document.body.classList.add('modal-open');

    // Reset success/form view when opening fresh booking tab
    const form = document.getElementById('test-drive-form');
    const successCard = document.getElementById('td-success-card');
    const errBanner = document.getElementById('td-error-banner');
    if (form && successCard && initialTab === 'book') {
      form.hidden = false;
      successCard.hidden = true;
    }
    if (errBanner) {
      errBanner.hidden = true;
      errBanner.textContent = '';
    }

    const trimSelect = document.getElementById('td-trim');
    if (trimSelect) {
      trimSelect.value = preselectTrimId || state.selection.trimId || 'long-range';
    }

    setActiveModalTab(initialTab);
    refreshReservationSummary();

    window.setTimeout(() => {
      const targetId = initialTab === 'lookup' ? 'lookup-code' : 'td-name';
      const firstField = document.getElementById(targetId);
      if (firstField) firstField.focus();
    }, 20);
  }

  function closeModal() {
    const modal = document.getElementById('test-drive-modal');
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.body.classList.remove('modal-open');
    if (state.lastFocusedElement && typeof state.lastFocusedElement.focus === 'function') {
      state.lastFocusedElement.focus();
    }
  }

  function renderDetailsList(container, entries) {
    clearNode(container);
    entries.forEach(([label, value]) => {
      const item = el('div', 'detail-item');
      item.appendChild(el('dt', '', label));
      item.appendChild(el('dd', '', value));
      container.appendChild(item);
    });
  }

  function initTestDriveModal() {
    const modal = document.getElementById('test-drive-modal');
    const closeBtn = document.getElementById('modal-close');
    const doneBtn = document.getElementById('td-done-btn');
    const tabBook = document.getElementById('tab-book');
    const tabLookup = document.getElementById('tab-lookup');
    const form = document.getElementById('test-drive-form');
    const lookupForm = document.getElementById('lookup-form');
    const copyBtn = document.getElementById('td-copy-code');
    const dateInput = document.getElementById('td-date');
    if (!modal) return;

    // Default date: tomorrow (local timezone safe), max: today + 365 days
    if (dateInput) {
      const toLocalISO = (d) =>
        `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      const now = new Date();
      const todayStr = toLocalISO(now);
      const tomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
      const maxDate = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 365);
      const tomorrowStr = toLocalISO(tomorrow);
      state.defaultDateStr = tomorrowStr;
      dateInput.min = todayStr;
      dateInput.max = toLocalISO(maxDate);
      dateInput.value = tomorrowStr;
    }

    document.querySelectorAll('[data-open-modal]').forEach((trigger) => {
      trigger.addEventListener('click', () => {
        const mode = trigger.dataset.openModal === 'lookup' ? 'lookup' : 'book';
        openModal(mode, state.selection.trimId);
      });
    });

    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    if (doneBtn) doneBtn.addEventListener('click', closeModal);
    modal.addEventListener('click', (e) => {
      if (e.target === modal) closeModal();
    });

    if (tabBook) tabBook.addEventListener('click', () => setActiveModalTab('book'));
    if (tabLookup) tabLookup.addEventListener('click', () => setActiveModalTab('lookup'));
    if (tabBook && tabLookup) {
      [tabBook, tabLookup].forEach((tab) => {
        tab.addEventListener('keydown', (e) => {
          if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight' && e.key !== 'Home' && e.key !== 'End') return;
          e.preventDefault();
          const target =
            e.key === 'Home' ? tabBook : e.key === 'End' ? tabLookup : tab === tabBook ? tabLookup : tabBook;
          setActiveModalTab(target === tabLookup ? 'lookup' : 'book');
          target.focus();
        });
      });
    }

    document.addEventListener('keydown', (e) => {
      if (modal.hidden) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        closeModal();
        return;
      }
      if (e.key === 'Tab') {
        const focusables = getFocusableElements(modal);
        if (!focusables.length) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    });

    if (copyBtn) {
      copyBtn.addEventListener('click', async () => {
        const codeEl = document.getElementById('td-success-code');
        const code = codeEl ? codeEl.textContent.trim() : '';
        if (!code || code === '—') return;
        try {
          await navigator.clipboard.writeText(code);
          copyBtn.textContent = 'Kopyalandı';
          window.setTimeout(() => {
            copyBtn.textContent = 'Kopyala';
          }, 1800);
        } catch {
          const sel = window.getSelection();
          if (sel && codeEl) {
            const range = document.createRange();
            range.selectNodeContents(codeEl);
            sel.removeAllRanges();
            sel.addRange(range);
          }
          copyBtn.textContent = 'Kod seçili';
        }
      });
    }

    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        await handleTestDriveSubmit(form);
      });
    }

    if (lookupForm) {
      lookupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        await handleLookupSubmit();
      });
    }
  }

  function clearFormErrors() {
    ['td-name', 'td-phone', 'td-email', 'td-city', 'td-date', 'td-trim', 'td-notes'].forEach((id) => {
      const input = document.getElementById(id);
      const err = document.getElementById(`err-${id}`);
      if (input) {
        input.classList.remove('is-invalid');
        input.removeAttribute('aria-invalid');
      }
      if (err) err.textContent = '';
    });
    const banner = document.getElementById('td-error-banner');
    if (banner) {
      banner.hidden = true;
      banner.textContent = '';
    }
  }

  function setFieldError(id, message) {
    const input = document.getElementById(id);
    const err = document.getElementById(`err-${id}`);
    if (input) {
      input.classList.add('is-invalid');
      input.setAttribute('aria-invalid', 'true');
    }
    if (err) err.textContent = message;
  }

  async function handleTestDriveSubmit(form) {
    clearFormErrors();
    const fullName = (document.getElementById('td-name').value || '').trim();
    const phone = (document.getElementById('td-phone').value || '').trim();
    const email = (document.getElementById('td-email').value || '').trim();
    const city = (document.getElementById('td-city').value || '').trim();
    const preferredDate = (document.getElementById('td-date').value || '').trim();
    const trimId = (document.getElementById('td-trim').value || '').trim();
    const notes = (document.getElementById('td-notes').value || '').trim();

    let firstInvalidId = null;
    const fail = (id, msg) => {
      setFieldError(id, msg);
      if (!firstInvalidId) firstInvalidId = id;
    };

    if (fullName.length < 2) {
      fail('td-name', 'Lütfen adınızı ve soyadınızı girin.');
    }
    if (!isValidPhone(phone)) {
      fail('td-phone', 'Lütfen geçerli bir telefon numarası girin (10–15 rakam).');
    }
    if (!isValidEmail(email)) {
      fail('td-email', 'Lütfen geçerli bir e-posta adresi girin.');
    }
    if (!city) {
      fail('td-city', 'Lütfen bir şehir seçin.');
    }
    const dateInputEl = document.getElementById('td-date');
    if (!preferredDate) {
      fail('td-date', 'Lütfen tercih ettiğiniz tarihi seçin.');
    } else if (
      (dateInputEl && dateInputEl.min && preferredDate < dateInputEl.min) ||
      (dateInputEl && dateInputEl.max && preferredDate > dateInputEl.max)
    ) {
      fail('td-date', 'Lütfen bugün ile önümüzdeki 365 gün arasında bir tarih seçin.');
    }
    if (!trimId) {
      fail('td-trim', 'Lütfen bir model seçin.');
    }
    if (notes.length > 500) {
      fail('td-notes', 'Not alanı en fazla 500 karakter olabilir.');
    }
    if (firstInvalidId) {
      const target = document.getElementById(firstInvalidId);
      if (target) target.focus();
      return;
    }

    const submitBtn = document.getElementById('td-submit');
    const banner = document.getElementById('td-error-banner');
    submitBtn.disabled = true;
    submitBtn.classList.add('is-loading');

    try {
      const payload = { fullName, email, phone, city, preferredDate, trimId };
      if (notes) payload.notes = notes;

      const res = await apiRequest('/api/test-drives', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      if (res.ok && res.data && res.data.confirmationCode) {
        form.reset();
        const dateInput = document.getElementById('td-date');
        if (dateInput && state.defaultDateStr) dateInput.value = state.defaultDateStr;

        const codeEl = document.getElementById('td-success-code');
        const detailsEl = document.getElementById('td-success-details');
        const successCard = document.getElementById('td-success-card');

        if (codeEl) codeEl.textContent = res.data.confirmationCode;
        if (detailsEl) {
          renderDetailsList(detailsEl, [
            ['Şehir', res.data.city || city],
            ['Tarih', res.data.preferredDate || preferredDate],
            ['Model', getTrimName(res.data.trimId || trimId)],
            ['Durum', STATUS_LABELS_TR[res.data.status] || 'Onaylandı'],
          ]);
        }
        form.hidden = true;
        if (successCard) successCard.hidden = false;
        refreshReservationSummary();
      } else {
        const msg =
          (res.data && (res.data.error || res.data.message)) ||
          'Rezervasyon kaydedilemedi. Lütfen bilgilerinizi kontrol edip tekrar deneyin.';
        if (banner) {
          banner.textContent = msg;
          banner.hidden = false;
        }
      }
    } catch {
      if (banner) {
        banner.textContent = 'Sunucuya şu an ulaşılamıyor. Lütfen bağlantınızı kontrol edip tekrar deneyin.';
        banner.hidden = false;
      }
    } finally {
      submitBtn.disabled = false;
      submitBtn.classList.remove('is-loading');
    }
  }

  async function handleLookupSubmit() {
    const codeInput = document.getElementById('lookup-code');
    const feedback = document.getElementById('lookup-feedback');
    const resultBox = document.getElementById('lookup-result');
    const detailsEl = document.getElementById('lookup-details');
    const submitBtn = document.getElementById('lookup-submit');
    if (!codeInput || !feedback || !resultBox || !detailsEl) return;

    const code = codeInput.value.trim().toUpperCase();
    resultBox.hidden = true;
    feedback.className = 'form-feedback';
    feedback.textContent = '';

    if (code.length < 4) {
      feedback.classList.add('is-error');
      feedback.textContent = 'Lütfen geçerli bir rezervasyon kodu girin.';
      return;
    }

    submitBtn.disabled = true;
    submitBtn.classList.add('is-loading');

    try {
      const res = await apiRequest(`/api/test-drives/${encodeURIComponent(code)}`);
      if (res.ok && res.data && res.data.confirmationCode) {
        renderDetailsList(detailsEl, [
          ['Rezervasyon Kodu', res.data.confirmationCode],
          ['Durum', STATUS_LABELS_TR[res.data.status] || res.data.status || 'Onaylandı'],
          ['Şehir', res.data.city || '—'],
          ['Tarih', res.data.preferredDate || '—'],
          ['Model', getTrimName(res.data.trimId || '')],
        ]);
        resultBox.hidden = false;
        feedback.classList.add('is-success');
        feedback.textContent = 'Rezervasyon kaydınız bulundu.';
      } else if (res.status === 404) {
        feedback.classList.add('is-error');
        feedback.textContent = 'Bu koda ait bir rezervasyon bulunamadı.';
      } else {
        feedback.classList.add('is-error');
        feedback.textContent = (res.data && res.data.error) || 'Sorgulama sırasında bir hata oluştu.';
      }
    } catch {
      feedback.classList.add('is-error');
      feedback.textContent = 'Sunucuya ulaşılamadı. Lütfen tekrar deneyin.';
    } finally {
      submitBtn.disabled = false;
      submitBtn.classList.remove('is-loading');
    }
  }

  // Newsletter signup
  function initNewsletter() {
    const form = document.getElementById('newsletter-form');
    const input = document.getElementById('newsletter-email');
    const feedback = document.getElementById('newsletter-feedback');
    const submitBtn = document.getElementById('newsletter-submit');
    if (!form || !input || !feedback || !submitBtn) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = input.value.trim();
      feedback.className = 'form-feedback';
      input.classList.remove('is-invalid');

      if (!isValidEmail(email)) {
        input.classList.add('is-invalid');
        input.setAttribute('aria-invalid', 'true');
        feedback.classList.add('is-error');
        feedback.textContent = 'Lütfen geçerli bir e-posta adresi girin.';
        input.focus();
        return;
      }
      input.removeAttribute('aria-invalid');

      submitBtn.disabled = true;
      submitBtn.classList.add('is-loading');
      feedback.textContent = '';

      try {
        const res = await apiRequest('/api/newsletter', {
          method: 'POST',
          body: JSON.stringify({ email }),
        });
        if (res.status === 201 || (res.ok && res.data && res.data.status === 'subscribed')) {
          feedback.classList.add('is-success');
          feedback.textContent = 'Bültene başarıyla kaydoldunuz. Teşekkür ederiz.';
          input.value = '';
        } else if (res.ok && res.data && res.data.status === 'already_subscribed') {
          feedback.classList.add('is-info');
          feedback.textContent = 'Bu e-posta adresi zaten listemizde kayıtlı.';
        } else {
          feedback.classList.add('is-error');
          feedback.textContent = (res.data && res.data.error) || 'Kayıt tamamlanamadı. Lütfen tekrar deneyin.';
        }
      } catch {
        feedback.classList.add('is-error');
        feedback.textContent = 'Şu an sunucuya ulaşılamıyor. Lütfen daha sonra tekrar deneyin.';
      } finally {
        submitBtn.disabled = false;
        submitBtn.classList.remove('is-loading');
      }
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initHeader();
    initMobileDrawer();
    initScrollEffects();
    initConfigurator();
    initSimulator();
    initTestDriveModal();
    initNewsletter();
  });
})();
