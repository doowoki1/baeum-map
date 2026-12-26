/* 배움지도 — search, combined filters, "우리 아이 저장함" (localStorage), drawer, nav */
(function () {
  'use strict';
  if ('serviceWorker' in navigator) { window.addEventListener('load', function () { navigator.serviceWorker.register('sw.js').catch(function () {}); }); }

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
  var isList = body.getAttribute('data-page') === 'list';
  var pageCat = body.getAttribute('data-page-cat') || '';
  var pageTotal = 0;

  var state = {
    q: '',
    cat: (isHome || isList) ? 'all' : pageCat,
    grade: 'all',
    level: 'all',
    format: 'all',
    region: 'all',
    openOnly: false,
    noadsOnly: false,
    officialOnly: false,
    koreanOnly: false,
    savedOnly: false,
    materialOnly: false,
    parentOnly: false,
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
  /* list.html 지연 렌더링: 정적으로 둔 첫 카드 뒤의 나머지는 assets/data.js로 카드 DOM을 만들어
     화면에 보일 만큼만 #allGrid에 붙인다(정적 HTML과 같은 구조·속성·문구를 유지한다). */
  var CARD_LEVEL_LABEL = { '처음': '처음(영상·놀이)', '보통': '보통(강좌·퀴즈)', '심화': '심화(읽을거리·자료)' };
  var CARD_BADGE_TITLES = {
    '무가입 바로 열기': '로그인 없이 핵심 콘텐츠를 볼 수 있어요',
    '일부 로그인': '둘러보기는 되지만 일부 기능은 계정이 필요해요',
    '무료 가입 필요': '시작부터 무료 계정이 필요해요',
    '광고 없음': '배너 등 제3자 광고가 없어요',
    '일부 광고': '화면에 광고 배너가 일부 있어요',
    '유튜브 · 일반 광고 가능': '유튜브 플랫폼 광고가 붙을 수 있어요. 부모와 함께 보세요',
    '국내': '운영 주체가 국내 기관·단체예요',
    '해외(영어)': '운영 주체가 해외 기관·단체예요 (대부분 영어)',
    '무료': '핵심 콘텐츠를 요금 없이 쓸 수 있어요',
    '부분 유료': '무료와 유료 강좌·회원이 섞여 있어요',
    '공식·공공': '정부·공공기관·EBS·비영리 기관의 공식 사이트예요',
    '한글 지원': '한국어 화면·콘텐츠를 지원해요',
    '한국어 지원': '한국어 화면·콘텐츠를 지원해요',
    '쉬운 영어': '짧고 쉬운 영어 문장 위주로 확인됐어요',
    '부모 도움 권장': '영어 안내가 있어 부모가 먼저 열어 보고 함께 쓰는 편이 좋아요',
    '부모와 함께 시청': '댓글·추천 영상이 보일 수 있어 부모와 함께 보세요'
  };
  function escHtml(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function svgIcon(name) { return '<svg class="icon" aria-hidden="true"><use href="#i-' + name + '"/></svg>'; }
  function cardBadge(cls, label) {
    var t = CARD_BADGE_TITLES[label] || '';
    return '<span class="badge ' + cls + '"' + (t ? ' title="' + escHtml(t) + '"' : '') + '>' + escHtml(label) + '</span>';
  }
  function cardIconHtml(s, catId) {
    var host = '';
    try { host = new URL(s.url).hostname.toLowerCase(); } catch (e) { /* ignore */ }
    var initial = (s.name.match(/[0-9A-Za-z가-힣]/) || ['배'])[0];
    var img = '';
    if (host && !GENERIC_HOSTS[host] && !NO_FAVICON_HOSTS[host]) {
      var scheme = s.url.indexOf('http:') === 0 ? 'http' : 'https';
      img = '<img src="' + escHtml(scheme + '://' + host + '/favicon.ico') + '" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">';
    }
    return '<span class="site-icon c-' + escHtml(catId) + '" aria-hidden="true">' + escHtml(initial) + img + '</span>';
  }
  function buildCardElement(s) {
    var cat = DATA.categories[s.c[0]] || { id: '', name: '', icon: 'map' };
    var host = '';
    try { host = new URL(s.url).hostname.toLowerCase(); } catch (e) { /* ignore */ }
    var loginCls = { '무가입 바로 열기': 'b-open', '일부 로그인': 'b-some', '무료 가입 필요': 'b-needed' }[s.login] || 'b-some';
    var costCls = s.cost === '무료' ? 'b-free' : 'b-paid';
    var regionCls = s.r === '국내' ? 'b-region-kr' : 'b-region-global';
    var isYt = (s.ads || '').indexOf('유튜브') === 0;
    var adsCls = s.ads === '광고 없음' ? 'b-noads' : (isYt ? 'b-youtube' : 'b-adssome');
    var regionLabel = s.r === '해외' ? '해외(영어)' : s.r;
    var core = [];
    if (s.kind && s.kind !== '학습 사이트') core.push('<span class="badge b-kind">' + escHtml(s.kind) + '</span>');
    if (isYt) core.push(cardBadge('b-youtube', '부모와 함께 시청'));
    if (s.lang) core.push(cardBadge('b-korean', s.lang));
    else if (s.kr) core.push(cardBadge('b-korean', '한국어 지원'));
    var rest = [
      cardBadge(loginCls, s.login),
      cardBadge(adsCls, s.ads),
      cardBadge('b-region ' + regionCls, regionLabel),
      cardBadge(costCls, s.cost)
    ];
    if (s.official) rest.push(cardBadge('b-official', '공식·공공'));
    rest.push('<span class="badge b-date">' + svgIcon('calendar') + '마지막 확인: ' + escHtml(DATA.verified || '') + '</span>');
    var tags = ['<span class="tag level">방식 ' + escHtml(CARD_LEVEL_LABEL[s.lv] || s.lv) + '</span>'];
    (s.grades || []).forEach(function (g) { tags.push('<span class="tag grade">' + escHtml(g) + '</span>'); });
    (s.formats || []).forEach(function (f) { tags.push('<span class="tag format">' + escHtml(f) + '</span>'); });
    (s.skills || []).forEach(function (k) { tags.push('<span class="tag skill">' + escHtml(k) + '</span>'); });
    var reportTitle = encodeURIComponent('[정보 제보] ' + s.name).replace(/[!'()*]/g, function (c) {
      return '%' + c.charCodeAt(0).toString(16).toUpperCase();
    });
    var reportUrl = (DATA.repo || 'https://github.com/doowoki1/baeum-map') + '/issues/new?title=' + reportTitle;
    var article = document.createElement('article');
    article.className = 'card';
    article.id = 'site-' + s.id;
    article.setAttribute('data-id', s.id);
    article.setAttribute('data-cats', (s.cats || []).join(' '));
    article.setAttribute('data-grades', (s.grades || []).join('|'));
    article.setAttribute('data-formats', (s.formats || []).join('|'));
    article.setAttribute('data-region', s.r);
    article.setAttribute('data-cost', s.cost);
    article.setAttribute('data-login', s.login);
    article.setAttribute('data-ads', s.ads);
    article.setAttribute('data-level', s.lv);
    article.setAttribute('data-official', s.official ? '1' : '0');
    article.setAttribute('data-korean', s.kr ? '1' : '0');
    article.setAttribute('data-lang', s.lang || '');
    article.setAttribute('data-kind', s.kind || '학습 사이트');
    article.setAttribute('data-skills', (s.skills || []).join('|'));
    article.innerHTML =
      '<div class="card-top">' +
        '<span class="cat-tag">' + svgIcon(cat.icon) + escHtml(cat.name) + '</span>' +
        '<button class="save-btn" type="button" data-save="' + escHtml(s.id) + '" aria-pressed="false" aria-label="우리 아이 저장함에 담기: ' + escHtml(s.name) + '">' +
          svgIcon('star') + '<span class="save-label">저장</span>' +
        '</button>' +
      '</div>' +
      '<h3><a class="site-name" href="' + escHtml(s.url) + '" target="_blank" rel="noopener noreferrer" aria-label="' + escHtml(s.name) + ' (새 창에서 열기)">' +
        cardIconHtml(s, cat.id) + '<span>' + escHtml(s.name) + '</span>' + svgIcon('external') +
      '</a></h3>' +
      '<p class="host">' + escHtml(host) + '</p>' +
      '<p class="desc">' + escHtml(s.desc) + '</p>' +
      (core.length ? '<div class="badges">' + core.join('') + '</div>' : '') +
      '<details class="card-more"><summary>자세히</summary>' +
        '<p class="desc-full">' + escHtml(s.full) + '</p>' +
        '<p class="tip-line">' + svgIcon('sparkle') + '<span>' + escHtml(s.tip) + '</span></p>' +
        '<p class="safety-line">' + svgIcon('shield') + '<span>' + escHtml(s.safety) + '</span></p>' +
        '<div class="badges">' + rest.join('') + '</div><div class="tags">' + tags.join('') + '</div>' +
      '</details>' +
      '<p class="report-line"><a href="' + escHtml(reportUrl) + '" target="_blank" rel="noopener noreferrer">정보가 바뀌었어요 (제보)</a></p>';
    return article;
  }
  var cards;
  if (isList) {
    cards = [];
    var listGrid = document.getElementById('allGrid');
    var htmlCards = listGrid ? Array.prototype.slice.call(listGrid.querySelectorAll('.card')) : [];
    var aligned = htmlCards.every(function (c, i) { return DATA.sites[i] && c.getAttribute('data-id') === DATA.sites[i].id; });
    if (!aligned) { if (listGrid) listGrid.textContent = ''; htmlCards = []; }
    htmlCards.forEach(function (c) { cards.push(c); });
    for (var li = htmlCards.length; li < DATA.sites.length; li++) cards.push(buildCardElement(DATA.sites[li]));
  } else {
    cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  }
  pageTotal = cards.length;
  cards.forEach(function (card, i) {
    card.setAttribute('data-order', String(i));
    var d = card.dataset;
    card._search = normalizeText(card.textContent + ' ' + d.grades + ' ' + d.cats + ' ' + d.skills + ' ' +
      d.kind + ' ' + d.ads + ' ' + d.login + ' ' + d.region + (d.region === '해외' ? ' 해외(영어) 영어' : ''));
    var h3 = card.querySelector('h3');
    card._name = h3 ? normalizeText(h3.textContent) : '';
  });
  var saveButtons = Array.prototype.slice.call(document.querySelectorAll('[data-save]'));
  var gradeChips = Array.prototype.slice.call(document.querySelectorAll('button[data-grade]'));
  var formatChips = Array.prototype.slice.call(document.querySelectorAll('button[data-format]'));
  var regionChips = Array.prototype.slice.call(document.querySelectorAll('button[data-region]'));
  var catChips = Array.prototype.slice.call(document.querySelectorAll('button[data-cat]'));
  var levelChips = Array.prototype.slice.call(document.querySelectorAll('button[data-level]'));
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
  function normalizeText(s) {
    return String(s || '').toLowerCase().replace(/[\s·\-_/()]/g, '');
  }
  var SYNONYMS = [
    ['분수', '나눗셈'], ['구구단', '곱셈'], ['연산', '계산'], ['도형', '기하'],
    ['받아쓰기', '맞춤법'], ['독서록', '독후감'], ['한자', '한문'], ['코딩', '프로그래밍'],
    ['영어듣기', '리스닝'], ['파닉스', '소리글자'], ['지도', '지리'], ['우주', '천문'],
    ['공룡', '화석'], ['날씨', '기상'], ['타자', '키보드'], ['명화', '미술작품']
  ];
  function tokenAlternatives(tok) {
    var n = normalizeText(tok), out = [n];
    SYNONYMS.forEach(function (g) {
      var gn = g.map(normalizeText);
      if (gn.indexOf(n) !== -1) gn.forEach(function (x) { if (out.indexOf(x) === -1) out.push(x); });
    });
    return out;
  }
  function tokens(q) {
    return q.toLowerCase().trim().split(/\s+/).filter(Boolean);
  }

  function updateBrowseLink() {
    var link = document.getElementById('browseLink');
    var label = document.getElementById('browseSummary');
    if (!link || !label) return;
    var grade = (state.grade && state.grade !== 'all') ? state.grade : selectedGrade;
    if (grade) {
      var n = DATA.sites.filter(function (x) { return x.grades && x.grades.indexOf(grade) !== -1; }).length;
      label.textContent = displayGrade(grade) + ' 전체 ' + n + '곳 더 찾아보기';
      link.href = 'list.html?grade=' + encodeURIComponent(grade) +
        (selectedCat ? '&subject=' + encodeURIComponent(selectedCat) : '') +
        (selectedLevel && selectedLevel !== 'all' ? '&level=' + encodeURIComponent(selectedLevel) : '');
    } else {
      label.textContent = '전체 ' + DATA.sites.length + '곳 더 찾아보기';
      link.href = 'list.html';
    }
  }

  function applyFilters(opts) {
    if (!(opts && opts.keepLimit)) shownLimit = PAGE_SIZE;
    var qTokens = tokens(state.q);
    var visible = 0;
    var matching = 0;
    cards.forEach(function (card) {
      var d = card.dataset;
      var show = true;
      if (isHome || isList) {
        if (state.cat !== 'all') {
          show = (' ' + d.cats + ' ').indexOf(' ' + state.cat + ' ') !== -1;
        }
      } else {
        show = true; // category pages are pre-scoped by build
      }
      if (show && state.grade !== 'all') {
        show = ('|' + d.grades + '|').indexOf('|' + state.grade + '|') !== -1;
      }
      if (show && state.level !== 'all' && d.level !== state.level) show = false;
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
      if (show && state.parentOnly && d.kind !== '부모용') show = false;
      if (show && state.skill !== 'all') show = ('|' + (d.skills || '') + '|').indexOf('|' + state.skill + '|') !== -1;
      if (show && state.hideYoutube && !state.savedOnly && (d.ads || '').indexOf('유튜브') === 0) show = false;
      var score = 0;
      if (show && qTokens.length) {
        for (var i = 0; i < qTokens.length; i++) {
          var alts = tokenAlternatives(qTokens[i]);
          if (alts.some(function (a) { return card._name.indexOf(a) !== -1; })) { score += 3; }
          else if (alts.some(function (a) { return card._search.indexOf(a) !== -1; })) { score += 1; }
          else { show = false; break; }
        }
      }
      card.setAttribute('data-match', show ? '1' : '0');
      card.hidden = !show;
      card.setAttribute('data-score', String(score));
      if (show) matching++;
    });
    var sortCmp = function (a, b) {
      if (qTokens.length) {
        var diff = Number(b.getAttribute('data-score') || 0) - Number(a.getAttribute('data-score') || 0);
        if (diff) return diff;
      }
      var kindRank = function (c) { return c.dataset.kind === '학습 사이트' ? 0 : (c.dataset.kind === '부모용' ? 2 : 1); };
      var kd = kindRank(a) - kindRank(b);
      if (kd) return kd;
      return Number(a.getAttribute('data-order') || 0) - Number(b.getAttribute('data-order') || 0);
    };
    var listRemain = 0;
    if (isList) {
      /* list.html: 조건에 맞는 카드 중 shownLimit장만 #allGrid에 붙이고 나머지는 떼어 둔다 */
      var gridEl = document.getElementById('allGrid');
      var matched = cards.filter(function (card) { return card.getAttribute('data-match') === '1'; });
      matched.sort(sortCmp);
      var shownCards = matched.slice(0, shownLimit);
      shownCards.forEach(function (card) {
        card.hidden = false;
        gridEl.appendChild(card);
        visible++;
      });
      Array.prototype.slice.call(gridEl.querySelectorAll('.card')).forEach(function (card) {
        if (shownCards.indexOf(card) === -1) gridEl.removeChild(card);
      });
      listRemain = matched.length - shownCards.length;
      syncSaveUI();
    } else {
      var grids = {};
      cards.forEach(function (card) {
        var parent = card.parentNode;
        if (!parent) return;
        (grids[parent.id || 'grid'] = grids[parent.id || 'grid'] || { el: parent, items: [] }).items.push(card);
      });
      Object.keys(grids).forEach(function (k) {
        var g = grids[k];
        g.items.sort(sortCmp);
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
      var remain;
      if (isList) {
        remain = listRemain;
      } else {
        var matchedInGrid = entry.grid.querySelectorAll('.card[data-match="1"]').length;
        var shownInGrid = entry.grid.querySelectorAll('.card[data-match="1"]:not([hidden])').length;
        remain = matchedInGrid - shownInGrid;
      }
      entry.btn.hidden = remain <= 0;
      entry.btn.textContent = '더 보기 (남은 ' + remain + '곳)';
    });

    if (isList) toggleSection('allSites', 'allGrid', true);
    updateBrowseLink();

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
      if (!isHome && !isList && saved.size > 0) {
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
        : '검색어를 짧게 줄이거나 필터를 풀어 보세요. 분수·구구단·독서록처럼 학습 주제로도 찾을 수 있어요.';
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
    if ((isHome || isList) && state.cat !== 'all') p.set('subject', state.cat);
    if (state.grade !== 'all') p.set('grade', state.grade);
    if (state.level !== 'all') p.set('level', state.level);
    if (state.format !== 'all') p.set('format', state.format);
    if (state.region !== 'all') p.set('region', state.region);
    if (state.openOnly) p.set('no_login', '1');
    if (state.noadsOnly) p.set('ad_free', '1');
    if (state.officialOnly) p.set('official', '1');
    if (state.koreanOnly) p.set('korean', '1');
    if (state.savedOnly) p.set('saved', '1');
    if (state.materialOnly) p.set('material', '1');
    if (state.parentOnly) p.set('parent', '1');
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
    state.q = ''; if (isHome || isList) state.cat = 'all';
    state.grade = 'all'; state.level = 'all'; state.format = 'all'; state.region = 'all';
    state.openOnly = state.noadsOnly = state.officialOnly = state.koreanOnly = state.savedOnly = state.materialOnly = state.parentOnly = false;
    state.hideYoutube = false;
    state.skill = 'all';
    if (searchInput) searchInput.value = '';
    if (!params.toString()) return;
    var q = params.get('q');
    if (q) state.q = q;
    if (isHome || isList) {
      var subject = params.get('subject');
      if (subject && DATA.categories.some(function (c) { return c.id === subject; })) state.cat = subject;
    }
    var grade = params.get('grade');
    if (grade && GRADE_NAMES.indexOf(grade) !== -1) state.grade = grade;
    var level = params.get('level');
    if (level && ['처음', '보통', '심화'].indexOf(level) !== -1) state.level = level;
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
    state.parentOnly = params.get('parent') === '1';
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
    levelChips.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-level') === state.level));
    });
    formatChips.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-format') === state.format));
    });
    regionChips.forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-region') === state.region));
    });
    levelChips.forEach(function (b) {
    b.addEventListener('click', function () {
      state.level = b.getAttribute('data-level');
      track('select_level', { level: state.level, subject: state.cat, grade: state.grade, source: 'list_filter' });
      syncChips(); applyFilters({ push: true });
    });
  });
  toggleChips.forEach(function (b) {
      var k = b.getAttribute('data-toggle');
      var on = (k === 'open' && state.openOnly) ||
               (k === 'noads' && state.noadsOnly) ||
               (k === 'official' && state.officialOnly) ||
               (k === 'korean' && state.koreanOnly) ||
               (k === 'saved' && state.savedOnly) ||
               (k === 'material' && state.materialOnly) ||
               (k === 'parent' && state.parentOnly) ||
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
    if (isHome || isList) state.cat = 'all';
    state.grade = 'all';
    state.level = 'all';
    state.format = 'all';
    state.region = 'all';
    state.openOnly = state.noadsOnly = state.officialOnly = state.koreanOnly = state.savedOnly = state.materialOnly = state.parentOnly = false;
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
      if (isHome && state.grade !== 'all') selectGrade(state.grade, 'grade_filter');
      syncChips(); applyFilters({ push: true });
    });
  });
  var skillSelect = document.getElementById('skillSelect');
  function onSkillChange() {
    state.skill = skillSelect.value;
    applyFilters({ push: true });
    /* 고른 학습 주제 결과가 바로 보이게 첫 카드(없으면 빈 안내)로 이동 */
    var target = document.querySelector('.card[data-match="1"]:not([hidden])') || emptyState;
    if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    if (state.skill !== 'all') toast('학습 주제 "' + state.skill + '"로 좁혔어요');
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
      if (!document.getElementById('picker')) return;
      e.preventDefault();
      rememberGrade(g);
      state.grade = g;
      selectGrade(g, 'hero_age');
      syncChips();
      applyFilters({ push: true });
      /* 스크롤 없이 그 자리 아래 흐름이 펼쳐진다 */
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
      state.cat = b.getAttribute('data-cat');
      track('select_subject', { subject: state.cat, grade: selectedGrade, source: 'list_filter' });
      syncChips(); applyFilters({ push: true });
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
      if (k === 'material') { state.materialOnly = !state.materialOnly; if (state.materialOnly) state.parentOnly = false; }
      if (k === 'parent') { state.parentOnly = !state.parentOnly; if (state.parentOnly) state.materialOnly = false; }
      if (k === 'youtube') state.hideYoutube = !state.hideYoutube;
      syncChips(); applyFilters({ push: true });
    });
  });
  if (resetBtn) resetBtn.addEventListener('click', resetFilters);
  if (emptyReset) emptyReset.addEventListener('click', resetFilters);
  if (emptyOpenSaved) emptyOpenSaved.addEventListener('click', function () { openDrawer(); });

  /* ---------- bookmarks ---------- */
  function syncSaveUI() {
    document.querySelectorAll('[data-save]').forEach(function (btn) {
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

  document.addEventListener('click', function (e) {
    var btn = e.target.closest ? e.target.closest('[data-save]') : null;
    if (btn) toggleSave(btn.getAttribute('data-save'));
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
      if (!window.confirm('저장함 ' + saved.size + '곳을 모두 비울까요? 되돌릴 수 없어요.')) return;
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
    if (isHome && state.grade && state.grade !== 'all') { selectedCat = state.cat !== 'all' ? state.cat : ''; selectedLevel = state.level; selectGrade(state.grade, null, true); }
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

  /* ---------- 나이 → 과목 → 방식 → 결과 (홈) ---------- */
  var SUBJECT_ORDER = ['english', 'math', 'science', 'reading', 'history', 'creative', 'ebs'];
  var LEVEL_ORDER = ['처음', '보통', '심화'];
  var LEVEL_LABEL = { '처음': '처음(영상·놀이)', '보통': '보통(강좌·퀴즈)', '심화': '심화(읽을거리·자료)' };
  var selectedCat = '';
  var selectedLevel = 'all';
  var resultLimit = 9;
  var currentPickId = '';
  /* 추천 점수: 기준 페이지(criteria.html#score) 공개표와 같은 규칙.
     기본 점수 + 수동 조정(공개표에 있는 사이트만) = 최종 점수 */
  function manualAdjustment(s) {
    var adj = 0;
    if (selectedCat === 'math' && s.id === 'cbeebies') adj -= 5;
    if (selectedCat === 'math' && s.id === 'pbskids') adj -= 3;
    if (selectedGrade.indexOf('유아') === 0 && selectedCat === 'math' &&
        ['topmarks-counting', 'mlc-apps', 'abcya', 'ict-games'].indexOf(s.id) !== -1) adj += 3;
    if (selectedGrade === '유아 5~7세' && selectedCat === 'english' && s.id === 'cbeebies') adj -= 2;
    if (selectedCat === 'reading') {
      /* 국어·독서·문해력: 아이가 바로 읽고 활동하는 플랫폼을 먼저, 참고용 사전·기관 포털은 뒤로 (tools/build.py MANUAL_ADJUSTMENTS와 같은 규칙) */
      if (['kdict', 'opendict', 'korean-go', 'nl-go', 'encykorea'].indexOf(s.id) !== -1) adj -= 6;
      else if (['nlcy', 'read365', 'ebs-literacy'].indexOf(s.id) !== -1) adj += 7;
      else if (['ebs-hanja', 'hangeul-museum', 'ebs-kids-web', 'icdl', 'gutenberg'].indexOf(s.id) !== -1) adj += 3;
    }
    return adj;
  }
  function baseScore(s) {
    var score = ({ '무가입 바로 열기': 3, '일부 로그인': 1, '무료 가입 필요': 0 })[s.login] || 0;
    score += s.ads === '광고 없음' ? 3 : (s.ads === '일부 광고' ? 1 : -3);
    if (s.official) score += 3;
    if (s.region === '국내') score += 2;
    if (s.cost !== '무료') score -= 2;
    score += Math.max(0, 3 - (s.grades || []).filter(function (g) { return g !== '중등 확장'; }).length);
    score += Math.min((s.formats || []).length, 3) * 0.1;
    return score + manualAdjustment(s);
  }
  function reasonText(s) {
    var bits = [s.login, s.ads];
    if (s.official) bits.push('공공·공식');
    return bits.join(' · ');
  }
  function resultPool() {
    if (!selectedGrade || !selectedCat) return [];
    return DATA.sites.filter(function (s) {
      return s.kind !== '부모용' && s.kind !== '프로그램·행사' &&
        !(selectedGrade === '초1~2' && s.id === 'ebs-kids-web') &&
        s.grades && s.grades.indexOf(selectedGrade) !== -1 &&
        s.cats && s.cats.indexOf(selectedCat) !== -1 &&
        (selectedLevel === 'all' || s.lv === selectedLevel);
    }).sort(function (a, b) {
      var ka = a.kind === '학습 사이트' ? 0 : 1, kb = b.kind === '학습 사이트' ? 0 : 1;
      if (ka !== kb) return ka - kb;
      return baseScore(b) - baseScore(a);
    });
  }
  function makeChip(label, count, pressed, onClick) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'chip picker-chip';
    b.setAttribute('aria-pressed', String(!!pressed));
    b.textContent = label;
    if (count !== null && count !== undefined) {
      var c = document.createElement('span'); c.className = 'chip-count'; c.textContent = String(count);
      b.appendChild(document.createTextNode(' ')); b.appendChild(c);
    }
    b.addEventListener('click', onClick);
    return b;
  }
  function renderSubjects() {
    var wrap = document.getElementById('subjectChips');
    if (!wrap) return;
    wrap.textContent = '';
    SUBJECT_ORDER.forEach(function (cid) {
      var n = DATA.sites.filter(function (s) {
        return s.kind !== '부모용' && s.kind !== '프로그램·행사' &&
          s.grades && s.grades.indexOf(selectedGrade) !== -1 &&
          s.cats && s.cats.indexOf(cid) !== -1;
      }).length;
      if (!n) return;
      wrap.appendChild(makeChip(catName[cid] || cid, n, cid === selectedCat, function () {
        selectedCat = cid; state.cat = cid; selectedLevel = 'all'; state.level = 'all';
        resultLimit = 9; currentPickId = '';
        track('select_subject', { subject: cid, grade: selectedGrade, source: 'home_picker' });
        renderSubjects(); renderLevels(); renderResults(true); updateRoutines();
        syncChips(); syncUrl(true);
      }));
    });
  }
  function renderLevels() {
    var step = document.getElementById('levelStep');
    var wrap = document.getElementById('levelChips');
    if (!step || !wrap) return;
    step.hidden = !selectedCat;
    wrap.textContent = '';
    if (!selectedCat) return;
    var all = DATA.sites.filter(function (s) {
      return s.kind !== '부모용' && s.kind !== '프로그램·행사' &&
        s.grades && s.grades.indexOf(selectedGrade) !== -1 &&
        s.cats && s.cats.indexOf(selectedCat) !== -1;
    });
    wrap.appendChild(makeChip('전체', all.length, selectedLevel === 'all', function () { pickLevel('all'); }));
    LEVEL_ORDER.forEach(function (lv) {
      var n = all.filter(function (s) { return s.lv === lv; }).length;
      if (!n) return;
      wrap.appendChild(makeChip(LEVEL_LABEL[lv] || lv, n, selectedLevel === lv, function () { pickLevel(lv); }));
    });
  }
  function pickLevel(lv) {
    selectedLevel = lv; state.level = lv; resultLimit = 9;
    track('select_level', { level: lv, subject: selectedCat, grade: selectedGrade });
    renderLevels(); renderResults(false);
    syncChips(); syncUrl(true);
  }
  function renderToday(pool, reroll) {
    var todayPick = document.getElementById('todayPick');
    if (!todayPick) return;
    if (!pool.length) { todayPick.hidden = true; currentPickId = ''; return; }
    var preferred = pool.filter(function (s) {
      return s.kind === '학습 사이트' && s.ads === '광고 없음' && s.login === '무가입 바로 열기';
    });
    var cand = preferred.length ? preferred : pool;
    var pick = cand.filter(function (s) { return s.id === currentPickId; })[0];
    if (!pick || reroll) {
      var choices = cand.filter(function (s) { return s.id !== currentPickId; });
      if (!choices.length) choices = cand;
      pick = choices[Math.floor(Math.random() * choices.length)];
      currentPickId = pick.id;
    }
    todayPick.hidden = false;
    todayPick.textContent = '';
    var label = document.createElement('span'); label.className = 'today-label';
    label.textContent = '오늘 저녁 10분';
    var link = nameLink(pick);
    link.setAttribute('data-track-first3', '');
    link.setAttribute('data-site-id', pick.id); link.setAttribute('data-site-name', pick.name);
    link.setAttribute('data-cat', selectedCat); link.setAttribute('data-grade', selectedGrade);
    link.setAttribute('data-rank', '0');
    var why = document.createElement('span'); why.className = 'today-why';
    why.textContent = (pick.desc || pick.why || '') + ((pick.skills && pick.skills.length) ? ' · 학습 주제 ' + pick.skills.slice(0, 3).join('·') : '');
    var again = document.createElement('button');
    again.type = 'button'; again.className = 'btn btn-ghost btn-sm';
    again.textContent = '다른 거 뽑기';
    again.addEventListener('click', function () { renderToday(resultPool(), true); });
    var saveBtn = document.createElement('button');
    saveBtn.type = 'button'; saveBtn.className = 'save-btn save-btn-sm';
    saveBtn.setAttribute('data-save', pick.id);
    saveBtn.innerHTML = '<span class="save-label">저장</span>';
    todayPick.appendChild(label); todayPick.appendChild(link);
    todayPick.appendChild(why); todayPick.appendChild(again); todayPick.appendChild(saveBtn);
  }
  function renderResults(reroll) {
    var step = document.getElementById('resultStep');
    var list = document.getElementById('resultList');
    var title = document.getElementById('resultTitle');
    var empty = document.getElementById('resultEmpty');
    var more = document.getElementById('resultMore');
    if (!step || !list) return;
    step.hidden = !selectedCat;
    if (!selectedCat) return;
    var pool = resultPool();
    renderToday(pool, reroll);
    title.textContent = displayGrade(selectedGrade) + ' · ' + (catName[selectedCat] || selectedCat) +
      (selectedLevel === 'all' ? '' : ' · ' + (LEVEL_LABEL[selectedLevel] || selectedLevel)) + ' ' + pool.length + '곳' +
      (pool.length ? ' — 먼저 열어 볼 3곳부터 보여 드려요' : '');
    list.textContent = '';
    pool.slice(0, resultLimit).forEach(function (s, i) {
      var row = document.createElement('article');
      row.className = 'result-row' + (i < 3 ? ' result-top' : '');
      var main = document.createElement('div'); main.className = 'result-main';
      var a = nameLink(s);
      a.setAttribute('data-track-first3', '');
      a.setAttribute('data-site-id', s.id); a.setAttribute('data-site-name', s.name);
      a.setAttribute('data-cat', selectedCat); a.setAttribute('data-grade', selectedGrade);
      a.setAttribute('data-rank', String(i + 1));
      var rank = document.createElement('span'); rank.className = 'result-rank';
      rank.textContent = i < 3 ? '먼저 열어 볼 곳 ' + (i + 1) : '';
      rank.hidden = i >= 3;
      var desc = document.createElement('p'); desc.className = 'result-desc'; desc.textContent = s.desc || s.why || '';
      var whyLine = document.createElement('p'); whyLine.className = 'result-why';
      whyLine.textContent = '추천 이유: ' + displayGrade(selectedGrade) + ' ' + (catName[selectedCat] || '') +
        '에 맞는 ' + (LEVEL_LABEL[s.lv] || s.lv || '') + ' 방식 · ' + reasonText(s);
      var meta = document.createElement('p'); meta.className = 'result-meta';
      meta.textContent = (s.formats || []).join('·') +
        ((s.skills && s.skills.length) ? ' · ' + s.skills.slice(0, 3).join('·') : '') +
        (s.kind && s.kind !== '학습 사이트' ? ' · ' + s.kind : '') +
        ((s.ads || '').indexOf('유튜브') === 0 ? ' · 부모와 함께 시청' : '');
      main.appendChild(rank); main.appendChild(a); main.appendChild(desc); main.appendChild(whyLine); main.appendChild(meta);
      var saveBtn = document.createElement('button');
      saveBtn.type = 'button'; saveBtn.className = 'save-btn save-btn-sm';
      saveBtn.setAttribute('data-save', s.id);
      saveBtn.innerHTML = '<span class="save-label">저장</span>';
      row.appendChild(main); row.appendChild(saveBtn);
      list.appendChild(row);
    });
    empty.hidden = pool.length !== 0;
    var remain = pool.length - Math.min(resultLimit, pool.length);
    more.hidden = remain <= 0;
    more.textContent = '더 보기 (남은 ' + remain + '곳)';
    syncSaveUI();
  }
  var resultMoreBtn = document.getElementById('resultMore');
  if (resultMoreBtn) resultMoreBtn.addEventListener('click', function () {
    resultLimit += 9; renderResults(false);
  });
  function updateRoutines() {
    var box = document.getElementById('routines');
    if (!box) return;
    box.hidden = !selectedCat;
    document.querySelectorAll('[data-routine-panel]').forEach(function (panel) {
      panel.hidden = !selectedCat || panel.getAttribute('data-routine-panel') !== selectedGrade;
    });
  }
  function selectGrade(grade, source, keepSubject) {
    if (source) track('select_age', { grade: grade, source: source });
    selectedGrade = grade;
    if (!keepSubject) { selectedCat = ''; selectedLevel = 'all'; state.level = 'all'; resultLimit = 9; currentPickId = ''; }
    var flow = document.getElementById('flow');
    if (flow) flow.hidden = false;
    /* 체크리스트 인쇄 버튼은 나이를 골라 흐름이 열렸을 때만 '전체 목록 더 찾아보기'와 같은 줄에 보인다 */
    var printBtn = document.getElementById('printChecklist');
    if (printBtn) printBtn.hidden = false;
    updateRoutines();
    document.querySelectorAll('[data-pick-grade]').forEach(function (a) {
      if (a.getAttribute('data-pick-grade') === grade) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
    renderSubjects(); renderLevels(); renderResults(false);
    updateBrowseLink();
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('[data-track-first3]') : null;
    if (!a) return;
    track('click_first3', {
      site_id: a.getAttribute('data-site-id'), site_name: a.getAttribute('data-site-name'),
      subject: a.getAttribute('data-cat'), grade: a.getAttribute('data-grade'),
      rank: Number(a.getAttribute('data-rank') || 0)
    });
  });

  /* ---------- 체크리스트 인쇄 ---------- */
  var printChecklistBtn = document.getElementById('printChecklist');
  if (printChecklistBtn) printChecklistBtn.addEventListener('click', function () {
    document.body.classList.add('printing-checklist');
    window.print();
    setTimeout(function () { document.body.classList.remove('printing-checklist'); }, 500);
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

  /* ---------- 로고: 완전 초기화된 홈으로 ---------- */
  document.querySelectorAll('[data-reset-home]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      try { localStorage.removeItem(GRADE_KEY); } catch (err) { /* ignore */ }
      window.location.href = 'index.html';
    });
  });

  /* ---------- init ---------- */
  if (window.URLSearchParams && new URLSearchParams(window.location.search).get('reset') === '1') {
    try { localStorage.removeItem(GRADE_KEY); } catch (e) { /* ignore */ }
    if (window.history && window.history.replaceState) window.history.replaceState(null, '', window.location.pathname);
  }
  importSharedSaved();
  readUrl();
  if (isHome && state.grade && state.grade !== 'all') {
    selectedCat = state.cat !== 'all' ? state.cat : '';
    selectedLevel = state.level;
    selectGrade(state.grade, null, true); rememberGrade(state.grade);
  } else if (isHome) {
    try {
      var storedGrade = localStorage.getItem(GRADE_KEY);
      if (storedGrade && GRADE_NAMES.indexOf(storedGrade) !== -1) { state.grade = storedGrade; selectGrade(storedGrade); }
    } catch (e) { /* ignore */ }
  }
  syncChips();
  syncSaveUI();
  renderDrawer();
  applyFilters();
})();
