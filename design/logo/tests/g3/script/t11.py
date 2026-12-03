import sys,json,subprocess,re,base64;sys.path.insert(0,'g3s')
from h import *
import numpy as np
def alpha(path,px):
    sv=open(path).read();sv=re.sub(r'<!--.*?-->','',sv,flags=re.S).replace('currentColor','#000')
    url='data:image/svg+xml;base64,'+base64.b64encode(sv.encode()).decode()
    html='<pre id=o></pre><script>const px=%d;const im=new Image();im.onload=()=>{const c=document.createElement("canvas");c.width=c.height=px;const x=c.getContext("2d");x.drawImage(im,0,0,px,px);const d=x.getImageData(0,0,px,px).data;const a=[];for(let i=3;i<d.length;i+=4)a.push(d[i]);document.getElementById("o").textContent=JSON.stringify(a)};im.src="%s"</script>'%(px,url)
    p=O+'_a.html';open(p,'w').write(html)
    r=subprocess.run([CH,'--headless','--disable-gpu','--virtual-time-budget=3000','--dump-dom','file://'+p],capture_output=True,text=True)
    import os;os.remove(p)
    return np.array(json.loads(re.search(r'<pre id="o">(.*?)</pre>',r.stdout,re.S).group(1))).reshape(px,px)
for c in 'AB':
    for px in (16,24,32):
        a=alpha(C[c]+'mark-small-%d.svg'%px,px)
        nz=a>0;grey=(a>10)&(a<245)
        # bordi: colonne/righe con transizioni nette
        print(c,px,'pixel non vuoti %d, grigi %d = %.0f%% ; pieni %d'%(nz.sum(),grey.sum(),100*grey.sum()/nz.sum(),(a>=245).sum()))
    if c=='A':
        a=alpha(C[c]+'appicon-48.svg',48);nz=a>0;grey=(a>10)&(a<245);print(c,'appicon-48 grigi %.0f%%'%(100*grey.sum()/nz.sum()))
