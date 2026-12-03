/* Esegue tutti gli oracoli su un bersaglio, in parallelo, e stampa la tabella degli esiti per id.
   Uso: node esegui-tutti.js --bersaglio=<prototipo|baseline|build|plancia> --url=<base> [--out=<cartella>] [--solo=v1,c9]
   Gli esiti grezzi stanno in <out>/<bersaglio>/<oracolo>.json (id, esito, valori, soglia per ogni cella). */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const ORACOLI = ['v1', 'v2v3', 'v2b', 'v4', 'v4b', 'v4c', 'v5v9', 'v6', 'v7v8v11g6', 'v8b_v10', 'v12', 'v13', 'v14', 'regress', 'c9'];
const a = {}; process.argv.slice(2).forEach(x => { const m = /^--([^=]+)=(.*)$/.exec(x); if (m) a[m[1]] = m[2]; });
const out = a.out || path.join(__dirname, 'esiti'); const lista = a.solo ? a.solo.split(',') : ORACOLI;
const passa = ['--bersaglio=' + (a.bersaglio || 'prototipo'), '--url=' + a.url, '--out=' + out];
if (!a.url) { console.error('manca --url'); process.exit(2); }
// un solo nuovo tentativo: lanciare molti Chromium insieme puo' far fallire l'avvio di uno
const lancia = o => new Promise(res => { const p = spawn(process.execPath, [path.join(__dirname, o + '.js'), ...passa], { stdio: 'ignore' }); p.on('close', c => res(c)); });
Promise.all(lista.map(async o => { let c = await lancia(o); if (c !== 0) c = await lancia(o); return [o, c]; })).then(r => {
  const dir = path.join(out, a.bersaglio || 'prototipo'); const righe = [];
  r.forEach(([o, c]) => { const f = path.join(dir, o + '.json'); if (c !== 0 || !fs.existsSync(f)) { righe.push(`${o}\tERRORE (exit ${c})`); return; }
    JSON.parse(fs.readFileSync(f, 'utf8')).esiti.forEach(e => righe.push(`${e.id}\t${e.esito}\tpass ${e.pass} fail ${e.fail} n/a ${e.non_applicabile} info ${e.informativo}`)); });
  console.log(righe.join('\n'));
});
