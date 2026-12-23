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

Il repo include `.github/workflows/pages.yml`: a ogni push su `main` compila
le immagini e il sito e pubblica `dist/` su GitHub Pages.

1. Settings → Pages → *Build and deployment* → Source: **GitHub Actions**.
2. Settings → Pages → *Custom domain*: inserisci il dominio e crea il record
   `CNAME` (o i record `A`/`AAAA` per l'apex) indicati da GitHub.
3. Attendi il certificato HTTPS (automatico) e abilita *Enforce HTTPS*.
4. Metti l'URL pubblico in `src/site.json` e ripusha, per canonical/sitemap/OG.

Costo: 0 € per l'hosting. Un sito così (13 MB, ~400 KB per visita) resta
larghissimamente sotto i limiti del piano gratuito (100 GB/mese di banda,
sito fino a 1 GB).
