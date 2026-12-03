# soli-ds 4.0.0 — provenienza dei file

Strati CSS di **@soli92/solids 4.0.0** (<https://soli92.github.io/solids/>), copiati senza modifiche dal
tarball pubblicato su npm. La plancia li serve da qui: nessuna rete, nessuna build (TSK-1258, TSK-1264, TSK-1254).

| | |
|---|---|
| pacchetto | `@soli92/solids@4.0.0` (npm `latest` il 2026-12-02, `npm view @soli92/solids version`) |
| tarball | `soli92-solids-4.0.0.tgz` da `npm pack @soli92/solids@4.0.0` |
| SHA-256 del tarball | `6879b17ae40c5fc3cc8afdcec2b9d5285e362da7ae3d19924cafbce1f0e97b85` |
| SHA-1 del tarball | `a14b7b7194965bbb7e1adc43c36df02f626560e5` = `dist.shasum` di npm |
| integrity npm | `sha512-o1Zw0yNrPUuT80lLr2613PZ9LH5URNyDjBG46x8ut7uNGHIEmgewVQ4OyL7V5oFtBjt0edoEY26RQPo8qu1BxQ==` |
| commit | `gitHead` `c1f3362` (release 4.0.0) di soli92/solids |
| licenza | MIT: testo in `LICENSE` e in `package.json` |

## File

| File | Origine nel tarball | SHA-256 |
|---|---|---|
| `variables.css` | `package/dist/css/variables.css` | `d5b843cf36f70a6fbfa206236c9e8ed74a93e7b551dc1c2870cb00c355b45e2c` |
| `themes.css` | `package/dist/css/themes.css` | `db1546d5deff6bc23c738a55203c59a5c0aa95bfade2ac5324ead1c814b636da` |
| `base.css` | `package/dist/css/base.css` | `d53349a573c77a0da5099e2223613fe22dfd8acf64082ca6842fc39faa87f3c6` |
| `utilities.css` | `package/dist/css/utilities.css` | `341ffa3c56eca537891dcb15e2c62b75e21fe7a3f5236d4e9bb5a46f278e09ca` |
| `LICENSE` | `package/LICENSE` | `b8fb082b6f2db9052b89f123d095447a50a33099bbaa51920f0e00264d4a2931` |

Novità di 4.0.0 negli strati copiati: 33 ruoli colore M3 `--sd-color-role-*` (in `variables.css` e in tutti i
temi di `themes.css`) e le opacità degli stati M3 `--sd-state-*`; il resto della major riguarda i componenti
React e `shadcn.css`, che la plancia non usa. Nessun token di 3.4.0 è stato tolto o rinominato (confronto dei
nomi `--sd-*` definiti nei tre strati: 491 in 3.4.0, 530 in 4.0.0, 0 rimossi). Cambiano valore solo
`--sd-color-text-tertiary` e `--sd-color-muted-foreground` (3 definizioni ciascuno), che la plancia non usa:
dei 61 token `--sd-*` usati dai fogli e dagli script della plancia nessuno cambia valore. In `base.css` l'anello
di focus diventa `var(--ring, var(--sd-color-border-focus))`: la plancia non definisce `--ring`, quindi resta
`--sd-color-border-focus`. `utilities.css` è identico a 3.4.0.

Non copiati: `shadcn.css` e `tailwind.css` (la plancia non usa React né Tailwind), `index.css` (importa anche
`shadcn.css`), `tokens/`, `icons/`, `brand-assets/`.

Il test `tests/visual/test_solids_vendor.py` ricalcola gli SHA-256 di questa tabella: un file modificato a mano
rende rosso. Come si aggiorna: `visual/README.md`, sezione «soli-ds».
