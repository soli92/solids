(() => {
const cv=document.createElement('canvas');cv.width=cv.height=1;const cx=cv.getContext('2d',{willReadFrequently:true});
function rgba(s){cx.clearRect(0,0,1,1);cx.fillStyle='#000';cx.fillStyle=s;cx.fillRect(0,0,1,1);const d=cx.getImageData(0,0,1,1).data;
 // alpha-preserving: re-draw on transparent keeps alpha premultiplied; approximate
 return [d[0],d[1],d[2],d[3]/255]}
function over(top,bot){const a=top[3];return [top[0]*a+bot[0]*(1-a),top[1]*a+bot[1]*(1-a),top[2]*a+bot[2]*(1-a),1]}
function lum(c){const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])}
function cr(a,b){const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
function bgOf(el){const chain=[];let e=el;while(e&&e.nodeType===1){const cs=getComputedStyle(e);const c=rgba(cs.backgroundColor);if(c[3]>0)chain.push(c);if(c[3]>=1)break;e=e.parentElement}
 let base=rgba(getComputedStyle(document.body).backgroundColor);if(base[3]<1)base=[255,255,255,1];
 let r=chain.length&&chain[chain.length-1][3]>=1?chain.pop():base; if(r[3]<1)r=over(r,base);
 while(chain.length){r=over(chain.pop(),r)}return r}
const vis=e=>{const r=e.getBoundingClientRect();if(r.width<1||r.height<1)return false;const cs=getComputedStyle(e);return cs.visibility!=='hidden'&&cs.display!=='none'&&parseFloat(cs.opacity)>0}
const out={text:[],targets:[],nontext:[]};
const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const seen=new Set();
while(n=w.nextNode()){const t=n.textContent.trim();if(!t)continue;const el=n.parentElement;if(seen.has(el)||!vis(el))continue;seen.add(el);
 if(el.closest('[disabled],[aria-disabled=true],[data-disabled]'))continue;
 const cs=getComputedStyle(el);let fg=rgba(cs.color);let bg=bgOf(el);
 // opacity of ancestors
 let op=1,p=el;while(p&&p!==document.body){op*=parseFloat(getComputedStyle(p).opacity);p=p.parentElement}
 if(fg[3]<1)fg=over(fg,bg); if(op<1)fg=over([fg[0],fg[1],fg[2],op],bg);
 const ratio=cr(fg,bg);const fs=parseFloat(cs.fontSize),fw=parseInt(cs.fontWeight);const large=fs>=24||(fs>=18.66&&fw>=700);
 if(ratio<(large?3:4.5))out.text.push({t:t.slice(0,40),r:+ratio.toFixed(2),fs,fg:fg.slice(0,3).map(Math.round).join(','),bg:bg.slice(0,3).map(Math.round).join(','),cls:(el.className||'').toString().slice(0,60),tag:el.tagName})}
const sel='button,a[href],input:not([type=hidden]),textarea,select,[role=button],[role=tab],[role=switch],[role=checkbox],[role=radio],[role=menuitem],[role=slider],[role=option],[tabindex="0"]';
document.querySelectorAll(sel).forEach(el=>{if(!vis(el))return;const r=el.getBoundingClientRect();
 let w=r.width,h=r.height;
 // hit area incl. ::after
 const a=getComputedStyle(el,'::after');let ah=0,aw=0;if(a.content!=='none'&&a.position==='absolute'){aw=parseFloat(a.width)||0;ah=parseFloat(a.height)||0}
 const ew=Math.max(w,aw),eh=Math.max(h,ah);
 if(Math.min(ew,eh)<48)out.targets.push({tag:el.tagName,role:el.getAttribute('role')||el.type||'',w:Math.round(w),h:Math.round(h),hitW:Math.round(ew),hitH:Math.round(eh),t:(el.textContent||el.getAttribute('aria-label')||'').trim().slice(0,20),cls:(el.className||'').toString().slice(0,50)})});
document.querySelectorAll('input:not([type=hidden]),textarea,[role=checkbox],[role=switch],[role=radio],button[role=combobox],[data-slot=input],[data-slot=textarea],[data-slot=select-trigger]').forEach(el=>{if(!vis(el))return;const cs=getComputedStyle(el);
 const bw=parseFloat(cs.borderTopWidth);const bc=rgba(cs.borderTopColor);const bg=bgOf(el.parentElement||el);let bgs=bgOf(el);
 if(bw>0&&bc[3]>0){const b=bc[3]<1?over(bc,bgs):bc;out.nontext.push({tag:el.tagName,role:el.getAttribute('role')||el.type||'',bw,vsParent:+cr(b,bg).toFixed(2),vsSelf:+cr(b,bgs).toFixed(2),cls:(el.className||'').toString().slice(0,40)})}
 else out.nontext.push({tag:el.tagName,role:el.getAttribute('role')||el.type||'',bw:0,vsSelfBg:+cr(bgs,bg).toFixed(2),cls:(el.className||'').toString().slice(0,40)})});
return out})()
