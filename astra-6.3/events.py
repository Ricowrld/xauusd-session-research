"""Breakout timing, causal direction models and intraday extensions."""
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
def calendar_mask(days):
    hol=USFederalHolidayCalendar().holidays(days[0],days[-1])
    return (~days.isin(hol)) & ~((days.month==11)&(days.weekday==4)&(days.day>=23)&(days.day<=29)) & ~((days.month==12)&(days.day>=23)&(days.day<=26)) & ~((days.month==7)&(days.day==3))

def predict(features,target,days):
    # One-year forward ridge models. Standardisation uses training rows only.
    A=pd.DataFrame(features,index=days).to_numpy()
    pred=np.full(len(days),np.nan)
    for yr in range(2018,days[-1].year+1):
        tr=(days.year<yr)&np.isfinite(A).all(axis=1)&np.isfinite(target)
        te=(days.year==yr)&np.isfinite(A).all(axis=1)
        if tr.sum()<250:continue
        a=A[tr]
        x=((A-a.mean(0))/np.maximum(a.std(0),1e-8)).clip(-4,4)
        z=np.column_stack([np.ones(len(x)),x])
        b=np.linalg.solve(z[tr].T@z[tr]+50*np.eye(z.shape[1]),z[tr].T@target[tr].clip(-25,25))
        pred[te]=z[te]@b
    return pd.Series(pred,index=days)
