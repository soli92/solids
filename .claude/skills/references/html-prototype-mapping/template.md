# Template di base del prototipo HTML

Riferimento di `html-prototype-mapping` (Fase C). Struttura minima che ogni prototipo rispetta: il generatore la
espande con il contenuto della spec. Il segnale di pronto (`data-pronto` sulla radice, `data-pronto-<regione>`
per regione) e' quello del contratto di misura §5.

```html
<!DOCTYPE html>
<html lang="it" data-state="default" data-pronto="false">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title><!-- PLACEHOLDER: Titolo componente/schermata --></title>

  <!-- CSS strategy: tailwind-cdn (default) -->
  <!-- Sostituire con <style> inline se css_strategy: inline | vanilla -->
  <script src="https://cdn.tailwindcss.com"></script>

  <style>
    /* Variabili CSS — art-director tokens o default */
    :root {
      --color-primary: #3B82F6;     /* Tailwind blue-500 — override con art_director_tokens.palette */
      --color-secondary: #6B7280;   /* Tailwind gray-500 */
      --color-error: #EF4444;       /* Tailwind red-500 */
      --color-success: #10B981;     /* Tailwind emerald-500 */
      --color-bg: #F9FAFB;          /* Tailwind gray-50 */
      --color-surface: #FFFFFF;
      --color-text: #111827;        /* Tailwind gray-900 */
      --color-text-muted: #6B7280;
      --spacing-unit: 0.25rem;      /* 4px base unit */
      --radius: 0.5rem;             /* 8px */
      --shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1);
      --font-family: system-ui, -apple-system, sans-serif;
    }

    /* Fallback offline minimale (se Tailwind CDN non raggiungibile) */
    body { font-family: var(--font-family); background: var(--color-bg); color: var(--color-text); margin: 0; padding: 1rem; }
    .card { background: var(--color-surface); border-radius: var(--radius); box-shadow: var(--shadow); padding: 1.5rem; }
    button { cursor: pointer; border-radius: var(--radius); padding: 0.5rem 1rem; border: none; }
    input, select, textarea { border-radius: var(--radius); border: 1px solid #D1D5DB; padding: 0.5rem; width: 100%; box-sizing: border-box; }

    /* Gestione stati — visibilita' condizionata a data-state */
    [data-state] .state-panel { display: none; }
    [data-state="default"] .state-default { display: block; }
    [data-state="hover"] .state-hover { display: block; }
    [data-state="active"] .state-active { display: block; }
    [data-state="error"] .state-error { display: block; }
    [data-state="empty"] .state-empty { display: block; }
    [data-state="success"] .state-success { display: block; }
    /* PLACEHOLDER: aggiungere regole per stati custom definiti nella spec */

    /* Indicatore stato corrente (debug/demo) */
    .state-indicator { position: fixed; bottom: 1rem; right: 1rem; background: rgba(0,0,0,0.7); color: #fff; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-family: monospace; }
  </style>
</head>
<body class="min-h-screen bg-gray-50">

  <!-- Indicatore stato corrente (utile in demo) -->
  <div class="state-indicator" id="state-label">Stato: default</div>

  <!-- Barra navigazione stati — esporre tutti gli stati come pulsanti cliccabili -->
  <nav class="flex gap-2 flex-wrap p-4 bg-white border-b border-gray-200 sticky top-0 z-10" aria-label="Navigazione stati prototipo">
    <span class="text-xs text-gray-500 self-center font-medium mr-2">Stati:</span>
    <button onclick="setState('default')" class="px-3 py-1 text-sm rounded-full bg-blue-100 text-blue-700 hover:bg-blue-200 transition">Default</button>
    <button onclick="setState('hover')" class="px-3 py-1 text-sm rounded-full bg-blue-100 text-blue-700 hover:bg-blue-200 transition">Hover</button>
    <button onclick="setState('error')" class="px-3 py-1 text-sm rounded-full bg-red-100 text-red-700 hover:bg-red-200 transition">Error</button>
    <button onclick="setState('empty')" class="px-3 py-1 text-sm rounded-full bg-gray-100 text-gray-700 hover:bg-gray-200 transition">Empty</button>
    <button onclick="setState('success')" class="px-3 py-1 text-sm rounded-full bg-green-100 text-green-700 hover:bg-green-200 transition">Success</button>
    <!-- PLACEHOLDER: aggiungere pulsanti per stati custom definiti nella spec -->
  </nav>

  <!-- Area principale — espandere con il contenuto della spec -->
  <main class="max-w-2xl mx-auto p-6" data-pronto-principale="false">

    <!-- STATO: default -->
    <div class="state-panel state-default card">
      <h1 class="text-2xl font-semibold text-gray-900 mb-4"><!-- PLACEHOLDER: Titolo --></h1>
      <p class="text-gray-600 mb-6"><!-- PLACEHOLDER: Descrizione o contenuto principale --></p>
      <!-- PLACEHOLDER: form, lista, card, ecc. derivati dalla spec -->
      <div class="flex gap-3">
        <button onclick="setState('active')" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition font-medium">
          <!-- PLACEHOLDER: Label CTA primaria -->
        </button>
        <button onclick="setState('error')" class="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition">
          Simula errore
        </button>
      </div>
    </div>

    <!-- STATO: hover (es. card in focus, pulsante hovered) -->
    <div class="state-panel state-hover card ring-2 ring-blue-400 ring-offset-2">
      <h2 class="text-lg font-medium text-gray-900 mb-2">Stato hover / focus</h2>
      <p class="text-gray-600 mb-4"><!-- PLACEHOLDER: Descrizione dello stato hover dalla spec --></p>
      <button onclick="setState('default')" class="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition">
        Torna a Default
      </button>
    </div>

    <!-- STATO: error -->
    <div class="state-panel state-error card border border-red-200 bg-red-50">
      <div class="flex items-start gap-3 mb-4">
        <svg class="w-5 h-5 text-red-500 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
          <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 00-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 00-1.06-1.06L10 8.94 8.28 7.22z" clip-rule="evenodd"/>
        </svg>
        <div>
          <h2 class="text-lg font-medium text-red-900"><!-- PLACEHOLDER: Titolo errore dalla spec --></h2>
          <p class="text-red-700 text-sm mt-1"><!-- PLACEHOLDER: Messaggio di errore dalla spec --></p>
        </div>
      </div>
      <button onclick="setState('default')" class="px-4 py-2 bg-white border border-red-300 text-red-700 rounded-lg hover:bg-red-50 transition">
        Riprova
      </button>
    </div>

    <!-- STATO: empty -->
    <div class="state-panel state-empty card text-center py-12">
      <svg class="w-12 h-12 text-gray-300 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"/>
      </svg>
      <h2 class="text-lg font-medium text-gray-900 mb-2"><!-- PLACEHOLDER: Titolo empty state dalla spec --></h2>
      <p class="text-gray-500 text-sm mb-6"><!-- PLACEHOLDER: Descrizione empty state --></p>
      <button onclick="setState('default')" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition">
        <!-- PLACEHOLDER: CTA per uscire dall'empty state -->
      </button>
    </div>

    <!-- STATO: success -->
    <div class="state-panel state-success card border border-green-200 bg-green-50 text-center py-8">
      <svg class="w-12 h-12 text-green-500 mx-auto mb-4" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
        <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z" clip-rule="evenodd"/>
      </svg>
      <h2 class="text-xl font-semibold text-green-900 mb-2"><!-- PLACEHOLDER: Titolo success dalla spec --></h2>
      <p class="text-green-700 text-sm mb-6"><!-- PLACEHOLDER: Messaggio di conferma dalla spec --></p>
      <button onclick="setState('default')" class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition">
        <!-- PLACEHOLDER: CTA ritorno o azione successiva -->
      </button>
    </div>

    <!-- PLACEHOLDER: Aggiungere pannelli per stati custom definiti nella spec -->
    <!--
    <div class="state-panel state-<custom>" ...>
      ...
    </div>
    -->

  </main>

  <script>
    // Gestione stato prototipo — JS puro, nessun framework
    function setState(newState) {
      document.documentElement.setAttribute('data-state', newState);
      document.getElementById('state-label').textContent = 'Stato: ' + newState;
      // PLACEHOLDER: aggiungere side-effect specifici per stato (es. focus su input)
    }

    // Evidenzia il pulsante dello stato attivo nella nav
    document.querySelectorAll('nav button').forEach(function(btn) {
      btn.addEventListener('click', function() {
        document.querySelectorAll('nav button').forEach(function(b) {
          b.setAttribute('aria-current', 'false');
        });
        btn.setAttribute('aria-current', 'page');
      });
    });

    // Inizializzazione + segnale di pronto (contratto §5): un attributo, mai un timeout.
    // Una regione che si riempie dopo (fonte, fetch) lo alza quando ha il suo contenuto.
    function pronto(regione) {
      document.querySelector('[data-pronto-' + regione + ']').setAttribute('data-pronto-' + regione, 'true');
      var tutte = Array.prototype.slice.call(document.querySelectorAll('*')).some(function(e) {
        return Array.prototype.some.call(e.attributes, function(a) {
          return a.name.indexOf('data-pronto-') === 0 && a.value !== 'true';
        });
      });
      if (!tutte) document.documentElement.setAttribute('data-pronto', 'true');
    }
    setState('default');
    pronto('principale');
  </script>

</body>
</html>
```
