import {open} from './cdp.mjs';import fs from 'fs';
const c=await open();await c.size(1280,900);
const fn=fs.readFileSync('audit_fn.js','utf8');
const idx=await (await fetch('http://localhost:6107/index.json')).json();
const ids=Object.keys(idx.entries).filter(i=>idx.entries[i].type==='story'&&(i.startsWith('solids-m3')||i.startsWith('solids-ui')));
const themes=process.argv[2].split(',');const res={};
for(const th of themes)for(const id of ids){
 const g=`&globals=theme:${th}`;
 await c.nav(`http://localhost:6107/iframe.html?id=${id}&viewMode=story${g}`,900);
 res[th+'|'+id]=await c.ev(fn);
}
fs.writeFileSync(`audit_${themes.join('-')}.json`,JSON.stringify(res));
c.close();
