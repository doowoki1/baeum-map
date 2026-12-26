/* 배움지도 — search, combined filters, "우리 아이 저장함" (localStorage), drawer, nav */
(function () {
  'use strict';

  var DATA = window.BAEUM_DATA || { sites: [], categories: [] };
  var STORAGE_KEY = 'baeummap:saved:v1';
  var GRADE_KEY = 'baeummap:grade:v1';
  var siteIndex = {};
  DATA.sites.forEach(function (s) { siteIndex[s.id] = s; });
  var catName = {};
  DATA.categories.forEach(function (c) { catName[c.id] = c.name; });
  var GRADE_NAMES = ['유아 3~4세', '유아 5~7세', '초1~2', '초3~4', '초5~6', '중등 확장'];
  function displayGrade(g) { return g.replace('유아 3~4세', '유아 만 3~4세').replace('유아 5~7세', '유아 만 5~7세'); }
  /* 이름 옆 아이콘: 로고 복사 없이 사이트 파비콘을 불러오고, 실패하면 과목 색 이니셜 */
  var GENERIC_HOSTS = { 'www.youtube.com': 1, 'youtube.com': 1, 'play.google.com': 1, 'apps.apple.com': 1 };
  var NO_FAVICON_HOSTS = { 'artsandculture.google.com': 1, 'askmath.kosac.re.kr': 1, 'astro.kasi.re.kr': 1, 'bedtimemath.org': 1, 'bookstart.org': 1, 'code.org': 1, 'docuprime.ebs.co.kr': 1, 'i815.or.kr': 1, 'jisike.ebs.co.kr': 1, 'kdict.korean.go.kr': 1, 'korearf.kpipa.or.kr': 1, 'learnenglishkids.britishcouncil.org': 1, 'learnenglishteens.britishcouncil.org': 1, 'mmca.go.kr': 1, 'musiclab.chromeexperiments.com': 1, 'nrich.maths.org': 1, 'opendict.korean.go.kr': 1, 'pengtalk-student.ebse.co.kr': 1, 'quickdraw.withgoogle.com': 1, 'species.nibr.go.kr': 1, 'ssec.si.edu': 1, 'storylineonline.net': 1, 'tong.mods.go.kr': 1, 'www.archives.go.kr': 1, 'www.bebras.kr': 1, 'www.childbook.org': 1, 'www.ck12.org': 1, 'www.ducksters.com': 1, 'www.ebsai.co.kr': 1, 'www.emuseum.go.kr': 1, 'www.eorinibook.org': 1, 'www.gogung.go.kr': 1, 'www.ilovesea.or.kr': 1, 'www.isafe.go.kr': 1, 'www.keep.go.kr': 1, 'www.lightbot.com': 1, 'www.mathlearningcenter.org': 1, 'www.moleg.go.kr': 1, 'www.ngii.go.kr': 1, 'www.nie.re.kr': 1, 'www.nl.go.kr': 1, 'www.nlcy.go.kr': 1, 'www.noaa.gov': 1, 'www.scienceall.com': 1, 'www.sciencebuddies.org': 1, 'www.teachyourmonster.org': 1, 'www.warmemo.or.kr': 1, 'www.worldatlas.com': 1 };
  function siteIcon(s) {
    var wrap = document.createElement('span');
    wrap.className = 'site-icon c-' + ((s.cats || [])[0] || 'ebs');
    wrap.setAttribute('aria-hidden', 'true');
    wrap.textContent = (s.name.match(/[0-9A-Za-z가-힣]/) || ['배'])[0];
    try {
      var u = new URL(s.url);
      if (!GENERIC_HOSTS[u.hostname] && !NO_FAVICON_HOSTS[u.hostname]) {
        var img = document.createElement('img');
        img.src = u.protocol + '//' + u.host + '/favicon.ico';
        img.alt = ''; img.loading = 'lazy';
        img.referrerPolicy = 'no-referrer';
        img.onerror = function () { img.remove(); };
        wrap.appendChild(img);
      }
    } catch (e) { /* 이니셜만 표시 */ }
    return wrap;
  }
  function nameLink(s, className) {
    var a = document.createElement('a');
    a.className = className || 'site-name';
    a.href = s.url; a.target = '_blank'; a.rel = 'noopener noreferrer';
    a.appendChild(siteIcon(s));
    var label = document.createElement('span');
    label.textContent = s.name;
    a.appendChild(label);
    return a;
  }
  var FORMAT_NAMES = ['영상', '퀴즈·실습', '읽을거리', '체험·게임'];
  /* 방문 분석: GA 측정 ID가 비어 있으면 gtag 자체가 없어 아무것도 전송되지 않는다 */
  function track(name, params) {
    if (typeof window.gtag !== 'function') return;
    try { window.gtag('event', name, params || {}); } catch (e) { /* ignore */ }
  }
  DATA.sites.forEach(function (s) {
    s.grades = (s.g || []).map(function (i) { return GRADE_NAMES[i]; });
    s.cats = (s.c || []).map(function (i) { return DATA.categories[i] && DATA.categories[i].id; });
    s.official = !!s.o;
    s.region = s.r;
    s.formats = (s.f || []).map(function (i) { return FORMAT_NAMES[i]; });
  });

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
    koreanOnly: false,
    savedOnly: false,
    materialOnly: false,
    hideYoutube: false,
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
  var storageOk = true;
  function safeWriteSaved() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(saved))); }
    catch (e) {
      if (storageOk) toast('이 브라우저에서는 저장함이 유지되지 않아요. 공유 링크나 내보내기로 옮겨 주세요');
      storageOk = false;
      var w = document.getElementById('drawerWarn');
      if (w) w.hidden = false;
    }
  }
  (function () {
    try { localStorage.setItem('baeummap:probe', '1'); localStorage.removeItem('baeummap:probe'); }
    catch (e) {
      storageOk = false;
      var w = document.getElementById('drawerWarn');
      if (w) w.hidden = false;
    }
  })();
  var saved = safeReadSaved();

  /* ---------- elements ---------- */
  var searchInput = document.getElementById('searchInput');
  var searchClear = document.getElementById('searchClear');
  var resultCount = document.getElementById('resultCount');
  var emptyState = document.getElementById('emptyState');
  var emptyReset = document.getElementById('emptyReset');
  var resetBtn = document.getElementById('resetFilters');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  cards.forEach(function (card, i) {
    card.setAttribute('data-order', String(i));
    var d = card.dataset;
    card._search = (card.textContent + ' ' + d.grades + ' ' + d.cats + ' ' + d.skills + ' ' +
      d.kind + ' ' + d.ads + ' ' + d.login + ' ' + d.region + (d.region === '해외' ? ' 해외(영어) 영어' : '')).toLowerCase();
    var h3 = card.querySelector('h3');
    card._name = h3 ? h3.textContent.toLowerCase() : '';
  });
  var saveButtons = Array.prototype.slice.call(document.querySelectorAll('[data-save]'));
  var gradeChips = Array.prototype.slice.call(document.querySelectorAll('button[data-grade]'));
  var formatChips = Array.prototype.slice.call(document.querySelectorAll('button[data-format]'));
  var regionChips = Array.prototype.slice.call(document.querySelectorAll('button[data-region]'));
  var catChips = Array.prototype.slice.call(document.querySelectorAll('button[data-cat]'));
  var toggleChips = Array.prototype.slice.call(document.querySelectorAll('button[data-toggle]'));
  var emptyTitle = document.getElementById('emptyTitle');
  var emptyDesc = document.getElementById('emptyDesc');
  var emptyOpenSaved = document.getElementById('emptyOpenSaved');

  var PAGE_SIZE = 24;
  var shownLimit = PAGE_SIZE;
  var selectedGrade = '';
  var loadMoreBtns = [];
  Array.prototype.slice.call(document.querySelectorAll('.cards')).forEach(function (grid) {
    var btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'btn btn-ghost load-more'; btn.hidden = true;
    btn.textContent = '더 보기';
    btn.addEventListener('click', function () { shownLimit += PAGE_SIZE; applyFilters({ keepLimit: true }); });
    grid.parentNode.insertBefore(btn, grid.nextSibling);
    loadMoreBtns.push({ grid: grid, btn: btn });
  });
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
    if (!(opts && opts.keepLimit)) shownLimit = PAGE_SIZE;
    var qTokens = tokens(state.q);
    var visible = 0;
    var matching = 0;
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
      if (show && state.koreanOnly && d.korean !== '1') show = false;
      if (show && state.savedOnly && !saved.has(d.id)) show = false;
      if (show && state.materialOnly && d.kind && d.kind !== '학습 사이트') show = false;
      if (show && state.skill !== 'all') show = ('|' + (d.skills || '') + '|').indexOf('|' + state.skill + '|') !== -1;
      if (show && state.hideYoutube && !state.savedOnly && (d.ads || '').indexOf('유튜브') === 0) show = false;
      var score = 0;
      if (show && qTokens.length) {
        for (var i = 0; i < qTokens.length; i++) {
          if (card._name.indexOf(qTokens[i]) !== -1) { score += 3; }
          else if (card._search.indexOf(qTokens[i]) !== -1) { score += 1; }
          else { show = false; break; }
        }
      }
      card.setAttribute('data-match', show ? '1' : '0');
      card.hidden = !show;
      card.setAttribute('data-score', String(score));
      if (show) matching++;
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
        var seen = 0;
        g.items.forEach(function (card) {
          if (card.getAttribute('data-match') === '1') {
            seen++;
            card.hidden = seen > shownLimit;
            if (!card.hidden) visible++;
          } else {
            card.hidden = true;
          }
        });
      });
    }
    loadMoreBtns.forEach(function (entry) {
      var matchedInGrid = entry.grid.querySelectorAll('.card[data-match="1"]').length;
      var shownInGrid = entry.grid.querySelectorAll('.card[data-match="1"]:not([hidden])').length;
      var remain = matchedInGrid - shownInGrid;
      entry.btn.hidden = remain <= 0;
      entry.btn.textContent = '더 보기 (남은 ' + remain + '곳)';
    });

    if (isHome) {
      var ebsGrid = document.getElementById('ebsHubGrid');
      var ebsBanner = document.getElementById('ebsBannerCount');
      if (ebsGrid && ebsBanner) {
        ebsBanner.textContent = String(ebsGrid.querySelectorAll('.card[data-match="1"]').length);
      }
      toggleSection('ebs-hub', 'ebsHubGrid', true);
      toggleSection('allSites', 'allGrid', true);
    }

    if (resultCount) {
      var ytTotal = cards.filter(function (c) { return (c.dataset.ads || '').indexOf('유튜브') === 0; }).length;
      resultCount.innerHTML = '<b>' + visible + '</b>곳 표시 · 조건에 맞는 곳 ' + matching + '곳 · 전체 ' + pageTotal + '곳' +
        (state.hideYoutube ? ' · 유튜브 ' + ytTotal + '곳 숨김' : '');
    }
    updateEmptyState(matching);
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
      emptyDesc.textContent = state.hideYoutube
        ? '검색어를 짧게 줄이거나 필터를 풀어 보세요. 유튜브 채널을 숨긴 상태이니, 채널을 찾으려면 위의 [유튜브 다시 보이기]를 눌러 주세요.'
        : '검색어를 짧게 줄이거나 필터를 풀어 다시 찾아보세요.';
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
    if (state.koreanOnly) p.set('korean', '1');
    if (state.savedOnly) p.set('saved', '1');
    if (state.materialOnly) p.set('material', '1');
    if (state.hideYoutube) p.set('yt', '0');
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
    state.openOnly = state.noadsOnly = state.officialOnly = state.koreanOnly = state.savedOnly = state.materialOnly = false;
    state.hideYoutube = false;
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
    state.koreanOnly = params.get('korean') === '1';
    state.savedOnly = params.get('saved') === '1';
    state.materialOnly = params.get('material') === '1';
    state.hideYoutube = params.get('yt') === '0';
    var skill = params.get('skill');
    var skillSel = document.getElementById('skillSelect');
    if (skill && skillSel && Array.prototype.some.call(skillSel.options, function (o) { return o.value === skill; })) state.skill = skill;
    if (searchInput && state.q) searchInput.value = state.q;
  }

  function toggleSection(sectionId, gridId, catOk) {
    var sec = document.getElementById(sectionId);
    if (!sec) return;
    var grid = document.getElementById(gridId);
    var any = grid && grid.querySelector('.card[data-match="1"]');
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
               (k === 'korean' && state.koreanOnly) ||
               (k === 'saved' && state.savedOnly) ||
               (k === 'material' && state.materialOnly) ||
               (k === 'youtube' && state.hideYoutube);
      b.setAttribute('aria-pressed', String(!!on));
      if (k === 'youtube') {
        var n = b.getAttribute('data-yt-count') || '';
        b.textContent = state.hideYoutube ? '유튜브 ' + n + '곳 다시 보이기' : '유튜브 ' + n + '곳 숨기기';
      }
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
    state.openOnly = state.noadsOnly = state.officialOnly = state.koreanOnly = state.savedOnly = state.materialOnly = false;
    state.hideYoutube = false;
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
      if (state.grade !== 'all') selectFirst3(state.grade, 'grade_filter');
      syncChips(); applyFilters({ push: true });
    });
  });
  var skillSelect = document.getElementById('skillSelect');
  function onSkillChange() {
    state.skill = skillSelect.value;
    applyFilters({ push: true });
    /* 고른 스킬 결과가 바로 보이게 첫 카드(없으면 빈 안내)로 이동 */
    var target = document.querySelector('.card[data-match="1"]:not([hidden])') || emptyState;
    if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    if (state.skill !== 'all') toast('스킬 "' + state.skill + '"로 좁혔어요');
  }
  if (skillSelect) {
    skillSelect.addEventListener('change', onSkillChange);
    skillSelect.addEventListener('input', onSkillChange);
  }
  /* 나이 카드: 새로고침 없이 바로 아래 추천(첫 3곳)을 바꾸고 그 자리로 이동 */
  document.querySelectorAll('[data-pick-grade]').forEach(function (a) {
    a.removeAttribute('aria-pressed');
    a.addEventListener('click', function (e) {
      var g = a.getAttribute('data-pick-grade');
      var panel = document.querySelector('[data-first3-panel="' + g + '"]');
      if (!panel) return; /* 추천 패널이 없는 페이지에서는 링크 그대로 */
      e.preventDefault();
      rememberGrade(g);
      state.grade = g;
      selectFirst3(g, 'age_card');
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
      track('select_subject', { subject: state.cat, grade: selectedGrade, source: 'list_filter' });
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
      if (k === 'korean') state.koreanOnly = !state.koreanOnly;
      if (k === 'saved') state.savedOnly = !state.savedOnly;
      if (k === 'material') state.materialOnly = !state.materialOnly;
      if (k === 'youtube') state.hideYoutube = !state.hideYoutube;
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
    track('save_site', { site_id: id, site_name: name, action: saved.has(id) ? 'save' : 'unsave', grade: selectedGrade });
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
      var a = nameLink(s, 'site-name drawer-name');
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
    track('share', { method: 'saved_list', grade: selectedGrade });
    if (saved.size === 0) { toast('아직 저장한 사이트가 없어요'); return; }
    var url = window.location.origin + window.location.pathname +
      '?savedList=' + Array.from(saved).join(',');
    copyText(url, '공유 링크를 복사했어요. 다른 기기에서 열면 같은 목록이 담겨요');
  });
  var exportSavedBtn = document.getElementById('exportSaved');
  if (exportSavedBtn) exportSavedBtn.addEventListener('click', function () {
    if (saved.size === 0) { toast('아직 저장한 사이트가 없어요'); return; }
    var payload = JSON.stringify({ app: 'baeum-map', saved: Array.from(saved) }, null, 2);
    var blob = new Blob([payload], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'baeum-map-saved.json';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    toast('저장 목록 파일을 내려받았어요');
  });
  var importSavedBtn = document.getElementById('importSaved');
  var importSavedFile = document.getElementById('importSavedFile');
  if (importSavedBtn && importSavedFile) {
    importSavedBtn.addEventListener('click', function () { importSavedFile.click(); });
    importSavedFile.addEventListener('change', function () {
      var f = importSavedFile.files && importSavedFile.files[0];
      if (!f) return;
      var reader = new FileReader();
      reader.onload = function () {
        var text = String(reader.result || '');
        var ids = [];
        try {
          var parsed = JSON.parse(text);
          ids = Array.isArray(parsed) ? parsed : (parsed.saved || []);
        } catch (e) {
          ids = text.split(/[\s,]+/);
        }
        var added = 0;
        ids.forEach(function (id) {
          id = String(id).trim();
          if (id && siteIndex[id] && !saved.has(id)) { saved.add(id); added++; }
        });
        safeWriteSaved(); syncSaveUI(); renderDrawer();
        if (state.savedOnly) applyFilters();
        toast(added ? '저장 목록 ' + added + '곳을 가져왔어요' : '가져올 새 목록이 없어요');
        importSavedFile.value = '';
      };
      reader.readAsText(f);
    });
  }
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
    track('share', { method: navigator.share ? 'web_share' : 'copy_link', grade: selectedGrade });
    syncUrl(false);
    var url = window.location.href;
    var title = document.title;
    if (navigator.share) {
      navigator.share({ title: title, url: url }).catch(function () { /* 사용자가 취소 */ });
    } else {
      copyText(url, '이 화면 링크를 복사했어요. 단톡방에 붙여넣어 공유하세요');
    }
  });

  /* ---------- 목적 칩 (고른 나이와 연동) ---------- */
  var PURPOSES = {
    homework: { label: '숙제 자료', desc: '오늘 숙제 근거를 빨리 찾을 때', skills: ['받아쓰기', '한글', '지도', '역사인물'], cats: ['reading', 'history'], course: '근거 한 줄 찾기 → 낱말 확인 → 개념 마무리 (15분)' },
    weekend: { label: '주말·방학', desc: '주말·방학에 길게 놀며 배울 때', skills: ['체험학습', '공룡', '명화', '악기'], cats: ['science', 'creative', 'history'], course: '관찰·감상 → 만들기·연주 → 오늘 본 것 한마디로 정리' },
    review: { label: '예습·복습', desc: '배운 단원을 다시 확인할 때', skills: ['연산', '받아쓰기', '영어듣기', '구구단'], cats: ['ebs', 'math', 'reading', 'english'], course: '강좌·영상 1편 → 연습 10분 → 틀린 것만 다시 보기' },
    basics: { label: '기초(한글·셈·파닉스)', desc: '한글·셈·파닉스 기초를 다질 때', skills: ['한글', '연산', '파닉스', '구구단'], cats: ['reading', 'math', 'english'], course: '한글 10분 → 셈 놀이 10분 → 파닉스 소리 10분' },
    interest: { label: '흥미 탐색', desc: '아이가 좋아하는 주제를 찾을 때', skills: ['공룡', '우주', '명화', '악기', '블록코딩'], cats: ['science', 'creative'], course: '궁금한 주제 하나 → 영상·게임 → 직접 만들어 보기' }
  };
  var currentPurpose = 'homework';
  function baseScore(s) {
    var score = ({ '무가입 바로 열기': 3, '일부 로그인': 1, '무료 가입 필요': 0 })[s.login] || 0;
    score += s.ads === '광고 없음' ? 3 : (s.ads === '일부 광고' ? 1 : -3);
    if (s.official) score += 3;
    if (s.region === '국내') score += 2;
    if (s.cost !== '무료') score -= 2;
    return score;
  }
  function reasonText(s) {
    var bits = [s.login, s.ads];
    if (s.official) bits.push('공공·공식');
    return bits.join(' · ');
  }
  function renderPurpose() {
    var panel = document.getElementById('purposePanel');
    var gradeNote = document.getElementById('purposeGrade');
    if (!panel) return;
    panel.textContent = '';
    if (!selectedGrade) {
      if (gradeNote) gradeNote.textContent = '';
      return;
    }
    var def = PURPOSES[currentPurpose];
    if (gradeNote) gradeNote.textContent = displayGrade(selectedGrade) + ' 기준으로 골랐어요.';
    var pool = DATA.sites.filter(function (s) {
      return s.kind === '학습 사이트' && (s.ads || '').indexOf('유튜브') !== 0 &&
        !(selectedGrade === '초1~2' && s.id === 'ebs-kids-web') &&
        s.grades && s.grades.indexOf(selectedGrade) !== -1;
    }).map(function (s) {
      var score = baseScore(s);
      (s.skills || []).forEach(function (k) { if (def.skills.indexOf(k) !== -1) score += 4; });
      (s.cats || []).forEach(function (c) { if (def.cats.indexOf(c) !== -1) score += 2; });
      return { s: s, score: score };
    }).sort(function (a, b) { return b.score - a.score; }).slice(0, 3);
    var desc = document.createElement('p');
    desc.className = 'purpose-desc';
    desc.textContent = def.desc + ' — ' + displayGrade(selectedGrade) + ' 아이에게 이 순서대로 열어 보세요.';
    panel.appendChild(desc);
    var card = document.createElement('article');
    card.className = 'first3-card purpose-card';
    var cardTitle = document.createElement('h3');
    cardTitle.textContent = '먼저 볼 ' + pool.length + '곳 (순서대로)';
    card.appendChild(cardTitle);
    var ol = document.createElement('ol');
    pool.forEach(function (entry, i) {
      var s = entry.s;
      var li = document.createElement('li');
      var num = document.createElement('span'); num.className = 'num'; num.textContent = String(i + 1);
      var item = document.createElement('span'); item.className = 'first3-item';
      var a = nameLink(s);
      a.setAttribute('data-track-first3', '');
      a.setAttribute('data-site-id', s.id); a.setAttribute('data-site-name', s.name);
      a.setAttribute('data-cat', 'purpose:' + currentPurpose);
      a.setAttribute('data-grade', selectedGrade); a.setAttribute('data-rank', String(i + 1));
      var descEl = document.createElement('small'); descEl.className = 'first3-desc';
      descEl.textContent = s.desc || '';
      var skillWrap = document.createElement('span'); skillWrap.className = 'skill-tags';
      (s.skills || []).slice(0, 3).forEach(function (k) {
        var t = document.createElement('span'); t.className = 'skill-tag'; t.textContent = k;
        skillWrap.appendChild(t);
      });
      var tags = document.createElement('small');
      tags.textContent = displayGrade(selectedGrade) + ' · ' + (s.formats || []).slice(0, 2).join('·');
      var reason = document.createElement('small'); reason.textContent = reasonText(s);
      item.appendChild(a); item.appendChild(descEl); item.appendChild(skillWrap);
      item.appendChild(tags); item.appendChild(reason);
      var saveBtn = document.createElement('button');
      saveBtn.type = 'button'; saveBtn.className = 'save-btn save-btn-sm';
      saveBtn.setAttribute('data-save', s.id);
      saveBtn.setAttribute('aria-pressed', String(saved.has(s.id)));
      saveBtn.innerHTML = '<span class="save-label">' + (saved.has(s.id) ? '저장됨' : '저장') + '</span>';
      saveBtn.addEventListener('click', function () { toggleSave(s.id); });
      li.appendChild(num); li.appendChild(item); li.appendChild(saveBtn);
      ol.appendChild(li);
    });
    card.appendChild(ol);
    var course = document.createElement('p');
    course.className = 'purpose-course';
    course.innerHTML = '<strong>코스 1개</strong> ';
    course.appendChild(document.createTextNode(def.course));
    card.appendChild(course);
    panel.appendChild(card);
  }
  var purposeChips = Array.prototype.slice.call(document.querySelectorAll('[data-purpose]'));
  purposeChips.forEach(function (b) {
    b.addEventListener('click', function () {
      currentPurpose = b.getAttribute('data-purpose');
      track('select_purpose', { purpose: currentPurpose, grade: selectedGrade });
      purposeChips.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      renderPurpose();
    });
  });

  /* ---------- 나이x과목 첫 3곳 (나이 선택은 위 카드 하나로) ---------- */
  function selectFirst3(grade, source) {
    if (source) track('select_age', { grade: grade, source: source });
    document.querySelectorAll('[data-first3-panel]').forEach(function (panel) {
      panel.hidden = panel.getAttribute('data-first3-panel') !== grade;
    });
    document.querySelectorAll('[data-pick-grade]').forEach(function (a) {
      if (a.getAttribute('data-pick-grade') === grade) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
    var ageSwitch = document.getElementById('ageSwitch');
    var ageSwitchLabel = document.getElementById('ageSwitchLabel');
    if (ageSwitch) ageSwitch.hidden = false;
    if (ageSwitchLabel) ageSwitchLabel.textContent = displayGrade(grade);
    var heading = document.getElementById('first3Heading');
    if (heading) heading.textContent = displayGrade(grade) + ' 추천, 과목별 첫 3곳';
    selectedGrade = grade;
    var empty = document.getElementById('first3Empty');
    if (empty) empty.hidden = true;
    var bar = document.getElementById('first3Bar');
    if (bar) bar.hidden = false;
    renderToday(grade);
    renderPurpose();
  }
  /* 나이 전환: 추천 화면 안에서 바로 바꾼다 */
  var ageSwitchBtn = document.getElementById('ageSwitchBtn');
  var ageSwitchMenu = document.getElementById('ageSwitchMenu');
  function closeAgeMenu() {
    if (ageSwitchMenu) ageSwitchMenu.hidden = true;
    if (ageSwitchBtn) ageSwitchBtn.setAttribute('aria-expanded', 'false');
  }
  if (ageSwitchBtn && ageSwitchMenu) {
    ageSwitchBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = ageSwitchMenu.hidden;
      ageSwitchMenu.hidden = !open;
      ageSwitchBtn.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('click', function (e) {
      if (!ageSwitchMenu.hidden && !ageSwitchMenu.contains(e.target)) closeAgeMenu();
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAgeMenu(); });
    ageSwitchMenu.querySelectorAll('[data-switch-grade]').forEach(function (b) {
      b.addEventListener('click', function () {
        var g = b.getAttribute('data-switch-grade');
        closeAgeMenu();
        rememberGrade(g);
        state.grade = g;
        selectFirst3(g, 'age_switch');
        syncChips();
        applyFilters({ push: true });
      });
    });
  }
  /* 첫 3곳은 한 과목씩이 기본, '전 과목 보기'를 누르면 모두 펼친다 */
  document.querySelectorAll('[data-first3-panel]').forEach(function (panel) {
    var grid = panel.querySelector('.first3-grid');
    var subjChips = Array.prototype.slice.call(panel.querySelectorAll('[data-first3-subj]'));
    var allBtn = panel.querySelector('[data-first3-all]');
    var cardsInPanel = Array.prototype.slice.call(panel.querySelectorAll('[data-first3-cat]'));
    if (!grid || !subjChips.length) return;
    function showSubj(cat) {
      grid.classList.add('single');
      subjChips.forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-first3-subj') === cat)); });
      track('select_subject', { subject: cat, grade: selectedGrade, source: 'first3' });
      if (allBtn) allBtn.setAttribute('aria-pressed', 'false');
      cardsInPanel.forEach(function (card) { card.classList.toggle('active', card.getAttribute('data-first3-cat') === cat); });
    }
    subjChips.forEach(function (b) {
      b.addEventListener('click', function () { showSubj(b.getAttribute('data-first3-subj')); });
    });
    if (allBtn) allBtn.addEventListener('click', function () {
      grid.classList.remove('single');
      subjChips.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
      cardsInPanel.forEach(function (card) { card.classList.remove('active'); });
      allBtn.setAttribute('aria-pressed', 'true');
      track('select_subject', { subject: 'all', grade: selectedGrade, source: 'first3' });
    });
  });
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('[data-track-first3]') : null;
    if (!a) return;
    track('click_first3', {
      site_id: a.getAttribute('data-site-id'), site_name: a.getAttribute('data-site-name'),
      subject: a.getAttribute('data-cat'), grade: a.getAttribute('data-grade'),
      rank: Number(a.getAttribute('data-rank') || 0)
    });
  });
  /* ---------- 오늘의 추천 (고른 나이와 연동) ---------- */
  function renderToday(grade) {
    var todayPick = document.getElementById('todayPick');
    if (!todayPick || !DATA.sites.length || !grade) return;
    var pool = DATA.sites.filter(function (s) {
      return s.kind === '학습 사이트' && s.ads === '광고 없음' && s.login === '무가입 바로 열기' &&
        !(grade === '초1~2' && s.id === 'ebs-kids-web') &&
        s.grades && s.grades.indexOf(grade) !== -1;
    });
    if (!pool.length) { todayPick.hidden = true; return; }
    var now = new Date();
    var seed = now.getFullYear() * 372 + (now.getMonth() + 1) * 31 + now.getDate();
    for (var i = 0; i < grade.length; i++) seed += grade.charCodeAt(i) * (i + 7);
    var pick = pool[seed % pool.length];
    todayPick.hidden = false;
    todayPick.textContent = '';
    var label = document.createElement('span'); label.className = 'today-label';
    label.textContent = '오늘의 추천 · ' + displayGrade(grade);
    var link = nameLink(pick);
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
      if (storedGrade && GRADE_NAMES.indexOf(storedGrade) !== -1) selectFirst3(storedGrade);
    } catch (e) { /* ignore */ }
  }
  if (!selectedGrade) renderPurpose();
  syncChips();
  syncSaveUI();
  renderDrawer();
  applyFilters();
})();
