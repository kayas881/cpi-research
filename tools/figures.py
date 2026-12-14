"""Draw the report figures from the two public aggregate tables."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

root = Path(__file__).resolve().parents[1]
out = root / 'figures'
out.mkdir(exist_ok=True)
ink, teal, rust, slate = '#162E43', '#00695F', '#A33D17', '#4E6378'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':ink,'xtick.color':ink,'ytick.color':ink,
                     'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False})
def table(name):
    with (root/'results'/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))
def panel(w,h):
    f,ax = plt.subplots(figsize=(w,h),facecolor='white')
    return f,ax
def save(f,name):
    f.savefig(out/(name+'.png'),dpi=205,facecolor=f.get_facecolor(),metadata={'Software':'CPI / Matplotlib'})
    plt.close(f)

def deadline_plot(dark: bool) -> None:
    if dark:
        bg, grid, guide = '#0D1117', '#303C49', '#8395A5'
        ink, teal, rust, slate = '#E6EDF3', '#6CDBCC', '#FFA878', '#A3BDD7'
    else:
        bg, grid, guide = 'white', '#DAE2E7', '#A3B2B8'
        ink, teal, rust, slate = '#162E43', '#00695F', '#A33D17', '#4E6378'
    with plt.rc_context({'text.color':ink, 'xtick.color':ink, 'ytick.color':ink}):
        r = table('deadlines')
        f,a=panel(9.6,4.05)
        f.set_facecolor(bg)
        a.set_facecolor(bg)
        f.subplots_adjust(left=.06,bottom=.20,right=.66,top=.84)
        f.text(.045,.914,'Opportunities meeting the deadline',weight='bold',fontsize=15)
        f.text(.95,.914,'11 windows   /   10 groups   /   1 speaker',ha='right',fontsize=10)
        x=[int(p['reserve_ms']) for p in r]
        a.set(xlim=(-14,516),ylim=(-.55,11.3),xticks=x,yticks=[0,2,4,6,8,10,11])
        a.grid(axis='y',color=grid,linewidth=.65)
        a.tick_params(length=0,pad=6)
        a.axvline(200,c=guide,ls=':',lw=1.25)
        a.set_xlabel('Time reserved to begin feedback (ms)',labelpad=8,color=ink)
        for key,label,c,mark,ls,y in [
         ('continuous_reference','Continuous reference',ink,'o','-',6.5),
         ('any_instant','Zero service cost',slate,'s','--',4.25),
         ('any','Queued service',teal,'o','-',2.25),
         ('verified','Accepted error',rust,'D',':',0)]:
            v=[int(p[key]) for p in r]
            a.plot(x,v,marker=mark,c=c,ls=ls,lw=2,ms=6.1 if key=='any_instant' else 4.2,
                   markerfacecolor=bg if key=='any_instant' else c,zorder=4)
            offset = [0, 1, 2, 3][['continuous_reference','any_instant','any','verified'].index(key)]
            ly = 7.6 - 1.95 * offset
            a.plot([536, 564], [ly,ly], c=c, marker=mark, markevery=[0], ms=5, lw=1.8, ls=ls, clip_on=False)
            a.text(574,ly,f'{label}   {v[2]}/11',color=c,va='center',fontsize=10,weight='bold')
        a.text(536,9.55,'HITS AT THE 200 MS RESERVE',weight='bold',color=slate,fontsize=9)
        f.text(.95,.045,'Descriptive counts on the same recordings',ha='right',color=slate,fontsize=9)
        save(f,'deadlines-dark' if dark else 'deadlines')


deadline_plot(False)
deadline_plot(True)

f,a=panel(9.6,3.52)
a.set_axis_off()
r=table('semantic')
f.text(.04,.88,'Recovering a value and grounding a claim',fontsize=15,weight='bold')
f.text(.04,.769,'Controlled text    /    60 groups    /    1,080 observations',color=slate)
for x,t in [(.24,'Value recall  /  448'),(.604,'Exact state  /  1,080')]:
    f.text(x,.627,t,weight='bold',fontsize=10)
for i,row in enumerate(r):
    y=.50-.119*i
    f.text(.04,y,row['arm'],va='center')
    for x,n,den,c in [(.24,row['correct'],448,teal),(.604,row['joint'],1080,ink)]:
        if not n:
            f.text(x,y,'Schema unavailable',va='center',color=slate,fontsize=10)
            continue
        for w,fc in [(.205,'#E9EEF1'),(.205*int(n)/den,c)]:
            f.add_artist(plt.Rectangle((x,y-.017),w,.034,facecolor=fc,transform=f.transFigure))
        f.text(x+.218,y,f'{int(n):,}  ({int(n)/den:.1%})',va='center',fontsize=10)
f.text(.04,.029,'Repeated observations share problems. Bars show sample proportions.',color=slate,fontsize=9)
save(f,'semantics')
f,a=panel(10,3.8)
f.subplots_adjust(left=0,right=1,bottom=0,top=1)
a.set(xlim=(0,10),ylim=(0,4))
a.set_axis_off()
def node(x,y,title,sub,c):
    a.text(x,y,title,fontsize=11.5,weight='bold',ha='center',color=c)
    a.text(x,y-.27,sub,fontsize=9.7,ha='center',color=slate)
def arrow(x,y,u,v):
    a.add_patch(FancyArrowPatch((x,y),(u,v),arrowstyle='-|>',mutation_scale=13,lw=1.2,color=slate))
a.text(.36,3.61,'ONLINE     /     record each update before seeing the next packet',color=teal,fontsize=10,weight='bold')
for i,(title,desc) in enumerate([('PCM16 audio','20 ms packets'),('Streaming ASR','current text'),('Arithmetic state','hold, reuse or accept'),('Decision log','cutoff and ready frames')]):
    node(1.21+2.5*i,2.98,title,desc,ink)
    if i<3:arrow(2.15+2.5*i,2.95,2.68+2.5*i,2.95)
a.plot([.36,9.64],[2.13,2.13],ls='--',color='#9AAFB8',lw=1)
a.text(.36,1.73,'EVALUATOR ONLY     /     labels join after replay',color=rust,fontsize=10,weight='bold')
node(1.56,.92,'Sealed judgments','prefix interpretations',ink)
node(4.39,.92,'Full-take review','evidence and timing intervals',ink)
node(8.58,.92,'Deadline score','one hit per opportunity',ink)
arrow(8.68,2.46,8.68,1.23)
arrow(5.86,.88,7.34,.88)
a.text(2.93,.89,'+',ha='center',color=slate,fontsize=14)
a.text(.36,.16,'The evaluator selects the scored windows. The recognizer never receives event times or future text.',fontsize=9.2,color=slate)
save(f,'architecture')
