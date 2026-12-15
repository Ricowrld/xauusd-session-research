"""Recreate the compressed research inputs from Study I's pinned archive."""
import calendar
import hashlib
from pathlib import Path
from urllib.request import urlopen
import numpy as np
import pandas as pd

REF = '922f83a60cc574e7395fb27397077288055a1ef6'
ROOT = Path(__file__).resolve().parent
CACHE = ROOT.parent / 'data'
def prepare(year, month, side):
    if not 2016 <= year <= 2023 or side not in ('bid','ask'):
        raise ValueError('Restricted sample')
    stem = f'{year}_{month:02d}'
    path = CACHE / f'{stem}_{side}'
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        url = f'https://raw.githubusercontent.com/kevingtlin/Market-Data-Lab/{REF}/xauusd/{side}/m1/xauusd_{side}_m1_{stem}.csv'
        with urlopen(url, timeout=90) as f:
            a = pd.read_csv(f)
        ts = pd.to_datetime(a.timestamp, unit='ms', utc=True)
        assert ts.is_monotonic_increasing and ts.is_unique and ts.dt.year.eq(year).all() and ts.dt.month.eq(month).all()
        minute = ts.dt.hour * 60 + ts.dt.minute
        t = (ts.dt.day - 1) * 1440 + minute
        assert ts.dt.floor('min').equals(ts) and (a.open>0).all()
        assert ((1000*a.open).round().sub(1000*a.open).abs()<1e-5).all()
        prev = (a.high > a.low).shift(1,fill_value=False) & a.timestamp.diff().eq(60000)
        take = (ts.dt.weekday < 5) & (minute <= 1261) & (minute%5 <= 1)
        table = pd.DataFrame({'t':t,'open':(a.open*1000).round().astype(int),'prev':prev.astype(int)})
        table.loc[take].to_csv(path,index=False,header=False,lineterminator='\n')
    return path

def load(end):
    days = pd.bdate_range('2016-01-01',f'{end}-12-31')
    frames = []
    manifest = []
    for y in range(2016,end+1):
        for m in range(1,13):
            sides = []
            for s in ('bid','ask'):
                path = prepare(y,m,s)
                a = pd.read_csv(path,names=['minute',s,s+'_active'],index_col=0)
                assert a.index.is_unique and a.index.is_monotonic_increasing
                sides.append(a)
                manifest.append([path.name,len(a),hashlib.sha256(path.read_bytes()).hexdigest()])
            pair = sides[0].join(sides[1],how='inner')
            pair.index = pd.Timestamp(y,m,1) + pd.to_timedelta(pair.index,unit='min')
            frames.append(pair)
    df = pd.concat(frames)
    assert df.index.is_unique and df.index.is_monotonic_increasing
    pd.DataFrame(manifest,columns=['input','snapshots','sha256']).to_csv(ROOT/'inputs.csv',index=False)
    valid = ((df.ask-df.bid).between(1,5000)) & ((df.bid_active+df.ask_active)>0)
    q = df.loc[valid,['bid','ask']]/1000
    assert (q.bid>0).all()
    print(len(days),'weekdays',len(df),'paired snapshots',len(q),'usable quotes')
    return days,q
