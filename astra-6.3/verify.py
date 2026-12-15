"""Post-selection diagnostics. No new candidate selection or threshold search."""
import numpy as np
import pandas as pd
from pathlib import Path
from quotes import load, ROOT
from events import calendar_mask
from search import build,pnl,stats

days,q=load(2023)
S,info=build(days,q)
X,D=pnl(S,info)
r=pd.read_csv(ROOT/'rules.csv',index_col=0)
assert r.index.is_unique and r.index.equals(S.columns)
assert len(r)==1222 and r.screen.sum()==2 and not r['pass'].any()
for yr in range(2016,2024):
    assert np.allclose(r[str(yr)],X[days.year==yr].sum(0),atol=1e-6)
# Recreate the New York lead with a separate daily loop and hard time boundaries.
ny='NY0800_240_wide_break'
j=S.columns.get_loc(ny)
mask=calendar_mask(days)
quotes={k: (a,b) for k,a,b in q.itertuples()}
history=[]
check=[]
for d,available in zip(days,mask):
    # Localise 08:00 directly to avoid relying on the time of a DST transition.
    start=(d+pd.Timedelta(hours=8)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)
    end=start+pd.Timedelta(hours=4)
    ent=start+pd.Timedelta(minutes=1)
    asia=[quotes.get(d+pd.Timedelta(minutes=k)) for k in range(10,361,5)]
    sample=[sum(x)/2 for x in asia if x]
    w=np.nan
    if len(sample)>=68 and asia[0] and asia[-1] and max(sample)-min(sample)>=.2:
        w=max(sample)-min(sample)
    past=[x for x in history[-25:] if np.isfinite(x)]
    history.append(w)
    if not (available and np.isfinite(w) and len(past)>=15 and w>=1.25*np.median(past)):continue
    if start not in quotes or ent not in quotes:continue
    b,a=quotes[start]; b1,a1=quotes[ent]
    if max(a-b,a1-b1)>1:continue
    side=int((b+a)/2>max(sample))-int((b+a)/2<min(sample))
    if side==0:continue
    assert end in quotes
    bx,ax=quotes[end]
    net=(bx-a1 if side>0 else b1-ax)-.17
    gross=side*((bx+ax)-(b1+a1))/2
    check.append([d,ent,end,side,gross,gross-net-.17,net])
out=pd.DataFrame(check,columns=['date','entry_utc','exit_utc','side','mid_move','spread_cost','net']).set_index('date')
assert np.allclose(out.net.reindex(days,fill_value=0),X[:,j],atol=1e-6)
assert np.array_equal(out.side.reindex(days,fill_value=0),D[:,j])
print('New York by period')
print(out.groupby(out.index.year).net.agg(['size','sum']))
for group in (out.loc[:'2021'],out.loc['2022':],out):
    print('total, costs and net',group[['mid_move','spread_cost','net']].sum().round(4).to_dict())
    print('sides',group.groupby('side').net.agg(['size','sum']))
    print('extras',group.net.sum()-group.net.nlargest(5).sum(),group.net.sum()-.34*len(group))
for name in r.index[r.screen].tolist()+[ny]:
    k=S.columns.get_loc(name)
    print(name,stats(X[:,k],D[:,k]))
# Same calendar dates. Only an approximate session comparison is possible.
def features(split):
    src=ROOT.parent/'gold-session-study-ii'/'results'/'oanda'/f'EXP001_corrected_gap_flat_retained_{split}_features.csv'
    return pd.read_csv(src,index_col='date',parse_dates=True)
f=pd.concat([features('development'),features('validation')]).reindex(days)
assert f.index.is_unique
f['ref_side']=D[:,j]
f['archive']=X[:,j]
f['proxy_move']=(f.new_york_close-f.new_york_open)*f.ref_side
f['proxy_net']=f.proxy_move-f.new_york_spread-.17
rows=[]
for era,ff in [('2016-21',f.loc[:'2021']),('2022-23',f.loc['2022':])]:
    a=ff[ff.ref_side!=0]
    b=a.dropna(subset=['proxy_net'])
    rows.append([era,len(a),len(b),b.archive.sum(),b.proxy_net.sum(),b.proxy_move.sum(),b.new_york_spread.sum(),b.proxy_net.gt(0).sum()])
summary=pd.DataFrame(rows,columns=['period','signals','matched','archive_net_matched','oanda_proxy_net','oanda_proxy_gross','estimated_spread','proxy_wins'])
print(summary.to_string())
summary.to_csv(ROOT/'feed_check.csv',index=False,float_format='%.5f')
# Verify post-split data cannot influence earlier choices using a full truncation.
early=days[days.year<2022]
s0,i0=build(early,q[q.index.year<2022])
x0,d0=pnl(s0,i0)
assert s0.equals(S.loc[early]) and np.array_equal(x0,X[:len(early)]) and np.array_equal(d0,D[:len(early)])
build(days,q) # restore full audit
print('PASS. Calendar split, annual totals and independent NY reconstruction agree.')

# Alternative measurement only. These are not executable fills or new dates.
w=f.asia_range.where(f.asia_range>=.20)
wide=w.ge(1.25*w.shift(1).rolling(25,min_periods=15).median())
side=(f.new_york_open>f.asia_high).astype(int)-(f.new_york_open<f.asia_low).astype(int)
side=side.where(wide&mask,0)
proxy=((f.new_york_close-f.new_york_open)*side-f.new_york_spread-.17).where(side!=0)
sub=[]
for tag,sl in [('2016-21',slice(None,'2021')),('2022-23',slice('2022',None))]:
    v=proxy.loc[sl].dropna()
    agree=(side.loc[v.index]==f.ref_side.loc[v.index]).sum()
    sub.append([tag,len(v),agree,v.sum(),v.gt(0).sum()])
pd.DataFrame(sub,columns=['period','proxy_trades','same_day_and_direction','proxy_net','proxy_wins']).to_csv(ROOT/'signal_check.csv',index=False,float_format='%.5f')
# Maximum adverse excursion on sampled quotes. This can miss intraminute extremes.
def worst_mark(row):
    window=q.loc[row.entry_utc:row.exit_utc]
    if row.side>0:
        return window.bid.min()-window.ask.iloc[0]-.17
    return window.bid.iloc[0]-window.ask.max()-.17
out['worst_sampled_net']=out.apply(worst_mark,axis=1)
assert (out.worst_sampled_net<=out.net+1e-8).all()
print('Worst sampled open P&L, worst close',out.worst_sampled_net.min(),out.net.min())
out.to_csv(ROOT/'ny_exploratory.csv',float_format='%.5f')
