"""Сдачи для независимой проверки. Меняется только целевая карточка, программы заморожены."""
import json
import sys
import pyodide
from _dsc_harness import run
import numpy as np
import sklearn


def emit(**data):
    print(json.dumps(data, ensure_ascii=False, allow_nan=False), flush=True)


def tasks(path):
    with open(path) as src:
        cards = [t for t in json.load(src) if t['lesson'].startswith('ch11/') and t['kind'] == 'task']
    by_id = {t['id']: t for t in cards}
    assert len(by_id) == len(cards)
    return by_id


emit(pyodide=pyodide.__version__, python=sys.version.split()[0], numpy=np.__version__, sklearn=sklearn.__version__)
frozen, actual = tasks('frozen.json'), tasks('tasks.json')
failures, executed = [], []


def probe(task, name, expected, *changes, extra='', guard=False):
    if only and task not in only.split(','):
        return
    code = frozen[task]['solution']
    for old, new in changes:
        assert old in code, (task, old)
        code = code.replace(old, new)
    card = actual[task]
    result = run(code + '\n' + extra, card['check'], card.get('setup'), card['display'])
    error, check = result['error'], result['check']
    ok = result['ok'] or (guard and error and error['type'] == 'AssertionError')
    matched = bool(ok and check and check['passed'] == expected)
    if not matched:
        failures.append(task + '/' + name)
    executed.append(task)
    emit(task=task, name=name, expected=expected, passed=check['passed'], matched=matched,
         message=check['msg'], error=error, output=result['out'].strip())


def early_update(task, extra):
    probe(task, 'early-W2', False,
          ('    dH = D @ W2.T * (Z1 > 0)\n    W2 = W2 - 0.5 * H.T @ D',
           '    W2 = W2 - 0.5 * H.T @ D\n    dH = D @ W2.T * (Z1 > 0)'), extra=extra)


early_update('own-net', 'print(acc_own)')
probe('own-net', '299-steps', False, ('range(300)', 'range(299)'), extra='print(acc_own)')
probe('mlp', 'wrong-alpha', False, ('alpha=1e-3','alpha=1e-4'), extra='print(acc_mlp)')
probe('smoke-test', 'one-loss', False, extra='res["b"] = res["b"][:1]')
probe('smoke-test', 'ignore-arguments', False, ('params = init()', 'n, steps, lr = 16, 300, .5\n    params = init()'))
probe('errors', 'strip-zeros', False, ('phone for phone','phone.lstrip("0") for phone'),
      extra="print(operator_queue(['012','12'],[True,True]))")
probe('errors', 'wrong-share', False, extra='review_share = round(review.sum() / (len(review)-n_errors), 3)\nprint(review_share,round(review.mean(),3))')
probe('look', 'left-title', True, ('ax.set_title(str(k))','ax.set_title(str(k), loc="left")'))
probe('look', 'invisible-title', False, ('ax.set_title(str(k))','ax.set_title(str(k), alpha=0)'))
probe('shift', 'wrong-comparison', False, ('plain_left = model.score','plain_left = final.score'))
probe('blur-transfer', 'short-observation', True, ('Размытие сгладило различия штрихов; сравню замкнутые области и края с прогнозом.','Штрихи слились'))
probe('shift', 'different-example', True,
      ('>= .9))[0]', '>= .9))[-1]'),
      ('ax.set_title(f"Цифра {y_val[example_idx]}, прогноз {plain[example_idx].argmax()}, p={plain[example_idx].max():.2f}")',
       'ax.set_xlabel(f"true={y_val[example_idx]}, pred={plain[example_idx].argmax()}, confidence={plain[example_idx].max():.1%}")'))
probe('shift', 'wrong-side', False, ('final.predict(left.reshape(-1,64))', 'final.predict(shift_right(X_test))'))
probe('shift', 'different-image', False, ('ax.imshow(right[example_idx]', 'ax.imshow(X_val[example_idx]'))
probe('blur-transfer', 'margin', True, extra='print(i, total_errors, caught_errors, missed_errors)')
probe('blur-transfer', 'confidence', True,
      ('>=.9))[0]', '>=.9))[-1]'),
      ('ax.set_title(f"Позиция {i}; истина {example[\'truth\']}; прогноз {example[\'prediction\']}; p={example[\'confidence\']:.2f}")',
       'ax.text(.01, 1.03, f"position {i} truth {validation[\'target\'][i]} prediction {pred[i]} confidence {confidence[i]:.2%}",transform=ax.transAxes)'),
      ('rule_name="margin"', 'rule_name="confidence"'),
      ('две наиболее вероятные цифры близки','модель наименее уверена'),
      ('top[:,-1]-top[:,-2]', 'top[:,-1]'),
      ('np.argsort(score,kind="stable")','np.lexsort((np.arange(len(score)),score))'),
      extra='print(i, total_errors, caught_errors, missed_errors)')
