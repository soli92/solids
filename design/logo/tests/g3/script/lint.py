import re,sys,math,glob,os
import numpy as np
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
R='/Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/master/'
def parse(f):
    s=open(f).read()
    forb=[t for t in ('stroke','<g','transform','<text','font','mask','clipPath','filter','gradient','opacity','<image','<use','style=') if t in re.sub(r'<!--.*?-->','',s,flags=re.S)]
    npaths=len(re.findall(r'<path',s))
    ds=re.findall(r' d="([^"]+)"',s)
    subs=[]
    for d in ds:
        toks=re.findall(r'[A-Za-z]|-?\d+\.?\d*(?:e-?\d+)?',d)
        i=0;cur=None;pos=None;cmds=set()
        while i<len(toks):
            t=toks[i]
            if t=='M': pos=(float(toks[i+1]),float(toks[i+2]));start=pos;cur=[];subs.append(cur);i+=3;cmds.add('M')
            elif t=='L': p=(float(toks[i+1]),float(toks[i+2]));cur.append(('L',pos,p));pos=p;i+=3
            elif t=='C':
                v=[float(x) for x in toks[i+1:i+7]];cur.append(('C',pos,(v[0],v[1]),(v[2],v[3]),(v[4],v[5])));pos=(v[4],v[5]);i+=7
            elif t=='Z':
                if pos!=start: cur.append(('L',pos,start));pos=start
                cur.append(('Z',));i+=1
            else: cmds.add(t);i+=1
        d_cmds=set(re.findall(r'[A-Za-z]',d))
    return subs,forb,npaths,d_cmds,s
def bz(p0,p1,p2,p3,t):
    a=(1-t)**3;b=3*t*(1-t)**2;c=3*t*t*(1-t);d=t**3
    return (a*p0[0]+b*p1[0]+c*p2[0]+d*p3[0],a*p0[1]+b*p1[1]+c*p2[1]+d*p3[1])
def poly(sub,n=40):
    P=[]
    for sg in sub:
        if sg[0]=='C':
            for k in range(n): P.append(bz(*sg[1:],k/n))
        elif sg[0]=='L': P.append(sg[1])
    return P
def area(P): return 0.5*sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))
def roots(a,b,c):
    # derivative coefficients of cubic 1D: returns t in (0,1)
    A=-a+3*b-3*c; # placeholder
def ext(p0,p1,p2,p3):
    # interior extrema of 1D bezier
    a=3*(-p0+3*p1-3*p2+p3);b=6*(p0-2*p1+p2);c=3*(p1-p0)
    r=[]
    if abs(a)<1e-9:
        if abs(b)>1e-9: r=[-c/b]
    else:
        D=b*b-4*a*c
        if D>=0: r=[(-b+math.sqrt(D))/(2*a),(-b-math.sqrt(D))/(2*a)]
    return [t for t in r if 1e-3<t<1-1e-3]
def infl(p0,p1,p2,p3,n=400):
    sg=[];
    for k in range(n+1):
        t=k/n
        d1=(3*((1-t)**2*(p1[0]-p0[0])+2*t*(1-t)*(p2[0]-p1[0])+t*t*(p3[0]-p2[0])),3*((1-t)**2*(p1[1]-p0[1])+2*t*(1-t)*(p2[1]-p1[1])+t*t*(p3[1]-p2[1])))
        d2=(6*((1-t)*(p2[0]-2*p1[0]+p0[0])+t*(p3[0]-2*p2[0]+p1[0])),6*((1-t)*(p2[1]-2*p1[1]+p0[1])+t*(p3[1]-2*p2[1]+p1[1])))
        sg.append(d1[0]*d2[1]-d1[1]*d2[0])
    ch=0
    for i in range(1,len(sg)):
        if sg[i-1]*sg[i]<0 and abs(sg[i])>1e-3 and abs(sg[i-1])>1e-3: ch+=1
    return ch
