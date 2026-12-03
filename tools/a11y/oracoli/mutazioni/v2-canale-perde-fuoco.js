/* TSK-1175, mutazione di V2: al cambio di stato del canale la pagina toglie il fuoco al campo e ne svuota il
   valore (il difetto che V2 sorveglia: un ridisegno che non conserva fuoco e valore). Atteso: rosso. */
document.addEventListener('canale:cambio', () => {
  const a = document.activeElement;
  if (a && a.tagName === 'INPUT') { a.value = ''; a.blur(); }
});
