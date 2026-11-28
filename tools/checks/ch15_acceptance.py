from acceptance_runner import Chapter,ROOT
with Chapter('ch15') as c:
    source=c.tasks['06-final-project','target']['solution']
    closure='''
def make_bound(frame):
    def target(cutoff,months=3):
        c=pd.Timestamp(cutoff)
        a=frame[(frame.start_date<=c)&(frame.end_date.isna()|(frame.end_date>c))]
        if c+pd.offsets.MonthEnd(months)>pd.Timestamp('2026-09-30'):
            return pd.Series(pd.NA,index=a.client_id.values,dtype='Int64')
        return pd.Series((a.end_date.notna()&(a.end_date<=c+pd.offsets.MonthEnd(months))).astype(int).values,index=a.client_id.values)
    return target
build_target=make_bound(base)
'''
    c.probe('06-final-project','target',code=source+closure,expected=True)
    module='\nimport sys\nsys.path.insert(0,'+repr(str(ROOT/'docs/audit-2026-11-13/ch15/student-project'))+')\nfrom src.features import build_target\n'
    c.probe('06-final-project','target',code=source+module,expected=True)
    c.probe('06-final-project','target',code=source.replace('pd.Series(pd.NA,index=active', 'pd.Series(0,index=active'))
    source=c.tasks['06-final-project','profit']['solution']
    c.probe('06-final-project','profit',code=source.replace('index[:call_limit]','index[:10]',1),expected=True)
    lesson = '06-final-project'
    model_card = c.tasks[lesson, 'models']
    financial_names = {'test', 'test_auc', 'historical_budget'}
    import ast
    for section in ('setup', 'starter', 'solution', 'check'):
        tree = ast.parse(model_card[section])
        names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        assert not financial_names & names, (section, financial_names & names)
    alternative = """
oof = pd.Series(oof, index=train.index).sort_index(ascending=False)
oof_calibration = oof_calibration.iloc[::-1].rename_axis('risk')
cv_auc['dummy'] = .5
"""
    c.probe(lesson, 'models', alternative, expected=True)
    c.probe(lesson, 'models', "oof = np.roll(oof, 1)")
    c.probe(lesson, 'models', "oof_calibration['churn'] = oof_calibration['risk']")
    c.probe(lesson, 'models', "cv_auc['dummy'] = .9")

    short = source.replace('call_limit = 150', 'call_limit = 3')
    alternative = short.replace(
        'test = open_june(historical_budget, call_limit)',
        'historical_budget = pd.Series(historical_budget).sort_index(ascending=False)\n'
        'test = open_june(historical_budget, call_limit)\n'
        'assert "churn" not in test\n'
        'test = test.sample(frac=1, random_state=42)')
    c.probe(lesson, 'profit', code=alternative + "\ntest.index.name = 'client_id'", expected=True)
    c.probe(lesson, 'profit', code=source.replace('call_limit = 150', 'call_limit = 0'), expected=True)
    c.probe(lesson, 'profit', code=short.replace('quarter["p"] * SAVE', 'quarter["churn"] * SAVE'))
    c.probe(lesson, 'profit', code=short.replace('ranked.head(call_limit)', 'ranked.head(150)'))
    c.probe(lesson, 'profit', code=short.replace('open_june(historical_budget, call_limit)',
                                               'open_june(dict.fromkeys(historical_budget, 0), call_limit)'))
    c.probe(lesson, 'profit', code=short.replace('june_outcomes(calls)', 'june_outcomes(calls[::-1])'))
    c.probe(lesson, 'profit', code=short + "\ntest_auc = .5")
    c.probe(lesson, 'profit', code=short + "\ntest['p'] = 1 - test['p']")
    c.probe(lesson, 'profit', code=short + "\nsensitivity.loc[.3, 'reselected_profit'] += 2000")

    # Два офиса делят первое место, а вместимость равна одному звонку.
    profit_card = c.tasks[lesson, 'profit']
    original_setup = profit_card['setup']
    profit_card['setup'] += """
_original_june = _june_snapshot
def _june_snapshot():
    june = _original_june()
    tied = june.nlargest(2, 'revenue_90').index
    june.loc[tied, 'p'] = 1.
    june.loc[tied, 'revenue_90'] = 2_000_000.
    return june
"""
    try:
        one = source.replace('call_limit = 150', 'call_limit = 1')
        c.probe(lesson, 'profit', code=one, expected=True)
        wrong_tie = one.replace('ascending=[False, True]).index[:call_limit]',
                                'ascending=[False, False]).index[:call_limit]', 1)
        c.probe(lesson, 'profit', code=wrong_tie)
    finally:
        profit_card['setup'] = original_setup

    import pandas as pd
    import shutil
    item=c.tasks['06-final-project','models']
    for filename in item['files']:shutil.copy(ROOT/'site/data'/filename,filename)
    ns={};exec(item['setup'],ns)
    cut=pd.Timestamp('2026-06-30')
    client=ns['active_at'](cut).sort_values('start_date').client_id.iloc[0]
    template=ns['orders'].iloc[:2].copy()
    template['client_id']=client;template['status']='доставлен';template['late_min']=0
    template['order_date']=[cut-pd.Timedelta(days=30),cut-pd.Timedelta(days=120)]
    for recent,previous in [(100,50),(-20,0),(0,0),(-1,0)]:
        orders=template.copy();orders['amount']=[recent,previous];ns['orders']=orders
        actual=ns['build_features'](cut).loc[client,'revenue_trend']
        expected=(recent-previous)/(recent+previous+1) if recent+previous+1 else 0
        assert abs(actual-expected)<1e-12,(recent,previous,actual)
        print('OK revenue_trend',recent,previous,actual)