def lint(f,unit=None):
    subs,forb,npaths,cmds,s=parse(f)
    out={}
    out['paths']=npaths;out['vietati']=forb;out['comandi']=''.join(sorted(cmds))
    out['contorni']=len(subs)
    chiusi=all(sg[-1][0]=='Z' for sg in subs);out['chiusi']=chiusi
    nonint=0;nodes=0;handles0=0;extr=0;infls=0;short=0;obl=[];ang_min=999;oblnodes=0
    areas=[]
    for sub in subs:
        segs=[x for x in sub if x[0]!='Z']
        P=poly(sub);areas.append(area(P))
        for sg in segs:
            pts=[p for p in sg[1:]]
            for p in pts:
                for v in p:
                    if abs(v-round(v))>1e-6: nonint+=1
            nodes+=1
            if sg[0]=='C':
                p0,h1,h2,p3=sg[1:]
                if h1==p0 or h2==p3: handles0+=1
                for ax in (0,1):
                    extr+=len(ext(p0[ax],h1[ax],h2[ax],p3[ax]))
                infls+=infl(*sg[1:])
                for (a,h) in ((p0,h1),(p3,h2)):
                    dx,dy=h[0]-a[0],h[1]-a[1]
                    if dx==0 and dy==0: continue
                    ang=math.degrees(math.atan2(dy,dx))%180
                    if not any(abs(ang-x)<0.5 for x in (0,90,180)): obl.append((a,round(ang,1),round(math.hypot(dx,dy),1)))
            L=math.hypot(sg[-1][0]-sg[1][0],sg[-1][1]-sg[1][1])
            if sg[0]=='L' and L<1e-9: short+=1
        # angoli agli spigoli
        n=len(segs)
        for k in range(n):
            a=segs[k-1];b=segs[k]
            def dout(sg): 
                if sg[0]=='L': return (sg[2][0]-sg[1][0],sg[2][1]-sg[1][1])
                return (sg[2][0]-sg[1][0],sg[2][1]-sg[1][1]) if sg[2]!=sg[1] else (sg[3][0]-sg[1][0],sg[3][1]-sg[1][1])
            def din(sg):
                if sg[0]=='L': return (sg[2][0]-sg[1][0],sg[2][1]-sg[1][1])
                h=sg[3] if sg[3]!=sg[4] else sg[2]; return (sg[4][0]-h[0],sg[4][1]-h[1])
            u=din(a);v=dout(b)
            tl=abs(math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1])))
            if tl>3:
                inner=180-tl
                ang_min=min(ang_min,inner)
    out['nodi_segmenti']=nodes;out['coord_non_intere']=nonint;out['maniglie_nulle']=handles0
    out['estremi_senza_nodo']=extr;out['flessi_in_cubica']=infls;out['seg_nulli']=short
    out['maniglie_oblique']=len(obl);out['angolo_min_spigolo']=None if ang_min==999 else round(ang_min,1)
    out['aree_con_segno']=[round(a) for a in areas]
    # sovrapposizioni: unione dei contorni esterni vs somma area
    # self-intersection per contorno
    si=[]
    for sub in subs:
        pg=Polygon(poly(sub,30))
        si.append(pg.is_valid)
    out['contorni_validi']=si
    # contorni che si intersecano fra loro
    pols=[Polygon(poly(sub,30)).buffer(0) for sub in subs]
    inter=0
    for i in range(len(pols)):
        for j in range(i+1,len(pols)):
            ls=LineString(list(pols[i].exterior.coords));lt=LineString(list(pols[j].exterior.coords))
            if ls.crosses(lt): inter+=1
    out['intersezioni_fra_contorni']=inter
    return out,obl,subs
if __name__=='__main__':
    for c in ('A-d5-05','B-d1-04'):
        print('#####',c)
        for f in sorted(glob.glob(R+c+'/rifinito/*.svg')):
            o,obl,subs=lint(f)
            print(os.path.basename(f),o)
            if obl: print('    obliqui:',obl[:12])
