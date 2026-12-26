/* 배움지도 — search, combined filters, "우리 아이 저장함" (localStorage), drawer, nav */
(function () {
  'use strict';

  var dataEl = document.getElementById('siteData');
  var DATA = { sites: [], categories: [] };
  if (dataEl) {
    try { DATA = JSON.parse(dataEl.textContent); } catch (e) { /* keep empty */ }
  }
  var STORAGE_KEY = 'baeummap:saved:v1';
  var siteIndex = {};
  DATA.sites.forEach(function (s) { siteIndex[s.id] = s; });
  var catName = {};
  DATA.categories.forEach(function (c) { catName[c.id] = c.name; });

  var body = document.body;
  var isHome = body.getAttribute('data-page') === 'home';
  var pageCat = body.getAttribute('data-page-cat') || '';
  var pageTotal = document.querySelectorAll('.card').length;

  var state = {
    q: '',
    cat: isHome ? 'all' : pageCat,
    grade: 'all',
    format: 'all',
    openOnly: false,
    noadsOnly: false,
    officialOnly: false,
    savedOnly: false
  };

  function safeReadSaved() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      var arr = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(arr)) return new Set();
      return new Set(arr.filter(function (x) { return typeof x === 'string' && siteIndex[x]; }));
    } catch (e) { return new Set(); }
  }
  function safeWriteSaved() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(saved))); } catch (e) { /* private mode */ }
  }
  var saved = safeReadSaved();

  /* ---------- elements ---------- */
  var searchInput = document.getElementById('searchInput');
  var searchClear = document.getElementById('searchClear');
  var resultCount = document.getElementById('resultCount');
  var emptyState = document.getElementById('emptyState');
  var emptyReset = document.getElementById('emptyReset');
  var resetBtn = document.getElementById('resetFilters');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  var saveButtons = Array.prototype.slice.call(document.querySelectorAll('[data-save]'));
  var gradeChips = Array.prototype.slice.call(document.querySelectorAll('button[data-grade]'));
  var formatChips = Array.prototype.slice.call(document.querySelectorAll('button[data-format]'));
  var catChips = Array.prototype.slice.call(document.querySelectorAll('button[data-cat]'));
  var toggleChips = Array.prototype.slice.call(document.querySelectorAll('button[data-toggle]'));

  var toastEl = document.getElementById('toast');
  var toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 2200);
  }

  /* ---------- filtering ---------- */
  function tokens(q) {
    return q.toLowerCase().trim().split(/\s+/).filter(Boolean);
  }

  function applyFilters() {
    var qTokens = tokens(state.q);
    var visible = 0;
    cards.forEach(function (card) {
      var d = card.dataset;
      var show = true;
      if (isHome) {
        if (state.cat !== 'all') {
          show = (' ' + d.cats + ' ').indexOf(' ' + state.cat + ' ') !== -1;
        }
      } else {
        show = true; // category pages are pre-scoped by build
      }
      if (show && state.grade !== 'all') {
        show = ('|' + d.grades + '|').indexOf('|' + state.grade + '|') !== -1;
      }
      if (show && state.format !== 'all') {
        show = ('|' + d.formats + '|').indexOf('|' + state.format + '|') !== -1;
      }
      if (show && state.openOnly && d.login !== '무가입 바로 열기') show = false;
      if (show && state.noadsOnly && d.ads !== '광고 없음') show = false;
      if (show && state.officialOnly && d.official !== '1') show = false;
      if (show && state.savedOnly && !saved.has(d.id)) show = false;
      if (show && qTokens.length) {
        for (var i = 0; i < qTokens.length; i++) {
          if (d.search.indexOf(qTokens[i]) === -1) { show = false; break; }
        }
      }
      card.hidden = !show;
      if (show) visible++;
    });

    if (isHome) {
      toggleSection('ebs-hub', 'ebsHubGrid', state.cat === 'all' || state.cat === 'ebs');
      toggleSection('allSites', 'allGrid', state.cat === 'all' || state.cat !== 'ebs');
    }

    if (resultCount) {
      resultCount.innerHTML = '<b>' + visible + '</b>곳 표시 · 전체 ' + pageTotal + '곳';
    }
    if (emptyState) emptyState.hidden = visible !== 0;
    if (searchClear) searchClear.classList.toggle('show', state.q.length > 0);
  }

  function toggleSection(sectionId, gridId, catOk) {
    var sec = document.getElementById(sectionId);
    if (!sec) return;
    var grid = document.getElementById(gridId);
    var any = grid && grid.querySelector('.card:not([hidden])');
    sec.hidden = !(catOk && any);
  }

  function syncChips() {
    catChips.forEach(function (b) {
      var v = b.getAttribute('data-cat');
      b.setAttribute('aria-pressed', String(v === state.cat));
    });
    gradeChips.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-grade') === state.grade));
    });
    formatChips.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-format') === state.format));
    });
    toggleChips.forEach(function (b) {
      var k = b.getAttribute('data-toggle');
      var on = (k === 'open' && state.openOnly) ||
               (k === 'noads' && state.noadsOnly) ||
               (k === 'official' && state.officialOnly) ||
               (k === 'saved' && state.savedOnly);
      b.setAttribute('aria-pressed', String(!!on));
    });
  }

  function resetFilters() {
    state.q = '';
    if (isHome) state.cat = 'all';
    state.grade = 'all';
    state.format = 'all';
    state.openOnly = state.noadsOnly = state.officialOnly = state.savedOnly = false;
    if (searchInput) searchInput.value = '';
    syncChips();
    applyFilters();
  }

  /* ---------- search ---------- */
  var searchTimer = null;
  if (searchInput) {
    searchInput.addEventListener('input', function () {
      clearTimeout(searchTimer);
      var v = searchInput.value;
      searchTimer = setTimeout(function () {
        state.q = v;
        applyFilters();
      }, 90);
    });
    searchInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        searchInput.value = '';
        state.q = '';
        applyFilters();
      }
    });
  }
  if (searchClear) {
    searchClear.addEventListener('click', function () {
      if (searchInput) { searchInput.value = ''; searchInput.focus(); }
      state.q = '';
      applyFilters();
    });
  }

  /* ---------- chips ---------- */
  gradeChips.forEach(function (b) {
    b.addEventListener('click', function () {
      state.grade = b.getAttribute('data-grade');
      syncChips(); applyFilters();
    });
  });
  formatChips.forEach(function (b) {
    b.addEventListener('click', function () {
      state.format = b.getAttribute('data-format');
      syncChips(); applyFilters();
    });
  });
  catChips.forEach(function (b) {
    b.addEventListener('click', function () {
      var prev = state.cat;
      state.cat = b.getAttribute('data-cat');
      syncChips(); applyFilters();
      if (state.cat === 'ebs' && prev !== 'ebs') {
        var hub = document.getElementById('ebs-hub');
        if (hub) hub.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else if (prev === 'ebs' && state.cat !== 'ebs') {
        var br = document.getElementById('browse');
        if (br) br.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });
  toggleChips.forEach(function (b) {
    b.addEventListener('click', function () {
      var k = b.getAttribute('data-toggle');
      if (k === 'open') state.openOnly = !state.openOnly;
      if (k === 'noads') state.noadsOnly = !state.noadsOnly;
      if (k === 'official') state.officialOnly = !state.officialOnly;
      if (k === 'saved') state.savedOnly = !state.savedOnly;
      syncChips(); applyFilters();
    });
  });
  if (resetBtn) resetBtn.addEventListener('click', resetFilters);
  if (emptyReset) emptyReset.addEventListener('click', resetFilters);

  /* ---------- bookmarks ---------- */
  function syncSaveUI() {
    saveButtons.forEach(function (btn) {
      var id = btn.getAttribute('data-save');
      var on = saved.has(id);
      btn.setAttribute('aria-pressed', String(on));
      var label = btn.querySelector('.save-label');
      if (label) label.textContent = on ? '저장됨' : '저장';
      btn.setAttribute('aria-label', (on ? '우리 아이 저장함에서 빼기: ' : '우리 아이 저장함에 담기: ') +
        ((siteIndex[id] && siteIndex[id].name) || '사이트'));
    });
    var count = saved.size;
    document.querySelectorAll('[data-saved-count]').forEach(function (el) {
      el.textContent = String(count);
      el.setAttribute('data-zero', String(count === 0));
    });
    var drawerCount = document.getElementById('drawerCount');
    if (drawerCount) drawerCount.textContent = String(count);
    var clearBtn = document.getElementById('clearSaved');
    if (clearBtn) clearBtn.hidden = count === 0;
  }

  function toggleSave(id) {
    if (!siteIndex[id]) return;
    var name = siteIndex[id].name;
    if (saved.has(id)) {
      saved.delete(id);
      toast('저장함에서 뺐어요: ' + name);
    } else {
      saved.add(id);
      toast('우리 아이 저장함에 담았어요: ' + name);
    }
    safeWriteSaved();
    syncSaveUI();
    renderDrawer();
    if (state.savedOnly) applyFilters();
  }

  saveButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      toggleSave(btn.getAttribute('data-save'));
    });
  });

  /* ---------- drawer ---------- */
  var drawer = document.getElementById('savedDrawer');
  var overlay = document.getElementById('drawerOverlay');
  var drawerBody = document.getElementById('drawerBody');
  var openSavedBtn = document.getElementById('openSaved');
  var closeDrawerBtn = document.getElementById('closeDrawer');
  var clearSavedBtn = document.getElementById('clearSaved');
  var lastFocus = null;

  function renderDrawer() {
    if (!drawerBody) return;
    drawerBody.textContent = '';
    if (saved.size === 0) {
      var empty = document.createElement('div');
      empty.className = 'drawer-empty';
      var strong = document.createElement('strong');
      strong.textContent = '아직 저장한 사이트가 없어요';
      var p = document.createElement('p');
      p.textContent = '카드의 [저장] 버튼을 누르면 우리 아이에게 맞는 사이트를 여기에 모아 둘 수 있어요.';
      empty.appendChild(strong); empty.appendChild(p);
      drawerBody.appendChild(empty);
      return;
    }
    Array.from(saved).reverse().forEach(function (id) {
      var s = siteIndex[id];
      if (!s) return;
      var item = document.createElement('div');
      item.className = 'drawer-item';

      var info = document.createElement('div');
      info.className = 'drawer-item-info';
      var cat = document.createElement('div');
      cat.className = 'drawer-item-cat';
      cat.textContent = (s.catNames || []).join(' · ');
      var a = document.createElement('a');
      a.href = s.url; a.target = '_blank'; a.rel = 'noopener';
      a.textContent = s.name + ' ↗';
      var meta = document.createElement('div');
      meta.className = 'drawer-item-meta';
      meta.textContent = s.cost + ' · ' + s.login;
      info.appendChild(cat); info.appendChild(a); info.appendChild(meta);

      var rm = document.createElement('button');
      rm.type = 'button';
      rm.className = 'drawer-remove';
      rm.setAttribute('aria-label', s.name + ' 저장 취소');
      rm.textContent = '빼기';
      rm.addEventListener('click', function () { toggleSave(id); });

      item.appendChild(info); item.appendChild(rm);
      drawerBody.appendChild(item);
    });
  }

  function openDrawer() {
    if (!drawer) return;
    lastFocus = document.activeElement;
    renderDrawer();
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    if (overlay) { overlay.classList.add('open'); overlay.hidden = false; }
    document.body.style.overflow = 'hidden';
    if (closeDrawerBtn) closeDrawerBtn.focus();
  }
  function closeDrawer() {
    if (!drawer) return;
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    if (overlay) overlay.classList.remove('open');
    document.body.style.overflow = '';
    if (lastFocus && typeof lastFocus.focus === 'function') lastFocus.focus();
  }
  if (openSavedBtn) openSavedBtn.addEventListener('click', openDrawer);
  if (closeDrawerBtn) closeDrawerBtn.addEventListener('click', closeDrawer);
  if (overlay) overlay.addEventListener('click', closeDrawer);
  if (clearSavedBtn) {
    clearSavedBtn.addEventListener('click', function () {
      if (saved.size === 0) return;
      saved.clear();
      safeWriteSaved(); syncSaveUI(); renderDrawer();
      if (state.savedOnly) applyFilters();
      toast('우리 아이 저장함을 비웠어요');
    });
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (drawer && drawer.classList.contains('open')) { closeDrawer(); return; }
      var header = document.querySelector('.site-header');
      if (header && header.classList.contains('nav-open')) {
        header.classList.remove('nav-open');
        var nt = document.getElementById('navToggle');
        if (nt) nt.setAttribute('aria-expanded', 'false');
      }
    }
    if (e.key === 'Tab' && drawer && drawer.classList.contains('open')) {
      var focusables = drawer.querySelectorAll('a[href], button:not([disabled])');
      if (!focusables.length) return;
      var first = focusables[0], last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  window.addEventListener('storage', function (e) {
    if (e.key !== STORAGE_KEY) return;
    saved = safeReadSaved();
    syncSaveUI(); renderDrawer();
    if (state.savedOnly) applyFilters();
  });

  /* ---------- mobile nav ---------- */
  var header = document.querySelector('.site-header');
  var navToggle = document.getElementById('navToggle');
  if (navToggle && header) {
    navToggle.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = header.classList.toggle('nav-open');
      navToggle.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('click', function (e) {
      if (!header.classList.contains('nav-open')) return;
      if (!header.contains(e.target)) {
        header.classList.remove('nav-open');
        navToggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /* ---------- back to top ---------- */
  var toTop = document.getElementById('toTop');
  if (toTop) {
    window.addEventListener('scroll', function () {
      toTop.classList.toggle('show', window.scrollY > 600);
    }, { passive: true });
    toTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  /* ---------- init ---------- */
  syncChips();
  syncSaveUI();
  renderDrawer();
  applyFilters();
})();
