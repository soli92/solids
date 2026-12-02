export async function open(){
  const l=await (await fetch('http://127.0.0.1:9333/json/list')).json();
  const t=l.find(x=>x.type==='page');
  const ws=new WebSocket(t.webSocketDebuggerUrl);
  await new Promise(r=>ws.onopen=r);
  let id=0;const p=new Map();const ev=[];
  ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id&&p.has(d.id)){p.get(d.id)(d);p.delete(d.id)}else ev.push(d)};
  const send=(method,params={})=>new Promise(r=>{const i=++id;p.set(i,r);ws.send(JSON.stringify({id:i,method,params}))});
  await send('Page.enable');
  const sleep=ms=>new Promise(r=>setTimeout(r,ms));
  const nav=async(url,w=1200)=>{await send('Page.navigate',{url});await sleep(w)};
  const ev_=async(expr)=>{const r=await send('Runtime.evaluate',{expression:expr,returnByValue:true,awaitPromise:true});if(r.result.exceptionDetails)return {err:JSON.stringify(r.result.exceptionDetails).slice(0,300)};return r.result.result.value};
  const shot=async(f,full=false)=>{const r=await send('Page.captureScreenshot',{format:'png'});(await import('fs')).writeFileSync(f,Buffer.from(r.result.data,'base64'))};
  const key=async(k,code,vk)=>{for(const type of['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:k,code,windowsVirtualKeyCode:vk})};
  const size=(w,h)=>send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile:false});
  return {send,nav,ev:ev_,shot,key,sleep,size,close:()=>ws.close()};
}
