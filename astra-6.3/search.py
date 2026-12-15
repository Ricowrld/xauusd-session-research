"""Astra 6.3. Run python search.py --development first, then python search.py."""
import sys
import numpy as np
import pandas as pd
from quotes import load, ROOT
from events import calendar_mask, predict
SEED = 631215
# Local time in minutes, fixed holding periods in minutes
WINDOWS = [
    ('Asia0010','UTC',10,[120,350]),
    ('Asia0200','UTC',120,[120,240]),
    ('Asia0600','UTC',360,[60,120]),
    ('London0800','Europe/London',480,[60,240]),
    ('London0900','Europe/London',540,[90,180]),
    ('London1030','Europe/London',630,[90,240]),
    ('London1200','Europe/London',720,[120,180]),
    ('London1430','Europe/London',870,[30,90]),
    ('London1500','Europe/London',900,[60,180]),
    ('NY0800','America/New_York',480,[60,240]),
    ('NY1000','America/New_York',600,[60,180]),
    ('NY1200','America/New_York',720,[60,180])]
def local(days,zone,t):
    return (days+pd.Timedelta(minutes=t)).tz_localize(zone).tz_convert('UTC').tz_localize(None)
def delta(m):
    return pd.Timedelta(minutes=m)
def build(days,q):
    # Every fill uses the quoted trading side. Signals see only quotes at or before t.
    def quote(t):
        return q.reindex(t).set_axis(days)
    def mid(t):
        z=quote(t)
        return (z.bid+z.ask)/2
    def lag(x,k=1):
        return x.ffill(limit=3).shift(k)
    def rolling(x):
        return x.shift(1).rolling(25,min_periods=15).median()
    def design(when):
        m = mid(when)
        s = {'long':pd.Series(1.,index=days),'day':np.sign(m-lag(m)),
             'week':np.sign(m-lag(m,5)),'month':np.sign(m-lag(m,20))}
        # No previous-day intraday lookbacks over the daily maintenance break.
        if (when-days).min()>=delta(30):
            r=m-mid(when-delta(30))
            s['last30']=np.sign(r)
            s['large30']=np.sign(r).where(r.abs()>1.5*rolling(r.abs()))
        if (when-days).min()>=delta(120):
            s['last120']=np.sign(m-mid(when-delta(120)))
        if (when-days).min()>=delta(360):
            a=pd.concat([mid(days+delta(i)) for i in range(10,361,5)],axis=1)
            eligible=(a.count(axis=1)>=68)&a.iloc[:,0].notna()&a.iloc[:,-1].notna()
            h=a.max(axis=1).where(eligible)
            l=a.min(axis=1).where(eligible)
            w=(h-l).where(h-l>=0.2)
            ratio=w/rolling(w)
            move=(a.iloc[:,-1]-a.iloc[:,0]).where(w.notna())
            side=np.sign(move)
            s.update(asia=side,asia_trend=side.where(move.abs()/w>=.6),
                     asia_wide=side.where(ratio>=1.25),asia_quiet=side.where(ratio<=.8),
                     asia_position=np.sign(a.iloc[:,-1]-(h+l)/2))
            if (when-days).min()>delta(360):
                br=np.sign(m-(h+l)/2).where(((m>h)|(m<l))&w.notna())
                s.update(gap=np.sign(m-a.iloc[:,-1]).where(eligible),outside=br,
                         wide_break=br.where(ratio>=1.25),quiet_break=br.where(ratio<=.8),
                         aligned=br.where(br==side))
        lo=local(days,'Europe/London',480)
        if (when>lo).all():
            x=m-mid(lo)
            s['london']=np.sign(x)
            s['london_large']=np.sign(x).where(x.abs()>1.5*rolling(x.abs()))
            s['london_agree']=np.sign(x).where(np.sign(x)==s['asia'])
            s['london_diverge']=np.sign(x).where(np.sign(x)==-s['asia'])
        return s
    cal=calendar_mask(days)
    frames=[]; info={}; audit=[]
    # Block calendar holidays at the decision time.
    for label,zone,start,holds in WINDOWS:
        t=local(days,zone,start)
        d=design(t)
        for hold in holds:
            key=f'{label}_{hold}'
            out=t+delta(hold)
            endpos=q.index.searchsorted(out)
            outprice=q.reindex(q.index.take(np.minimum(endpos,len(q)-1))).set_axis(days)
            delay=(q.index.take(np.minimum(endpos,len(q)-1))-out).total_seconds()/60
            open1=quote(t+delta(1))
            open5=quote(t+delta(5))
            # Tradability is checked at signal and actual entry, never at a future exit.
            sig=quote(t)
            ok=cal&(sig.ask-sig.bid<=1)&(open1.ask-open1.bid<=1)
            late=cal&(sig.ask-sig.bid<=1)&(open5.ask-open5.bid<=1)
            assert not ((delay<0)&(ok|late)).any()
            assert not ((delay>=240)&(ok|late)).any()
            pos=pd.DataFrame(d).fillna(0)
            cols=pd.concat([pos,-pos.rename(columns=lambda x:'short' if x=='long' else x+'_fade')],axis=1)
            cols.columns=[key+'_'+j for j in cols]
            frames.append(cols.astype('int8'))
            info[key]=(cols.columns,t,out,open1,open5,outprice,ok,late,delay)
            audit.append([key,int(ok.sum()),int(((delay>0)&ok).sum()),float(delay[ok].max()),int(((delay>=60)&ok).sum())])
    # Wave 2. Keep separate from the first development scan.
    # Reuse the same execution and filtering logic for variable event times.
    a=pd.concat([mid(days+delta(i)) for i in range(10,361,5)],axis=1)
    ready=(a.count(axis=1)>=68)&a.iloc[:,0].notna()&a.iloc[:,-1].notna()
    h=a.max(axis=1).where(ready); l=a.min(axis=1).where(ready)
    w=(h-l).where(h-l>=.20)
    ratio=w/rolling(w)
    ar=a.iloc[:,-1]-a.iloc[:,0]
    london=local(days,'Europe/London',480)
    am=local(days,'America/New_York',480)
    pm=local(days,'America/New_York',720)
    def add(key,t,out,d,both=True):
        endpos=q.index.searchsorted(out)
        assert endpos.max()<len(q)
        outprice=q.iloc[endpos].set_axis(days)
        delay=(q.index[endpos]-out).total_seconds()/60
        open1=quote(t+delta(1)); open5=quote(t+delta(5)); sig=quote(t)
        ok=(sig.ask-sig.bid<=1)&(open1.ask-open1.bid<=1)&cal
        late=(sig.ask-sig.bid<=1)&(open5.ask-open5.bid<=1)&cal
        assert not ((delay>=240)&(ok|late)).any()
        pos=pd.DataFrame(d).fillna(0)
        cols=pd.concat([pos,-pos.add_suffix('_fade')],axis=1) if both else pos
        cols.columns=[key+'_'+j for j in cols]
        frames.append(cols.astype('int8'))
        info[key]=(cols.columns,t,out,open1,open5,outprice,ok,late,delay)
        audit.append([key,int(ok.sum()),int(((delay>0)&ok).sum()),float(delay[ok].max()),int(((delay>=60)&ok).sum())])
    for clock,t0 in [('L',london),('N',am)]:
        for box in ('Asia','Open'):
            if box=='Asia':
                top,bot=h,l
                start=0
            else:
                obs=pd.concat([mid(t0+delta(i)) for i in range(0,31,5)],axis=1)
                top=obs.max(axis=1,skipna=False); bot=obs.min(axis=1,skipna=False)
                start=35
            for buf in (0,.2):
                span=top-bot
                side=np.zeros(len(days)); minute=np.zeros(len(days),int)
                for i in range(start,121,5):
                    m=mid(t0+delta(i))
                    hit=(m>top+buf*span).astype(int)-(m<bot-buf*span).astype(int)
                    take=(side==0)&(hit!=0)&(span>=.2)
                    side[take]=hit[take];minute[take]=i
                t=t0+pd.to_timedelta(minute,unit='min')
                z=pd.Series(side,index=days)
                d={'any':z,'wide':z.where(ratio>=1.25),'quiet':z.where(ratio<=.8),
                   'normal':z.where(ratio.between(.8,1.25)),
                   'agree':z.where(np.sign(ar)==z),'counter':z.where(np.sign(ar)==-z)}
                for exitmin in ([240,480] if clock=='L' else [240]):
                    add(f'{clock}{box}{int(buf*100)}_{exitmin}',t,t0+delta(exitmin),d)
    for name,t,out in [('Early',days+delta(10),london),('AsiaUS',days+delta(10),pm),
                        ('Europe',days+delta(360),pm),('LondonUS',london,pm),
                        ('LondonPM',london,local(days,'Europe/London',960)),
                        ('After',local(days,'Europe/London',900),local(days,'America/New_York',900))]:
        d=design(t)
        ones=pd.Series(1.,index=days)
        for dow in range(5):
            d['dow'+str(dow)]=ones.where(days.weekday==dow)
        d['month_end']=ones.where((days+pd.offsets.BDay(3)).month!=days.month)
        d['month_start']=ones.where((days-pd.offsets.BDay(3)).month!=days.month)
        add(name+'_span',t,out,d)
    for name,t,out in [('London',london,london+delta(240)),('US',am,pm),('Combined',london,pm)]:
        p=mid(t)
        g=p-a.iloc[:,-1]
        scale=rolling(w)
        features=dict(asia=ar/scale,width=ratio,gap=g/scale,
                      close=(a.iloc[:,-1]-l)/w,prev=(p-lag(p))/scale,
                      week=(p-lag(p,5))/scale,month=(p-lag(p,20))/scale,
                      momentum=(p-mid(t-delta(30)))/scale,interaction=ar*ratio/scale,
                      gap_int=g*ratio/scale,outside=((p-h).clip(lower=0)+(p-l).clip(upper=0))/scale)
        for j in range(4):features['d'+str(j)]=(days.weekday==j).astype(float)
        f=predict(features,(mid(out)-mid(t+delta(1))).to_numpy(),days)
        add(name+'_ridge',t,out,{'above'+str(k):np.sign(f).where(f.abs()>k/100) for k in (0,50,100,150)},False)
    pd.DataFrame(audit,columns=['window','base_available','deferred','max_delay_min','delay_60_plus']).to_csv(ROOT/'audit.csv',index=False)
    return pd.concat(frames,axis=1),info

