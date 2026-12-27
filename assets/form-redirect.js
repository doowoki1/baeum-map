/* 양식별 공유 페이지(forms-<양식>.html)에서 설정 쿼리를 그대로 들고
   forms.html의 해당 양식으로 이동한다. */
(function () {
  'use strict';
  var script = document.currentScript;
  var target = script && script.getAttribute('data-form-target');
  if (!target) return;
  window.location.replace('forms.html' + window.location.search + '#' + target);
})();
