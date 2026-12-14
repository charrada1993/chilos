/* ==========================================================================
   CHILO'S MONASTIR — Smart Menu
   Public script: data loading, i18n (FR/AR/EN), categories, search, modal.
   Browse only — there is NO ordering, cart, payment or reservation logic here.
   ========================================================================== */

(function () {
  'use strict';

  // ------------------------------------------------------------------ i18n
  const I18N = {
    fr: {
      heroEyebrow: 'Menu digital',
      discover: 'Découvrir notre menu',
      search: 'Rechercher un plat…',
      all: 'Tout',
      loading: 'Chargement du menu…',
      available: 'Disponible',
      unavailable: 'Indisponible',
      verify: 'À vérifier',
      noResults: 'Aucun résultat',
      noResultsHint: 'Essayez un autre nom de plat.',
      catAvailable: 'Disponible',
      ourMenu: 'Notre menu',
      footerNote: 'Menu digital — aucune commande en ligne.'
    },
    ar: {
      heroEyebrow: 'قائمة رقمية',
      discover: 'اكتشف قائمتنا',
      search: 'ابحث عن طبق…',
      all: 'الكل',
      loading: 'جارٍ تحميل القائمة…',
      available: 'متوفر',
      unavailable: 'غير متوفر',
      verify: 'يُرجى التحقق',
      noResults: 'لا توجد نتائج',
      noResultsHint: 'جرّب اسم طبق آخر.',
      catAvailable: 'متوفر',
      ourMenu: 'قائمتنا',
      footerNote: 'قائمة رقمية — بدون طلب عبر الإنترنت.'
    },
    en: {
      heroEyebrow: 'Digital menu',
      discover: 'Discover our menu',
      search: 'Search a dish…',
      all: 'All',
      loading: 'Loading the menu…',
      available: 'Available',
      unavailable: 'Unavailable',
      verify: 'To verify',
      noResults: 'No results',
      noResultsHint: 'Try another dish name.',
      catAvailable: 'Available',
      ourMenu: 'Our menu',
      footerNote: 'Digital menu — no online ordering.'
    }
  };

  const ICONS = {
    sandwich: '<path d="M4 9c0-3 3.6-5 8-5s8 2 8 5v1a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M4 14h16a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M5 19h14"/>',
    plate: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.6"/>',
    skewer: '<path d="M4 20L20 4"/><path d="M7.5 16.5l2-2M11.5 12.5l2-2M15.5 8.5l2-2"/>',
    cheese: '<path d="M3 16l9-9 9 4.2V16z"/><circle cx="8.5" cy="14" r="1"/><circle cx="13.5" cy="13" r="1"/>',
    drink: '<path d="M8 3h8l-1 18H9z"/><path d="M7 7h10"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>'
  };

  const icon = (name) => {
    const path = ICONS[name] || ICONS.menu;
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`;
  };

  // ----------------------------------------------------------------- state
  const settings = JSON.parse(document.getElementById('initialSettings').textContent || '{}');
  const state = {
    lang: localStorage.getItem('chilos_lang') || 'fr',
    data: null,
    query: ''
  };

  const els = {
    html: document.documentElement,
    header: document.getElementById('siteHeader'),
    nav: document.getElementById('categoryNav'),
    root: document.getElementById('menuRoot'),
    search: document.getElementById('searchInput'),
    searchClear: document.getElementById('searchClear'),
    discover: document.getElementById('discoverBtn'),
    toolbar: document.getElementById('toolbar'),
    modal: document.getElementById('productModal')
  };

  const t = (key) => (I18N[state.lang] || I18N.fr)[key] || key;

  const currency = () => settings.currency || 'DT';

  const fmtPrice = (value) => {
    const n = Number(value);
    if (!isFinite(n)) return String(value);
    return Number.isInteger(n) ? String(n) : String(parseFloat(n.toFixed(3)));
  };

  const normalize = (str) =>
    (str || '').toString().toLowerCase()
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '');

  const localName = (obj) => {
    if (!obj) return '';
    return obj[state.lang] || obj.fr || obj.en || obj.ar || '';
  };

  const escapeHtml = (s) =>
    (s || '').toString().replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));

  // ---------------------------------------------------------------- render
  function applyStaticI18n() {
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (key === 'tagline' || key === 'welcome') {
        el.textContent = settings[`${key}_${state.lang}`] || settings[`${key}_fr`] || '';
      } else {
        el.textContent = t(key);
      }
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach((el) => {
      el.setAttribute('placeholder', t(el.getAttribute('data-i18n-placeholder')));
    });
    if (els.search) els.search.setAttribute('aria-label', t('search'));
  }

  function renderNav() {
    const cats = (state.data && state.data.categories) || [];
    let html = `<button class="cat-chip is-active" data-cat="__all">${icon('menu')}${escapeHtml(t('all'))}</button>`;
    cats.forEach((c) => {
      html += `<button class="cat-chip" data-cat="${c.id}">${icon(c.icon)}${escapeHtml(localName(c.name))}</button>`;
    });
    els.nav.innerHTML = html;
  }

  function statusPills(product) {
    let html = '';
    html += product.available
      ? `<span class="pill pill-ok">${escapeHtml(t('available'))}</span>`
      : `<span class="pill pill-off">${escapeHtml(t('unavailable'))}</span>`;
    if (product.uncertain) {
      html += `<span class="pill pill-check">${escapeHtml(t('verify'))}</span>`;
    }
    return html;
  }

  function productCard(product) {
    const desc = localName(product.description);
    const img = product.image || '';
    return `
      <article class="product-card${product.available ? '' : ' is-unavailable'}" data-id="${product.id}" tabindex="0">
        <div class="product-thumb">
          <img src="${escapeHtml(img)}" alt="${escapeHtml(localName(product.name))}" loading="lazy">
        </div>
        <div class="product-info">
          <h3 class="product-name">${escapeHtml(localName(product.name))}</h3>
          ${desc ? `<p class="product-desc">${escapeHtml(desc)}</p>` : ''}
          <div class="product-row">
            <span class="price">${escapeHtml(fmtPrice(product.price))}<small>${escapeHtml(currency())}</small></span>
            ${statusPills(product)}
          </div>
        </div>
      </article>`;
  }

  function matches(product) {
    if (!state.query) return true;
    const q = normalize(state.query);
    const names = product.name || {};
    return ['fr', 'ar', 'en'].some((l) => normalize(names[l]).includes(q));
  }

  function renderMenu() {
    if (!state.data) return;
    const cats = state.data.categories || [];
    let html = '';
    let total = 0;

    cats.forEach((cat) => {
      const products = (cat.products || []).filter(matches);
      total += products.length;
      if (!products.length) return;
      html += `
        <section class="menu-section" id="cat-${cat.id}" data-cat="${cat.id}">
          <div class="section-head">
            <span class="deco">★</span>
            <h2 class="section-title">${escapeHtml(localName(cat.name))}</h2>
            ${cat.needs_verification ? `<span class="section-flag">${escapeHtml(t('verify'))}</span>` : ''}
          </div>
          <div class="product-grid">${products.map(productCard).join('')}</div>
        </section>`;
    });

    if (!total) {
      html = `<div class="empty"><strong>${escapeHtml(t('noResults'))}</strong><p>${escapeHtml(t('noResultsHint'))}</p></div>`;
    }

    els.root.innerHTML = html;
    observeCards();
    bindCards();
  }

  function observeCards() {
    const cards = els.root.querySelectorAll('.product-card');
    if (!('IntersectionObserver' in window)) {
      cards.forEach((c) => c.classList.add('is-visible'));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry, i) => {
        if (entry.isIntersecting) {
          const el = entry.target;
          const delay = (Array.prototype.indexOf.call(cards, el) % 4) * 55;
          setTimeout(() => el.classList.add('is-visible'), delay);
          io.unobserve(el);
        }
      });
    }, { rootMargin: '0px 0px -40px 0px', threshold: 0.05 });
    cards.forEach((c) => io.observe(c));
  }

  function bindCards() {
    els.root.querySelectorAll('.product-card').forEach((card) => {
      const open = () => openModal(Number(card.dataset.id));
      card.addEventListener('click', open);
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); }
      });
    });
  }

  // ----------------------------------------------------------------- modal
  function findProduct(id) {
    for (const cat of state.data.categories) {
      const p = (cat.products || []).find((x) => x.id === id);
      if (p) return { product: p, category: cat };
    }
    return null;
  }

  function openModal(id) {
    const found = findProduct(id);
    if (!found) return;
    const { product, category } = found;
    document.getElementById('modalImage').src = product.image || '';
    document.getElementById('modalImage').alt = localName(product.name);
    document.getElementById('modalCategory').textContent = localName(category.name);
    document.getElementById('modalTitle').textContent = localName(product.name);
    document.getElementById('modalPrice').innerHTML =
      `${escapeHtml(fmtPrice(product.price))}<small>${escapeHtml(currency())}</small>`;
    document.getElementById('modalDesc').textContent = localName(product.description);
    document.getElementById('modalStatus').innerHTML = statusPills(product);

    els.modal.hidden = false;
    document.body.style.overflow = 'hidden';
    const closeBtn = els.modal.querySelector('.modal-close');
    if (closeBtn) closeBtn.focus();
  }

  function closeModal() {
    els.modal.hidden = true;
    document.body.style.overflow = '';
  }

  // ------------------------------------------------------------ categories
  function activeChip(catId) {
    els.nav.querySelectorAll('.cat-chip').forEach((chip) => {
      chip.classList.toggle('is-active', chip.dataset.cat === String(catId));
    });
  }

  function scrollToCategory(catId) {
    if (catId === '__all') {
      const y = els.toolbar.offsetTop - 8;
      window.scrollTo({ top: y, behavior: 'smooth' });
      activeChip('__all');
      return;
    }
    const section = document.getElementById(`cat-${catId}`);
    if (section) {
      const y = section.getBoundingClientRect().top + window.scrollY
        - (els.toolbar.offsetTop + els.toolbar.offsetHeight) - 14;
      window.scrollTo({ top: Math.max(y, 0), behavior: 'smooth' });
      activeChip(catId);
    }
  }

  function bindNav() {
    els.nav.addEventListener('click', (e) => {
      const chip = e.target.closest('.cat-chip');
      if (chip) scrollToCategory(chip.dataset.cat);
    });
  }

  function scrollSpy() {
    const sections = els.root.querySelectorAll('.menu-section');
    if (!sections.length) return;
    const offset = els.toolbar.offsetTop + els.toolbar.offsetHeight + 30;
    let current = sections[0].dataset.cat;
    sections.forEach((sec) => {
      if (sec.getBoundingClientRect().top - offset <= 0) current = sec.dataset.cat;
    });
    if (state.query) return;
    activeChip(current);
  }

  // -------------------------------------------------------------- language
  function setLanguage(lang) {
    if (!I18N[lang]) lang = 'fr';
    state.lang = lang;
    localStorage.setItem('chilos_lang', lang);
    const rtl = lang === 'ar';
    els.html.setAttribute('lang', lang);
    els.html.setAttribute('dir', rtl ? 'rtl' : 'ltr');
    document.querySelectorAll('.lang-btn').forEach((b) => {
      b.classList.toggle('is-active', b.dataset.lang === lang);
    });
    const title = `${settings.restaurant_name || "CHILO'S"} — ${(I18N[lang] || {}).ourMenu || ''}`;
    document.title = title;
    applyStaticI18n();
    if (state.data) { renderNav(); renderMenu(); }
  }

  // --------------------------------------------------------------- loading
  async function loadMenu() {
    try {
      const res = await fetch('/api/menu', { headers: { 'Accept': 'application/json' } });
      if (!res.ok) throw new Error('network');
      state.data = await res.json();
      renderNav();
      renderMenu();
    } catch (err) {
      els.root.innerHTML = `<div class="empty"><strong>${escapeHtml(t('noResults'))}</strong><p>${escapeHtml(t('noResultsHint'))}</p></div>`;
    }
  }

  // ------------------------------------------------------------------ init
  function init() {
    const y = document.getElementById('year');
    if (y) y.textContent = new Date().getFullYear();

    let lang = state.lang;
    const urlLang = new URLSearchParams(location.search).get('lang');
    if (urlLang && I18N[urlLang]) lang = urlLang;

    document.querySelectorAll('.lang-btn').forEach((btn) => {
      btn.addEventListener('click', () => setLanguage(btn.dataset.lang));
    });

    els.search.addEventListener('input', (e) => {
      state.query = e.target.value.trim();
      els.searchClear.hidden = !state.query;
      renderMenu();
    });
    els.searchClear.addEventListener('click', () => {
      state.query = '';
      els.search.value = '';
      els.searchClear.hidden = true;
      renderMenu();
      els.search.focus();
    });

    if (els.discover) {
      els.discover.addEventListener('click', () => {
        const y2 = els.toolbar.getBoundingClientRect().top + window.scrollY - (parseInt(getComputedStyle(els.html).getPropertyValue('--header-h')) || 64) - 8;
        window.scrollTo({ top: y2, behavior: 'smooth' });
      });
    }

    els.modal.addEventListener('click', (e) => { if (e.target.hasAttribute('data-close')) closeModal(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !els.modal.hidden) closeModal(); });

    window.addEventListener('scroll', () => {
      els.header.classList.toggle('is-scrolled', window.scrollY > 12);
      scrollSpy();
    }, { passive: true });

    bindNav();
    setLanguage(lang);
    loadMenu();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
