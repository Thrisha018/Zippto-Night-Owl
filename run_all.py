import duckdb, numpy as np, pandas as pd
from scipy import stats
c=duckdb.connect()
for f in ['01_clean.sql','02_answers.sql']:
    for q in c.extract_statements(open(''+f).read()):
        r=c.execute(q)
        if f.startswith('02'): print(r.df().to_string(index=False))
o=c.execute('select * from orders_clean').df(); a=c.execute('select * from assignment').df().set_index('customer_id')
o['var_cm']=o.net_revenue-o.rider_cost-o.packaging
p=o[o.since_launch]; n=p[p.night]
u=a.copy()
def add(name,s): u[name]=s.reindex(u.index).fillna(0)
add('night_orders',n.groupby('customer_id').size()); u['night_conv']=(u.night_orders>0).astype(float)
add('day_orders',p[~p.night].groupby('customer_id').size()); add('all_orders',p.groupby('customer_id').size())
add('var_margin',p.groupby('customer_id').var_cm.sum()); add('pre_orders',o[~o.since_launch].groupby('customer_id').size())
g=u.experiment_group
print('SRM p',stats.chisquare(g.value_counts()).pvalue)
def test(x,y):
    d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    return f'free {x.mean():.4f} ctrl {y.mean():.4f} diff {d:.4f} CI [{d-1.96*se:.4f},{d+1.96*se:.4f}] lift {100*d/y.mean():.2f}% p {stats.ttest_ind(x,y,equal_var=False).pvalue:.3g}'
for m in ['pre_orders','night_conv','night_orders','day_orders','all_orders','var_margin']:
    print(m,test(u[g=='free_delivery'][m],u[g=='control'][m]))
# AOV and margin per night order: user-clustered (delta method)
for col in ['gmv','var_cm']:
    v={}
    for k in ['free_delivery','control']:
        ids=g[g==k].index; s=n.groupby('customer_id')[col].sum().reindex(ids).fillna(0); N=u.night_orders[ids]
        R=s.sum()/N.sum(); v[k]=(R,((s-R*N).var()/len(ids))/N.mean()**2)
    d=v['free_delivery'][0]-v['control'][0]; se=np.sqrt(v['free_delivery'][1]+v['control'][1])
    print('night',col,'per order',v['free_delivery'][0],v['control'][0],'diff',d,'CI',d-1.96*se,d+1.96*se)
wk=((n.ts-pd.Timestamp('2026-09-28')).dt.days//7+1)
w=n.assign(w=wk, g=n.customer_id.map(g)).groupby(['w','g']).size().unstack()/g.value_counts()
w['lift%']=100*(w.free_delivery/w.control-1); print(w.round(4))
h=p.assign(band=pd.cut(p.ts.dt.hour,[-1,3,9,16,21,23],labels=['00-04','04-10','10-17','17-22','22-24'])).groupby(['band','city'],observed=True).var_cm.mean().unstack(); print(h.round(2))

print('---X')
ncost=16*56*2300
for lab,col in [('costsheet',p.var_cm),('less_refunds',p.var_cm-p.refund),('less_22pct_refunds',p.var_cm-.22*p.refund)]:
    s=col.groupby(p.night).sum(); c_=p.groupby('night').size(); print(lab,'day',round(s[False]/c_[False],2),'night',round((s[True]-ncost)/c_[True],2))
x=n.groupby(wk).agg(orders=('var_cm','size'),vcm=('var_cm','sum')); x['per_store_night']=x.orders/112; x['cm_total']=x.vcm-112*2300; x['cm_order']=x.cm_total/x.orders; print(x.round(1))
print((n.groupby('city').size()/224).round(1))
