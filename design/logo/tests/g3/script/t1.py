import sys,random,json;sys.path.insert(0,'g3s')
from h import *
FONTS='/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/'
FF='<style>@font-face{font-family:DMS;src:url(%sDMSans.ttf);font-weight:100 1000}</style>'%FONTS
# spec distrattore: (etichetta, font css, char, y0, H, dot(diam, y0) o None)
def cv(i,px,font,ch,y0,H,dot,color):
    d=json.dumps(dict(f=font,ch=ch,px=px,y0=y0,H=H,dot=dot,col=color))
    return "<canvas width='%d' height='%d' style='display:block' data-s='%s'></canvas>"%(px,px,d)
JS='''<script>document.fonts.load("900 20px DMS").then(()=>{document.querySelectorAll("canvas").forEach(c=>{const s=JSON.parse(c.dataset.s);const x=c.getContext("2d");x.fillStyle=s.col;x.textAlign="center";x.textBaseline="alphabetic";
x.font=s.f.replace("SIZE","100px");const m=x.measureText(s.ch);const h=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;const k=s.H/h*100;x.font=s.f.replace("SIZE",k+"px");const m2=x.measureText(s.ch);
x.fillText(s.ch,s.px/2,s.y0+m2.actualBoundingBoxAscent);if(s.dot){x.beginPath();x.arc(s.px/2,s.dot[1]+s.dot[0]/2,s.dot[0]/2,0,7);x.fill();}});document.title="ok";});</script>'''
def dist(c,px,col):
    if c=='A':
        H=16 if px==16 else 28; y0=0 if px==16 else 2
        return [('S Helvetica Bold',cv(0,px,'700 SIZE Helvetica','S',y0,H,None,col)),('S DM Sans 900',cv(0,px,'900 SIZE DMS','S',y0,H,None,col)),('S Georgia Bold',cv(0,px,'700 SIZE Georgia','S',y0,H,None,col)),('$ Helvetica Bold',cv(0,px,'700 SIZE Helvetica','$',y0,H,None,col))]
    H=10 if px==16 else 20; y0=6 if px==16 else 9; dd=4 if px==16 else 5; d0=1 if px==16 else 2
    return [('S Helvetica Bold + punto',cv(0,px,'700 SIZE Helvetica','S',y0,H,(dd,d0),col)),('S Arial Bold + punto',cv(0,px,'700 SIZE Arial','S',y0,H,(dd,d0),col)),('S Futura Bold + punto',cv(0,px,'700 SIZE Futura','S',y0,H,(dd,d0),col)),('S Georgia Bold',cv(0,px,'700 SIZE Georgia','S',y0,H,None,col))]
res={}
for seed in (11,29):
  for c in 'AB':
    for tema,(bg,fg) in {'chiaro':('#fff','#111'),'scuro':('#202124','#eee')}.items():
        rows='';info=[]
        for px,name in ((16,'mark-small-16.svg'),(32,'mark-small-32.svg')):
            items=[('CANDIDATO',svg(c,name,px))]+dist(c,px,fg)
            random.seed(seed*100+px+ord(c));random.shuffle(items)
            pos=[i for i,x in enumerate(items) if x[0]=='CANDIDATO'][0]+1
            info.append((px,pos,[x[0] for x in items]))
            rows+='<div style="display:flex;gap:%dpx;margin:14px;align-items:center">'%(px)+''.join('<div>%s</div>'%x[1] for x in items)+'</div>'
        html=FF+'<body style="margin:0;background:%s;color:%s">%s%s'%(bg,fg,rows,JS)
        n='t1-%s-%s-s%d'%(c,tema,seed)
        shot(html,n,330,100)
        zoom(n,n+'-x5',330,100,5)
        res[n]=info
        print(n,info)
json.dump(res,open('g3s/t1.json','w'))
