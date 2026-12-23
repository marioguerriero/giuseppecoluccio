# giuseppecoluccio

Sito dell'artista Giuseppe Coluccio — scultura. Statico, senza framework,
senza dipendenze a runtime: **quattro pagine HTML + un CSS + ~100 righe di JS**.

Contenuto (testi, titoli, alt, contatti) identico a quello del sito storico:
è stato estratto automaticamente dai vecchi file, non riscritto a mano.

## Come è fatto

```
src/                     sorgenti del sito nuovo
  works.json             77 opere: id, titolo, alt, immagine originale, dimensioni
  content.json           citazione, biografia, premi, contatti (estratto dai vecchi file)
  site.json              nome, descrizione, url pubblico (per canonical/sitemap)
  templates/*.html       base + le 4 pagine
  static/css/style.css   unico stylesheet, custom properties, mobile first
  static/js/site.js      slideshow home + lightbox galleria, zero dipendenze
  static/fonts/          Cormorant Garamond (self-hosted, 2 woff2, latin)
tools/
  extract_works.py       (una tantum) opere.html  -> src/works.json
  extract_content.py     (una tantum) testi legacy -> src/content.json
  strip_metadata.py      (una tantum) rimuove EXIF/GPS/XMP dagli originali
  build_images.py        originali -> dist/img/**/*.webp (ffmpeg)
  build.py               src/ -> dist/
dist/                    output statico da pubblicare (generato)
img/opere/wide/          immagini originali, mai modificate
home.html, biografia.html, opere.html, contatti.html, css/, js/
                         sito storico, tenuto come archivio dei contenuti
```

## Build

Serve solo `python3` e `ffmpeg` (con libwebp). Nessun `npm install`, nessun
`node_modules`.

```sh
./build.sh build        # immagini + pagine
./build.sh serve        # build + http://localhost:8090
./build.sh serve 8000   # su un'altra porta
./build.sh clean
```

In alternativa c'è un `Makefile` (`make build`, `make serve`), se `make` è
installato. La prima build impiega circa due minuti (77 immagini × 3 formati),
poi è istantanea: le immagini vengono rigenerate solo se l'originale è più
recente.

## Pubblicazione

Pubblica la cartella `dist/` su qualsiasi hosting statico (GitHub Pages,
Netlify, Cloudflare Pages, nginx/Apache, Caddy…). I residui Heroku
(`index.php`, `composer.json`) sono stati rimossi: non servono più a niente.

Per canonical, Open Graph, `sitemap.xml` e `robots.txt`, imposta l'URL pubblico
in `src/site.json` (`"url": "https://tuo-dominio.it"`) e rifai `./build.sh build`.

## Aggiungere un'opera

1. copia il file in `img/opere/wide/` (meglio se JPEG/PNG grande);
2. aggiungi una voce in `src/works.json`:

```json
{
  "id": "nome-breve-unico",
  "title": "Titolo mostrato",
  "alt": "Descrizione per screen reader",
  "source": "img/opere/wide/nome-file.jpg",
  "width": 650,
  "height": 897,
  "year": 2004,
  "technique": "marmo di Carrara"
}
```

3. `./build.sh build` (o `make build`).

Gli originali possono restare dove sono: la build scrive solo in `dist/img/`.

## Scelte tecniche

- **Immagini**: da 48 MB di originali (alcuni PNG da 3,4 MB) a tre derivative
  WebP per opera (thumb 400 px, 800 px, 1600 px). La griglia carica i thumb,
  la lightbox l'800/1600 con `srcset`, `loading="lazy"` e `decoding="async"`.
  L'HTML usa `width`/`height` reali per evitare layout shift.
- **CSS**: un solo file, ~700 righe, custom properties, grid fluida da 320 px a
  oltre 2560 px, `prefers-reduced-motion`, stili di stampa.
- **JS**: vanilla; la lightbox usa `<dialog>` nativo (focus trap, Esc), frecce
  tastiera, swipe, preload dei vicini; lo slideshow si ferma su hover/focus e
  con `prefers-reduced-motion`.
- **Font**: **Lora** per il testo corrente (citazione, biografia, premi,
  contatti) — disegnato per la lettura a schermo, x-height ampia, corsivi veri;
  **Cormorant Garamond** solo per i titoli di pagina, dove la sua eleganza
  sottile funziona. Entrambi self-hosted (woff2, subset latin) con `preload`,
  al posto di *Monotype Corsiva* che esiste solo su Windows (sul resto dei
  dispositivi la citazione cadeva su Times). La firma nell'header resta
  l'immagine originale.
- **Accessibilità**: `lang="it"`, skip-link, landmark semantici, focus visibile,
  alt significativi, dialog annunciato (`aria-live`); 0 violazioni axe
  (WCAG 2.1 AA) sulle 4 pagine.