probe('blur-transfer', 'hidden', False, ('rule_name="margin"', 'ax.title.set_visible(False)\nrule_name="margin"'), guard=True)
probe('blur-transfer', 'wrong-position', False, ('Позиция {i}', 'Позиция {i+1}'), guard=True)
probe('blur-transfer', 'reverse-queue', False, ('[:37].tolist()', '[:37][::-1].tolist()'), guard=True)
probe('blur-transfer', 'change-after-open', False, extra='queue.reverse()')
probe('blur-transfer', 'other-truth', False, extra='final_labels = np.roll(final_labels,1)')
probe('blur-transfer', 'phone-accuracy', False, extra='phone_accuracy = 1 - missed_errors / len(final_labels)')
probe('errors', 'stable-and-dedup', True,
      ("np.argsort(proba.max(1),kind='stable')[:37].tolist()", "sorted(range(len(pred)), key=lambda i:(proba[i].max(),i))[:37]"),
      ("np.argsort(knn_proba.max(1),kind='stable')[:37].tolist()", "sorted(range(len(pred)), key=lambda i:(knn_proba[i].max(),i))[:37]"),
      ('return list(dict.fromkeys(phone for phone, review in zip(phone_ids,digit_review) if review))', '''result = []
    for key, flagged in zip(phone_ids, digit_review):
        if flagged and key not in result:
            result.append(key)
    return result'''), extra='''print(top_pair,n_errors,review.sum(),review_share,errors_caught,missed_mlp,missed_knn)
print(np.argwhere(off==off.max()).tolist())
print(np.unique(knn_proba.max(1)[queue_knn],return_counts=True))
print(operator_queue(["0007","02","7","0007","02"],[False,True,True,True,True]))''')
probe('errors', 'reversed-pair', False, extra='top_pair = top_pair[::-1]')
probe('errors', 'transposed-matrix', False, extra='cm = cm.T')
probe('errors', 'tie-descending', False,
      ("np.argsort(knn_proba.max(1),kind='stable')[:37].tolist()", "np.lexsort((-np.arange(len(pred)),knn_proba.max(1)))[:37].tolist()"))
probe('errors', 'first-document-instead-of-first-flag', False, extra='''
def operator_queue(phone_ids,digit_review):
    flagged = {key for key, flag in zip(phone_ids,digit_review) if flag}
    return list(dict.fromkeys(key for key in phone_ids if key in flagged))''')
probe('errors', 'missed-as-caught', False, extra='missed_mlp = int(errors[queue_mlp].sum())')
probe('mlp', 'argmax', True, ('model.predict(X_test)', 'model.predict_proba(X_test).argmax(1)'))
probe('mlp', 'shifted-probabilities', False, extra='proba = np.roll(proba, 1, axis=0)')
probe('own-net', 'dot', True, ('D @ W2.T', 'D.dot(W2.T)'), ('H.T @ D', 'H.T.dot(D)'), extra='print(acc_own)')
probe('own-net', 'shifted-probabilities', False, extra='own_proba = np.roll(own_proba, 1, axis=0)')
probe('arch-grid', 'new-test-labels', True, ('grid.fit(X_train, y_train)', '''real = y_test.copy()
y_test = 1 - y_test
grid.fit(X_train, y_train)
print("AUC with flipped test labels",roc_auc_score(y_test, grid.predict_proba(X_test)[:,1]))
y_test = real'''))
probe('arch-grid', 'validation-as-test', False, extra='test_auc = cv_auc')
probe('n-params', 'factored', True, ('n_in * n_out + n_out', '(n_in+1)*n_out'))
probe('n-params', 'no-bias', False, ('n_in * n_out + n_out', 'n_in*n_out'))
probe('shapes', 'dot', True, ('A @ W', 'A.dot(W)'))
probe('shapes', 'fixed-batch', False, ('shapes.append(A.shape)', 'shapes.append((100,A.shape[1]))'))
probe('train-net', 'broadcast', True, ('np.outer(d2, w2)', 'd2[:,None]*w2[None,:]'), extra='print(acc)')
probe('train-net', 'early-w2', False,
      ('        dH = np.outer(d2, w2) * (Z1 > 0)\n        w2 = w2 - lr * H.T @ d2',
       '        w2 = w2 - lr * H.T @ d2\n        dH = np.outer(d2, w2) * (Z1 > 0)'),extra='print(acc)')