def pnl(S,info,late=False,cost=.17):
    pnl=[]; flags=[]
    for cs,t,out,o1,o5,x,ok,lok,delay in info.values():
        o,mask=(o5,lok) if late else (o1,ok)
        side=S[cs].to_numpy()*mask.to_numpy()[:,None]
        buy=(x.bid-o.ask-cost).to_numpy()[:,None]
        sell=(o.bid-x.ask-cost).to_numpy()[:,None]
        pnl.append(np.where(side>0,buy,np.where(side<0,sell,0.)).round(6))
        flags.append(side)
    return np.hstack(pnl),np.hstack(flags)

def ratio(x):
    return x.mean(0)*np.sqrt(252)/np.maximum(x.std(0,ddof=1),1e-8)
def eligible(x,side,years):
    totals=np.stack([x[years==yr].sum(0) for yr in np.unique(years)])
    count=(side!=0).sum(0)
    return (count>=250)&((totals>0).sum(0)>=4)&(x.sum(0)>.34*count)&(x.sum(0)-totals.max(0)>0)
def pick(x,side,years):
    good=eligible(x,side,years)
    return np.argmax(np.where(good,ratio(x),-np.inf)) if good.any() else None

def stats(a,side):
    a=np.asarray(a); s=np.asarray(side)
    equity=np.cumsum(a,axis=0)
    dd=(np.maximum.accumulate(np.maximum(equity,0),axis=0)-equity).max(0)
    n=(s!=0).sum(0)
    return dict(trades=n,net=a.sum(0),mean=a.sum(0)/np.maximum(n,1),win=(a>0).sum(0)/np.maximum(n,1),
                pf=a.clip(0).sum(0)/np.maximum((-a).clip(0).sum(0),1e-8),dd=dd,
                daily_ratio=ratio(a),ex_best5=a.sum(0)-np.sort(a,axis=0)[-5:].sum(0))

