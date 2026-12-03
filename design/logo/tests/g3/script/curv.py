import sys,math;sys.path.insert(0,'g3s')
from lint import *
def kap(p0,p1,p2,p3,t):
    d1=(3*((1-t)**2*(p1[0]-p0[0])+2*t*(1-t)*(p2[0]-p1[0])+t*t*(p3[0]-p2[0])),3*((1-t)**2*(p1[1]-p0[1])+2*t*(1-t)*(p2[1]-p1[1])+t*t*(p3[1]-p2[1])))
    d2=(6*((1-t)*(p2[0]-2*p1[0]+p0[0])+t*(p3[0]-2*p2[0]+p1[0])),6*((1-t)*(p2[1]-2*p1[1]+p0[1])+t*(p3[1]-2*p2[1]+p1[1])))
    return (d1[0]*d2[1]-d1[1]*d2[0])/(math.hypot(*d1)**3 if math.hypot(*d1)>1e-9 else 1)
def tin(sg):
    h=sg[3] if sg[3]!=sg[4] else sg[2]; return (sg[4][0]-h[0],sg[4][1]-h[1])
def tout(sg):
    h=sg[2] if sg[2]!=sg[1] else sg[3]; return (h[0]-sg[1][0],h[1]-sg[1][1])
for c,d in (('A','A-d5-05'),('B','B-d1-04')):
    for f in ('mark.svg','wordmark.svg'):
        subs,*_=parse(R+d+'/rifinito/'+f)
        print('##',c,f)
        mx=0
        for si,s in enumerate(subs):
            segs=[x for x in s if x[0]!='Z']
            for k in range(len(segs)):
                a=segs[k-1];b=segs[k]
                if a[0]!='C' or b[0]!='C': continue
                u=tin(a);v=tout(b)
                ang=abs(math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1])))
                if ang<1.5:
                    ka=kap(*a[1:],1.0);kb=kap(*b[1:],0.0)
                    L=max(abs(ka),abs(kb))
                    # scala in 1/u (u=10 per A, 40 per B)
                    un=10 if c=='A' else 40
                    print('  nodo',b[1],'G1 ang %.2f'%ang,'k_in %.4f k_out %.4f (1/u: %.3f %.3f) salto %.3f /u'%(ka,kb,ka*un,kb*un,abs(ka-kb)*un))
                    mx=max(mx,abs(ka-kb)*un)
                elif ang<8: print('  nodo',b[1],'quasi-G1 ang %.2f'%ang)
        print('  salto max /u: %.3f'%mx)