probe('train-net', 'fixed-steps', False, ('range(steps)', 'range(1500)'))
probe('backprop-check', 'component', True, ('a = g_W1[0, 1]', 'a = sum(X[:,0] * dH[:,1])'),extra='print(g_analytic,g_numeric,rel_err)')
probe('backprop-check', 'wrong-weight', False, ('a = g_W1[0, 1]', 'a = g_W1[1, 0]'))
probe('backprop-check', 'negative-error', False, extra='rel_err = -abs(rel_err) - 0.1')
probe('lr', 'separate-loop', True, ('metrics = {lr: train(lr, 2000) for lr in [0.05, 0.5, 5, 20]}',
                                   'metrics = {}\nfor rate in (20, 5, .5, .05):\n    metrics[rate] = train(rate,2000)'))
probe('lr', 'swapped-loss-and-accuracy', False, extra='res[5] = res[5][::-1]')
probe('zero-init', 'vectorized', True, ('all(np.allclose(W1[:, j], W1[:, 0]) for j in range(8))','np.allclose(W1, W1[:,:1])'))
probe('zero-init', 'strict', False, ('Z1 >= 0','Z1 > 0'))
probe('he-layers', 'vectorized', True, ('m_one = [np.sqrt(n) * s_he[0] for n in n_in]', 'm_one = np.sqrt(np.array(n_in) * 2 / n_in[0])'))
probe('he-layers', 'early-round', False, ('np.sqrt(2 / n)', 'round(np.sqrt(2 / n),3)'))
probe('clip-norm', 'clip-whole-vector', True, ('n = np.linalg.norm(g)', 'n = np.sqrt(g.dot(g))'))
probe('clip-norm', 'clip-elements', False, ('g * (max_norm / n)','np.clip(g,-max_norm,max_norm)'))
probe('first-mlp', 'shape', True, ('model[-1].coefs_[0].size','16*X_train.shape[1]'), extra='print(auc,n_weights)')
probe('first-mlp', 'training-score', False, ('y_validation, model.predict_proba(X_validation)', 'y_train, model.predict_proba(X_train)'))
probe('zero-grad', 'conditional', True, ('if zero_grad:\n            grad = 0.0', 'grad = 0 if zero_grad else grad'),
      extra='print(run(True,steps=2),run(False,steps=2))')
probe('zero-grad', 'ignore-steps', False, ('range(steps)','range(30)'))
probe('batches', 'shuffle', True, ('order = rng.permutation(len(y))','order = np.arange(len(y))\n    rng.shuffle(order)'))
probe('batches', 'constant-rng', False, ('rng.permutation(len(y))', 'np.random.default_rng(0).permutation(len(y))'))
probe('batches', 'incomplete', False, ('range(0, len(y), size)', 'range(0, len(y)-size+1, size)'))
probe('softmax-net', 'preserve-output-weights', True,
      ('    dH = D @ W2.T * (Z1 > 0)\n    W2 = W2 - 0.5 * H.T @ D',
       '    previous = W2.copy()\n    W2 -= .5 * H.T @ D\n    dH = D.dot(previous.T) * (Z1 > 0)'), extra='print(acc)')
early_update('softmax-net', 'print(acc)')
for layer in ('W1','W2'):
    probe('softmax-net', 'stale-' + layer, False, ('for _ in range(500):','for _ in range(500):\n    previous='+layer+'.copy()'),
          extra='print(acc)\n'+layer+'=previous')
probe('dropout','broadcast',True,('H * mask / (1 - rate)','np.where(mask,H/(1-rate),0)'))
probe('dropout','forget-input',False,('H * mask / (1 - rate)','mask / (1 - rate)'))
probe('start-loss','natural-log',True,('np.log(K)','np.log(float(K))'))
probe('start-loss','binary-log',False,('np.log(K)','np.log2(K)'))
probe('smoke-test','independent-loop',True,('for _ in range(steps):','for _ in range(1,steps+1):'))
probe('simple','score',True,('.predict(X_test) == y_test).mean()', '.score(X_test,y_test))'), extra='print(acc_lr,acc_knn)')
probe('simple','swapped',False,extra='acc_lr,acc_knn=acc_knn,acc_lr')
probe('look','matshow',True,('ax.imshow(mean_imgs[k]', 'ax.matshow(mean_imgs[k]/16'))
probe('look','rotated-images',False,('ax.imshow(mean_imgs[k]', 'ax.imshow(mean_imgs[(k+1)%10]'))
# Отдельные повторения спорных наблюдений эксперта после первого набора независимых проб.
probe('zero-init', 'no-hidden-bias-update', False,
      ('b1 = b1 - lr * dH.sum(axis=0)', 'b1 = b1.copy()'), extra='print(acc_const,same_neurons,b1)')
probe('zero-init', 'no-output-update', False,
      ('w2 = w2 - lr * H.T @ d2', 'w2 = w2.copy()'), extra='print(acc_const,same_neurons,w2)')
probe('arch-grid', 'training-score', False,
      ('y_test, grid.predict_proba(X_test)', 'y_train, grid.predict_proba(X_train)'))
emit(total=len(executed), tasks=len(set(executed)), discrepancies=failures)
int(bool(failures))
