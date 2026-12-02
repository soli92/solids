import {open} from './cdp.mjs';import fs from 'fs';
const c=await open();await c.size(1280,900);
const ths=process.argv[2].split(',');const idsArg=process.argv[3];
const idx=await (await fetch('http://localhost:6107/index.json')).json();
const ids=idsArg==='all'?Object.keys(idx.entries).filter(i=>idx.entries[i].type==='story'&&(i.startsWith('solids-m3')||i.startsWith('solids-ui'))):idsArg.split(',');
const probe=`(()=>{const e=document.activeElement;if(!e||e===document.body)return null;const cs=getComputedStyle(e);const r=e.getBoundingClientRect();
const cv=document.createElement('canvas');cv.width=cv.height=1;const cx=cv.getContext('2d');const rgba=s=>{cx.clearRect(0,0,1,1);cx.fillStyle=s;cx.fillRect(0,0,1,1);return [...cx.getImageData(0,0,1,1).data]};
let bg=null,p=e;while(p){const b=rgba(getComputedStyle(p).backgroundColor);if(b[3]===255){bg=b;break}p=p.parentElement}
const L=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
const oc=rgba(cs.outlineColor);const ratio=bg?(Math.max(L(oc),L(bg))+.05)/(Math.min(L(oc),L(bg))+.05):null;
return {tag:e.tagName,role:e.getAttribute('role')||e.type||'',t:(e.getAttribute('aria-label')||e.textContent||e.placeholder||'').trim().slice(0,18),ow:cs.outlineWidth,os:cs.outlineStyle,oo:cs.outlineOffset,oc:cs.outlineColor,bs:cs.boxShadow==='none'?'':cs.boxShadow.slice(0,50),ratio:ratio&&+ratio.toFixed(2),fv:e.matches(':focus-visible'),w:Math.round(r.width),h:Math.round(r.height)}})()`;
const res={};
for(const th of ths)for(const id of ids){
 await c.nav(`http://localhost:6107/iframe.html?id=${id}&viewMode=story&globals=theme:${th}`,700);
 await c.ev('document.activeElement&&document.activeElement.blur()');
 const seen=[];let last='';
 for(let i=0;i<22;i++){await c.key('Tab','Tab',9);await c.sleep(420);const p=await c.ev(probe);if(!p)break;const k=JSON.stringify([p.tag,p.t,p.w,p.h,p.role]);if(seen.some(s=>s.k===k)&&i>3){}
  seen.push({k,...p})}
 res[th+'|'+id]=seen;
}
fs.writeFileSync(`focus_${ths.join('-')}.json`,JSON.stringify(res));c.close();
