import sys,math;sys.path.insert(0,'g3s')
from lint import *
for c,f,size in (('A','appicon-1024.svg',1024),('A','appicon-48.svg',48),('B','appicon-1024.svg',1024)):
    subs,*_=parse(R+{'A':'A-d5-05','B':'B-d1-04'}[c]+'/rifinito/'+f)
    P=[]
    for s in subs[1:]: P+=poly(s,200)
    xs=[p[0] for p in P];ys=[p[1] for p in P]
    cx=cy=size/2
    r=max(math.hypot(x-cx,y-cy) for x,y in P)
    safe=0.61*size
    bb=(min(xs),min(ys),max(xs),max(ys))
    print(c,f,'bbox %.1f,%.1f - %.1f,%.1f'%bb,'w %.1f h %.1f'%(bb[2]-bb[0],bb[3]-bb[1]),'zona 61%%: %.1f..%.1f'%((size-safe)/2,(size+safe)/2),'dentro' if bb[0]>=(size-safe)/2 and bb[2]<=(size+safe)/2 and bb[1]>=(size-safe)/2 and bb[3]<=(size+safe)/2 else 'FUORI','r max %.1f vs cerchio 40%% %.1f'%(r,0.4*size),'centro bbox (%.1f,%.1f)'%((bb[0]+bb[2])/2,(bb[1]+bb[3])/2))
# spessore minimo e S bbox per mark
for c,d in (('A','A-d5-05'),('B','B-d1-04')):
    subs,*_=parse(R+d+'/rifinito/mark.svg')
    P=[]
    for s in subs: P+=poly(s,200)
    xs=[p[0] for p in P];ys=[p[1] for p in P]
    print(c,'mark bbox',min(xs),min(ys),max(xs),max(ys),'viewBox')
