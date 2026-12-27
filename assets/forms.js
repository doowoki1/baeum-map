/* 배움지도 인쇄 양식 — 구구단·받아쓰기·한글·연산·한자/영단어·독서록·계획표·기록·실생활·시즌·학년 세트
   모든 문제는 이 파일에서 직접 생성한다(외부 문제 복사 없음).
   인쇄 버튼을 누르면 해당 양식 한 장만 인쇄되고, 브라우저 인쇄 창에서 PDF로도 저장할 수 있다. */
(function () {
  'use strict';
  if (!document.getElementById('formsPage')) return;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function rnd(min, max) { return min + Math.floor(Math.random() * (max - min + 1)); }
  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function gcd(a, b) { return b ? gcd(b, a % b) : a; }
  function frac(n, d) {
    if (n === 0) return '0';
    var g = gcd(Math.abs(n), d); n /= g; d /= g;
    return d === 1 ? String(n) : n + '/' + d;
  }

  /* 칩 그룹: 버튼 하나를 고르면 aria-pressed가 바뀌고 콜백이 불린다 */
  function chipGroup(container, options, initial, onChange) {
    container.innerHTML = '';
    var buttons = options.map(function (opt) {
      var b = el('button', 'chip', opt.label);
      b.type = 'button';
      b.setAttribute('data-value', String(opt.value));
      b.setAttribute('aria-pressed', opt.value === initial ? 'true' : 'false');
      b.addEventListener('click', function () {
        buttons.forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
        b.setAttribute('aria-pressed', 'true');
        onChange(opt.value);
      });
      container.appendChild(b);
      return b;
    });
    return {
      set: function (value, fire) {
        var hit = null;
        buttons.forEach(function (b) {
          var on = b.getAttribute('data-value') === String(value);
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
          if (on) hit = b;
        });
        if (hit && fire) hit.click();
        return !!hit;
      }
    };
  }
  function toggleChip(button, initial, onChange) {
    var state = !!initial;
    button.setAttribute('aria-pressed', state ? 'true' : 'false');
    button.addEventListener('click', function () {
      state = !state;
      button.setAttribute('aria-pressed', state ? 'true' : 'false');
      onChange(state);
    });
    return {
      set: function (value, fire) {
        if (!!value === state) { if (fire) onChange(state); return; }
        button.click();
      },
      get: function () { return state; }
    };
  }

  /* 설정 저장·공유: 학년·급수·종류만 이 브라우저(localStorage)와 공유 주소에 담는다.
     이름·날짜·직접 넣은 문장은 공유 주소에 넣지 않는다. */
  var SETTINGS_KEY = 'baeum-forms-settings-v1';
  var SHARE_KEYS = ['setGrade', 'guguKind', 'guguDan', 'guguAnswers', 'dictGrade', 'dictLevel',
    'dictMode', 'dictTrace', 'hangulKind', 'mathGrade', 'mathCount', 'mathLevel', 'mathType',
    'mathLayout', 'mathAnswers', 'wordKind', 'hanjaLevel', 'engTopic', 'wordRandom', 'wordHide',
    'bookKind', 'planKind', 'recordKind', 'lifeKind', 'lifeAnswers', 'seasonKind', 'inkSave'];
  var savedSettings = {};
  try { savedSettings = JSON.parse(window.localStorage.getItem(SETTINGS_KEY) || '{}') || {}; } catch (e) { savedSettings = {}; }
  var urlParams = new URLSearchParams(window.location.search);
  function setting(key, fallback) {
    if (urlParams.has(key)) return urlParams.get(key);
    return savedSettings[key] != null ? savedSettings[key] : fallback;
  }
  function settingBool(key, fallback) {
    var v = setting(key, fallback ? '1' : '0');
    return v === true || v === '1' || v === 'true';
  }
  function noteSettings(obj) {
    Object.keys(obj).forEach(function (k) { savedSettings[k] = obj[k]; });
    try { window.localStorage.setItem(SETTINGS_KEY, JSON.stringify(savedSettings)); } catch (e) { /* 저장 불가 환경에서는 이번 화면만 유지 */ }
  }
  var toastTimer = null;
  function formToast(msg) {
    var t = document.getElementById('toast');
    if (!t) return;
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove('show'); }, 2400);
  }
  function shareUrl(section) {
    var params = new URLSearchParams();
    SHARE_KEYS.forEach(function (k) {
      if (savedSettings[k] != null && savedSettings[k] !== '') params.set(k, String(savedSettings[k]));
    });
    var qs = params.toString();
    var page = section === 'forms' ? 'forms.html' : 'forms-' + section + '.html';
    return window.location.origin + window.location.pathname.replace(/[^/]*$/, '') + page +
      (qs ? '?' + qs : '') + (section === 'forms' ? '' : '#' + section);
  }
  function copyText(text, okMsg) {
    function done() { formToast(okMsg); }
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); done(); }
      catch (e) { formToast('복사가 안 됐어요. 주소창의 주소를 직접 복사해 주세요.'); }
      document.body.removeChild(ta);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else fallback();
  }
  document.querySelectorAll('[data-share-form]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var section = btn.getAttribute('data-share-form');
      var url = shareUrl(section);
      var title = document.title;
      if (navigator.share) {
        navigator.share({ title: title, url: url }).catch(function () {
          copyText(url, '공유 링크를 복사했어요. 카카오톡 등에 붙여넣으세요.');
        });
      } else {
        copyText(url, '공유 링크를 복사했어요. 카카오톡 등에 붙여넣으세요.');
      }
    });
  });
  var inkToggle = document.getElementById('inkSaveToggle');
  if (inkToggle) {
    var inkApi = toggleChip(inkToggle, settingBool('inkSave', false), function (on) {
      document.body.classList.toggle('ink-save', on);
      noteSettings({ inkSave: on ? '1' : '0' });
    });
    document.body.classList.toggle('ink-save', inkApi.get());
  }

  /* 이름·날짜를 모든 양식 머리에 함께 채운다 */
  var nameInput = document.getElementById('formName');
  var dateInput = document.getElementById('formDate');
  if (dateInput && !dateInput.value) {
    var now = new Date();
    dateInput.value = now.getFullYear() + '년 ' + (now.getMonth() + 1) + '월 ' + now.getDate() + '일';
  }
  function syncHead() {
    var name = nameInput ? nameInput.value.trim() : '';
    var date = dateInput ? dateInput.value.trim() : '';
    document.querySelectorAll('.sheet-name').forEach(function (n) { n.textContent = name; });
    document.querySelectorAll('.sheet-date').forEach(function (n) { n.textContent = date; });
  }
  if (nameInput) nameInput.addEventListener('input', function () {
    syncHead();
    if (window.__baeumRenderHangul) window.__baeumRenderHangul();
  });
  if (dateInput) dateInput.addEventListener('input', syncHead);

  /* 양식 한 장만 인쇄 */
  document.querySelectorAll('[data-print-sheet]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var section = document.getElementById(btn.getAttribute('data-print-sheet'));
      if (!section) return;
      if (section.id === 'sets' && window.__baeumRenderSet) window.__baeumRenderSet();
      document.body.classList.add('printing-form');
      section.classList.add('print-section');
      var cleanup = function () {
        document.body.classList.remove('printing-form');
        section.classList.remove('print-section');
        window.removeEventListener('afterprint', cleanup);
      };
      window.addEventListener('afterprint', cleanup);
      window.print();
      setTimeout(cleanup, 1000);
    });
  });

  /* ------------------------------------------------------------------ */
  /* 1. 받아쓰기 — 문장은 배움지도에서 직접 지은 연습 문장이다 */
  var DICTATION = {
    '1': [
      ['나는 학교에 가요.', '토끼가 뛰어요.', '엄마가 웃어요.', '새가 노래해요.', '우유를 마셔요.',
       '사과가 빨개요.', '친구와 놀아요.', '비가 내려요.', '꽃이 피었어요.', '그림을 그려요.'],
      ['밥을 맛있게 먹어요.', '집에 일찍 왔어요.', '손을 깨끗이 씻어요.', '책가방이 무거워요.', '운동장에서 달려요.',
       '연필로 글씨를 써요.', '강아지가 짖어요.', '할머니 댁에 가요.', '맛있는 귤을 먹어요.', '신발을 가지런히 놓아요.'],
      ['꽃잎이 떨어져요.', '떡을 맛있게 먹어요.', '토끼가 깡충깡충 뛰어요.', '빠르게 달려갔어요.', '씩씩하게 인사해요.',
       '학교 앞 문방구에 가요.', '코끼리가 커요.', '책상을 깨끗이 닦아요.', '할아버지께서 오셨어요.', '쌀을 씻어서 밥을 지어요.'],
      ['앉아서 책을 읽어요.', '값이 비싸요.', '닭이 알을 낳아요.', '흙으로 그릇을 만들어요.', '밝은 달이 떴어요.',
       '맑은 물을 마셔요.', '읽고 싶은 책이 많아요.', '짧은 연필을 깎아요.', '부엌에서 요리를 해요.', '밖에 눈이 쌓였어요.'],
      ['나는 동생과 함께 공원에 갔어요.', '오늘은 날씨가 참 맑고 따뜻해요.', '선생님께서 그림책을 읽어 주셨어요.',
       '우리 반 친구들은 모두 사이좋게 지내요.', '저녁에 가족과 맛있는 밥을 먹었어요.', '내일은 할머니 댁에 놀러 갈 거예요.',
       '학교에서 배운 노래를 집에서 불러요.', '작은 씨앗이 자라서 큰 나무가 되었어요.', '비가 그친 뒤 무지개가 떴어요.',
       '약속 시간을 잘 지키는 어린이가 될래요.']
    ],
    '2': [
      ['봄이 오면 꽃이 활짝 핍니다.', '나는 매일 아침 일찍 일어납니다.', '친구와 함께 도서관에 갔습니다.',
       '강아지가 꼬리를 흔들며 반깁니다.', '맛있는 점심을 먹고 운동장에 나갔습니다.', '할머니께서 따뜻한 국을 끓여 주셨습니다.',
       '새싹이 땅 위로 살짝 고개를 내밀었습니다.', '우리 가족은 주말에 산에 올랐습니다.', '선생님 말씀을 귀 기울여 듣습니다.',
       '깨끗한 손으로 밥을 먹습니다.'],
      ['값싼 물건을 골랐습니다.', '닭장 속 닭이 울었습니다.', '앉은자리에서 책을 읽었습니다.', '맑은 하늘에 구름이 떠 있습니다.',
       '흙 묻은 신발을 털었습니다.', '읽을 책을 가방에 넣었습니다.', '밝은 햇살이 창가에 비칩니다.', '짧은 글짓기를 했습니다.',
       '부엌에서 맛있는 냄새가 납니다.', '밖에 나간 동생이 돌아왔습니다.'],
      ['같이 놀던 친구가 집에 갔습니다.', '해돋이를 보러 바닷가에 갔습니다.', '우표를 봉투에 붙였습니다.',
       '퀴즈의 답을 맞혔습니다.', '책상 위에 연필이 놓여 있습니다.', '맏형이 동생을 돌봅니다.', '낟알이 여물었습니다.',
       '솔잎 향기가 좋습니다.', '꽃잎이 바람에 날립니다.', '겉옷을 입고 나갔습니다.'],
      ['할아버지, 진지 드세요.', '선생님께서 교실에 들어오셨습니다.', '어머니께서 장을 보러 가셨습니다.',
       '“조심해!”라고 소리쳤습니다.', '내일 비가 올까요?', '정말 재미있는 이야기였습니다.',
       '아버지께서 신문을 읽고 계십니다.', '할머니 댁에 언제 가나요?', '동생아, 같이 가자.', '선생님, 질문이 있습니다.'],
      ['비가 온 뒤에 맑게 갠 하늘에서 무지개를 보았습니다.', '작은 도토리 하나가 자라서 커다란 참나무가 되었습니다.',
       '친구들과 힘을 모아 교실을 깨끗하게 청소했습니다.', '봄바람에 꽃잎이 눈처럼 흩날리는 모습을 보았습니다.',
       '약속을 지키는 것은 친구와의 믿음을 지키는 일입니다.', '책을 많이 읽으면 생각하는 힘이 쑥쑥 자랍니다.',
       '할머니께서 들려주시는 옛날이야기가 참 재미있습니다.', '운동장에서 땀을 흘리며 축구를 하니 기분이 상쾌합니다.',
       '씨앗을 심고 매일 물을 주었더니 싹이 났습니다.', '우리 마을 뒷산에는 사계절 내내 푸른 소나무가 있습니다.']
    ],
    '3': [["앉은자리에서 그림을 그렸습니다.", "값이 비싼 책을 골랐습니다.", "닭이 마당을 돌아다녔습니다.", "흙을 밟고 걸었습니다.", "밝은 교실에서 공부했습니다.", "맑은 강물이 흘렀습니다.", "읽을 책을 빌렸습니다.", "짧은 연필을 깎았습니다.", "부엌에서 설거지를 했습니다.", "밖에 나가 줄넘기를 했습니다."], ["꽃잎이 바람에 날렸습니다.", "떡볶이를 맛있게 먹었습니다.", "토끼가 깡충깡충 뛰었습니다.", "씩씩하게 대답했습니다.", "빠르게 달려갔습니다.", "학교 앞에서 친구를 만났습니다.", "코끼리 코가 깁니다.", "책상을 깨끗이 닦았습니다.", "쌀을 씻어 밥을 지었습니다.", "할아버지께서 웃으셨습니다."], ["나는 도서관에서 책을 읽었습니다.", "친구와 함께 숙제를 했습니다.", "오늘은 날씨가 참 좋습니다.", "동생이 그림을 잘 그립니다.", "우리는 운동장에서 축구를 했습니다.", "엄마와 시장에 다녀왔습니다.", "새가 나무 위에서 노래합니다.", "나는 매일 일기를 씁니다.", "교실 창문을 활짝 열었습니다.", "맛있는 점심을 먹었습니다."], ["선생님께서 숙제를 내 주셨습니다.", "할머니, 안녕히 주무세요.", "아버지께서 회사에 가셨습니다.", "어머니께서 저녁을 차려 주셨습니다.", "선생님 말씀을 잘 들었습니다.", "할아버지께 편지를 썼습니다.", "어른께 공손히 인사했습니다.", "선생님, 질문이 있습니다.", "부모님께 감사하다고 말씀드렸습니다.", "할머니 댁에 다녀왔습니다."], ["봄비가 내린 뒤 산과 들에 새싹이 돋아났습니다.", "친구들과 힘을 모아 교실 청소를 마쳤습니다.", "책 속 주인공처럼 용기를 내어 발표했습니다.", "할머니께서 들려주신 옛날이야기가 재미있었습니다.", "약속 시간을 지키려고 서둘러 집을 나섰습니다.", "작은 씨앗이 자라서 커다란 해바라기가 되었습니다.", "비가 그치자 하늘에 무지개가 걸렸습니다.", "동생과 함께 만든 종이배를 개울에 띄웠습니다.", "선생님께서 칭찬해 주셔서 기분이 좋았습니다.", "우리 마을 도서관에는 재미있는 책이 많습니다."]],
    '4': [["앉아서 차분히 글을 읽었습니다.", "값어치를 따져 보고 골랐습니다.", "닭장 문을 닫아 주었습니다.", "흙냄새가 나는 밭을 걸었습니다.", "밝은 표정으로 인사했습니다.", "맑은 목소리로 노래했습니다.", "읽은 책 내용을 정리했습니다.", "짧은 시간에 문제를 풀었습니다.", "부엌 창문을 열어 두었습니다.", "밖에 쌓인 눈을 치웠습니다."], ["꽃잎이 떨어져 길에 쌓였습니다.", "떡국을 끓여 가족과 나누었습니다.", "토끼풀을 뜯어 토끼에게 주었습니다.", "씩씩한 목소리로 발표했습니다.", "빠른 걸음으로 역에 도착했습니다.", "학교 앞 횡단보도를 건넜습니다.", "코끼리처럼 큰 발자국을 보았습니다.", "책상 서랍을 정리했습니다.", "쌀가루로 송편을 빚었습니다.", "할아버지께서 옛날이야기를 하셨습니다."], ["나는 주말마다 도서관에 갑니다.", "친구와 약속한 시간을 지켰습니다.", "오늘 배운 내용을 복습했습니다.", "동생은 피아노를 열심히 칩니다.", "우리는 모둠별로 조사했습니다.", "엄마와 함께 장을 보았습니다.", "새들이 하늘 높이 날아갑니다.", "나는 관찰 일지를 씁니다.", "교실 칠판을 깨끗이 닦았습니다.", "맛있는 과일을 나누어 먹었습니다."], ["선생님께서 모범을 보이셨습니다.", "할머니께 전화로 안부를 여쭈었습니다.", "아버지께서 무거운 짐을 드셨습니다.", "어머니께서 도시락을 싸 주셨습니다.", "선생님께 감사 편지를 드렸습니다.", "할아버지, 진지 드세요.", "어른들께 자리를 양보했습니다.", "선생님께서 질문에 답해 주셨습니다.", "부모님 말씀을 새겨들었습니다.", "할머니께서 손을 잡아 주셨습니다."], ["여름 방학 동안 읽은 책이 열 권이 넘습니다.", "친구와 다툰 뒤 먼저 사과하니 마음이 가벼워졌습니다.", "실험 결과를 표로 정리해 발표했습니다.", "할머니 댁 마당에는 감나무가 서 있습니다.", "약속을 지키는 사람이 믿음을 얻습니다.", "작은 노력이 모여 큰 변화를 만듭니다.", "비가 온 뒤 개울물이 맑게 흘렀습니다.", "동생과 함께 연을 만들어 날렸습니다.", "선생님께서 노력한 과정을 칭찬하셨습니다.", "우리 동네 공원에는 운동 기구가 많습니다."]],
    '5': [["앉은뱅이책상에서 공부를 했습니다.", "값비싼 물건이라고 다 좋은 것은 아닙니다.", "닭고기 요리를 맛있게 먹었습니다.", "흙탕물이 튀어 신발이 더러워졌습니다.", "밝은 미래를 꿈꾸며 노력합니다.", "맑은 정신으로 문제를 풀었습니다.", "읽을거리가 많아 골라 읽었습니다.", "짧은 글에 마음을 담았습니다.", "부엌일을 돕는 일이 즐겁습니다.", "밖에 나가 별을 관찰했습니다."], ["꽃잎이 흩날리는 봄날이었습니다.", "떡메로 쳐서 인절미를 만들었습니다.", "토끼가 풀숲으로 숨었습니다.", "씩씩하게 자기소개를 했습니다.", "빠르게 변하는 날씨에 대비했습니다.", "학교 앞 문구점에서 준비물을 샀습니다.", "코끼리 무리가 강을 건넜습니다.", "책상 위에 놓인 편지를 읽었습니다.", "쌀농사를 짓는 농부의 땀을 생각했습니다.", "할아버지께서 지팡이를 짚으셨습니다."], ["나는 토론 시간에 근거를 들어 말했습니다.", "친구와 역할을 나누어 조사했습니다.", "오늘의 목표를 세우고 실천했습니다.", "동생은 스스로 숙제를 마쳤습니다.", "우리는 자료를 비교하며 결론을 냈습니다.", "엄마와 함께 가계부를 정리했습니다.", "새의 울음소리를 듣고 일어났습니다.", "나는 독서 기록을 꾸준히 씁니다.", "교실 게시판을 새 작품으로 바꿨습니다.", "맛있는 음식을 골고루 먹었습니다."], ["선생님께서 진심 어린 조언을 해 주셨습니다.", "할머니께 안부 편지를 보내 드렸습니다.", "아버지께서 이른 아침 출근하셨습니다.", "어머니께서 정성껏 음식을 만드셨습니다.", "선생님께 배운 내용을 되새겼습니다.", "할아버지께서 건강하시길 바랍니다.", "어른의 말씀을 경청했습니다.", "선생님께서 발표자를 정해 주셨습니다.", "부모님께 고마운 마음을 전했습니다.", "할머니께서 따뜻하게 맞아 주셨습니다."], ["환경을 지키는 작은 실천이 모여 큰 힘이 됩니다.", "친구와 협력하면 어려운 과제도 해낼 수 있습니다.", "실패를 두려워하지 않고 다시 도전했습니다.", "할머니께서 가꾸신 텃밭에 채소가 자랐습니다.", "약속과 규칙을 지키는 태도가 중요합니다.", "작은 배려가 누군가에게 큰 위로가 됩니다.", "비가 그친 하늘은 유난히 맑고 푸르렀습니다.", "동생과 함께 과학 실험을 했습니다.", "선생님께서 질문하는 습관을 강조하셨습니다.", "우리 학교 도서관에는 다양한 책이 있습니다."]],
    '6': [["앉아서 명상하며 마음을 가다듬었습니다.", "값어치를 매길 수 없는 추억이 쌓였습니다.", "닭이 새벽을 알리며 울었습니다.", "흙으로 빚은 그릇이 단단해졌습니다.", "밝은 사회를 만들기 위해 노력합니다.", "맑은 양심으로 행동하겠습니다.", "읽은 내용을 요약해 발표했습니다.", "짧은 기간에 큰 성과를 냈습니다.", "부엌에서 풍기는 냄새가 정겨웠습니다.", "밖에 나가 운동으로 건강을 지켰습니다."], ["꽃잎이 떨어지는 모습을 바라보았습니다.", "떡볶이 국물에 튀김을 찍어 먹었습니다.", "토끼와 거북이 이야기를 읽었습니다.", "씩씩한 기상으로 대회에 임했습니다.", "빠르게 발전하는 기술을 배웠습니다.", "학교 앞 정류장에서 버스를 탔습니다.", "코끼리의 긴 코는 손과 같습니다.", "책상 정리를 마치고 공부를 시작했습니다.", "쌀 한 톨에도 농부의 땀이 담겼습니다.", "할아버지께서 젊은 시절을 회상하셨습니다."], ["나는 졸업 작품을 준비하고 있습니다.", "친구와 함께 봉사 활동을 했습니다.", "오늘 배운 개념을 문제에 적용했습니다.", "동생은 중학교 생활을 궁금해합니다.", "우리는 토론을 통해 의견을 좁혔습니다.", "엄마와 함께 진로를 이야기했습니다.", "새로운 도전을 앞두고 설레었습니다.", "나는 매일 운동 기록을 남깁니다.", "교실 분위기가 차분해졌습니다.", "맛있는 급식을 남기지 않고 먹었습니다."], ["선생님께서 졸업생들에게 격려를 보내셨습니다.", "할머니께 감사 인사를 드렸습니다.", "아버지께서 가족을 위해 애쓰셨습니다.", "어머니께서 응원의 말을 건네셨습니다.", "선생님께 배운 가르침을 잊지 않겠습니다.", "할아버지께서 건강을 유지하시길 빕니다.", "어른들께 예의를 갖추어 대했습니다.", "선생님께서 진로 상담을 해 주셨습니다.", "부모님의 사랑에 보답하고 싶습니다.", "할머니께서 옛 사진을 보여 주셨습니다."], ["졸업을 앞두고 친구들과의 추억을 되돌아보았습니다.", "어려운 상황에서도 포기하지 않는 끈기가 필요합니다.", "실험과 관찰을 통해 가설을 검증했습니다.", "할머니 댁에서 보낸 여름이 그리워졌습니다.", "약속을 지키는 습관은 평생의 자산입니다.", "작은 친절이 공동체를 따뜻하게 만듭니다.", "비가 내린 뒤 공기가 한결 깨끗해졌습니다.", "동생에게 공부 방법을 알려 주었습니다.", "선생님께서 스스로 생각하는 힘을 길러 주셨습니다.", "우리 사회의 문제를 함께 해결해야 합니다."]]
  };
  var dictState = {
    grade: String(setting('dictGrade', '1')),
    level: Math.min(4, Math.max(0, parseInt(setting('dictLevel', '0'), 10) || 0)),
    mode: setting('dictMode', 'normal'),
    trace: settingBool('dictTrace', false),
    custom: []
  };
  try { dictState.custom = JSON.parse(window.localStorage.getItem('baeum-dict-custom') || '[]') || []; } catch (e) { dictState.custom = []; }
  if (!DICTATION[dictState.grade]) dictState.grade = '1';
  if (['normal', 'custom', 'mock'].indexOf(dictState.mode) === -1) dictState.mode = 'normal';
  function dictSentences() {
    if (dictState.mode === 'custom' && dictState.custom.length) return dictState.custom.slice(0, 10);
    var levels = DICTATION[dictState.grade];
    if (dictState.mode === 'mock') {
      return [levels[0][0], levels[1][2], levels[2][4], levels[3][6], levels[4][8],
              levels[0][5], levels[1][7], levels[2][9], levels[3][3], levels[4][1]];
    }
    return levels[dictState.level];
  }
  function renderDictation() {
    var sentences = dictSentences();
    noteSettings({ dictGrade: dictState.grade, dictLevel: String(dictState.level),
      dictMode: dictState.mode, dictTrace: dictState.trace ? '1' : '0' });
    document.getElementById('dictCustomBox').hidden = dictState.mode !== 'custom';
    var readList = document.getElementById('dictReadList');
    readList.innerHTML = '';
    sentences.forEach(function (s, i) {
      readList.appendChild(el('li', null, (i + 1) + '. ' + s));
    });
    document.getElementById('dictSheetTitle').textContent =
      '받아쓰기 ' + dictState.grade + '학년 ' +
      (dictState.mode === 'custom' ? '직접 넣은 문장'
        : dictState.mode === 'mock' ? '학교 받아쓰기 모의 문항'
        : (dictState.level + 1) + '급');
    var preview = document.getElementById('dictPreview');
    preview.innerHTML = '';
    var seenWords = {}, words = [];
    sentences.forEach(function (sentence) {
      sentence.replace(/[.,!?“”"]/g, '').split(/\s+/).forEach(function (w) {
        if (w && !seenWords[w]) { seenWords[w] = true; words.push(w); }
      });
    });
    preview.appendChild(el('strong', null, '낱말 미리보기'));
    var wordBox = el('div', 'preview-words');
    words.slice(0, 24).forEach(function (w) { wordBox.appendChild(el('span', 'preview-word', w)); });
    preview.appendChild(wordBox);
    var body = document.getElementById('dictSheetBody');
    body.innerHTML = '';
    sentences.forEach(function (s, i) {
      var row = el('div', 'write-row');
      row.appendChild(el('span', 'write-num', String(i + 1)));
      var line = el('div', 'write-line');
      if (dictState.trace) line.appendChild(el('span', 'trace-text', s));
      row.appendChild(line);
      body.appendChild(row);
    });
    syncHead();
  }
  var dictGradeApi = chipGroup(document.getElementById('dictGradeChips'),
    [1, 2, 3, 4, 5, 6].map(function (g) { return { value: String(g), label: g + '학년' }; }),
    dictState.grade,
    function (v) { dictState.grade = v; renderDictation(); });
  var dictLevelApi = chipGroup(document.getElementById('dictLevelChips'),
    [0, 1, 2, 3, 4].map(function (i) { return { value: i, label: (i + 1) + '급' }; }), dictState.level,
    function (v) { dictState.level = v; renderDictation(); });
  var dictModeApi = chipGroup(document.getElementById('dictModeChips'),
    [{ value: 'normal', label: '급수 문장' }, { value: 'custom', label: '직접 넣기' },
     { value: 'mock', label: '모의 문항' }], dictState.mode,
    function (v) { dictState.mode = v; renderDictation(); });
  var dictTraceApi = toggleChip(document.getElementById('dictTraceToggle'), dictState.trace, function (on) {
    dictState.trace = on; renderDictation();
  });
  toggleChip(document.getElementById('dictReadToggle'), true, function (on) {
    document.getElementById('dictReadBox').hidden = !on;
  });
  var dictCustomInput = document.getElementById('dictCustomInput');
  if (dictCustomInput && dictState.custom.length) dictCustomInput.value = dictState.custom.join('\n');
  document.getElementById('dictCustomApply').addEventListener('click', function () {
    var lines = dictCustomInput.value.split(/[\n,]+/).map(function (x) { return x.trim(); })
      .filter(function (x) { return x; }).slice(0, 10);
    if (!lines.length) { formToast('낱말이나 문장을 한 줄씩 넣어 주세요.'); return; }
    dictState.custom = lines;
    try { window.localStorage.setItem('baeum-dict-custom', JSON.stringify(lines)); } catch (e) { /* 이번 화면만 유지 */ }
    renderDictation();
    formToast(lines.length + '개 문장으로 만들었어요.');
  });
  renderDictation();

  /* ------------------------------------------------------------------ */
  /* 2. 연산 학습지 — 학년별 유형에서 무작위 생성, 정답지 포함 */
  function mathProblem(grade) {
    var a, b, c, d;
    if (grade === 1) {
      return pick([
        function () { a = rnd(2, 9); b = rnd(1, 9); return { q: a + ' + ' + b, a: String(a + b) }; },
        function () { a = rnd(3, 10); b = rnd(1, a - 1); return { q: a + ' − ' + b, a: String(a - b) }; },
        function () { a = rnd(6, 9); b = rnd(5, 9); return { q: a + ' + ' + b, a: String(a + b) }; },
        function () { a = rnd(11, 18); b = rnd(5, 9); return { q: a + ' − ' + b, a: String(a - b) }; }
      ])();
    }
    if (grade === 2) {
      return pick([
        function () { a = rnd(15, 89); b = rnd(12, 89); return { q: a + ' + ' + b, a: String(a + b) }; },
        function () { a = rnd(31, 99); b = rnd(12, a - 5); return { q: a + ' − ' + b, a: String(a - b) }; },
        function () { a = rnd(2, 9); b = rnd(2, 9); return { q: a + ' × ' + b, a: String(a * b) }; }
      ])();
    }
    if (grade === 3) {
      return pick([
        function () { a = rnd(120, 890); b = rnd(110, 890); return { q: a + ' + ' + b, a: String(a + b) }; },
        function () { a = rnd(320, 990); b = rnd(110, a - 50); return { q: a + ' − ' + b, a: String(a - b) }; },
        function () { a = rnd(12, 89); b = rnd(3, 9); return { q: a + ' × ' + b, a: String(a * b) }; },
        function () { b = rnd(2, 9); c = rnd(2, 9); return { q: (b * c) + ' ÷ ' + b, a: String(c) }; }
      ])();
    }
    if (grade === 4) {
      return pick([
        function () { a = rnd(12, 89); b = rnd(12, 49); return { q: a + ' × ' + b, a: String(a * b) }; },
        function () { b = rnd(3, 9); c = rnd(21, 99); return { q: (b * c) + ' ÷ ' + b, a: String(c) }; },
        function () {
          d = pick([5, 7, 8, 9, 10, 12]); a = rnd(1, d - 2); b = rnd(1, d - a - 1);
          return { q: a + '/' + d + ' + ' + b + '/' + d, a: frac(a + b, d) };
        },
        function () {
          d = pick([5, 7, 8, 9, 10, 12]); a = rnd(3, d - 1); b = rnd(1, a - 1);
          return { q: a + '/' + d + ' − ' + b + '/' + d, a: frac(a - b, d) };
        }
      ])();
    }
    if (grade === 5) {
      return pick([
        function () { a = rnd(12, 89); b = rnd(11, 79); return { q: (a / 10) + ' + ' + (b / 10), a: String((a + b) / 10) }; },
        function () { a = rnd(35, 99); b = rnd(11, a - 5); return { q: (a / 10) + ' − ' + (b / 10), a: String((a - b) / 10) }; },
        function () { a = rnd(12, 89); b = rnd(3, 9); return { q: (a / 10) + ' × ' + b, a: String(a * b / 10) }; },
        function () {
          var pair = pick([[2, 3], [3, 4], [2, 5], [3, 8], [4, 6], [6, 8], [4, 12], [3, 6]]);
          d = pair[0]; c = pair[1]; a = rnd(1, d - 1); b = rnd(1, c - 1);
          return { q: a + '/' + d + ' + ' + b + '/' + c, a: frac(a * c + b * d, d * c) };
        }
      ])();
    }
    return pick([
      function () {
        a = rnd(1, 8); b = pick([3, 4, 5, 6, 8, 9]); c = rnd(1, 8); d = pick([3, 4, 5, 6, 8, 9]);
        return { q: a + '/' + b + ' × ' + c + '/' + d, a: frac(a * c, b * d) };
      },
      function () {
        a = rnd(1, 8); b = pick([3, 4, 5, 6, 8, 9]); c = rnd(1, 8); d = pick([3, 4, 5, 6, 8, 9]);
        return { q: a + '/' + b + ' ÷ ' + c + '/' + d, a: frac(a * d, b * c) };
      },
      function () { b = pick([2, 4, 5, 8]); c = rnd(12, 89); return { q: (b * c / 10) + ' ÷ ' + b, a: String(c / 10) }; },
      function () { a = rnd(120, 890); b = rnd(12, 49); return { q: a + ' × ' + b, a: String(a * b) }; }
    ])();
  }

  /* 종류·난이도를 고른 경우의 생성기. 기본은 학년 범위, 응용은 한 단계 넓힌다. */
  function mathProblemTyped(grade, level, type) {
    var a, b, c, d, adv = level === 'advanced';
    var kinds = type === 'mixed' ? ['add', 'sub', 'mul', 'div'] : [type];
    var kind = pick(kinds);
    if (kind === 'add' || kind === 'sub') {
      var max = [10, 100, 1000, 10000, 1000, 10000][grade - 1] * (adv ? 2 : 1);
      if (grade >= 5 && !adv && Math.random() < 0.5) {
        a = rnd(12, 99); b = rnd(11, 89);
        if (kind === 'add') return { q: (a / 10) + ' + ' + (b / 10), a: String((a + b) / 10) };
        if (a < b) { var t = a; a = b; b = t; }
        return { q: (a / 10) + ' − ' + (b / 10), a: String((a - b) / 10) };
      }
      a = rnd(Math.max(2, Math.floor(max / 10)), max);
      b = rnd(2, max);
      if (kind === 'add') return { q: a + ' + ' + b, a: String(a + b) };
      if (a < b) { var t2 = a; a = b; b = t2; }
      return { q: a + ' − ' + b, a: String(a - b) };
    }
    if (kind === 'mul') {
      if (grade === 1) { a = rnd(adv ? 5 : 2, 9); b = rnd(2, 9); }
      else if (grade === 2) { a = rnd(2, 9); b = rnd(2, 9); }
      else if (grade === 3) { a = rnd(12, adv ? 99 : 89); b = rnd(3, 9); }
      else if (grade === 4) { a = rnd(12, 99); b = rnd(adv ? 21 : 12, 99); }
      else if (grade === 5) { a = rnd(12, 99); b = rnd(3, 9); return { q: (a / 10) + ' × ' + b, a: String(a * b / 10) }; }
      else if (adv) {
        a = rnd(1, 8); b = pick([3, 4, 5, 6, 8, 9]); c = rnd(1, 8); d = pick([3, 4, 5, 6, 8, 9]);
        return { q: a + '/' + b + ' × ' + c + '/' + d, a: frac(a * c, b * d) };
      } else { a = rnd(120, 890); b = rnd(12, 49); }
      return { q: a + ' × ' + b, a: String(a * b) };
    }
    if (kind === 'div') {
      if (grade === 6 && adv) {
        a = rnd(1, 8); b = pick([3, 4, 5, 6, 8, 9]); c = rnd(1, 8); d = pick([3, 4, 5, 6, 8, 9]);
        return { q: a + '/' + b + ' ÷ ' + c + '/' + d, a: frac(a * d, b * c) };
      }
      b = rnd(2, 9);
      c = grade <= 2 ? rnd(2, 9) : grade === 3 ? rnd(3, 9) : rnd(adv ? 31 : 12, 99);
      return { q: (b * c) + ' ÷ ' + b, a: String(c) };
    }
    /* 분수·소수 */
    if (grade >= 6) {
      a = rnd(1, 8); b = pick([3, 4, 5, 6, 8, 9]); c = rnd(1, 8); d = pick([3, 4, 5, 6, 8, 9]);
      return Math.random() < 0.5
        ? { q: a + '/' + b + ' × ' + c + '/' + d, a: frac(a * c, b * d) }
        : { q: a + '/' + b + ' ÷ ' + c + '/' + d, a: frac(a * d, b * c) };
    }
    if (grade === 5) {
      var pair = pick([[2, 3], [3, 4], [2, 5], [3, 8], [4, 6], [6, 8], [4, 12]]);
      d = pair[0]; c = pair[1]; a = rnd(1, d - 1); b = rnd(1, c - 1);
      return { q: a + '/' + d + ' + ' + b + '/' + c, a: frac(a * c + b * d, d * c) };
    }
    d = pick([5, 7, 8, 9, 10, 12]);
    if (Math.random() < 0.5) {
      a = rnd(1, d - 2); b = rnd(1, d - a - 1);
      return { q: a + '/' + d + ' + ' + b + '/' + d, a: frac(a + b, d) };
    }
    a = rnd(3, d - 1); b = rnd(1, a - 1);
    return { q: a + '/' + d + ' − ' + b + '/' + d, a: frac(a - b, d) };
  }
  var MATH_LABEL = {
    1: '한 자리 덧셈·뺄셈', 2: '두 자리 덧셈·뺄셈과 구구단', 3: '세 자리 덧셈·뺄셈, 곱셈과 나눗셈',
    4: '두 자리 곱셈, 나눗셈, 분수 덧셈·뺄셈', 5: '소수 계산과 분수 덧셈', 6: '분수 곱셈·나눗셈과 소수 나눗셈'
  };
  var mathState = {
    grade: Math.min(6, Math.max(1, parseInt(setting('mathGrade', '2'), 10) || 2)),
    count: [10, 20, 30].indexOf(parseInt(setting('mathCount', '20'), 10)) !== -1
      ? parseInt(setting('mathCount', '20'), 10) : 20,
    level: setting('mathLevel', 'basic') === 'advanced' ? 'advanced' : 'basic',
    type: ['mixed', 'add', 'sub', 'mul', 'div', 'frac'].indexOf(setting('mathType', 'mixed')) !== -1
      ? setting('mathType', 'mixed') : 'mixed',
    layout: setting('mathLayout', 'row') === 'vertical' ? 'vertical' : 'row',
    answers: settingBool('mathAnswers', false)
  };
  var MATH_TYPE_LABEL = { mixed: '섞어서', add: '덧셈', sub: '뺄셈', mul: '곱셈', div: '나눗셈', frac: '분수·소수' };
  function renderMath() {
    noteSettings({ mathGrade: String(mathState.grade), mathCount: String(mathState.count),
      mathLevel: mathState.level, mathType: mathState.type, mathLayout: mathState.layout,
      mathAnswers: mathState.answers ? '1' : '0' });
    document.getElementById('mathSheetTitle').textContent =
      '연산 학습지 ' + mathState.grade + '학년 — ' + MATH_LABEL[mathState.grade] +
      ' · ' + MATH_TYPE_LABEL[mathState.type] + ' ' + mathState.count + '문제' +
      (mathState.level === 'advanced' ? ' (응용)' : '');
    var seen = {}, problems = [], guard = 0;
    while (problems.length < mathState.count && guard++ < 1200) {
      var p = (mathState.type === 'mixed' && mathState.level === 'basic')
        ? mathProblem(mathState.grade)
        : mathProblemTyped(mathState.grade, mathState.level, mathState.type);
      if (seen[p.q]) continue;
      seen[p.q] = true;
      problems.push(p);
    }
    var body = document.getElementById('mathSheetBody');
    body.innerHTML = '';
    body.classList.toggle('math-vertical-grid', mathState.layout === 'vertical');
    problems.forEach(function (p, i) {
      var item = el('div', 'math-item' + (mathState.layout === 'vertical' ? ' math-vertical' : ''));
      item.appendChild(el('span', 'write-num', String(i + 1)));
      var parts = p.q.split(/\s+([+−×÷])\s+/);
      if (mathState.layout === 'vertical' && parts.length === 3) {
        var stack = el('div', 'math-stack');
        stack.appendChild(el('span', 'math-stack-top', parts[0]));
        stack.appendChild(el('span', 'math-stack-bottom', parts[1] + ' ' + parts[2]));
        stack.appendChild(el('span', 'math-stack-answer'));
        item.appendChild(stack);
      } else {
        item.appendChild(el('span', 'math-q', p.q + ' ='));
        item.appendChild(el('span', 'math-blank'));
      }
      body.appendChild(item);
    });
    var key = document.getElementById('mathAnswerKey');
    key.innerHTML = '';
    key.appendChild(el('h4', null, '정답'));
    var list = el('div', 'answer-list');
    problems.forEach(function (p, i) {
      list.appendChild(el('span', null, (i + 1) + ') ' + p.a));
    });
    key.appendChild(list);
    document.getElementById('mathSheet').classList.toggle('show-answers', mathState.answers);
    syncHead();
  }
  var mathGradeApi = chipGroup(document.getElementById('mathGradeChips'),
    [1, 2, 3, 4, 5, 6].map(function (g) { return { value: g, label: g + '학년' }; }), mathState.grade,
    function (v) { mathState.grade = v; renderMath(); });
  var mathCountApi = chipGroup(document.getElementById('mathCountChips'),
    [10, 20, 30].map(function (n) { return { value: n, label: n + '문제' }; }), mathState.count,
    function (v) { mathState.count = v; renderMath(); });
  var mathLevelApi = chipGroup(document.getElementById('mathLevelChips'),
    [{ value: 'basic', label: '기본' }, { value: 'advanced', label: '응용' }], mathState.level,
    function (v) { mathState.level = v; renderMath(); });
  var mathTypeApi = chipGroup(document.getElementById('mathTypeChips'),
    [{ value: 'mixed', label: '섞어서' }, { value: 'add', label: '덧셈' },
     { value: 'sub', label: '뺄셈' }, { value: 'mul', label: '곱셈' },
     { value: 'div', label: '나눗셈' }, { value: 'frac', label: '분수·소수' }], mathState.type,
    function (v) { mathState.type = v; renderMath(); });
  var mathLayoutApi = chipGroup(document.getElementById('mathLayoutChips'),
    [{ value: 'row', label: '가로셈' }, { value: 'vertical', label: '세로셈' }], mathState.layout,
    function (v) { mathState.layout = v; renderMath(); });
  document.getElementById('mathNewBtn').addEventListener('click', renderMath);
  var mathAnswerApi = toggleChip(document.getElementById('mathAnswerToggle'), mathState.answers, function (on) {
    mathState.answers = on;
    noteSettings({ mathAnswers: on ? '1' : '0' });
    document.getElementById('mathSheet').classList.toggle('show-answers', on);
  });
  renderMath();

  /* ------------------------------------------------------------------ */
  /* 3. 한자 급수 · 영단어 */
  var HANJA = {
    '8': [['一', '한 일'], ['二', '두 이'], ['三', '석 삼'], ['四', '넉 사'], ['五', '다섯 오'],
          ['六', '여섯 륙'], ['七', '일곱 칠'], ['八', '여덟 팔'], ['九', '아홉 구'], ['十', '열 십'],
          ['百', '일백 백'], ['千', '일천 천'], ['萬', '일만 만'], ['日', '날 일'], ['月', '달 월'],
          ['火', '불 화'], ['水', '물 수'], ['木', '나무 목'], ['金', '쇠 금'], ['土', '흙 토'],
          ['山', '뫼 산'], ['川', '내 천'], ['人', '사람 인'], ['大', '큰 대'], ['小', '작을 소'],
          ['中', '가운데 중'], ['上', '위 상'], ['下', '아래 하'], ['左', '왼 좌'], ['右', '오른 우']],
    '7': [['東', '동녘 동'], ['西', '서녘 서'], ['南', '남녘 남'], ['北', '북녘 북'], ['父', '아비 부'],
          ['母', '어미 모'], ['兄', '맏 형'], ['弟', '아우 제'], ['子', '아들 자'], ['女', '계집 녀'],
          ['男', '사내 남'], ['學', '배울 학'], ['校', '학교 교'], ['生', '날 생'], ['先', '먼저 선'],
          ['後', '뒤 후'], ['前', '앞 전'], ['內', '안 내'], ['外', '밖 외'], ['門', '문 문'],
          ['車', '수레 차'], ['馬', '말 마'], ['魚', '물고기 어'], ['鳥', '새 조'], ['花', '꽃 화'],
          ['草', '풀 초'], ['雨', '비 우'], ['雪', '눈 설'], ['風', '바람 풍'], ['雲', '구름 운']],
    '6': [['國', '나라 국'], ['民', '백성 민'], ['王', '임금 왕'], ['友', '벗 우'], ['愛', '사랑 애'],
          ['心', '마음 심'], ['力', '힘 력'], ['氣', '기운 기'], ['天', '하늘 천'], ['地', '땅 지'],
          ['海', '바다 해'], ['江', '강 강'], ['河', '물 하'], ['林', '수풀 림'], ['森', '수풀 삼'],
          ['石', '돌 석'], ['田', '밭 전'], ['米', '쌀 미'], ['食', '밥 식'], ['衣', '옷 의'],
          ['住', '살 주'], ['行', '다닐 행'], ['來', '올 래'], ['去', '갈 거'], ['見', '볼 견'],
          ['聞', '들을 문'], ['言', '말씀 언'], ['語', '말씀 어'], ['讀', '읽을 독'], ['書', '글 서']]
  };
  var WORDS = {
    '동물': [['dog', '개'], ['cat', '고양이'], ['rabbit', '토끼'], ['bear', '곰'], ['lion', '사자'],
             ['tiger', '호랑이'], ['elephant', '코끼리'], ['monkey', '원숭이'], ['bird', '새'],
             ['fish', '물고기'], ['frog', '개구리'], ['pig', '돼지']],
    '음식': [['apple', '사과'], ['banana', '바나나'], ['bread', '빵'], ['milk', '우유'], ['egg', '달걀'],
             ['rice', '밥'], ['cake', '케이크'], ['cheese', '치즈'], ['grape', '포도'],
             ['orange', '오렌지'], ['water', '물'], ['juice', '주스']],
    '학교': [['book', '책'], ['pencil', '연필'], ['school', '학교'], ['teacher', '선생님'], ['friend', '친구'],
             ['bag', '가방'], ['desk', '책상'], ['chair', '의자'], ['paper', '종이'],
             ['ruler', '자'], ['eraser', '지우개'], ['clock', '시계']],
    '가족·몸': [['mother', '엄마'], ['father', '아빠'], ['sister', '누나·언니·여동생'], ['brother', '형·오빠·남동생'],
             ['baby', '아기'], ['head', '머리'], ['eye', '눈'], ['nose', '코'],
             ['mouth', '입'], ['hand', '손'], ['foot', '발'], ['ear', '귀']],
    '색깔·숫자': [['red', '빨강'], ['blue', '파랑'], ['yellow', '노랑'], ['green', '초록'], ['black', '검정'],
             ['white', '하양'], ['pink', '분홍'], ['one', '하나'], ['two', '둘'],
             ['three', '셋'], ['four', '넷'], ['five', '다섯']]
  };
  var wordState = {
    kind: setting('wordKind', 'hanja') === 'eng' ? 'eng' : 'hanja',
    level: ['8', '7', '6'].indexOf(setting('hanjaLevel', '8')) !== -1 ? setting('hanjaLevel', '8') : '8',
    topic: WORDS[setting('engTopic', '동물')] ? setting('engTopic', '동물') : '동물',
    random: settingBool('wordRandom', false), hide: settingBool('wordHide', false)
  };
  function renderWords() {
    noteSettings({ wordKind: wordState.kind, hanjaLevel: wordState.level, engTopic: wordState.topic,
      wordRandom: wordState.random ? '1' : '0', wordHide: wordState.hide ? '1' : '0' });
    var body = document.getElementById('wordSheetBody');
    body.innerHTML = '';
    if (wordState.kind === 'hanja') {
      document.getElementById('wordSheetTitle').textContent = '한자 ' + wordState.level + '급 연습지';
      var items = HANJA[wordState.level].slice(0, 12);
      if (wordState.random) items = shuffle(HANJA[wordState.level]).slice(0, 12);
      items.forEach(function (pair, i) {
        var row = el('div', 'word-row');
        row.appendChild(el('span', 'write-num', String(i + 1)));
        var main = el('div', 'word-main');
        main.appendChild(el('span', 'hanja-char', pair[0]));
        main.appendChild(el('span', 'word-meaning', pair[1]));
        row.appendChild(main);
        var boxes = el('div', 'trace-boxes');
        for (var k = 0; k < 4; k++) boxes.appendChild(el('span', 'trace-box'));
        row.appendChild(boxes);
        body.appendChild(row);
      });
    } else {
      document.getElementById('wordSheetTitle').textContent = '영단어 연습지 — ' + wordState.topic;
      var words = WORDS[wordState.topic].slice();
      if (wordState.random) words = shuffle(words);
      words.forEach(function (pair, i) {
        var row = el('div', 'word-row');
        row.appendChild(el('span', 'write-num', String(i + 1)));
        var main = el('div', 'word-main');
        main.appendChild(el('span', 'eng-word', wordState.hide ? '？' : pair[0]));
        main.appendChild(el('span', 'word-meaning', pair[1]));
        row.appendChild(main);
        var lines = el('div', 'trace-lines');
        lines.appendChild(el('span', 'trace-line'));
        lines.appendChild(el('span', 'trace-line'));
        row.appendChild(lines);
        body.appendChild(row);
      });
    }
    document.getElementById('hanjaControls').hidden = wordState.kind !== 'hanja';
    document.getElementById('engControls').hidden = wordState.kind !== 'eng';
    syncHead();
  }
  var wordKindApi = chipGroup(document.getElementById('wordKindChips'),
    [{ value: 'hanja', label: '한자 급수' }, { value: 'eng', label: '영단어' }], wordState.kind,
    function (v) { wordState.kind = v; renderWords(); });
  var hanjaLevelApi = chipGroup(document.getElementById('hanjaLevelChips'),
    [{ value: '8', label: '8급' }, { value: '7', label: '7급' }, { value: '6', label: '6급' }], wordState.level,
    function (v) { wordState.level = v; renderWords(); });
  var engTopicApi = chipGroup(document.getElementById('engTopicChips'),
    Object.keys(WORDS).map(function (t) { return { value: t, label: t }; }), wordState.topic,
    function (v) { wordState.topic = v; renderWords(); });
  toggleChip(document.getElementById('wordRandomToggle'), wordState.random, function (on) {
    wordState.random = on; renderWords();
  });
  toggleChip(document.getElementById('wordHideToggle'), wordState.hide, function (on) {
    wordState.hide = on; renderWords();
  });
  document.getElementById('wordNewBtn').addEventListener('click', renderWords);
  renderWords();

  /* ------------------------------------------------------------------ */
  /* 4. 독서록 */
  var bookState = { kind: ['young', 'old', 'list'].indexOf(setting('bookKind', 'young')) !== -1 ? setting('bookKind', 'young') : 'young' };
  function fieldRow(label, lines) {
    var wrap = el('div', 'book-field');
    wrap.appendChild(el('span', 'book-label', label));
    var area = el('div', 'book-lines');
    for (var i = 0; i < lines; i++) {
      var line = el('div', 'book-line');
      line.setAttribute('contenteditable', 'true');
      line.setAttribute('role', 'textbox');
      line.setAttribute('aria-label', label + ' 쓰기');
      area.appendChild(line);
    }
    wrap.appendChild(area);
    return wrap;
  }
  function renderBook() {
    noteSettings({ bookKind: bookState.kind });
    var body = document.getElementById('bookSheetBody');
    body.innerHTML = '';
    document.getElementById('bookSheetTitle').textContent =
      bookState.kind === 'young' ? '독서록 — 저학년용'
        : bookState.kind === 'old' ? '독서록 — 고학년용' : '읽은 책 누적 목록표';
    if (bookState.kind === 'list') {
      var table = el('table', 'plan-table book-list-table');
      var thead = el('thead'); var hrow = el('tr');
      ['읽은 날짜', '책 제목', '지은이', '한 줄 느낌', '별점'].forEach(function (h) {
        hrow.appendChild(el('th', null, h));
      });
      thead.appendChild(hrow); table.appendChild(thead);
      var tbody = el('tbody');
      for (var r = 0; r < 14; r++) {
        var row = el('tr');
        for (var c = 0; c < 4; c++) row.appendChild(editableCell());
        row.appendChild(el('td', 'book-list-stars', '☆☆☆☆☆'));
        tbody.appendChild(row);
      }
      table.appendChild(tbody);
      body.appendChild(table);
      body.appendChild(el('p', 'sheet-note', '한 권 읽을 때마다 한 줄씩 쌓아 보세요. 칸을 눌러 화면에서 바로 적을 수도 있어요.'));
      syncHead();
      return;
    }
    var head = el('div', 'book-head');
    [['책 제목', 1], ['지은이', 1], ['읽은 날짜', 1]].forEach(function (f) {
      head.appendChild(fieldRow(f[0], f[1]));
    });
    var star = el('div', 'book-field');
    star.appendChild(el('span', 'book-label', '별점'));
    star.appendChild(el('span', 'book-stars', '☆ ☆ ☆ ☆ ☆'));
    head.appendChild(star);
    body.appendChild(head);
    if (bookState.kind === 'young') {
      var draw = el('div', 'book-field');
      draw.appendChild(el('span', 'book-label', '가장 기억에 남는 장면 그리기'));
      draw.appendChild(el('div', 'draw-box'));
      body.appendChild(draw);
      body.appendChild(fieldRow('어떤 이야기였나요?', 3));
      body.appendChild(fieldRow('읽고 난 느낌 한 줄', 2));
    } else {
      body.appendChild(fieldRow('줄거리', 5));
      body.appendChild(fieldRow('인상 깊은 문장', 2));
      body.appendChild(fieldRow('읽고 난 생각과 느낌', 5));
      body.appendChild(fieldRow('친구에게 추천하는 이유', 2));
    }
    syncHead();
  }
  var bookKindApi = chipGroup(document.getElementById('bookKindChips'),
    [{ value: 'young', label: '저학년용 (그림+한 줄)' }, { value: 'old', label: '고학년용 (줄글)' },
     { value: 'list', label: '누적 목록표' }], bookState.kind,
    function (v) { bookState.kind = v; renderBook(); });
  renderBook();

  /* ------------------------------------------------------------------ */
  /* 5. 방학·생활계획표 */
  var planState = { kind: ['day', 'week', 'vacation'].indexOf(setting('planKind', 'day')) !== -1 ? setting('planKind', 'day') : 'day' };
  function editableCell(cls) {
    var td = el('td', cls || null);
    td.setAttribute('contenteditable', 'true');
    return td;
  }
  function renderPlan() {
    noteSettings({ planKind: planState.kind });
    var body = document.getElementById('planSheetBody');
    body.innerHTML = '';
    if (planState.kind === 'day') {
      document.getElementById('planSheetTitle').textContent = '하루 생활계획표';
      var table = el('table', 'plan-table');
      var thead = el('thead');
      var hrow = el('tr');
      ['시간', '할 일', '시간', '할 일'].forEach(function (h) { hrow.appendChild(el('th', null, h)); });
      thead.appendChild(hrow);
      table.appendChild(thead);
      var tbody = el('tbody');
      for (var h = 6; h <= 13; h++) {
        var row = el('tr');
        row.appendChild(el('td', 'plan-time', h + '시'));
        row.appendChild(editableCell());
        row.appendChild(el('td', 'plan-time', (h + 8) + '시'));
        row.appendChild(editableCell());
        tbody.appendChild(row);
      }
      table.appendChild(tbody);
      body.appendChild(table);
      body.appendChild(fieldRow('오늘 꼭 지킬 약속', 2));
    } else if (planState.kind === 'week') {
      document.getElementById('planSheetTitle').textContent = '주간 학습 계획표';
      body.appendChild(fieldRow('이번 주 목표', 1));
      var wtable = el('table', 'plan-table week-table');
      var whead = el('thead'); var whrow = el('tr');
      ['요일', '공부할 것', '시간', '끝냈어요'].forEach(function (h) { whrow.appendChild(el('th', null, h)); });
      whead.appendChild(whrow); wtable.appendChild(whead);
      var wbody = el('tbody');
      ['월요일', '화요일', '수요일', '목요일', '금요일', '토요일', '일요일'].forEach(function (day) {
        var row = el('tr');
        row.appendChild(el('td', 'plan-time', day));
        row.appendChild(editableCell());
        row.appendChild(editableCell('plan-minutes'));
        row.appendChild(el('td', 'check-cell', '☐'));
        wbody.appendChild(row);
      });
      wtable.appendChild(wbody);
      body.appendChild(wtable);
      body.appendChild(fieldRow('이번 주 잘한 일', 2));
    } else {
      document.getElementById('planSheetTitle').textContent = '방학 계획표';
      body.appendChild(fieldRow('이번 방학 목표', 2));
      body.appendChild(fieldRow('방학 동안 해 보고 싶은 일', 2));
      var check = el('table', 'plan-table check-table');
      var chead = el('thead');
      var crow = el('tr');
      ['매일 약속', '월', '화', '수', '목', '금', '토', '일'].forEach(function (h) {
        crow.appendChild(el('th', null, h));
      });
      chead.appendChild(crow);
      check.appendChild(chead);
      var cbody = el('tbody');
      ['일찍 일어나기', '책 읽기', '운동·놀이', '숙제·공부', '일기 쓰기'].forEach(function (label) {
        var row = el('tr');
        var first = el('td', 'plan-promise', label);
        first.setAttribute('contenteditable', 'true');
        row.appendChild(first);
        for (var i = 0; i < 7; i++) row.appendChild(el('td', 'check-cell', '☐'));
        cbody.appendChild(row);
      });
      check.appendChild(cbody);
      body.appendChild(check);
      var note = el('p', 'sheet-note', '약속을 지킨 날은 칸에 ○를 그려 보세요. 약속 글자는 눌러서 바꿀 수 있어요.');
      body.appendChild(note);
    }
    syncHead();
  }
  var planKindApi = chipGroup(document.getElementById('planKindChips'),
    [{ value: 'day', label: '하루 생활계획표' }, { value: 'week', label: '주간 학습 계획표' },
     { value: 'vacation', label: '방학 계획표' }], planState.kind,
    function (v) { planState.kind = v; renderPlan(); });
  renderPlan();

  /* ------------------------------------------------------------------ */
  /* 6. 구구단 묶음 — 빈칸 완성표·단표·속도 연습·스티커표 */
  var guguState = {
    kind: ['blank', 'table', 'speed', 'sticker'].indexOf(setting('guguKind', 'blank')) !== -1
      ? setting('guguKind', 'blank') : 'blank',
    dan: setting('guguDan', 'all'),
    answers: settingBool('guguAnswers', false)
  };
  if (guguState.dan !== 'all' && (parseInt(guguState.dan, 10) < 2 || parseInt(guguState.dan, 10) > 9)) guguState.dan = 'all';
  function renderGugudan() {
    noteSettings({ guguKind: guguState.kind, guguDan: String(guguState.dan),
      guguAnswers: guguState.answers ? '1' : '0' });
    var body = document.getElementById('guguSheetBody');
    var key = document.getElementById('guguAnswerKey');
    body.innerHTML = ''; key.innerHTML = '';
    var answers = [];
    var dans = guguState.dan === 'all' ? [2, 3, 4, 5, 6, 7, 8, 9] : [parseInt(guguState.dan, 10)];
    var title = { blank: '구구단 빈칸 완성표', table: '구구단 단표',
      speed: '구구단 속도 연습 30문제', sticker: '외운 단 색칠 스티커표' }[guguState.kind];
    document.getElementById('guguSheetTitle').textContent =
      title + (guguState.dan === 'all' ? ' (2~9단)' : ' (' + guguState.dan + '단)');
    if (guguState.kind === 'table') {
      var grid = el('div', 'gugu-table-grid');
      dans.forEach(function (dan) {
        var col = el('div', 'gugu-col');
        col.appendChild(el('h4', null, dan + '단'));
        for (var n = 1; n <= 9; n++) {
          col.appendChild(el('p', 'gugu-line', dan + ' × ' + n + ' = ' + (dan * n)));
        }
        grid.appendChild(col);
      });
      body.appendChild(grid);
    } else if (guguState.kind === 'blank') {
      var bgrid = el('div', 'gugu-table-grid');
      dans.forEach(function (dan) {
        var col = el('div', 'gugu-col');
        col.appendChild(el('h4', null, dan + '단'));
        for (var n = 1; n <= 9; n++) {
          var hide = (dan + n) % 3; /* 0: 답, 1: 뒤 숫자, 2: 앞 숫자 빈칸 */
          var text = hide === 0 ? dan + ' × ' + n + ' = □'
            : hide === 1 ? dan + ' × □ = ' + (dan * n)
            : '□ × ' + n + ' = ' + (dan * n);
          col.appendChild(el('p', 'gugu-line', text));
          answers.push(dan + '×' + n + '=' + (dan * n));
        }
        bgrid.appendChild(col);
      });
      body.appendChild(bgrid);
    } else if (guguState.kind === 'speed') {
      body.appendChild(el('p', 'sheet-note speed-note', '걸린 시간: ______분 ______초 · 맞힌 개수: ______ / 30'));
      var seen = {}, probs = [], guard = 0;
      while (probs.length < 30 && guard++ < 600) {
        var dan2 = pick(dans), n2 = rnd(2, 9), q = dan2 + ' × ' + n2;
        if (seen[q]) continue;
        seen[q] = true;
        probs.push({ q: q, a: dan2 * n2 });
      }
      var sgrid = el('div', 'math-grid');
      probs.forEach(function (pr, i) {
        var item = el('div', 'math-item');
        item.appendChild(el('span', 'write-num', String(i + 1)));
        item.appendChild(el('span', 'math-q', pr.q + ' ='));
        item.appendChild(el('span', 'math-blank'));
        sgrid.appendChild(item);
        answers.push((i + 1) + ') ' + pr.a);
      });
      body.appendChild(sgrid);
    } else {
      var table = el('table', 'plan-table sticker-table');
      var thead = el('thead'); var hrow = el('tr');
      hrow.appendChild(el('th', null, '단 \\ 곱하는 수'));
      for (var n3 = 1; n3 <= 9; n3++) hrow.appendChild(el('th', null, '×' + n3));
      thead.appendChild(hrow); table.appendChild(thead);
      var tbody = el('tbody');
      dans.forEach(function (dan) {
        var row = el('tr');
        row.appendChild(el('td', 'plan-time', dan + '단'));
        for (var n4 = 1; n4 <= 9; n4++) row.appendChild(el('td', 'sticker-cell', '☆'));
        tbody.appendChild(row);
      });
      table.appendChild(tbody);
      body.appendChild(table);
      body.appendChild(el('p', 'sheet-note', '외운 칸은 색칠하거나 스티커를 붙여 보세요. 한 줄을 다 외우면 그 단을 거꾸로도 물어보세요.'));
    }
    key.appendChild(el('h4', null, '정답'));
    var list = el('div', 'answer-list');
    answers.forEach(function (a) { list.appendChild(el('span', null, a)); });
    key.appendChild(list);
    document.getElementById('guguSheet').classList.toggle('show-answers',
      guguState.answers && answers.length > 0);
    syncHead();
  }
  var guguKindApi = chipGroup(document.getElementById('guguKindChips'),
    [{ value: 'blank', label: '빈칸 완성표' }, { value: 'table', label: '단표' },
     { value: 'speed', label: '속도 연습 30문제' }, { value: 'sticker', label: '스티커표' }],
    guguState.kind, function (v) { guguState.kind = v; renderGugudan(); });
  var guguDanApi = chipGroup(document.getElementById('guguDanChips'),
    [{ value: 'all', label: '2~9단 모두' }].concat(
      [2, 3, 4, 5, 6, 7, 8, 9].map(function (d) { return { value: String(d), label: d + '단' }; })),
    String(guguState.dan), function (v) { guguState.dan = v; renderGugudan(); });
  document.getElementById('guguNewBtn').addEventListener('click', renderGugudan);
  var guguAnswerApi = toggleChip(document.getElementById('guguAnswerToggle'), guguState.answers, function (on) {
    guguState.answers = on; renderGugudan();
  });
  renderGugudan();

  /* ------------------------------------------------------------------ */
  /* 7. 한글 기초 — 자음·모음 따라쓰기, 이름 쓰기, 획순 안내 */
  var CONSONANTS = [['ㄱ', '기역', '가방'], ['ㄴ', '니은', '나무'], ['ㄷ', '디귿', '다리'],
    ['ㄹ', '리을', '라면'], ['ㅁ', '미음', '모자'], ['ㅂ', '비읍', '바다'], ['ㅅ', '시옷', '사과'],
    ['ㅇ', '이응', '우유'], ['ㅈ', '지읒', '자동차'], ['ㅊ', '치읓', '치즈'], ['ㅋ', '키읔', '코끼리'],
    ['ㅌ', '티읕', '토끼'], ['ㅍ', '피읖', '포도'], ['ㅎ', '히읗', '해']];
  var VOWELS = [['ㅏ', '아', '아기'], ['ㅑ', '야', '야구'], ['ㅓ', '어', '어머니'], ['ㅕ', '여', '여우'],
    ['ㅗ', '오', '오리'], ['ㅛ', '요', '요리'], ['ㅜ', '우', '우산'], ['ㅠ', '유', '유리'],
    ['ㅡ', '으', '으뜸'], ['ㅣ', '이', '이불']];
  var STROKES = {
    'ㄱ': '가로 → 아래로', 'ㄴ': '아래로 → 오른쪽으로', 'ㄷ': '가로 → 아래로 → 가로',
    'ㄹ': '가로 → 아래 → 가로 → 아래 → 가로', 'ㅁ': '아래로 → 가로·아래 → 가로',
    'ㅂ': '아래로 → 아래로 → 가로 → 가로', 'ㅅ': '왼쪽 아래로 → 오른쪽 아래로',
    'ㅇ': '동그라미 한 번에', 'ㅈ': '가로 → 왼쪽 아래 → 오른쪽 아래',
    'ㅊ': '짧은 획 → 가로 → 왼쪽 아래 → 오른쪽 아래', 'ㅋ': 'ㄱ 먼저 → 가운데 가로',
    'ㅌ': 'ㄷ 먼저 → 가운데 가로', 'ㅍ': '가로 → 아래 → 아래 → 가로',
    'ㅎ': '짧은 획 → 가로 → 동그라미',
    'ㅏ': '세로 → 오른쪽 짧은 가로', 'ㅑ': '세로 → 오른쪽 가로 두 번',
    'ㅓ': '왼쪽 짧은 가로 → 세로', 'ㅕ': '왼쪽 가로 두 번 → 세로',
    'ㅗ': '짧은 세로 → 가로', 'ㅛ': '짧은 세로 두 번 → 가로',
    'ㅜ': '가로 → 아래 짧은 세로', 'ㅠ': '가로 → 아래 세로 두 번',
    'ㅡ': '가로 한 번', 'ㅣ': '세로 한 번'
  };
  var hangulState = {
    kind: ['consonant', 'vowel', 'name', 'stroke'].indexOf(setting('hangulKind', 'consonant')) !== -1
      ? setting('hangulKind', 'consonant') : 'consonant'
  };
  function traceRow(big, label, boxes) {
    var row = el('div', 'word-row');
    var main = el('div', 'word-main hangul-main');
    main.appendChild(el('span', 'hanja-char', big));
    main.appendChild(el('span', 'word-meaning', label));
    row.appendChild(main);
    var boxWrap = el('div', 'trace-boxes hangul-boxes');
    for (var i = 0; i < boxes; i++) {
      var box = el('span', 'trace-box');
      if (i === 0) box.appendChild(el('span', 'trace-char', big));
      boxWrap.appendChild(box);
    }
    row.appendChild(boxWrap);
    return row;
  }
  function renderHangul() {
    noteSettings({ hangulKind: hangulState.kind });
    var body = document.getElementById('hangulSheetBody');
    body.innerHTML = '';
    var titles = { consonant: '자음 따라쓰기', vowel: '모음 따라쓰기',
      name: '내 이름 쓰기', stroke: '획순 방향 안내' };
    document.getElementById('hangulSheetTitle').textContent = titles[hangulState.kind];
    if (hangulState.kind === 'consonant' || hangulState.kind === 'vowel') {
      (hangulState.kind === 'consonant' ? CONSONANTS : VOWELS).forEach(function (item) {
        body.appendChild(traceRow(item[0], item[1] + ' · ' + item[2], 4));
      });
    } else if (hangulState.kind === 'name') {
      var name = (nameInput && nameInput.value.trim()) || '내 이름';
      body.appendChild(el('p', 'sheet-note', '위에 이름을 넣으면 아래 칸에 연한 글씨로 나와요.'));
      name.split('').forEach(function (ch) {
        if (ch.trim()) body.appendChild(traceRow(ch, '이름 글자', 5));
      });
      body.appendChild(fieldRow('내 이름을 소개해요', 2));
    } else {
      body.appendChild(el('p', 'sheet-note', '획순은 위에서 아래로, 왼쪽에서 오른쪽으로가 기본이에요. 화살표 순서대로 천천히 써 보세요.'));
      CONSONANTS.concat(VOWELS).forEach(function (item) {
        var row = el('div', 'stroke-row');
        row.appendChild(el('span', 'hanja-char stroke-char', item[0]));
        row.appendChild(el('span', 'stroke-guide', STROKES[item[0]] || ''));
        var boxes = el('div', 'trace-boxes hangul-boxes');
        for (var i = 0; i < 2; i++) {
          var box = el('span', 'trace-box');
          if (i === 0) box.appendChild(el('span', 'trace-char', item[0]));
          boxes.appendChild(box);
        }
        row.appendChild(boxes);
        body.appendChild(row);
      });
    }
    syncHead();
  }
  window.__baeumRenderHangul = function () { if (hangulState.kind === 'name') renderHangul(); };
  var hangulKindApi = chipGroup(document.getElementById('hangulKindChips'),
    [{ value: 'consonant', label: '자음 14자' }, { value: 'vowel', label: '모음 10자' },
     { value: 'name', label: '이름 넣어 쓰기' }, { value: 'stroke', label: '획순 안내' }],
    hangulState.kind, function (v) { hangulState.kind = v; renderHangul(); });
  renderHangul();

  /* ------------------------------------------------------------------ */
  /* 8. 기록 — 일일 기록표·칭찬 스티커판·오답 노트 */
  var recordState = {
    kind: ['daily', 'sticker', 'wrong'].indexOf(setting('recordKind', 'daily')) !== -1
      ? setting('recordKind', 'daily') : 'daily'
  };
  function renderRecord() {
    noteSettings({ recordKind: recordState.kind });
    var body = document.getElementById('recordSheetBody');
    body.innerHTML = '';
    if (recordState.kind === 'daily') {
      document.getElementById('recordSheetTitle').textContent = '일일 학습 기록표';
      var table = el('table', 'plan-table record-table');
      var thead = el('thead'); var hrow = el('tr');
      ['날짜', '과목', '문제 수', '걸린 시간', '완료', '메모'].forEach(function (h) {
        hrow.appendChild(el('th', null, h));
      });
      thead.appendChild(hrow); table.appendChild(thead);
      var tbody = el('tbody');
      for (var r = 0; r < 14; r++) {
        var row = el('tr');
        for (var c = 0; c < 4; c++) row.appendChild(editableCell());
        row.appendChild(el('td', 'check-cell', '☐'));
        row.appendChild(editableCell());
        tbody.appendChild(row);
      }
      table.appendChild(tbody);
      body.appendChild(table);
    } else if (recordState.kind === 'sticker') {
      document.getElementById('recordSheetTitle').textContent = '칭찬 스티커판';
      body.appendChild(fieldRow('모으는 목표', 1));
      var grid = el('div', 'sticker-grid');
      for (var i = 1; i <= 30; i++) {
        var cell = el('div', 'sticker-slot');
        cell.appendChild(el('span', 'sticker-num', String(i)));
        cell.appendChild(el('span', 'sticker-star', '☆'));
        grid.appendChild(cell);
      }
      body.appendChild(grid);
      body.appendChild(fieldRow('다 모으면 하고 싶은 일', 1));
    } else {
      document.getElementById('recordSheetTitle').textContent = '오답 노트';
      var wtable = el('table', 'plan-table wrong-table');
      var whead = el('thead'); var whrow = el('tr');
      ['날짜·과목', '틀린 문제', '왜 틀렸나요?', '다시 풀기'].forEach(function (h) {
        whrow.appendChild(el('th', null, h));
      });
      whead.appendChild(whrow); wtable.appendChild(whead);
      var wbody = el('tbody');
      for (var r2 = 0; r2 < 8; r2++) {
        var wrow = el('tr');
        for (var c2 = 0; c2 < 4; c2++) wrow.appendChild(editableCell('wrong-cell'));
        wbody.appendChild(wrow);
      }
      wtable.appendChild(wbody);
      body.appendChild(wtable);
      body.appendChild(el('p', 'sheet-note', '틀린 이유는 계산 실수·문제 읽기·개념 헷갈림 중에서 골라 적어 보세요.'));
    }
    syncHead();
  }
  var recordKindApi = chipGroup(document.getElementById('recordKindChips'),
    [{ value: 'daily', label: '일일 기록표' }, { value: 'sticker', label: '칭찬 스티커판' },
     { value: 'wrong', label: '오답 노트' }], recordState.kind,
    function (v) { recordState.kind = v; renderRecord(); });
  renderRecord();

  /* ------------------------------------------------------------------ */
  /* 9. 실생활 — 시계 보기·화폐 계산·모눈종이 */
  var lifeState = {
    kind: ['clock', 'money', 'grid', 'square'].indexOf(setting('lifeKind', 'clock')) !== -1
      ? setting('lifeKind', 'clock') : 'clock',
    answers: settingBool('lifeAnswers', false)
  };
  function clockSvg(hour, minute, blank) {
    var cx = 60, cy = 60;
    var parts = ['<svg viewBox="0 0 120 120" class="clock-svg" role="img" aria-label="시계">',
      '<circle cx="60" cy="60" r="54" fill="#fff" stroke="#1e3a34" stroke-width="3"/>'];
    for (var n = 1; n <= 12; n++) {
      var ang = (n * 30 - 90) * Math.PI / 180;
      parts.push('<text x="' + (cx + 42 * Math.cos(ang)).toFixed(1) + '" y="' +
        (cy + 42 * Math.sin(ang) + 5).toFixed(1) +
        '" text-anchor="middle" font-size="13" font-weight="700" fill="#1e3a34">' + n + '</text>');
    }
    if (!blank) {
      var ha = ((hour % 12) * 30 + minute * 0.5 - 90) * Math.PI / 180;
      var ma = (minute * 6 - 90) * Math.PI / 180;
      parts.push('<line x1="60" y1="60" x2="' + (cx + 28 * Math.cos(ha)).toFixed(1) + '" y2="' +
        (cy + 28 * Math.sin(ha)).toFixed(1) + '" stroke="#1e3a34" stroke-width="5" stroke-linecap="round"/>');
      parts.push('<line x1="60" y1="60" x2="' + (cx + 42 * Math.cos(ma)).toFixed(1) + '" y2="' +
        (cy + 42 * Math.sin(ma)).toFixed(1) + '" stroke="#b3543f" stroke-width="3.5" stroke-linecap="round"/>');
    }
    parts.push('<circle cx="60" cy="60" r="4" fill="#1e3a34"/></svg>');
    return parts.join('');
  }
  function renderLife() {
    noteSettings({ lifeKind: lifeState.kind, lifeAnswers: lifeState.answers ? '1' : '0' });
    var body = document.getElementById('lifeSheetBody');
    var key = document.getElementById('lifeAnswerKey');
    body.innerHTML = ''; key.innerHTML = '';
    var answers = [];
    if (lifeState.kind === 'clock') {
      document.getElementById('lifeSheetTitle').textContent = '시계 보기 — 몇 시 몇 분인가요?';
      var grid = el('div', 'clock-grid');
      for (var i = 0; i < 8; i++) {
        var hour = rnd(1, 12), minute = pick([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55]);
        var item = el('div', 'clock-item');
        item.appendChild(el('span', 'write-num', String(i + 1)));
        var holder = el('div', 'clock-holder');
        holder.innerHTML = clockSvg(hour, minute, false);
        item.appendChild(holder);
        item.appendChild(el('p', 'clock-answer-line', '____시 ____분'));
        grid.appendChild(item);
        answers.push((i + 1) + ') ' + hour + '시 ' + minute + '분');
      }
      body.appendChild(grid);
      body.appendChild(el('h4', 'life-subtitle', '바늘 그리기'));
      var grid2 = el('div', 'clock-grid');
      for (var j = 0; j < 4; j++) {
        var h2 = rnd(1, 12), m2 = pick([0, 15, 30, 45]);
        var item2 = el('div', 'clock-item');
        item2.appendChild(el('span', 'write-num', String(j + 1)));
        var holder2 = el('div', 'clock-holder');
        holder2.innerHTML = clockSvg(h2, m2, true);
        item2.appendChild(holder2);
        item2.appendChild(el('p', 'clock-answer-line', h2 + '시 ' + m2 + '분 바늘 그리기'));
        grid2.appendChild(item2);
      }
      body.appendChild(grid2);
    } else if (lifeState.kind === 'money') {
      document.getElementById('lifeSheetTitle').textContent = '화폐 계산 — 모두 얼마인가요?';
      var coins = [1000, 500, 100, 50, 10];
      var names = { 1000: '1000원 지폐', 500: '500원 동전', 100: '100원 동전', 50: '50원 동전', 10: '10원 동전' };
      for (var k = 0; k < 10; k++) {
        var picked = shuffle(coins).slice(0, rnd(2, 3));
        var total = 0, desc = [];
        picked.forEach(function (coin) {
          var cnt = rnd(1, 4);
          total += coin * cnt;
          desc.push(names[coin] + ' ' + cnt + '개');
        });
        var row = el('div', 'write-row');
        row.appendChild(el('span', 'write-num', String(k + 1)));
        row.appendChild(el('span', 'money-q', desc.join(' + ') + ' ='));
        var line = el('div', 'write-line money-line');
        line.appendChild(el('span', 'money-unit', '원'));
        row.appendChild(line);
        body.appendChild(row);
        answers.push((k + 1) + ') ' + total.toLocaleString('ko-KR') + '원');
      }
      body.appendChild(el('p', 'sheet-note', '큰 돈부터 차례로 더하면 실수가 줄어요.'));
    } else {
      var square = lifeState.kind === 'square';
      document.getElementById('lifeSheetTitle').textContent = square ? '칸종이' : '모눈종이';
      body.appendChild(el('div', square ? 'square-paper' : 'grid-paper'));
      body.appendChild(el('p', 'sheet-note', square
        ? '한 칸에 한 글자씩 또박또박 써 보세요.'
        : '도형 그리기, 그래프, 글씨 연습에 써 보세요.'));
    }
    key.appendChild(el('h4', null, '정답'));
    var list = el('div', 'answer-list');
    answers.forEach(function (a) { list.appendChild(el('span', null, a)); });
    key.appendChild(list);
    document.getElementById('lifeSheet').classList.toggle('show-answers',
      lifeState.answers && answers.length > 0);
    syncHead();
  }
  var lifeKindApi = chipGroup(document.getElementById('lifeKindChips'),
    [{ value: 'clock', label: '시계 보기' }, { value: 'money', label: '화폐 계산' },
     { value: 'grid', label: '모눈종이' }, { value: 'square', label: '칸종이' }], lifeState.kind,
    function (v) { lifeState.kind = v; renderLife(); });
  document.getElementById('lifeNewBtn').addEventListener('click', renderLife);
  var lifeAnswerApi = toggleChip(document.getElementById('lifeAnswerToggle'), lifeState.answers, function (on) {
    lifeState.answers = on; renderLife();
  });
  renderLife();

  /* ------------------------------------------------------------------ */
  /* 10. 시즌 — 개학 체크리스트·방학 확장·시험 2주 준비표 */
  var seasonState = {
    kind: ['school', 'vacation', 'exam'].indexOf(setting('seasonKind', 'school')) !== -1
      ? setting('seasonKind', 'school') : 'school'
  };
  function checklist(groups) {
    var wrap = el('div', 'checklist-groups');
    groups.forEach(function (group) {
      var box = el('div', 'checklist-group');
      box.appendChild(el('h4', null, group[0]));
      group[1].forEach(function (item) {
        var row = el('label', 'checklist-row');
        var input = document.createElement('input');
        input.type = 'checkbox';
        row.appendChild(input);
        row.appendChild(el('span', null, item));
        box.appendChild(row);
      });
      wrap.appendChild(box);
    });
    return wrap;
  }
  function renderSeason() {
    noteSettings({ seasonKind: seasonState.kind });
    var body = document.getElementById('seasonSheetBody');
    body.innerHTML = '';
    if (seasonState.kind === 'school') {
      document.getElementById('seasonSheetTitle').textContent = '개학 준비 체크리스트';
      body.appendChild(checklist([
        ['준비물', ['책가방·필통 정리', '연필·지우개·자', '실내화와 실내화 주머니', '물통', '알림장·숙제 확인']],
        ['생활 리듬', ['일찍 자고 일찍 일어나기', '아침밥 먹기', '등교 길 안전 확인', '학원·방과후 시간표 확인']],
        ['마음 준비', ['새 학년 목표 한 가지', '친구에게 먼저 인사하기', '선생님께 궁금한 것 적기']]
      ]));
      body.appendChild(fieldRow('새 학년 목표', 2));
    } else if (seasonState.kind === 'vacation') {
      document.getElementById('seasonSheetTitle').textContent = '방학 계획 확장표';
      body.appendChild(fieldRow('이번 방학 목표', 2));
      var table = el('table', 'plan-table');
      var thead = el('thead'); var hrow = el('tr');
      ['주차', '공부 계획', '해 보고 싶은 일', '끝냈어요'].forEach(function (h) {
        hrow.appendChild(el('th', null, h));
      });
      thead.appendChild(hrow); table.appendChild(thead);
      var tbody = el('tbody');
      for (var w = 1; w <= 6; w++) {
        var row = el('tr');
        row.appendChild(el('td', 'plan-time', w + '주차'));
        row.appendChild(editableCell());
        row.appendChild(editableCell());
        row.appendChild(el('td', 'check-cell', '☐'));
        tbody.appendChild(row);
      }
      table.appendChild(tbody);
      body.appendChild(table);
      body.appendChild(fieldRow('방학이 끝나면 자랑하고 싶은 것', 2));
    } else {
      document.getElementById('seasonSheetTitle').textContent = '중간·기말 2주 준비표';
      body.appendChild(fieldRow('시험 과목과 날짜', 2));
      var etable = el('table', 'plan-table');
      var ehead = el('thead'); var ehrow = el('tr');
      ['남은 날', '오늘 공부할 것', '복습했어요'].forEach(function (h) {
        ehrow.appendChild(el('th', null, h));
      });
      ehead.appendChild(ehrow); etable.appendChild(ehead);
      var ebody = el('tbody');
      for (var d = 14; d >= 1; d--) {
        var erow = el('tr');
        erow.appendChild(el('td', 'plan-time', 'D-' + d));
        erow.appendChild(editableCell());
        erow.appendChild(el('td', 'check-cell', '☐'));
        ebody.appendChild(erow);
      }
      etable.appendChild(ebody);
      body.appendChild(etable);
      body.appendChild(el('p', 'sheet-note', '전날은 새 문제보다 틀렸던 문제와 교과서 굵은 글씨를 다시 보세요.'));
    }
    syncHead();
  }
  var seasonKindApi = chipGroup(document.getElementById('seasonKindChips'),
    [{ value: 'school', label: '개학 준비' }, { value: 'vacation', label: '방학 계획 확장' },
     { value: 'exam', label: '시험 2주 준비' }], seasonState.kind,
    function (v) { seasonState.kind = v; renderSeason(); });
  renderSeason();

  /* ------------------------------------------------------------------ */
  /* 11. 학년 세트 — 프리셋을 적용한 양식들을 한 장 묶음으로 모은다 */
  var setState = {
    grade: ['preschool', 'g12', 'g34', 'g56'].indexOf(setting('setGrade', 'g12')) !== -1
      ? setting('setGrade', 'g12') : 'g12'
  };
  var SET_LABEL = { preschool: '유아·예비초 세트', g12: '초1~2 세트', g34: '초3~4 세트', g56: '초5~6 세트' };
  function applySetPreset() {
    if (setState.grade === 'preschool') {
      hangulKindApi.set('consonant', true);
      recordKindApi.set('sticker', true);
      planKindApi.set('day', true);
      return [['hangulSheet', '한글 따라쓰기'], ['recordSheet', '칭찬 스티커판'], ['planSheet', '하루 생활계획표']];
    }
    if (setState.grade === 'g12') {
      dictGradeApi.set('1', true); dictLevelApi.set(0, true); dictModeApi.set('normal', true);
      mathGradeApi.set(1, true); mathCountApi.set(10, true);
      mathLevelApi.set('basic', true); mathTypeApi.set('mixed', true);
      hangulKindApi.set('name', true);
      return [['dictSheet', '받아쓰기 1학년 1급'], ['mathSheet', '연산 1학년 10문제'], ['hangulSheet', '이름 쓰기']];
    }
    if (setState.grade === 'g34') {
      guguKindApi.set('speed', true); guguDanApi.set('all', true);
      mathGradeApi.set(3, true); mathCountApi.set(20, true);
      mathLevelApi.set('basic', true); mathTypeApi.set('mixed', true);
      bookKindApi.set('young', true);
      return [['guguSheet', '구구단 속도 연습'], ['mathSheet', '연산 3학년 20문제'], ['bookSheet', '독서록']];
    }
    mathGradeApi.set(5, true); mathCountApi.set(20, true);
    mathLevelApi.set('advanced', true); mathTypeApi.set('mixed', true);
    wordKindApi.set('hanja', true); hanjaLevelApi.set('6', true);
    bookKindApi.set('old', true);
    return [['mathSheet', '연산 5학년 응용 20문제'], ['wordSheet', '한자 6급 연습지'], ['bookSheet', '독서록 고학년용']];
  }
  function renderSet() {
    noteSettings({ setGrade: setState.grade });
    /* 프리셋은 세트 묶음을 만들 때만 적용하고, 끝나면 사용자가 고른
       각 양식 설정을 그대로 되돌린다(공유 링크·저장 설정이 덮이지 않게). */
    var before = {
      dictGrade: dictState.grade, dictLevel: dictState.level, dictMode: dictState.mode,
      mathGrade: mathState.grade, mathCount: mathState.count, mathLevel: mathState.level,
      mathType: mathState.type, mathLayout: mathState.layout,
      hangulKind: hangulState.kind, recordKind: recordState.kind, planKind: planState.kind,
      guguKind: guguState.kind, guguDan: guguState.dan, bookKind: bookState.kind,
      wordKind: wordState.kind, hanjaLevel: wordState.level
    };
    var sheets = applySetPreset();
    document.getElementById('setSheetTitle').textContent = SET_LABEL[setState.grade] + ' — 하루 10분 묶음';
    var body = document.getElementById('setSheetBody');
    body.innerHTML = '';
    body.appendChild(el('p', 'sheet-note', '아래 양식들을 차례로 풀어 보세요. 세트 인쇄를 누르면 묶음 전체가 인쇄됩니다.'));
    sheets.forEach(function (pair, i) {
      var src = document.getElementById(pair[0]);
      if (!src) return;
      var wrap = el('div', 'set-sheet');
      wrap.appendChild(el('h4', 'set-sheet-label', (i + 1) + '. ' + pair[1]));
      var clone = src.cloneNode(true);
      clone.removeAttribute('id');
      clone.querySelectorAll('[id]').forEach(function (n) { n.removeAttribute('id'); });
      clone.querySelectorAll('[contenteditable]').forEach(function (n) {
        n.removeAttribute('contenteditable');
      });
      wrap.appendChild(clone);
      body.appendChild(wrap);
    });
    dictGradeApi.set(before.dictGrade, true);
    dictLevelApi.set(before.dictLevel, true);
    dictModeApi.set(before.dictMode, true);
    mathGradeApi.set(before.mathGrade, true);
    mathCountApi.set(before.mathCount, true);
    mathLevelApi.set(before.mathLevel, true);
    mathTypeApi.set(before.mathType, true);
    mathLayoutApi.set(before.mathLayout, true);
    hangulKindApi.set(before.hangulKind, true);
    recordKindApi.set(before.recordKind, true);
    planKindApi.set(before.planKind, true);
    guguKindApi.set(before.guguKind, true);
    guguDanApi.set(before.guguDan, true);
    bookKindApi.set(before.bookKind, true);
    wordKindApi.set(before.wordKind, true);
    hanjaLevelApi.set(before.hanjaLevel, true);
    noteSettings({ setGrade: setState.grade });
    syncHead();
  }
  window.__baeumRenderSet = renderSet;
  var setGradeApi = chipGroup(document.getElementById('setGradeChips'),
    [{ value: 'preschool', label: '유아·예비초' }, { value: 'g12', label: '초1~2' },
     { value: 'g34', label: '초3~4' }, { value: 'g56', label: '초5~6' }], setState.grade,
    function (v) { setState.grade = v; renderSet(); });
  document.getElementById('setRefreshBtn').addEventListener('click', renderSet);
  renderSet();

  /* 공유 링크·앵커로 들어온 경우 해당 양식으로 스크롤 */
  if (window.location.hash) {
    var target = document.querySelector(window.location.hash);
    if (target) setTimeout(function () { target.scrollIntoView(); }, 60);
  }


  syncHead();
})();