def bootstrap(a,L,B=10000):
    # Joint null of zero mean. Common circular block indices preserve rule dependence.
    rng=np.random.default_rng(SEED+L)
    n=len(a)
    k=(n+L-1)//L
    sim=np.empty((B,a.shape[1]))
    for j in range(0,B,200):
        ix=(rng.integers(0,n,(200,k,1))+np.arange(L)).reshape(200,-1)[:,:n]%n
        w=np.zeros((200,n))
        np.add.at(w,(np.arange(200)[:,None],ix),1.)
        sim[j:j+200]=w@a
    total=a.sum(0)
    se=np.maximum(sim.std(0,ddof=1),1e-7)
    z=(sim-total)/se
    maxz=z.max(1)
    return dict(lo=np.quantile(sim,.025,axis=0),hi=np.quantile(sim,.975,axis=0),
                p=(1+(z>=total/se).sum(0))/(B+1),
                adj=(1+(maxz[:,None]>=total/se).sum(0))/(B+1))

def main(end):
    days,q=load(end)
    S,info=build(days,q)
    x,s=pnl(S,info)
    delayed,ds=pnl(S,info,late=True)
    y=days.year.to_numpy()
    dev=y<=2021; val=~dev
    result=pd.DataFrame(index=S.columns)
    result.index.name='rule'
    for year in range(2016,end+1):
        result[str(year)]=x[y==year].sum(0)
    for tag,ix in [('dev',dev),('check',val)]:
        if not ix.any():continue
        for k,v in stats(x[ix],s[ix]).items():result[tag+'_'+k]=v
        result[tag+'_late']=delayed[ix].sum(0)
        result[tag+'_stress']=x[ix].sum(0)-.34*(s[ix]!=0).sum(0)
    result['screen']=eligible(x[dev],s[dev],y[dev])
    best=pick(x[dev],s[dev],y[dev])
    print('rules',len(result),'eligible',result.screen.sum(),'leader',S.columns[best] if best is not None else 'none')
    print(result.sort_values('dev_daily_ratio',ascending=False).head(8).round(2).to_string())
    # Roll forward 1 year at a time. Require at least four profitable training years.
    wf=[]
    for yr in range(2020,end+1):
        tr=y<yr; te=y==yr
        k=pick(x[tr],s[tr],y[tr])
        wf.append([yr,S.columns[k] if k is not None else 'cash',int(np.count_nonzero(s[te,k])) if k is not None else 0,x[te,k].sum() if k is not None else 0])
    pd.DataFrame(wf,columns=['year','rule','trades','net']).to_csv(ROOT/'walk.csv',index=False,float_format='%.4f')
    if val.any():
        # Estimate uncertainty across ALL windows and directions, even failed screens.
        for block in (5,20):
            for k,v in bootstrap(x[val],block).items():
                result[f'{k}{block}']=v
        result['pass']=result.screen&(result.check_trades>=80)&(result['2022']>0)&(result['2023']>0)&(result.check_stress>0)&(result.check_late>0)&(result.check_ex_best5>0)&(result.adj5<.05)&(result.adj20<.05)
        if best is not None:
            name=S.columns[best]
            cs,t,out,o1,o5,exitq,ok,late,delay=info['_'.join(name.split('_')[:2])]
            led=pd.DataFrame({'entry_utc':t+delta(1),'exit_utc':out+pd.to_timedelta(delay,unit='min'),'side':s[:,best],
                              'net':x[:,best],'stress':x[:,best]-.34*abs(s[:,best]),'delayed_side':ds[:,best],'delayed_net':delayed[:,best]},index=days)
            led.loc[(led.side!=0)|(led.delayed_side!=0)].to_csv(ROOT/'leader.csv',index_label='date',float_format='%.4f')
    result.to_csv(ROOT/'rules.csv',float_format='%.6f')
if __name__=='__main__':
    main(2021 if '--development' in sys.argv else 2023)
