from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from matplotlib.dates import YearLocator, DateFormatter
root=Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.hashsalt':'astra63','svg.fonttype':'none'})
fig, ax=plt.subplots(figsize=(10.6,5.4))
fig.subplots_adjust(left=.085,right=.87,bottom=.20,top=.72)
navy='#142f42'; teal='#06776b'; orange='#aa4d25'; grey='#536575'
def label(x,y,s,sz,c=navy,b=False):
    fig.text(x,y,s,color=c,fontsize=sz,weight='bold' if b else 'normal')
label(.025,.935,'ASTRA 6.3    /    XAUUSD                                       2016–2023     •     ONE OUNCE PER TRADE',10,teal,True)
label(.025,.857,'The two breakouts diverged after 2021',20,navy,True)
label(.025,.795,'Cumulative net P&L in USD, including quoted spreads, commission and modelled slippage',11,grey)
start=pd.Timestamp('2016-01-01'); boundary=pd.Timestamp('2022-01-01'); end=pd.Timestamp('2024-01-01')
ax.axvspan(boundary,end,color='#ecf3f6',lw=0)
ax.axvline(boundary,ls='--',color='#8c9fa8',lw=1.1)
ax.axhline(0,color='#899da7',lw=.9)
ax.text(.02,.91,'DEVELOPMENT',transform=ax.transAxes,color=grey,fontsize=9,weight='bold')
ax.text(.765,.91,'LATER CHECK',transform=ax.transAxes,color=grey,fontsize=9,weight='bold')
for f,c,name in [('leader',orange,'London'),('ny_exploratory',teal,'New York')]:
    t=pd.read_csv(root/(f+'.csv'),parse_dates=['date']).set_index('date').net
    z=t.reindex(pd.date_range(start,end),fill_value=0).cumsum()
    ax.step(z.index,z,where='post',lw=1.55,color=c)
    ax.scatter([end],[z.iloc[-1]],s=24,c=c,zorder=5,clip_on=False)
    ax.annotate(f'{name}\n+${z.iloc[-1]:,.2f}',(end,z.iloc[-1]),xytext=(9,0),textcoords='offset points',ha='left',va='center',weight='bold',color=c,fontsize=10,annotation_clip=False)
ax.set(xlim=(start,end),ylim=(-215,490),yticks=[-200,-100,0,100,200,300,400])
ax.set_xticks(pd.date_range(start,'2023-01-01',freq='YS'))
ax.xaxis.set_major_formatter(DateFormatter('%Y'))
ax.tick_params(length=0,pad=9,colors=grey)
ax.grid(axis='y',color='#dbe3e7',lw=.6)
ax.set_axisbelow(True)
for s in ax.spines.values():s.set_visible(False)
label(.025,.065,'London was selected before the later check. New York was identified after reviewing all 1,222 results.',10,grey)
fig.savefig(root/'comparison.svg',metadata={'Date':None})

