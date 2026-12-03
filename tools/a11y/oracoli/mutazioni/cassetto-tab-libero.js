/* TSK-1175, mutazione di REG-cassetto-shifttab: `inert` non ha effetto e il Tab non e' trattenuto dal guscio
   (il gestore su document non lo riceve), quindi il fuoco esce dal cassetto. Atteso: rosso. */
Object.defineProperty(HTMLElement.prototype, 'inert', { configurable: true, get() { return false; }, set() {} });
window.addEventListener('keydown', e => { if (e.key === 'Tab') e.stopImmediatePropagation(); }, true);
