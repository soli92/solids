import sys,json,subprocess,re,base64;sys.path.insert(0,'g3s')
from h import *
FONTS='/private/tmp/claude-502/-Users-simone-olivieri-Documents-Personal-Repos-solids/2d7c587f-3e04-4442-8d1d-5ef1c1ebcf08/scratchpad/fonts/'
def specs(c,px):
    if c=='A':
        H=16 if px==16 else 28; y0=0 if px==16 else 2
        L=[('Helvetica Bold S','700 SIZE Helvetica','S',None),('DM Sans 900 S','900 SIZE DMS','S',None),('Georgia Bold S','700 SIZE Georgia','S',None),('$ Helvetica Bold','700 SIZE Helvetica','$',None)]
        return [(n,f,ch,y0,H,d) for n,f,ch,d in L]
    H=10 if px==16 else 20; y0=6 if px==16 else 9; dd=4 if px==16 else 5; d0=1 if px==16 else 2
    L=[('Helvetica Bold S+punto','700 SIZE Helvetica','S',(dd,d0)),('Arial Bold S+punto','700 SIZE Arial','S',(dd,d0)),('Futura Bold S+punto','700 SIZE Futura','S',(dd,d0)),('Georgia Bold S','700 SIZE Georgia','S',None)]
    return [(n,f,ch,y0,H,d) for n,f,ch,d in L]
out={}
for c in 'AB':
  for px in (16,32):
    sv=open(C[c]+'mark-small-%d.svg'%px).read()
    sv=re.sub(r'<!--.*?-->','',sv,flags=re.S).replace('currentColor','#000')
    dataurl='data:image/svg+xml;base64,'+base64.b64encode(sv.encode()).decode()
    sp=[dict(n=n,f=f,ch=ch,y0=y0,H=H,dot=d) for n,f,ch,y0,H,d in specs(c,px)]
    html='''<style>@font-face{font-family:DMS;src:url(%sDMSans.ttf);font-weight:100 1000}</style><pre id=o></pre><script>
const px=%d,sp=%s;const res={};
function alpha(c){const d=c.getContext("2d").getImageData(0,0,px,px).data;const a=[];for(let i=3;i<d.length;i+=4)a.push(d[i]);return a;}
document.fonts.load("900 20px DMS").then(()=>{
 for(const s of sp){const c=document.createElement("canvas");c.width=c.height=px;const x=c.getContext("2d");x.fillStyle="#000";x.textAlign="center";
  x.font=s.f.replace("SIZE","100px");const m=x.measureText(s.ch);const h=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;x.font=s.f.replace("SIZE",(s.H/h*100)+"px");const m2=x.measureText(s.ch);
  x.fillText(s.ch,px/2,s.y0+m2.actualBoundingBoxAscent);if(s.dot){x.beginPath();x.arc(px/2,s.dot[1]+s.dot[0]/2,s.dot[0]/2,0,7);x.fill();}res[s.n]=alpha(c);}
 const im=new Image();im.onload=()=>{const c=document.createElement("canvas");c.width=c.height=px;c.getContext("2d").drawImage(im,0,0,px,px);res["CAND"]=alpha(c);document.getElementById("o").textContent=JSON.stringify(res);};
 im.src="%s";});</script>'''%(FONTS,px,json.dumps(sp),dataurl)
    p=O+'_iou.html';open(p,'w').write(html)
    r=subprocess.run([CH,'--headless','--disable-gpu','--virtual-time-budget=4000','--dump-dom','file://'+p],capture_output=True,text=True)
    m=re.search(r'<pre id="o">(.*?)</pre>',r.stdout,re.S)
    res=json.loads(m.group(1).replace('&quot;','"'))
    import numpy as np
    A={k:np.array(v,float)/255 for k,v in res.items()}
    def iou(a,b): return np.minimum(a,b).sum()/np.maximum(a,b).sum()
    names=[k for k in A if k!='CAND']
    cand={k:round(iou(A['CAND'],A[k]),2) for k in names}
    pairs=[round(iou(A[a],A[b]),2) for i,a in enumerate(names) for b in names[i+1:]]
    print(c,px,'cand-vs',cand,'| distrattori fra loro: media %.2f min %.2f max %.2f'%(sum(pairs)/len(pairs),min(pairs),max(pairs)))
    out['%s%d'%(c,px)]=dict(cand=cand,pairs=pairs)
json.dump(out,open('g3s/t1iou.json','w'))
