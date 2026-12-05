import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator
plt.rcParams['font.family']='DejaVu Sans'
data=[('No. 3, Op. 2/3',['I','II','III','IV'],[802121,726641,595864,564315]),
 ('No. 5, Op. 10/1',['I','II','III'],[761375,669077,539960]),
 ('No. 6, Op. 10/2',['I','II','III'],[524590,473693,490785]),
 ('No. 8 “Pathétique”',['I','II','III'],[2284303,5722907,2480504]),
 ('No. 9, Op. 14/1',['I','II','III'],[428709,458411,331662]),
 ('No. 14 “Moonlight”',['I','II','III'],[48540720,8168590,20072757]),
 ('No. 16, Op. 31/1',['I','II','III'],[226502,196734,165190]),
 ('No. 20, Op. 49/2',['I','II'],[268731,220636]),
 ('No. 30, Op. 109',['I','II','III'],[211664,217658,184673])]
BG='#F7F5EF'; BLUE='#257de0'; ORANGE='#f47230'; GRAY='#9a9a9a'; TXT='#1B2230'; TXT2='#4A5568'
col={'No. 8 “Pathétique”':BLUE,'No. 14 “Moonlight”':ORANGE}
fig,ax=plt.subplots(figsize=(16.64,5.6),dpi=100)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.axvspan(1,4.6,color='#EAE6DA',zorder=0)
ax.axvline(1,color=TXT2,lw=2,zorder=1)
rows=list(reversed(data))
for y,(name,mv,p) in enumerate(rows):
    c=col.get(name,GRAY)
    ax.axhline(y,color='#E2DED3',lw=1,zorder=0)
    for i in range(len(p)-1):
        r=p[i+1]/p[i]
        ax.scatter(r,y,s=260 if c!=GRAY else 150,color=c,edgecolor=BG,linewidth=2.5,zorder=3)
        if c!=GRAY:
            ax.annotate(f'{mv[i]}→{mv[i+1]}  {r:.2f}×',(r,y),xytext=(0,14),textcoords='offset points',ha='center',fontsize=18,color=TXT,fontweight='bold')
yp=[r[0] for r in rows].index('No. 8 “Pathétique”')
ax.text(2.45,yp+0.88,'My note: the Adagio was the movement\nI found hardest to memorize',fontsize=15,style='italic',color=TXT,ha='center',va='bottom',linespacing=1.15)
y30=[r[0] for r in rows].index('No. 30, Op. 109')
ax.annotate('My note: III (variations) was near-impossible to memorize',xy=(184673/217658,y30),xytext=(0.13,y30),fontsize=15,style='italic',color=TXT,ha='left',va='center',bbox=dict(fc=BG,ec='none',pad=3),arrowprops=dict(arrowstyle='-',color=TXT2,lw=1.5,shrinkA=4,shrinkB=9))
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows],fontsize=18)
for t,(name,_,_) in zip(ax.get_yticklabels(),rows):
    t.set_color(TXT if name in col else TXT2); 
    if name in col: t.set_fontweight('bold')
ax.set_xscale('log'); ax.set_xlim(0.12,4.6)
ax.xaxis.set_major_locator(FixedLocator([0.125,0.25,0.5,1,2,4])); ax.xaxis.set_minor_locator(NullLocator())
ax.set_xticklabels(['0.125×','0.25×','0.5×','1×','2×','4×'],fontsize=17)
ax.set_ylim(-0.6,len(rows)-0.2)
for s in ['top','right','left']: ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#BDB8AA'); ax.tick_params(axis='y',length=0); ax.tick_params(axis='x',color='#BDB8AA',labelcolor=TXT2)
ax.set_xlabel('Plays of a movement ÷ plays of the movement before it  (log scale)',fontsize=17,color=TXT2,labelpad=8)
ax.text(1.05,len(rows)-0.35,'Rises: listeners starting mid-sonata',fontsize=17,color=TXT,va='top')
ax.text(0.95,len(rows)-0.35,'Falls: listeners dropping off',fontsize=17,color=TXT2,va='top',ha='right')
fig.subplots_adjust(left=0.19,right=0.985,top=0.98,bottom=0.15)
fig.savefig('chart_slide.png',dpi=200,facecolor=BG)
print('ok')
