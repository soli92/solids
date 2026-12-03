import re,subprocess,os,random
R='/Users/simone.olivieri/Documents/Personal/Repos/solids/design/logo/'
O=R+'tests/g3/'
CH='/Users/simone.olivieri/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell'
C={'A':R+'master/A-d5-05/rifinito/','B':R+'master/B-d1-04/rifinito/'}
def svg(c,name,w=None,h=None,style=''):
    s=open(C[c]+name).read()
    s=re.sub(r'<!--.*?-->','',s,flags=re.S)
    a=''
    if w: a+=' width="%s"'%w
    if h: a+=' height="%s"'%h
    return s.replace('<svg ','<svg%s style="display:block;%s" '%(a,style),1)
def shot(html,name,w,h,dpr=1):
    p=O+name+'.html';open(p,'w').write(html)
    r=subprocess.run([CH,'--headless','--disable-gpu','--hide-scrollbars','--virtual-time-budget=3000','--force-device-scale-factor=%s'%dpr,'--window-size=%d,%d'%(w,h),'--screenshot='+O+name+'.png','file://'+p],capture_output=True)
    return O+name+'.png'
def zoom(png,name,w,h,scale,bg='#888'):
    html='<body style="margin:0;background:%s"><img src="%s" style="image-rendering:pixelated;width:%dpx;display:block">'%(bg,O+png+'.png',w*scale)
    return shot(html,name,w*scale,h*scale)
