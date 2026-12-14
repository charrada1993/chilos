/* ==========================================================================
   CHILO'S MONASTIR — Admin script
   Handles the login page and the dashboard (products, categories, settings,
   image uploads, QR code and password change).
   ========================================================================== */

(function () {
  'use strict';

  let csrf = '';
  let menu = { settings: {}, categories: [] };

  const PREVIEW_MAP = { image: 'productPreview', logo: 'logoPreview', hero_image: 'heroPreview' };

  // ------------------------------------------------------------------ utils
  function toast(message, type) {
    const el = document.getElementById('toast');
    if (!el) return;
    el.textContent = message;
    el.className = 'toast ' + (type || '');
    el.hidden = false;
    clearTimeout(el._timer);
    el._timer = setTimeout(() => { el.hidden = true; }, 3200);
  }

  async function api(url, options) {
    const opts = Object.assign({ headers: {} }, options || {});
    opts.headers['Accept'] = 'application/json';
    if (opts.body && !(opts.body instanceof FormData)) {
      opts.headers['Content-Type'] = 'application/json';
      if (typeof opts.body !== 'string') opts.body = JSON.stringify(opts.body);
    }
    if (csrf && opts.method && opts.method !== 'GET') {
      opts.headers['X-CSRF-Token'] = csrf;
    }
    const res = await fetch(url, opts);
    if (res.status === 401 && location.pathname !== '/admin') {
      location.href = '/admin';
      throw new Error('unauthenticated');
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || 'Erreur serveur.');
    return data;
  }

  const esc = (s) => (s == null ? '' : String(s)).replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));

  const ICON = {
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M6 6l1 14h10l1-14"/></svg>',
    cat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>'
  };

  const CAT_ICON = {
    sandwich: '<path d="M4 9c0-3 3.6-5 8-5s8 2 8 5v1a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M4 14h16a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M5 19h14"/>',
    plate: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.6"/>',
    skewer: '<path d="M4 20L20 4"/><path d="M7.5 16.5l2-2M11.5 12.5l2-2M15.5 15.5l2-2"/>',
    cheese: '<path d="M3 16l9-9 9 4.2V16z"/><circle cx="8.5" cy="14" r="1"/><circle cx="13.5" cy="13" r="1"/>',
    drink: '<path d="M8 3h8l-1 18H9z"/><path d="M7 7h10"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>'
  };

  // ============================================================== LOGIN ====
  function initLogin() {
    const form = document.getElementById('loginForm');
    const errorEl = document.getElementById('loginError');
    const btn = document.getElementById('loginBtn');
    const toggle = document.getElementById('togglePwd');
    const pwd = document.getElementById('password');

    if (toggle) {
      toggle.addEventListener('click', () => {
        const show = pwd.type === 'password';
        pwd.type = show ? 'text' : 'password';
        toggle.textContent = show ? 'Masquer' : 'Voir';
      });
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      errorEl.hidden = true;
      btn.disabled = true;
      btn.textContent = 'Connexion…';
      try {
        await api('/api/login', {
          method: 'POST',
          body: {
            username: form.username.value.trim(),
            password: form.password.value
          }
        });
        location.href = '/admin/dashboard';
      } catch (err) {
        errorEl.textContent = err.message === 'unauthenticated'
          ? 'Identifiant ou mot de passe incorrect.' : err.message;
        errorEl.hidden = false;
        btn.disabled = false;
        btn.textContent = 'Se connecter';
      }
    });
  }

  // ========================================================== DASHBOARD ====
  function initDashboard() {
    loadSession().then(() => {
      initTabs();
      initModals();
      initForms();
      initUploads();
      initQr();
      loadAll();
    });
  }

  async function loadSession() {
    try {
      const s = await api('/api/admin/session');
      if (!s.authenticated) { location.href = '/admin'; return; }
      csrf = s.csrf;
      const who = document.getElementById('whoAmI');
      if (who) who.textContent = 'Connecté : ' + s.username;
      document.getElementById('logoutBtn').addEventListener('click', async () => {
        try { await api('/api/logout', { method: 'POST' }); } catch (e) { /* ignore */ }
        location.href = '/admin';
      });
    } catch (e) {
      location.href = '/admin';
    }
  }

  function initTabs() {
    const tabs = document.querySelectorAll('#adminTabs .tab');
    tabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        tabs.forEach((t) => t.classList.toggle('is-active', t === tab));
        document.querySelectorAll('.tab-panel').forEach((p) => {
          p.classList.toggle('is-active', p.dataset.panel === tab.dataset.tab);
        });
      });
    });
  }

  function initModals() {
    document.querySelectorAll('.modal').forEach((modal) => {
      modal.addEventListener('click', (e) => {
        if (e.target.hasAttribute('data-close')) modal.hidden = true;
      });
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') document.querySelectorAll('.modal').forEach((m) => { m.hidden = true; });
    });

    document.getElementById('addProductBtn').addEventListener('click', () => openProductModal(null));
    document.getElementById('addCategoryBtn').addEventListener('click', () => openCategoryModal(null));

    document.getElementById('productFilter').addEventListener('change', renderProducts);
  }

  // --------------------------------------------------------- data loading
  async function loadAll() {
    menu = await api('/api/admin/products');
    renderCategoryOptions();
    renderProducts();
    renderCategories();
    loadSettings();
    loadQrSettings();
  }

  function categoryName(cat) { return (cat && cat.name) ? (cat.name.fr || cat.name.en || '') : ''; }

  function categoryById(id) { return menu.categories.find((c) => c.id === id); }

  // ------------------------------------------------------------- products
  function renderCategoryOptions() {
    const filter = document.getElementById('productFilter');
    const productSelect = document.getElementById('productCategory');
    const keep = filter.value;
    filter.innerHTML = '<option value="">Toutes les catégories</option>' +
      menu.categories.map((c) => `<option value="${c.id}">${esc(categoryName(c))}</option>`).join('');
    filter.value = keep;
    productSelect.innerHTML = menu.categories.map((c) =>
      `<option value="${c.id}">${esc(categoryName(c))}</option>`).join('');
  }

  function productRow(p) {
    const cat = categoryById(p.category_id);
    return `
      <div class="row-item" data-id="${p.id}">
        <div class="row-thumb"><img src="${esc(p.image)}" alt=""></div>
        <div class="row-body">
          <div class="row-title">${esc(p.name.fr)}</div>
          <div class="row-meta">
            <span>${esc(categoryName(cat))}</span>
            ${p.available ? '<span class="badge badge-ok">Disponible</span>' : '<span class="badge badge-off">Indisponible</span>'}
            ${p.uncertain ? '<span class="badge badge-check">À vérifier</span>' : ''}
          </div>
        </div>
        <span class="row-price">${esc(fmtPrice(p.price))} DT</span>
        <div class="row-actions">
          <button class="icon-btn" data-action="edit" title="Modifier">${ICON.edit}</button>
          <button class="icon-btn danger" data-action="delete" title="Supprimer">${ICON.trash}</button>
        </div>
      </div>`;
  }

  function fmtPrice(v) {
    const n = Number(v);
    return Number.isInteger(n) ? String(n) : String(parseFloat(n.toFixed(3)));
  }

  function allProducts() {
    const out = [];
    menu.categories.forEach((c) => (c.products || []).forEach((p) => out.push(p)));
    return out;
  }

  function renderProducts() {
    const filter = document.getElementById('productFilter').value;
    const list = document.getElementById('productsList');
    let items = allProducts();
    if (filter) items = items.filter((p) => String(p.category_id) === String(filter));
    if (!items.length) {
      list.innerHTML = '<p class="muted">Aucun produit pour le moment.</p>';
      return;
    }
    list.innerHTML = items.map(productRow).join('');
    list.querySelectorAll('.row-item').forEach((row) => {
      const id = Number(row.dataset.id);
      row.querySelector('[data-action="edit"]').addEventListener('click', () => {
        openProductModal(allProducts().find((p) => p.id === id));
      });
      row.querySelector('[data-action="delete"]').addEventListener('click', () => deleteProduct(id));
    });
  }

  function openProductModal(product) {
    const modal = document.getElementById('productModal');
    const form = document.getElementById('productForm');
    form.reset();
    form.id.value = product ? product.id : '';
    document.getElementById('productModalTitle').textContent =
      product ? 'Modifier le produit' : 'Ajouter un produit';
    const preview = document.getElementById('productPreview');

    if (product) {
      form.category_id.value = product.category_id;
      form.name_fr.value = product.name.fr || '';
      form.name_ar.value = product.name.ar || '';
      form.name_en.value = product.name.en || '';
      form.price.value = product.price;
      form.description_fr.value = product.description.fr || '';
      form.description_ar.value = product.description.ar || '';
      form.description_en.value = product.description.en || '';
      form.image.value = product.image || '';
      form.available.checked = product.available;
      form.uncertain.checked = product.uncertain;
      preview.src = product.image || '';
    } else {
      if (menu.categories[0]) form.category_id.value = menu.categories[0].id;
      form.available.checked = true;
      form.uncertain.checked = false;
      preview.removeAttribute('src');
    }
    modal.hidden = false;
  }

  async function deleteProduct(id) {
    if (!confirm('Supprimer ce produit ? Cette action est définitive.')) return;
    try {
      await api('/api/admin/products/' + id, { method: 'DELETE' });
      toast('Produit supprimé.', 'ok');
      await loadAll();
    } catch (err) { toast(err.message, 'err'); }
  }

  // ----------------------------------------------------------- categories
  function renderCategories() {
    const list = document.getElementById('categoriesList');
    if (!menu.categories.length) {
      list.innerHTML = '<p class="muted">Aucune catégorie.</p>';
      return;
    }
    list.innerHTML = menu.categories.map((c) => {
      const count = (c.products || []).length;
      const icon = CAT_ICON[c.icon] || CAT_ICON.menu;
      return `
        <div class="row-item" data-id="${c.id}">
          <div class="row-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icon}</svg></div>
          <div class="row-body">
            <div class="row-title">${esc(categoryName(c))}</div>
            <div class="row-meta">
              <span>${esc(c.slug)}</span>
              <span>${count} produit(s)</span>
              ${c.needs_verification ? '<span class="badge badge-check">À vérifier</span>' : ''}
            </div>
          </div>
          <div class="row-actions">
            <button class="icon-btn" data-action="edit" title="Modifier">${ICON.edit}</button>
            <button class="icon-btn danger" data-action="delete" title="Supprimer">${ICON.trash}</button>
          </div>
        </div>`;
    }).join('');
    list.querySelectorAll('.row-item').forEach((row) => {
      const id = Number(row.dataset.id);
      row.querySelector('[data-action="edit"]').addEventListener('click', () =>
        openCategoryModal(menu.categories.find((c) => c.id === id)));
      row.querySelector('[data-action="delete"]').addEventListener('click', () => deleteCategory(id));
    });
  }

  function openCategoryModal(cat) {
    const form = document.getElementById('categoryForm');
    form.reset();
    form.id.value = cat ? cat.id : '';
    document.getElementById('categoryModalTitle').textContent =
      cat ? 'Modifier la catégorie' : 'Ajouter une catégorie';
    if (cat) {
      form.name_fr.value = cat.name.fr || '';
      form.name_ar.value = cat.name.ar || '';
      form.name_en.value = cat.name.en || '';
      form.icon.value = cat.icon || 'menu';
      form.sort_order.value = cat.sort_order;
      form.needs_verification.checked = cat.needs_verification;
    } else {
      form.icon.value = 'menu';
      form.sort_order.value = 0;
    }
    document.getElementById('categoryModal').hidden = false;
  }

  async function deleteCategory(id) {
    if (!confirm('Supprimer cette catégorie ?')) return;
    try {
      await api('/api/admin/categories/' + id, { method: 'DELETE' });
      toast('Catégorie supprimée.', 'ok');
      await loadAll();
    } catch (err) { toast(err.message, 'err'); }
  }

  // -------------------------------------------------------------- forms
  function initForms() {
    document.getElementById('productForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      const id = form.id.value;
      const payload = {
        category_id: Number(form.category_id.value),
        name_fr: form.name_fr.value.trim(),
        name_ar: form.name_ar.value.trim(),
        name_en: form.name_en.value.trim(),
        description_fr: form.description_fr.value.trim(),
        description_ar: form.description_ar.value.trim(),
        description_en: form.description_en.value.trim(),
        price: form.price.value,
        image: form.image.value.trim(),
        available: form.available.checked,
        uncertain: form.uncertain.checked
      };
      if (!payload.name_fr) { toast('Le nom (FR) est obligatoire.', 'err'); return; }
      if (!payload.category_id) { toast('Sélectionnez une catégorie.', 'err'); return; }
      try {
        await api(id ? '/api/admin/products/' + id : '/api/admin/products', {
          method: id ? 'PUT' : 'POST', body: payload
        });
        toast(id ? 'Produit mis à jour.' : 'Produit ajouté.', 'ok');
        document.getElementById('productModal').hidden = true;
        await loadAll();
      } catch (err) { toast(err.message, 'err'); }
    });

    document.getElementById('categoryForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      const id = form.id.value;
      const payload = {
        name_fr: form.name_fr.value.trim(),
        name_ar: form.name_ar.value.trim(),
        name_en: form.name_en.value.trim(),
        icon: form.icon.value,
        sort_order: Number(form.sort_order.value || 0),
        needs_verification: form.needs_verification.checked
      };
      if (!payload.name_fr) { toast('Le nom (FR) est obligatoire.', 'err'); return; }
      try {
        await api(id ? '/api/admin/categories/' + id : '/api/admin/categories', {
          method: id ? 'PUT' : 'POST', body: payload
        });
        toast(id ? 'Catégorie mise à jour.' : 'Catégorie ajoutée.', 'ok');
        document.getElementById('categoryModal').hidden = true;
        await loadAll();
      } catch (err) { toast(err.message, 'err'); }
    });

    document.getElementById('settingsForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      const payload = {};
      Array.prototype.forEach.call(form.elements, (el) => {
        if (el.name) payload[el.name] = el.value;
      });
      try {
        const saved = await api('/api/admin/settings', { method: 'PUT', body: payload });
        menu.settings = saved;
        toast('Informations enregistrées.', 'ok');
      } catch (err) { toast(err.message, 'err'); }
    });

    document.getElementById('passwordForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      if (form.new_password.value !== form.confirm_password.value) {
        toast('Les deux mots de passe ne correspondent pas.', 'err');
        return;
      }
      try {
        await api('/api/admin/password', {
          method: 'POST',
          body: {
            current_password: form.current_password.value,
            new_password: form.new_password.value
          }
        });
        toast('Mot de passe mis à jour.', 'ok');
        form.reset();
      } catch (err) { toast(err.message, 'err'); }
    });
  }

  // ------------------------------------------------------------ settings
  async function loadSettings() {
    const settings = await api('/api/admin/settings');
    menu.settings = settings;
    const form = document.getElementById('settingsForm');
    Array.prototype.forEach.call(form.elements, (el) => {
      if (el.name && settings[el.name] !== undefined) el.value = settings[el.name];
    });
    const logo = document.getElementById('logoPreview');
    const hero = document.getElementById('heroPreview');
    if (logo) logo.src = settings.logo || '';
    if (hero) hero.src = settings.hero_image || '';
  }

  // ------------------------------------------------------------- uploads
  function initUploads() {
    // manual text change updates previews
    document.querySelectorAll('input[name="logo"], input[name="hero_image"], #productForm input[name="image"]')
      .forEach((input) => {
        input.addEventListener('input', () => updatePreview(input.name, input.value));
      });
    document.querySelectorAll('input[type="file"][data-upload-target]').forEach((fileInput) => {
      fileInput.addEventListener('change', async () => {
        const file = fileInput.files[0];
        if (!file) return;
        const target = fileInput.dataset.uploadTarget;
        const formData = new FormData();
        formData.append('file', file);
        try {
          const res = await api('/api/admin/upload', { method: 'POST', body: formData });
          const form = fileInput.closest('form');
          const textInput = form.querySelector(`[name="${target}"]`);
          if (textInput) textInput.value = res.url;
          updatePreview(target, res.url);
          toast('Image téléversée.', 'ok');
        } catch (err) { toast(err.message, 'err'); }
        fileInput.value = '';
      });
    });
  }

  function updatePreview(target, url) {
    const id = PREVIEW_MAP[target];
    if (!id) return;
    const img = document.getElementById(id);
    if (!img) return;
    if (url) img.src = url; else img.removeAttribute('src');
  }

  // ------------------------------------------------------------- QR code
  function initQr() {
    document.getElementById('qrRegenerate').addEventListener('click', async () => {
      const url = document.getElementById('qrUrlInput').value.trim();
      try {
        const res = await api('/api/admin/qr', { method: 'POST', body: { url } });
        const bust = '?v=' + Date.now();
        document.getElementById('qrImage').src = res.path + bust;
        document.getElementById('printQr').src = res.path + bust;
        document.getElementById('qrDownload').href = res.path;
        toast('QR Code régénéré.', 'ok');
      } catch (err) { toast(err.message, 'err'); }
    });
    document.getElementById('qrPrint').addEventListener('click', () => window.print());
  }

  async function loadQrSettings() {
    const input = document.getElementById('qrUrlInput');
    if (input) input.value = (menu.settings && menu.settings.public_base_url) || location.origin;
  }

  // ================================================================ BOOT ===
  if (document.getElementById('loginForm')) {
    initLogin();
  } else if (document.getElementById('adminTabs')) {
    initDashboard();
  }
})();
