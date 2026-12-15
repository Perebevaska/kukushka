// node tools/checks/ch01_python_regression.mjs cards.json [before.json]
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from '../../site/assets/vendor/pyodide/pyodide.mjs';

const [currentFile, baselineFile] = process.argv.slice(2);
assert(currentFile, 'Укажите свежий экспорт карточек.');

function readCards(file) {
  const cards = JSON.parse(readFileSync(file, 'utf8'));
  return new Map(cards.filter(card => card.solution).map(card => [card.lesson + '/' + card.id, card]));
}

const current = readCards(currentFile);
const baseline = baselineFile ? readCards(baselineFile) : null;
const py = await loadPyodide({
  indexURL: fileURLToPath(new URL('../../site/assets/vendor/pyodide/', import.meta.url)),
});
py.FS.writeFile('harness.py', readFileSync(new URL('../../site/assets/harness.py', import.meta.url), 'utf8'));
const harness = py.pyimport('harness');
const run = harness.run;

function check(card, code) {
  const response = run(code, card.check, card.setup ?? null, !!card.display);
  try {
    return response.toJs({ dict_converter: Object.fromEntries }).check;
  } finally {
    response.destroy();
  }
}

let count = 0;
let beforeCount = 0;

function probe(card, label, code, passed, feedback, before) {
  const description = card.id + ' — ' + label;
  const result = check(card, code);
  assert.equal(result.passed, passed, description + '\n' + result.msg);
  if (feedback) assert.match(result.msg, feedback, description);
  count++;
  if (baseline && before !== undefined) {
    const resultBefore = check(baseline.get(card.lesson + '/' + card.id), code);
    assert.equal(resultBefore.passed, before, description + ' до исправления\n' + resultBefore.msg);
    beforeCount++;
  }
}

const median = current.get('ch01/04-lists/median');
probe(median, 'числа в комментарии', median.solution + '\n# Для сверки 45100 и 47600', true, null, false);
probe(median, 'деление нацело', median.solution.replace(' / 2', ' // 2'), false, /46 350,5/, true);
probe(median, 'готовое число', median.starter + '\nmedian = 46350.0', false, /отсортированного списка/, true);
probe(median, 'сортировка на месте', median.solution.replace('s = sorted(revenue)', 'revenue.sort()\ns = revenue'), true);

const countBy = current.get('ch01/09-functions/count-by');
const directCalls = 'drinks = count_by(orders)\ncities = count_by(order_cities)';
probe(countBy, 'прямые вызовы', countBy.solution, true);
probe(countBy, 'вызовы в цикле', countBy.solution.replace(directCalls, [
  'answers = []',
  'for items in [orders, order_cities]:',
  '    answers.append(count_by(items))',
  'drinks, cities = answers',
].join('\n')), true, null, true);
probe(countBy, 'while в теле функции', countBy.solution.replace(
  '    for x in items:\n        counts[x] = counts.get(x, 0) + 1',
  '    i = 0\n    while i < len(items):\n        x = items[i]\n        counts[x] = counts.get(x, 0) + 1\n        i += 1',
), true, null, true);
probe(countBy, 'map через другое имя', countBy.solution.replace(
  directCalls, 'by = count_by\ndrinks, cities = map(by, [orders, order_cities])',
), true, null, true);
probe(countBy, 'оба результата в обход функции', countBy.solution.replace(
  directCalls, 'from collections import Counter\ndrinks, cities = map(Counter, [orders, order_cities])',
), false, /count_by.*orders/, true);
probe(countBy, 'один результат в обход функции', countBy.solution.replace(
  'cities = count_by(order_cities)', 'from collections import Counter\ncities = Counter(order_cities)',
), false, /count_by.*order_cities/, true);

const tidy = current.get('ch01/09b-style/tidy');
const division = 'round(revenue / orders, ndigits=2)';
probe(tidy, 'обычная запись', tidy.solution, true, null, true);
for (const divider of ['\n        / ', ' /\n        ']) {
  const code = tidy.solution.replace(division, 'round(\n        revenue' + divider + 'orders,\n        ndigits=2,\n    )');
  probe(tidy, 'перенос у деления ' + JSON.stringify(divider), code, true, null, false);
}
probe(tidy, 'слитное деление', tidy.solution.replace(' / ', '/'), false, /отделите \/ с обеих сторон/i, false);

const markup = current.get('ch01/11-comprehensions/markup');
probe(markup, 'генератор только для подготовки цен', markup.starter +
  '\nclean = [int(p) for p in prices]\nnew_prices = []\nfor p in clean:\n    new_prices.append(round(p * 1.1))',
  false, /Соберите new_prices генератором/);
probe(markup, 'генератор внутри функции', markup.starter +
  '\ndef adjust(values):\n    return [round(p * 1.1) for p in values]\nnew_prices = adjust(prices)', true);
probe(markup, 'комментарий про append', markup.solution + '\n# Здесь append не нужен', true, null, false);
probe(markup, 'отбрасывание дробной части', markup.solution.replace('round(p * 1.1)', 'p * 110 // 100'), false, /199 ₽.*218,90 ₽/, true);
probe(markup, 'цикл с append', markup.starter + '\nnew_prices = []\nfor p in prices:\n    new_prices.append(round(p * 1.1))',
  false, /генератором списка/, false);
probe(markup, 'отдельное имя для результата включения', markup.solution.replace('new_prices =', 'marked =') + '\nnew_prices = marked', true);

run.destroy();
harness.destroy();
console.log(`Проверено ${count} отправок на свежем экспорте и ${beforeCount} на исходном.`);
