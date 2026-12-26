# Scenario: every user pays the Rs 25 night fee and behaves like the control group
import duckdb, numpy as np, pandas as pd
c = duckdb.connect()
for q in c.extract_statements(open('01_clean.sql').read()): c.execute(q)
o = c.execute('select * from orders_clean where since_launch and night').df()
a = c.execute("select a.*, c.city from assignment a join 'customers.csv' c using (customer_id)").df()
o['cm'] = o.net_revenue - o.rider_cost - o.packaging
o['cm_ref'] = o.cm - o.refund
ctrl = a[a.experiment_group == 'control']
for city, users in ctrl.groupby('city'):
    x = o[o.customer_id.isin(users.customer_id)]
    scale = (a.city == city).sum() / len(users)
    for col in ['cm', 'cm_ref']:
        v = x.groupby('customer_id')[col].sum().reindex(users.customer_id, fill_value=0)
        per_sn = scale * v.sum() / 224          # 4 stores x 56 nights
        se = scale * v.std() * np.sqrt(len(v)) / 224
        print(city, col, 'orders/store-night', round(scale*len(x)/224, 1), 'margin/order', round(x[col].mean(), 1),
              'profit/store-night', round(per_sn-2300), 'CI', round(per_sn-1.96*se-2300), round(per_sn+1.96*se-2300),
              'per 30 days', round((per_sn-2300)*4*30))
print('today per store-night by city')
t = o.groupby('city').cm.sum()/224 - 2300
print(t.round(), 'total 8 weeks', round(o.cm.sum()-896*2300))
