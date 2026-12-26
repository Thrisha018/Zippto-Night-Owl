import duckdb, numpy as np, pandas as pd
from scipy import stats
c = duckdb.connect()
for q in c.extract_statements(open('01_clean.sql').read()): c.execute(q)
o = c.execute('select * from orders_clean').df()
a = c.execute('select * from assignment').df()
cu = c.execute("select customer_id, city from 'customers.csv'").df()
g = a.set_index('customer_id').experiment_group
p = o[o.since_launch].copy(); p['week'] = (p.ts - pd.Timestamp('2026-09-28')).dt.days // 7 + 1
print('users\n', g.value_counts(), '\nsplit p', stats.chisquare(g.value_counts()).pvalue)
x = a.merge(cu, on='customer_id')
print('city balance p', stats.chi2_contingency(pd.crosstab(x.city, x.experiment_group)).pvalue)

def per_user(rows, col=None):
    s = rows.groupby('customer_id')
    s = s.size() if col is None else s[col].sum()
    return s.reindex(g.index, fill_value=0).astype(float)

def compare(name, v):
    f, k = v[g == 'free_delivery'], v[g == 'control']
    d = f.mean() - k.mean(); se = np.sqrt(f.var()/len(f) + k.var()/len(k))
    print(f'{name}: free {f.mean():.4f} control {k.mean():.4f} diff {d:.4f} '
          f'CI [{d-1.96*se:.4f}, {d+1.96*se:.4f}] p {stats.ttest_ind(f, k, equal_var=False).pvalue:.3g}')

p['cm'] = p.net_revenue - p.rider_cost - p.packaging
n = p[p.night]
pre = o[~o.since_launch]
compare('pre-launch orders', per_user(pre))
compare('pre-launch GMV', per_user(pre, 'gmv'))
compare('night conversion', (per_user(n) > 0).astype(float))
compare('night orders', per_user(n))
compare('day orders', per_user(p[~p.night]))
compare('all orders', per_user(p))
compare('contribution before store cost', per_user(p, 'cm'))
print('weekly night orders per user, free minus control')
for w in range(1, 9):
    compare(f'week {w}', per_user(n[n.week == w]))
