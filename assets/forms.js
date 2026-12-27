/* 배움지도 인쇄 양식 — 받아쓰기·연산·한자/영단어·독서록·계획표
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
      b.setAttribute('aria-pressed', opt.value === initial ? 'true' : 'false');
      b.addEventListener('click', function () {
        buttons.forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
        b.setAttribute('aria-pressed', 'true');
        onChange(opt.value);
      });
      container.appendChild(b);
      return b;
    });
  }
  function toggleChip(button, initial, onChange) {
    var state = !!initial;
    button.setAttribute('aria-pressed', state ? 'true' : 'false');
    button.addEventListener('click', function () {
      state = !state;
      button.setAttribute('aria-pressed', state ? 'true' : 'false');
      onChange(state);
    });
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
  if (nameInput) nameInput.addEventListener('input', syncHead);
  if (dateInput) dateInput.addEventListener('input', syncHead);

  /* 양식 한 장만 인쇄 */
  document.querySelectorAll('[data-print-sheet]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var section = document.getElementById(btn.getAttribute('data-print-sheet'));
      if (!section) return;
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
    ]
  };
  var dictState = { grade: '1', level: 0, trace: false };
  function renderDictation() {
    var sentences = DICTATION[dictState.grade][dictState.level];
    var readList = document.getElementById('dictReadList');
    readList.innerHTML = '';
    sentences.forEach(function (s, i) {
      readList.appendChild(el('li', null, (i + 1) + '. ' + s));
    });
    document.getElementById('dictSheetTitle').textContent =
      '받아쓰기 ' + dictState.grade + '학년 ' + (dictState.level + 1) + '급';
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
  chipGroup(document.getElementById('dictGradeChips'),
    [{ value: '1', label: '1학년' }, { value: '2', label: '2학년' }], '1',
    function (v) { dictState.grade = v; renderDictation(); });
  chipGroup(document.getElementById('dictLevelChips'),
    [0, 1, 2, 3, 4].map(function (i) { return { value: i, label: (i + 1) + '급' }; }), 0,
    function (v) { dictState.level = v; renderDictation(); });
  toggleChip(document.getElementById('dictTraceToggle'), false, function (on) {
    dictState.trace = on; renderDictation();
  });
  toggleChip(document.getElementById('dictReadToggle'), true, function (on) {
    document.getElementById('dictReadBox').hidden = !on;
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
  var MATH_LABEL = {
    1: '한 자리 덧셈·뺄셈', 2: '두 자리 덧셈·뺄셈과 구구단', 3: '세 자리 덧셈·뺄셈, 곱셈과 나눗셈',
    4: '두 자리 곱셈, 나눗셈, 분수 덧셈·뺄셈', 5: '소수 계산과 분수 덧셈', 6: '분수 곱셈·나눗셈과 소수 나눗셈'
  };
  var mathState = { grade: 2, answers: false };
  function renderMath() {
    document.getElementById('mathSheetTitle').textContent =
      '연산 학습지 ' + mathState.grade + '학년 — ' + MATH_LABEL[mathState.grade];
    var seen = {}, problems = [], guard = 0;
    while (problems.length < 20 && guard++ < 400) {
      var p = mathProblem(mathState.grade);
      if (seen[p.q]) continue;
      seen[p.q] = true;
      problems.push(p);
    }
    var body = document.getElementById('mathSheetBody');
    body.innerHTML = '';
    problems.forEach(function (p, i) {
      var item = el('div', 'math-item');
      item.appendChild(el('span', 'write-num', String(i + 1)));
      item.appendChild(el('span', 'math-q', p.q + ' ='));
      item.appendChild(el('span', 'math-blank'));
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
  chipGroup(document.getElementById('mathGradeChips'),
    [1, 2, 3, 4, 5, 6].map(function (g) { return { value: g, label: g + '학년' }; }), 2,
    function (v) { mathState.grade = v; renderMath(); });
  document.getElementById('mathNewBtn').addEventListener('click', renderMath);
  toggleChip(document.getElementById('mathAnswerToggle'), false, function (on) {
    mathState.answers = on;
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
  var wordState = { kind: 'hanja', level: '8', topic: '동물', random: false, hide: false };
  function renderWords() {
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
  chipGroup(document.getElementById('wordKindChips'),
    [{ value: 'hanja', label: '한자 급수' }, { value: 'eng', label: '영단어' }], 'hanja',
    function (v) { wordState.kind = v; renderWords(); });
  chipGroup(document.getElementById('hanjaLevelChips'),
    [{ value: '8', label: '8급' }, { value: '7', label: '7급' }, { value: '6', label: '6급' }], '8',
    function (v) { wordState.level = v; renderWords(); });
  chipGroup(document.getElementById('engTopicChips'),
    Object.keys(WORDS).map(function (t) { return { value: t, label: t }; }), '동물',
    function (v) { wordState.topic = v; renderWords(); });
  toggleChip(document.getElementById('wordRandomToggle'), false, function (on) {
    wordState.random = on; renderWords();
  });
  toggleChip(document.getElementById('wordHideToggle'), false, function (on) {
    wordState.hide = on; renderWords();
  });
  document.getElementById('wordNewBtn').addEventListener('click', renderWords);
  renderWords();

  /* ------------------------------------------------------------------ */
  /* 4. 독서록 */
  var bookState = { kind: 'young' };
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
    var body = document.getElementById('bookSheetBody');
    body.innerHTML = '';
    document.getElementById('bookSheetTitle').textContent =
      bookState.kind === 'young' ? '독서록 — 저학년용' : '독서록 — 고학년용';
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
  chipGroup(document.getElementById('bookKindChips'),
    [{ value: 'young', label: '저학년용 (그림+한 줄)' }, { value: 'old', label: '고학년용 (줄글)' }], 'young',
    function (v) { bookState.kind = v; renderBook(); });
  renderBook();

  /* ------------------------------------------------------------------ */
  /* 5. 방학·생활계획표 */
  var planState = { kind: 'day' };
  function editableCell(cls) {
    var td = el('td', cls || null);
    td.setAttribute('contenteditable', 'true');
    return td;
  }
  function renderPlan() {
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
  chipGroup(document.getElementById('planKindChips'),
    [{ value: 'day', label: '하루 생활계획표' }, { value: 'vacation', label: '방학 계획표' }], 'day',
    function (v) { planState.kind = v; renderPlan(); });
  renderPlan();

  syncHead();
})();
