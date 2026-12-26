/* 배움지도 — search, combined filters, "우리 아이 저장함" (localStorage), drawer, nav */
(function () {
  'use strict';

  var dataEl = document.getElementById('siteData');
  var DATA = { sites: [], categories: [] };
  if (dataEl) {
    try { DATA = JSON.parse(dataEl.textContent); } catch (e) { /* keep empty */ }
  }
  var STORAGE_KEY = 'baeummap:saved:v1';
  var GRADE_KEY = 'baeummap:grade:v1';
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
    region: 'all',
    openOnly: false,
    noadsOnly: false,
    officialOnly: false,
    savedOnly: false,
    materialOnly: false,
    skill: 'all'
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
  cards.forEach(function (card, i) { card.setAttribute('data-order', String(i)); });
  var saveButtons = Array.prototype.slice.call(document.querySelectorAll('[data-save]'));
  var gradeChips = Array.prototype.slice.call(document.querySelectorAll('button[data-grade]'));
  var formatChips = Array.prototype.slice.call(document.querySelectorAll('button[data-format]'));
  var regionChips = Array.prototype.slice.call(document.querySelectorAll('button[data-region]'));
  var catChips = Array.prototype.slice.call(document.querySelectorAll('button[data-cat]'));
  var toggleChips = Array.prototype.slice.call(document.querySelectorAll('button[data-toggle]'));
  var emptyTitle = document.getElementById('emptyTitle');
  var emptyDesc = document.getElementById('emptyDesc');
  var emptyOpenSaved = document.getElementById('emptyOpenSaved');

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

  function applyFilters(opts) {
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
      if (show && state.region !== 'all' && d.region !== state.region) show = false;
      if (show && state.openOnly && d.login !== '무가입 바로 열기') show = false;
      if (show && state.noadsOnly && d.ads !== '광고 없음') show = false;
      if (show && state.officialOnly && d.official !== '1') show = false;
      if (show && state.savedOnly && !saved.has(d.id)) show = false;
      if (show && state.materialOnly && d.kind && d.kind !== '학습 사이트') show = false;
      if (show && state.skill !== 'all') show = ('|' + (d.skills || '') + '|').indexOf('|' + state.skill + '|') !== -1;
      var score = 0;
      if (show && qTokens.length) {
        for (var i = 0; i < qTokens.length; i++) {
          if (d.search.indexOf(qTokens[i]) !== -1) { score += 2; }
          else if ((d.searchTip || '').indexOf(qTokens[i]) !== -1) { score += 1; }
          else { show = false; break; }
        }
      }
      card.hidden = !show;
      card.setAttribute('data-score', String(score));
      if (show) visible++;
    });
    if (true) {
      var grids = {};
      cards.forEach(function (card) {
        var parent = card.parentNode;
        if (!parent) return;
        (grids[parent.id || 'grid'] = grids[parent.id || 'grid'] || { el: parent, items: [] }).items.push(card);
      });
      Object.keys(grids).forEach(function (k) {
        var g = grids[k];
        g.items.sort(function (a, b) {
          if (qTokens.length) {
            var diff = Number(b.getAttribute('data-score') || 0) - Number(a.getAttribute('data-score') || 0);
            if (diff) return diff;
          }
          return Number(a.getAttribute('data-order') || 0) - Number(b.getAttribute('data-order') || 0);
        });
        g.items.forEach(function (card) { g.el.appendChild(card); });
      });
    }

    if (isHome) {
      var ebsGrid = document.getElementById('ebsHubGrid');
      var ebsBanner = document.getElementById('ebsBannerCount');
      if (ebsGrid && ebsBanner) {
        ebsBanner.textContent = String(ebsGrid.querySelectorAll('.card:not([hidden])').length);
      }
      toggleSection('ebs-hub', 'ebsHubGrid', true);
      toggleSection('allSites', 'allGrid', true);
    }

    if (resultCount) {
      resultCount.innerHTML = '<b>' + visible + '</b>곳 표시 · 전체 ' + pageTotal + '곳';
    }
    updateEmptyState(visible);
    if (searchClear) searchClear.classList.toggle('show', state.q.length > 0);
    syncUrl(!!(opts && opts.push));
  }

  /* ---------- empty state (저장함 빈 안내 포함) ---------- */
  function updateEmptyState(visible) {
    if (!emptyState) return;
    emptyState.hidden = visible !== 0;
    if (visible !== 0) return;
    if (state.savedOnly) {
      if (!isHome && saved.size > 0) {
        emptyTitle.textContent = '이 과목에 저장한 곳이 없어요 (전체 저장함 ' + saved.size + '곳)';
        emptyDesc.textContent = '다른 과목에서 저장한 사이트는 저장함에 그대로 있어요. 저장함을 열어 확인해 보세요.';
        emptyOpenSaved.hidden = false;
      } else if (saved.size === 0) {
        emptyTitle.textContent = '아직 저장한 사이트가 없어요';
        emptyDesc.textContent = '카드의 [저장] 버튼을 누르면 우리 아이에게 맞는 사이트를 여기에 모아 둘 수 있어요.';
        emptyOpenSaved.hidden = true;
      } else {
        emptyTitle.textContent = '조건에 맞는 저장한 사이트가 없어요';
        emptyDesc.textContent = '저장함에 있는 사이트가 다른 조건과 맞지 않아요. 필터를 풀거나 저장함을 열어 확인해 보세요.';
        emptyOpenSaved.hidden = false;
      }
    } else {
      emptyTitle.textContent = '조건에 맞는 사이트가 없어요';
      emptyDesc.textContent = '검색어를 짧게 줄이거나 필터를 풀어 다시 찾아보세요.';
      emptyOpenSaved.hidden = true;
    }
  }

  /* ---------- URL 쿼리 동기화 (공유한 필터 링크를 그대로 재현) ---------- */
  function availableValues(chips, attr) {
    return chips.map(function (b) { return b.getAttribute(attr); });
  }
  function syncUrl(push) {
    if (!window.history || !window.history.replaceState) return;
    var p = new URLSearchParams();
    if (state.q.trim()) p.set('q', state.q.trim());
    if (isHome && state.cat !== 'all') p.set('subject', state.cat);
    if (state.grade !== 'all') p.set('grade', state.grade);
    if (state.format !== 'all') p.set('format', state.format);
    if (state.region !== 'all') p.set('region', state.region);
    if (state.openOnly) p.set('no_login', '1');
    if (state.noadsOnly) p.set('ad_free', '1');
    if (state.officialOnly) p.set('official', '1');
    if (state.savedOnly) p.set('saved', '1');
    if (state.materialOnly) p.set('material', '1');
    if (state.skill !== 'all') p.set('skill', state.skill);
    var qs = p.toString();
    var url = window.location.pathname + (qs ? '?' + qs : '') + window.location.hash;
    if (push && window.history.pushState) window.history.pushState(null, '', url);
    else window.history.replaceState(null, '', url);
  }
  function readUrl() {
    if (!window.URLSearchParams) return;
    var params = new URLSearchParams(window.location.search);
    state.q = ''; if (isHome) state.cat = 'all';
    state.grade = 'all'; state.format = 'all'; state.region = 'all';
    state.openOnly = state.noadsOnly = state.officialOnly = state.savedOnly = state.materialOnly = false;
    state.skill = 'all';
    if (searchInput) searchInput.value = '';
    if (!params.toString()) return;
    var q = params.get('q');
    if (q) state.q = q;
    if (isHome) {
      var subject = params.get('subject');
      if (subject && availableValues(catChips, 'data-cat').indexOf(subject) !== -1) state.cat = subject;
    }
    var grade = params.get('grade');
    if (grade && availableValues(gradeChips, 'data-grade').indexOf(grade) !== -1) state.grade = grade;
    var format = params.get('format');
    if (format && availableValues(formatChips, 'data-format').indexOf(format) !== -1) state.format = format;
    var region = params.get('region');
    if (region && availableValues(regionChips, 'data-region').indexOf(region) !== -1) state.region = region;
    state.openOnly = params.get('no_login') === '1';
    state.noadsOnly = params.get('ad_free') === '1';
    state.officialOnly = params.get('official') === '1';
    state.savedOnly = params.get('saved') === '1';
    state.materialOnly = params.get('material') === '1';
    var skill = params.get('skill');
    var skillSel = document.getElementById('skillSelect');
    if (skill && skillSel && Array.prototype.some.call(skillSel.options, function (o) { return o.value === skill; })) state.skill = skill;
    if (searchInput && state.q) searchInput.value = state.q;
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
    regionChips.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-region') === state.region));
    });
    toggleChips.forEach(function (b) {
      var k = b.getAttribute('data-toggle');
      var on = (k === 'open' && state.openOnly) ||
               (k === 'noads' && state.noadsOnly) ||
               (k === 'official' && state.officialOnly) ||
               (k === 'saved' && state.savedOnly) ||
               (k === 'material' && state.materialOnly);
      b.setAttribute('aria-pressed', String(!!on));
    });
    var ss = document.getElementById('skillSelect');
    if (ss) ss.value = state.skill;
  }

  function resetFilters() {
    state.q = '';
    if (isHome) state.cat = 'all';
    state.grade = 'all';
    state.format = 'all';
    state.region = 'all';
    state.openOnly = state.noadsOnly = state.officialOnly = state.savedOnly = state.materialOnly = false;
    state.skill = 'all';
    if (searchInput) searchInput.value = '';
    syncChips();
    applyFilters({ push: true });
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
  function rememberGrade(g) {
    try { if (g && g !== 'all') localStorage.setItem(GRADE_KEY, g); } catch (e) { /* ignore */ }
  }
  gradeChips.forEach(function (b) {
    b.addEventListener('click', function () {
      state.grade = b.getAttribute('data-grade');
      rememberGrade(state.grade);
      if (state.grade !== 'all') selectFirst3(state.grade);
      syncChips(); applyFilters({ push: true });
    });
  });
  var skillSelect = document.getElementById('skillSelect');
  function onSkillChange() {
    state.skill = skillSelect.value;
    applyFilters({ push: true });
    /* 고른 스킬 결과가 바로 보이게 첫 카드(없으면 빈 안내)로 이동 */
    var target = document.querySelector('.card:not([hidden])') || emptyState;
    if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    if (state.skill !== 'all') toast('스킬 "' + state.skill + '"로 좁혔어요');
  }
  if (skillSelect) {
    skillSelect.addEventListener('change', onSkillChange);
    skillSelect.addEventListener('input', onSkillChange);
  }
  /* 나이 카드: 새로고침 없이 바로 아래 추천(첫 3곳)을 바꾸고 그 자리로 이동 */
  document.querySelectorAll('[data-pick-grade]').forEach(function (a) {
    a.setAttribute('aria-pressed', 'false');
    a.addEventListener('click', function (e) {
      var g = a.getAttribute('data-pick-grade');
      var panel = document.querySelector('[data-first3-panel="' + g + '"]');
      if (!panel) return; /* 추천 패널이 없는 페이지에서는 링크 그대로 */
      e.preventDefault();
      rememberGrade(g);
      state.grade = g;
      selectFirst3(g);
      syncChips();
      applyFilters({ push: true });
      var sec = document.getElementById('first3');
      if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
  formatChips.forEach(function (b) {
    b.addEventListener('click', function () {
      state.format = b.getAttribute('data-format');
      syncChips(); applyFilters({ push: true });
    });
  });
  regionChips.forEach(function (b) {
    b.addEventListener('click', function () {
      state.region = b.getAttribute('data-region');
      syncChips(); applyFilters({ push: true });
    });
  });
  catChips.forEach(function (b) {
    b.addEventListener('click', function () {
      var prev = state.cat;
      state.cat = b.getAttribute('data-cat');
      syncChips(); applyFilters({ push: true });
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
      if (k === 'material') state.materialOnly = !state.materialOnly;
      syncChips(); applyFilters({ push: true });
    });
  });
  if (resetBtn) resetBtn.addEventListener('click', resetFilters);
  if (emptyReset) emptyReset.addEventListener('click', resetFilters);
  if (emptyOpenSaved) emptyOpenSaved.addEventListener('click', function () { openDrawer(); });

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
    drawer.removeAttribute('inert');
    drawer.inert = false;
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
    drawer.setAttribute('inert', '');
    drawer.inert = true;
    if (overlay) { overlay.classList.remove('open'); overlay.hidden = true; }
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

  window.addEventListener('popstate', function () {
    readUrl();
    if (state.grade && state.grade !== 'all') selectFirst3(state.grade);
    syncChips();
    applyFilters();
  });

  /* ---------- 저장함 공유 링크 / 복사 / 인쇄 ---------- */
  function savedListText() {
    return Array.from(saved).map(function (id) {
      var s = siteIndex[id];
      return s ? s.name + ' - ' + s.url : '';
    }).filter(Boolean).join('\n');
  }
  function copyText(text, okMsg) {
    function done() { toast(okMsg); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text); done(); });
    } else { fallbackCopy(text); done(); }
  }
  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); } catch (e) { /* ignore */ }
    document.body.removeChild(ta);
  }
  function importSharedSaved() {
    if (!window.URLSearchParams) return;
    var list = new URLSearchParams(window.location.search).get('savedList');
    if (!list) return;
    var added = 0;
    list.split(',').forEach(function (id) {
      id = id.trim();
      if (id && siteIndex[id] && !saved.has(id)) { saved.add(id); added++; }
    });
    if (added) {
      safeWriteSaved();
      setTimeout(function () { toast('공유받은 저장 목록 ' + added + '곳을 저장함에 담았어요'); }, 300);
    }
  }
  var copySavedBtn = document.getElementById('copySaved');
  if (copySavedBtn) copySavedBtn.addEventListener('click', function () {
    if (saved.size === 0) { toast('아직 저장한 사이트가 없어요'); return; }
    copyText(savedListText(), '저장 목록을 복사했어요');
  });
  var shareSavedBtn = document.getElementById('shareSaved');
  if (shareSavedBtn) shareSavedBtn.addEventListener('click', function () {
    if (saved.size === 0) { toast('아직 저장한 사이트가 없어요'); return; }
    var url = window.location.origin + window.location.pathname +
      '?savedList=' + Array.from(saved).join(',');
    copyText(url, '공유 링크를 복사했어요. 다른 기기에서 열면 같은 목록이 담겨요');
  });
  var printSavedBtn = document.getElementById('printSaved');
  if (printSavedBtn) printSavedBtn.addEventListener('click', function () {
    if (saved.size === 0) { toast('아직 저장한 사이트가 없어요'); return; }
    document.body.classList.add('printing-saved');
    window.print();
    setTimeout(function () { document.body.classList.remove('printing-saved'); }, 500);
  });


  /* ---------- 이 화면 공유 (Web Share + 복사) ---------- */
  var sharePageBtn = document.getElementById('sharePage');
  if (sharePageBtn) sharePageBtn.addEventListener('click', function () {
    syncUrl(false);
    var url = window.location.href;
    var title = document.title;
    if (navigator.share) {
      navigator.share({ title: title, url: url }).catch(function () { /* 사용자가 취소 */ });
    } else {
      copyText(url, '이 화면 링크를 복사했어요. 단톡방에 붙여넣어 공유하세요');
    }
  });

  /* ---------- 목적 칩 ---------- */
  var purposeChips = Array.prototype.slice.call(document.querySelectorAll('[data-purpose]'));
  purposeChips.forEach(function (b) {
    b.addEventListener('click', function () {
      var pid = b.getAttribute('data-purpose');
      purposeChips.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      document.querySelectorAll('[data-purpose-panel]').forEach(function (panel) {
        panel.hidden = panel.getAttribute('data-purpose-panel') !== pid;
      });
    });
  });

  /* ---------- 학년x과목 첫 3곳 탭 ---------- */
  var first3Tabs = Array.prototype.slice.call(document.querySelectorAll('[data-first3-grade]'));
  function selectFirst3(grade) {
    first3Tabs.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-first3-grade') === grade));
    });
    document.querySelectorAll('[data-first3-panel]').forEach(function (panel) {
      panel.hidden = panel.getAttribute('data-first3-panel') !== grade;
    });
    document.querySelectorAll('[data-pick-grade]').forEach(function (a) {
      a.setAttribute('aria-pressed', String(a.getAttribute('data-pick-grade') === grade));
    });
    var label = document.getElementById('first3GradeLabel');
    if (label) label.textContent = grade;
  }
  /* 첫 3곳은 과목 하나씩만 보여 첫 화면을 짧게, '전 과목'으로 펼칠 수 있다 */
  document.querySelectorAll('[data-first3-panel]').forEach(function (panel) {
    var grid = panel.querySelector('.first3-grid');
    var subjChips = Array.prototype.slice.call(panel.querySelectorAll('[data-first3-subj]'));
    var allBtn = panel.querySelector('[data-first3-all]');
    var cardsInPanel = Array.prototype.slice.call(panel.querySelectorAll('[data-first3-cat]'));
    if (!grid || !subjChips.length) return;
    grid.classList.add('single');
    function showSubj(cat) {
      grid.classList.add('single');
      subjChips.forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-first3-subj') === cat)); });
      if (allBtn) allBtn.setAttribute('aria-pressed', 'false');
      cardsInPanel.forEach(function (card) { card.classList.toggle('active', card.getAttribute('data-first3-cat') === cat); });
    }
    subjChips.forEach(function (b) {
      b.addEventListener('click', function () { showSubj(b.getAttribute('data-first3-subj')); });
    });
    if (allBtn) allBtn.addEventListener('click', function () {
      var expand = grid.classList.contains('single');
      grid.classList.toggle('single', !expand);
      allBtn.setAttribute('aria-pressed', String(expand));
      allBtn.textContent = expand ? '한 과목씩 보기' : '전 과목 한 번에 보기';
      if (!expand) showSubj(subjChips[0].getAttribute('data-first3-subj'));
    });
    showSubj(subjChips[0].getAttribute('data-first3-subj'));
  });
  first3Tabs.forEach(function (b) {
    b.addEventListener('click', function () {
      var g = b.getAttribute('data-first3-grade');
      selectFirst3(g);
      rememberGrade(g);
      state.grade = g;
      syncChips();
      applyFilters({ push: true });
    });
  });

  /* ---------- 오늘의 추천 (날짜 기준, 광고·앱·행사 제외) ---------- */
  var todayPick = document.getElementById('todayPick');
  if (todayPick && DATA.sites.length) {
    var pool = DATA.sites.filter(function (s) {
      return s.kind === '학습 사이트' && s.ads === '광고 없음' && s.login === '무가입 바로 열기';
    });
    if (pool.length) {
      var now = new Date();
      var seed = now.getFullYear() * 372 + (now.getMonth() + 1) * 31 + now.getDate();
      var pick = pool[seed % pool.length];
      todayPick.hidden = false;
      todayPick.textContent = '';
      var label = document.createElement('span'); label.className = 'today-label';
      label.textContent = '오늘의 추천';
      var link = document.createElement('a');
      link.href = pick.url; link.target = '_blank'; link.rel = 'noopener noreferrer';
      link.textContent = pick.name;
      var why = document.createElement('span'); why.className = 'today-why';
      why.textContent = ((pick.skills && pick.skills.length) ? pick.skills.slice(0, 3).join('·') + ' · ' : '') + pick.login + ' · ' + pick.ads;
      var saveBtn = document.createElement('button');
      saveBtn.type = 'button'; saveBtn.className = 'save-btn save-btn-sm';
      saveBtn.setAttribute('data-save', pick.id);
      saveBtn.setAttribute('aria-pressed', String(saved.has(pick.id)));
      saveBtn.setAttribute('aria-label', '우리 아이 저장함에 담기: ' + pick.name);
      saveBtn.innerHTML = '<span class="save-label">' + (saved.has(pick.id) ? '저장됨' : '저장') + '</span>';
      saveBtn.addEventListener('click', function () { toggleSave(pick.id); });
      todayPick.appendChild(label); todayPick.appendChild(link);
      todayPick.appendChild(why); todayPick.appendChild(saveBtn);
      saveButtons.push(saveBtn);
    }
  }

  /* ---------- 체크리스트 인쇄 ---------- */
  var printChecklistBtn = document.getElementById('printChecklist');
  if (printChecklistBtn) printChecklistBtn.addEventListener('click', function () {
    var folds = Array.prototype.slice.call(document.querySelectorAll('#routines details.fold-section'));
    var wasOpen = folds.map(function (d) { return d.open; });
    folds.forEach(function (d) { d.open = true; });
    document.body.classList.add('printing-checklist');
    window.print();
    setTimeout(function () {
      document.body.classList.remove('printing-checklist');
      folds.forEach(function (d, i) { d.open = wasOpen[i]; });
    }, 500);
  });

  /* ---------- 모바일 필터 접기 ---------- */
  var filterToggle = document.getElementById('filterToggle');
  var filterPanel = document.getElementById('filterPanel');
  if (filterToggle && filterPanel) {
    filterToggle.addEventListener('click', function () {
      var open = filterPanel.classList.toggle('open');
      filterToggle.setAttribute('aria-expanded', String(open));
      filterToggle.textContent = open ? '필터 닫기' : '필터 열기';
    });
  }

  /* ---------- init ---------- */
  importSharedSaved();
  readUrl();
  if (state.grade && state.grade !== 'all') { selectFirst3(state.grade); rememberGrade(state.grade); }
  else {
    try {
      var storedGrade = localStorage.getItem(GRADE_KEY);
      if (storedGrade && first3Tabs.some(function (b) { return b.getAttribute('data-first3-grade') === storedGrade; })) selectFirst3(storedGrade);
    } catch (e) { /* ignore */ }
  }
  syncChips();
  syncSaveUI();
  renderDrawer();
  applyFilters();
})();