- **HTML**: valido (`html-validate`), niente `<table>` per la griglia, niente
  jQuery né Shadowbox.
- **SEO**: titoli e description unici per pagina, canonical e Open Graph/Twitter
  quando `url` è impostato in `src/site.json`, `sitemap.xml`, `robots.txt`,
  JSON-LD (`Person`, `WebSite`, `ProfilePage`, `CollectionPage` con le 77
  `VisualArtwork`, `ContactPage`), `rel="me"` verso Instagram, 404 dedicata con
  `noindex`. Le immagini hanno `alt` descrittivi e i vecchi file non più usati
  (`home.html`) sono `noindex`.
- **Metadata**: gli originali sono stati ripuliti da EXIF/GPS/XMP
  (`tools/strip_metadata.py`, rimozione dei segmenti, pixel identici) — un JPEG
  conteneva le coordinate esatte dello studio. I WebP generati non hanno
  metadati.

## Licenze

- Il codice del sito: vedi `NOTICE` (opere e testi sono di Giuseppe Coluccio,
  tutti i diritti riservati; le immagini non sono libere da riusare).
- Font: Cormorant Garamond e Lora, SIL Open Font License 1.1 — testi in
  `src/static/fonts/OFL-*.txt`, copiati anche in `dist/fonts/`.

## Hosting gratuito (GitHub Pages)

Il sito è già configurato per `https://marioguerriero.github.io/giuseppecoluccio`
(valore `url` in `src/site.json`). Il repo include
`.github/workflows/pages.yml`: a ogni push su `main` compila le immagini e il
sito e pubblica `dist/` su GitHub Pages.

Per andare online:

1. Settings → General → *Danger Zone* → **Make public** (Pages gratuito richiede
   un repo pubblico).
2. Settings → Pages → *Build and deployment* → Source: **GitHub Actions**.
3. Actions → *Deploy to GitHub Pages* → **Run workflow** (oppure un nuovo push).
   La prima esecuzione dura 2–4 minuti (rigenera i WebP), le successive ~15 s
   grazie alla cache di `dist/img`.
4. Aprire `https://marioguerriero.github.io/giuseppecoluccio/` e verificare che
   CSS, font e immagini si carichino (tutti i percorsi sono relativi, quindi il
   sottopercorso funziona).

Se il job di deploy fallisce con `Get Pages site failed` / `NotFound`, manca il
passo 2 (sorgente non impostata su *GitHub Actions*): impostarla e rilanciare.

Costo: 0 € per l'hosting. Un sito così (13 MB, ~400 KB per visita) resta
larghissimamente sotto i limiti del piano gratuito (100 GB/mese di banda,
sito fino a 1 GB).

## Cambiare dominio (quando lo compri)

Tutto dipende da **una sola riga**: `url` in `src/site.json`.

```json
{
 "url": "https://www.nuovodominio.it",
 ...
}
```

Da quel valore la build genera automaticamente:

| generato | esempio con `https://www.nuovodominio.it` |
|---|---|
| `<link rel="canonical">` su ogni pagina | `https://www.nuovodominio.it/opere.html` |
| `og:url`, `og:image`, `twitter:image` | `.../img/og.jpg` |
| `sitemap.xml` (4 URL) | `.../sitemap.xml` |
| `robots.txt` (`Disallow` + `Sitemap:`) | — |
| URL delle immagini nel JSON-LD | `.../img/opere/<id>-800.webp` |

Procedura:

1. Modifica `url` in `src/site.json` (dominio **senza** slash finale; con
   `www.` o senza, purché sia quello che usi davvero).
2. `./build.sh build` e controlla:
   `grep canonical dist/index.html` → deve mostrare il nuovo dominio.
3. Commit + push su `main`: il workflow rifà la build e ripubblica.
4. GitHub → Settings → Pages → **Custom domain**: inserisci lo stesso dominio e
   salva. GitHub mostra i record DNS da creare:
   - dominio con `www` (consigliato): `CNAME www → marioguerriero.github.io`
   - dominio "apex" (`nuovodominio.it`): i 4 record `A`
     `185.199.108.153`, `.109.153`, `.110.153`, `.111.153` (più gli `AAAA`
     indicati da GitHub)
5. Attendi *DNS check successful*, poi abilita **Enforce HTTPS**.
6. Il vecchio indirizzo `*.github.io` reindirizza automaticamente al dominio
   personalizzato; non serve toccare altro nel codice.

Note:

- `dist/` è generato e non va committato: si modifica solo `src/`.
- `home.html` (redirect) e `404.html` usano percorsi relativi e non richiedono
  modifiche.
- Se in futuro togli il dominio personalizzato, ricordati di rimettere `url` a
  `https://marioguerriero.github.io/giuseppecoluccio`.
