/* DS для аналитиков — главная, заметки, статистика, шпаргалка. */
(function () {
  'use strict';

  var D = window.DSC, u = D.u, P = D.Progress;
  var $ = u.$, $$ = u.$$, el = u.el, esc = u.esc, ROOT = D.ROOT;
  var page = document.body.dataset.page;
  var reportChecks = ['run', 'conclusions'];
  var graduationChecks = ['stage-1', 'stage-2', 'stage-3', 'stage-4', 'stage-5'];
  function projectChecks(lesson) {
    return lesson === 'ch15/06-final-project' ? graduationChecks : reportChecks;
  }

  function fmtDate(s) { return new Date(s.length === 10 ? s + 'T00:00' : s).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' }); }

  // ---------- сводка по прогрессу ----------
  function summary() {
    var tasks = D.allTasks();
    var solved = tasks.filter(function (x) { return P.isSolved(x.key); });
    var clean = solved.filter(function (x) { return !(P.task(x.key).help); });
    var lessonsReady = 0, lessonsDone = 0;
    D.COURSE.forEach(function (ch) {
      ch.lessons.forEach(function (ls) {
        if (!ls.tasks.length) return;
        lessonsReady++;
        var p = D.lessonProgress(ch.id + '/' + ls.id, ls.tasks);
        if (p.complete) lessonsDone++;
      });
    });
    // решено по дням (первое решение задачи)
    var byDay = {};
    solved.forEach(function (x) { var d = u.dayStr(new Date(P.task(x.key).solved)); byDay[d] = (byDay[d] || 0) + 1; });
    // серия: дни подряд до сегодня (или до вчера, если сегодня ещё ничего)
    var streak = 0, d = new Date();
    if (!byDay[u.dayStr(d)]) d.setDate(d.getDate() - 1);
    while (byDay[u.dayStr(d)]) { streak++; d.setDate(d.getDate() - 1); }
    return { tasks: tasks, solved: solved, clean: clean, lessonsReady: lessonsReady, lessonsDone: lessonsDone, byDay: byDay, streak: streak };
  }

  function reviewList(host, limit) {
    var due = P.dueList();
    host.textContent = '';
    if (!due.length) return 0;
    var box = el('section', 'review');
    box.innerHTML = '<div class="review-head"><h2>Повторить сегодня</h2><span class="muted">' + due.length + ' ' +
      u.plural(due.length, 'задача', 'задачи', 'задач') + ' — решите заново без подсказок</span></div>';
    var ol = el('ol', 'review-list');
    due.slice(0, limit || 50).forEach(function (x) {
      var e = P.task(x.key);
      var li = el('li'); var a = el('a'); a.href = x.url;
      a.innerHTML = '<span class="rt">' + esc(x.t.title) + '</span><span class="rl">' + esc(x.ls.n + '. ' + x.ls.title) + '</span>' +
        '<span class="rw">' + (e.help === 2 ? 'было по решению' : e.help === 1 ? 'было с подсказкой' : 'на повторение') + '</span>';
      li.appendChild(a); ol.appendChild(li);
    });
    box.appendChild(ol);
    if (due.length > (limit || 50)) box.appendChild(el('p', 'muted', 'И ещё ' + (due.length - limit) + ' — на странице статистики.'));
    host.appendChild(box);
    return due.length;
  }

  // ---------- главная ----------
  function home() {
    function render() {
      var last = P.state.last;
      var e = last && (D.lessonEntry(last.lesson) || D.examEntry(last.lesson));
      var step = e && (e.ls || e.ex);
      var routeChapter = last && D.routeChapter(last.lesson);
      var isIntro = routeChapter && last.lesson === routeChapter.id + '/_intro';
      var isTest = routeChapter && last.lesson === routeChapter.id + '/test';
      var resumeCore = D.coreOnly() && routeChapter && routeChapter.routeAware && e && e.ls && !e.ls.core;
      var anchor = last && last.anchor;
      if (isIntro) step = { title: routeChapter.title, url: routeChapter.intro };
      if (isTest) {
        step = D.chapterTestStep(routeChapter);
        if (D.coreOnly() && routeChapter.routeAware && !routeChapter.test.coreQuestions.includes(anchor)) anchor = '';
      }
      if (resumeCore) {
        step = D.nextCoreStep(routeChapter, e.ls);
        anchor = '';
      }
      var task = step && (step.tasks || []).find(function (t) { return 'task-' + t.id === anchor; });
      var chapter = e ? e.ch : routeChapter;
      $('#resume').hidden = false;
      $('#resume-label').textContent = step ? 'Продолжить' : 'С чего начать';
      $('#resume-title').textContent = step ? 'Глава ' + chapter.n + (step.n ? ' · Урок ' + step.n : '') + '. ' + step.title : 'Глава 1. Python для аналитика';
      $('#resume-where').textContent = step ? (resumeCore ? 'Следующий шаг основного пути' : task ? 'с задачи «' + task.title + '»' : '') :
        'Первый отчёт по заказам · Можно начать с короткой диагностики';
      $('#resume-link').textContent = !step ? 'К первой главе' : e && e.ex ? 'Открыть контрольную' :
        isTest || resumeCore && !step.n ? 'Открыть тест' : isIntro ? 'Открыть введение' : 'Открыть урок';
      $('#resume-link').href = step ? step.url + (anchor ? '#' + anchor : '') : 'ch01/index.html';
      var s = summary();
      $('#stats').innerHTML = '<div><b>' + s.lessonsDone + ' / ' + s.lessonsReady + '</b>уроков пройдено</div>' +
        '<div><b>' + s.solved.length + ' / ' + s.tasks.length + '</b>задач решено</div>' +
        '<div><b>' + s.streak + '</b>' + u.plural(s.streak, 'день', 'дня', 'дней') + ' подряд</div>';
      reviewList($('#review'), 6);
      var cp = $('.core-path');
      if (cp) {
        var keys = (cp.dataset.coreKeys || '').split(' ').filter(Boolean), cdone = 0, cstart = 0;
        keys.forEach(function (k) { var e2 = D.lessonEntry(k); if (!e2) return; var q = D.lessonProgress(k, e2.ls.tasks); if (q.complete) cdone++; else if (q.started) cstart++; });
        $('i', cp).style.width = (keys.length ? 100 * cdone / keys.length : 0) + '%';
        $('#core-progress').textContent = 'пройдено ' + cdone + ' из ' + keys.length + (cstart ? ' · начато ' + cstart : '');
      }
      D.markDots(document);
      D.markAutumnProject(document);
      ['ii', 'iii', 'iv'].forEach(function (id) {
        var stage = $('#stage-' + id);
        var complete = $$('[data-stage-project]', stage).map(function (project) {
          var progress = D.projectProgress(project.dataset.stageProject, projectChecks(project.dataset.stageProject));
          $$('[data-project-status]', project).forEach(function (status) {
            status.textContent = progress[status.dataset.projectStatus];
          });
          return progress.complete;
        }).every(Boolean);
        $('[data-stage-' + id + '-status]', stage).textContent = complete ? 'Этап завершён.' : 'Этап ещё в работе.';
      });
      if (D.treeFocus && last && last.lesson) D.treeFocus(last.lesson.split('/')[0]);
      $('#storage-note').textContent = P.mode === 'file'
        ? 'Прогресс и заметки сохраняются в файл progress/progress.json в папке курса.'
        : 'Прогресс хранится только в этом браузере — открывайте курс через ' + D.launcher + ', чтобы он сохранялся в файл.';
    }
    $('#export-btn').onclick = D.exportProgress;
    $('#import-file').onchange = function (ev) { var f = ev.target.files[0]; if (f) D.importProgress(f); };
    P.init().then(render); render();
    P.onChange(render);
    document.addEventListener('course-route-change', render);
  }

  // ---------- заметки ----------
  function notes() {
    function render() {
      var host = $('#notes-list'); host.textContent = '';
      var any = false, md = ['# Мои заметки — Data Science для аналитиков', ''];
      D.COURSE.forEach(function (ch) {
        ch.lessons.forEach(function (ls) {
          var n = P.state.notes[ch.id + '/' + ls.id];
          if (!n || !n.text.trim()) return;
          any = true;
          var card = el('article', 'note-card');
          card.innerHTML = '<div class="eyebrow">Глава ' + ch.n + ' · ' + esc(fmtDate(n.t)) + '</div><h2><a href="' + ROOT + ls.url + '#notes">' +
            esc(ls.n + '. ' + ls.title) + '</a></h2>';
          var body = el('div', 'note-text', n.text); card.appendChild(body);
          host.appendChild(card);
          md.push('## Глава ' + ch.n + ', урок ' + ls.n + '. ' + ls.title, '', n.text.trim(), '');
        });
      });
      if (!any) host.appendChild(el('p', 'muted', 'Заметок пока нет. Их можно писать в конце каждого урока — блок «Мои заметки».'));
      $('#notes-export').hidden = !any;
      $('#notes-export').onclick = function () {
        var blob = new Blob([md.join('\n')], { type: 'text/markdown' });
        var a = el('a'); a.href = URL.createObjectURL(blob); a.download = 'заметки-ds-course.md'; document.body.appendChild(a); a.click(); a.remove();
      };
    }
    P.init().then(render); render(); P.onChange(render);
  }

  // ---------- статистика ----------
  function projectForecast(host, lesson, title, preparation, checks) {
    var status = D.projectProgress(lesson, checks);
    host.hidden = status.complete;
    if (host.hidden) return;
    var link = el('a', '', title);
    link.href = lesson + '.html#project-review';
    var pending = [];
    if (!status.prepared) pending.push(preparation);
    if (status.remaining) pending.push('самопроверка (' + status.remaining + ' из ' + checks.length + ' пунктов ещё открыты)');
    host.replaceChildren(link, ' — ' + pending.join(' и ') + '.');
  }

  function stats() {
    function render() {
      var s = summary();
      var tiles = [
        [s.solved.length + ' / ' + s.tasks.length, 'задач решено'],
        [s.lessonsDone + ' / ' + s.lessonsReady, 'уроков пройдено'],
        [s.streak, u.plural(s.streak, 'день', 'дня', 'дней') + ' подряд'],
        [s.solved.length ? Math.round(100 * s.clean.length / s.solved.length) + '%' : '—', 'решено без подсказок']
      ];
      $('#tiles').innerHTML = tiles.map(function (t) { return '<div class="tile"><b>' + t[0] + '</b><span>' + t[1] + '</span></div>'; }).join('');

      // столбики: задач в день за 30 дней
      var days = [], max = 1;
      for (var i = 29; i >= 0; i--) { var d = new Date(); d.setDate(d.getDate() - i); var k = u.dayStr(d); days.push([d, s.byDay[k] || 0]); max = Math.max(max, s.byDay[k] || 0); }
      var top = Math.max(4, Math.ceil(max / 4) * 4);
      var chart = $('#chart'); chart.innerHTML = '';
      var plot = el('div', 'bars'); plot.setAttribute('role', 'img');
      plot.setAttribute('aria-label', 'Решено задач по дням за последние 30 дней, всего ' + days.reduce(function (a, x) { return a + x[1]; }, 0));
      [top, top / 2, 0].forEach(function (v) { var g = el('div', 'grid-line'); g.style.bottom = (100 * v / top) + '%'; g.dataset.v = v; plot.appendChild(g); });
      days.forEach(function (x, i) {
        var col = el('div', 'bar-col');
        var label = x[0].toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' }) + ': ' + x[1] + ' ' + u.plural(x[1], 'задача', 'задачи', 'задач');
        col.dataset.tip = label; col.setAttribute('aria-label', label); col.tabIndex = 0;
        var b = el('i'); b.style.height = (100 * x[1] / top) + '%'; if (!x[1]) b.className = 'zero';
        col.appendChild(b); plot.appendChild(col);
      });
      chart.appendChild(plot);
      var axis = el('div', 'bars-axis');
      [days[0][0], days[14][0], days[29][0]].forEach(function (d, i) { var sp = el('span', '', i === 2 ? 'сегодня' : d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })); axis.appendChild(sp); });
      chart.appendChild(axis);
      $('#chart-table').innerHTML = '<table><thead><tr><th>День</th><th>Решено</th></tr></thead><tbody>' +
        days.filter(function (x) { return x[1]; }).map(function (x) { return '<tr><td>' + x[0].toLocaleDateString('ru-RU') + '</td><td>' + x[1] + '</td></tr>'; }).join('') + '</tbody></table>';

      // темп и прогноз по готовым урокам
      // окно темпа: 14 дней, но не раньше первого решения (иначе в начале курса темп занижен)
      var routeTasks = D.coreOnly() ? s.tasks.filter(function (x) { return x.ls.core && x.t.level !== 'star'; }) : s.tasks;
      var routeSolved = routeTasks.filter(function (x) { return P.isSolved(x.key); });
      var solvedDates = routeSolved.map(function (x) { return P.task(x.key).solved; }).sort();
      var first = solvedDates[0];
      var span = first ? Math.min(14, Math.floor((new Date(u.dayStr()) - new Date(u.dayStr(new Date(first)))) / 864e5) + 1) : 14;
      var cutoff = u.addDays(1 - span);
      var lastN = solvedDates.filter(function (date) { return u.dayStr(new Date(date)) >= cutoff; }).length;
      var left = routeTasks.length - routeSolved.length;
      var pace = lastN / span;
      var forecast = $('#forecast');
      forecast.dataset.remaining = String(left);
      var remaining = 'На выбранном пути осталось ' + left + ' ' + u.plural(left, 'задача', 'задачи', 'задач') + '.';
      if (!routeSolved.length) forecast.textContent = remaining + ' Темп появится после первых решений.';
      else if (!left) forecast.textContent = 'Все задачи выбранного пути решены.';
      else if (!pace) forecast.textContent = 'За последние две недели задач не было. ' + remaining;
      else {
        var daysLeft = Math.ceil(left / pace), end = new Date(); end.setDate(end.getDate() + daysLeft);
        forecast.innerHTML = 'Темп за ' + span + ' ' + u.plural(span, 'день', 'дня', 'дней') + ' — <b>' + pace.toFixed(1).replace('.', ',') + '</b> задачи в день. ' +
          remaining + ' При этом темпе потребуется примерно <b>' + daysLeft + ' ' + u.plural(daysLeft, 'день', 'дня', 'дней') +
          '</b>, до ' + end.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' }) + '.';
      }
      projectForecast($('#project-forecast'), 'ch02/09-project', 'Отчёт по продажам', 'подготовка блокнота и README', D.autumnChecks);
      projectForecast($('#delivery-project-forecast'), 'ch04/09-project', 'Отчёт по доставкам', 'подготовка блокнота по шагам 1–8', reportChecks);
      projectForecast($('#experiment-project-forecast'), 'ch05/09-project', 'Решение по эксперименту', 'подготовка блокнота и трёх предложений руководителю', reportChecks);
      projectForecast($('#churn-project-forecast'), 'ch06/09-project', 'Отчёт по оттоку гостей', 'подготовка блокнота со сравнением очередей и декабрьской выдачей', reportChecks);
      projectForecast($('#catering-project-forecast'), 'ch07/09-project', 'Очереди заявок на кейтеринг', 'подготовка блокнота и комплекта для передачи', reportChecks);
      $$('[data-project-forecast]').forEach(function (host) {
        var data = host.dataset;
        projectForecast(host, data.projectForecast, data.title, data.preparation, projectChecks(data.projectForecast));
      });

      // главы
      var chHost = $('#chapters'); chHost.innerHTML = '';
      D.COURSE.forEach(function (ch) {
        if (ch.routeAware || ch.specialization) {
          var row = el('div', 'ch-row ch-row-route');
          var link = el('a', 'ch-name', ch.n + '. ' + ch.title);
          link.href = ch.intro;
          var progress = el('div', 'chapter-route-progress');
          progress.setAttribute('data-' + ch.id + '-progress', '');
          progress.dataset.routeProgress = ch.id;
          progress.innerHTML = '<div data-progress-route></div><progress value="0" max="1" aria-label="Прочитанные разделы и решённые задачи на выбранном пути"></progress><div data-progress-total></div>';
          row.append(link, progress);
          chHost.appendChild(row);
          return;
        }
        var all = 0, done = 0, ready = 0;
        ch.lessons.forEach(function (ls) { if (!ls.tasks.length) return; ready++; var p = D.lessonProgress(ch.id + '/' + ls.id, ls.tasks); all += p.count; done += p.all; });
        if (!ready) return;
        var row = el('div', 'ch-row');
        row.innerHTML = '<span class="ch-name">' + ch.n + '. ' + esc(ch.title) + '</span><div class="meter"><i style="width:' + (all ? 100 * done / all : 0) + '%"></i></div>' +
          '<span class="ch-val">' + done + ' / ' + all + '</span>';
        chHost.appendChild(row);
      });
      D.markDots(chHost);

      // трудные места
      hardSpots($('#hard'));

      // повторение
      if (!reviewList($('#review'))) {
        var later = D.allTasks().filter(function (x) { var e = P.task(x.key); return e && e.solved && e.due; }).length;
        $('#review').innerHTML = '<h2>Повторение</h2><p class="muted">Сегодня повторять нечего.' + (later ? ' Запланировано на другие дни: ' + later + '.' : '') + '</p>';
      }
    }
    P.init().then(render); render(); P.onChange(render);
    document.addEventListener('course-route-change', render);
  }

  // ---------- трудные места ----------
  function hardSpots(host) {
    if (!host) return;
    var byKey = {}; D.allTasks().forEach(function (x) { byKey[x.key] = x; });
    var tasks = Object.keys(P.state.tasks).filter(function (k) { return byKey[k]; }).map(function (k) {
      var e = P.state.tasks[k];
      var score = Math.max(0, (e.att || 0) - 1) + 2 * (e.hints || 0) + (e.help === 2 ? 4 : 0) + (e.solved ? 0 : (e.att ? 2 : 0));
      return { x: byKey[k], e: e, score: score };
    }).filter(function (r) { return r.score >= 2; }).sort(function (a, b) { return b.score - a.score; }).slice(0, 10);
    var wrong = Object.keys(P.state.quiz).filter(function (k) { return !P.state.quiz[k].ok; });
    var unclear = Object.keys(P.state.fb).filter(function (k) { return P.state.fb[k].v < 0; });
    var html = '<h2>Где было трудно</h2><p class="muted small">По попыткам, подсказкам, открытым решениям, ответам «Предскажите вывод» и «Проверьте себя» и отметкам «Не очень». ' +
      'По этим данным уроки и правятся.</p>';
    if (!tasks.length && !wrong.length && !unclear.length) { host.innerHTML = html + '<p class="muted">Пока трудных мест нет.</p>'; return; }
    if (tasks.length) {
      html += '<h3>Задачи</h3><ul class="hard-list">' + tasks.map(function (r) {
        var d = []; if (r.e.att) d.push('попыток: ' + r.e.att); if (r.e.hints) d.push('подсказок: ' + r.e.hints);
        if (r.e.help === 2) d.push('решено по решению'); if (!r.e.solved) d.push('не решена');
        return '<li><a href="' + r.x.url + '">' + esc(r.x.t.title) + '</a> <span class="muted">— урок ' + r.x.ls.n + '. ' + esc(r.x.ls.title) + ' · ' + d.join(' · ') + '</span></li>';
      }).join('') + '</ul>';
    }
    if (unclear.length) {
      html += '<h3>Разделы «Не очень понятно»</h3><ul class="hard-list">' + unclear.map(function (k) {
        var p = k.split('#'), e = D.lessonEntry(p[0]); var f = P.state.fb[k];
        return '<li><a href="' + (e ? ROOT + e.ls.url + '#' + p[1] : '#') + '">' + esc(e ? e.ls.n + '. ' + e.ls.title : p[0]) + ' → ' + esc(f.h || p[1].replace(/-/g, ' ')) + '</a>' +
          (f.c ? '<div class="muted small">«' + esc(f.c) + '»</div>' : '') + '</li>';
      }).join('') + '</ul>';
    }
    if (wrong.length) {
      var byL = {}; wrong.forEach(function (k) { var l = k.split('#')[0]; byL[l] = (byL[l] || 0) + 1; });
      html += '<h3>Неверные ответы: «Предскажите вывод» и «Проверьте себя»</h3><ul class="hard-list">' + Object.keys(byL).map(function (l) {
        var e = D.lessonEntry(l), isTest = /\/test$/.test(l), ch = isTest && (window.DSC_COURSE || []).filter(function (c) { return c.id === l.split('/')[0]; })[0];
        var href = e ? ROOT + e.ls.url : isTest ? ROOT + l + '.html' : '#';
        var name = e ? e.ls.n + '. ' + e.ls.title : ch ? 'Итоговый тест главы ' + ch.n + '. ' + ch.title : l;
        return '<li><a href="' + href + '">' + esc(name) + '</a> <span class="muted">— ' + byL[l] + '</span></li>';
      }).join('') + '</ul>';
    }
    host.innerHTML = html;
  }

  // ---------- шпаргалка: фильтр ----------
  function cheatsheet() {
    var input = $('#cs-filter'), cards = $$('.cs-card'), empty = $('#cs-empty');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase().replace(/ё/g, 'е');
      var n = 0;
      cards.forEach(function (c) {
        var ok = !q || c.textContent.toLowerCase().replace(/ё/g, 'е').indexOf(q) >= 0;
        c.hidden = !ok; if (ok) n++;
      });
      $$('.cs-lesson').forEach(function (s) { s.hidden = !$$('.cs-card', s).some(function (c) { return !c.hidden; }); });
      empty.hidden = n > 0;
    });
    P.init();
  }

  ({ home: home, notes: notes, stats: stats, cheatsheet: cheatsheet }[page] || function () {})();
})();
