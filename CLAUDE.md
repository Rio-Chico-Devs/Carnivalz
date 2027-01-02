# Carnivalz: notes for Claude sessions (pixel-art levels work)

Handoff from the session that built the plains, the tree lake and the goblin cave. Keep this file short and current.

## Working with Bru (the user, art director)
- Reply in the language of their last message (Italian or English). Keep it short and plain, with no excuses.
- No screenshots, GIFs or recordings for Bru any more (December 2026: "D'ora in poi limitati a mettere le cose nel
  gioco non mi interessano screenshot o recordings ok? Dobbiamo essere piu svelti testo io e vedo io nella demo"): put
  the change in the game, run the checks, update the demo and say in a few lines what changed. Check your own work
  internally as much as needed, but don't send the pictures.
- Follow their references exactly: shapes, structure and pixel layout. Only colours may shift to blend with the scene.
  A drawing they send to trace is traced 1:1 at game scale.
- Pixel art must be crisp:
  - no blur, no dithering or checkerboard;
  - steps of 2–5 flat tones instead of gradients;
  - no thin dark outline lines;
  - light from the top-left;
  - 3/4 view, so ground shadows are squashed (tree crowns 0.45, clouds 0.55).
- The target style is Lei (`strumenti/protagonisti/lei_chibi`): hand-placed pixel art at 1:1, frame 40x74, chibi,
  17-25 colours, 3-4 flat tones per material, light from the top-left, no black outline (the edge is the darkest
  tone of the same colour), clean clusters, no dithering or noise. Every scene and piece must match her pixel size
  and detail. Bru's drawings use soft fake pixels of about 2.5 px, so filters can't reach this: redraw at her scale.
  Bru (December 2026): one style only, one pixel size, everything at her scale, even when they send a drawing. No
  smears, nothing fake: a pixel artist's work, precise to their drawings, turned into real pixel art.
- Our tree style is only `pezzi/piante138` (twisted trunk, round leaf clumps, pink-flower vines) and the purple
  `alberi/albero_contorto`. Bru called the others "merda" and they were deleted: the snake and straight
  `ruscello/albero_alto_*`, `pianure/albero_alto_gigante`, `standard/albero_grande`, `standard/muro_di_bosco`,
  `bru/salice`, `alberi/albero_1-4`. Never use or regenerate them (`rr.pezzo` hands out `albero_alto_138` instead).
- Bru judges hard. Check the result frame by frame on zoomed crops before showing it, and say plainly what still
  differs from the reference.
- Never let a tone change show its boundary (Bru, December 2026: "hai questo grosso problema di far vedere i confini del
  cambio di tonalita', lo odio tienilo a mente, le forme ovali che crei sono terribili e non si adattano alla scena").
  Light, darkness, vignettes, glows and mist laid over a scene fade smoothly, with no stepped rings, bands or ovals,
  and take their shape from the scene (open ground, walls, objects), never from a geometric ellipse. The "2–5 flat
  tones" rule is for drawing materials and objects, not for these overlays. Check the light layer for jumps between
  neighbouring pixels before showing it.
- The picture must never show (Bru, December 2026: "si vede troppo il fatto di usare un'immagine cosa che tipo negli head
  quarters non succede ... la visuale deve essere fatta in modo che non si notino i difetti dell'utilizzo delle
  immagini"). The base works because every room is a silhouette surrounded by the page's out-of-map colour, so the
  image has no edge. Same everywhere: a scene is never a full rectangle cut straight at its border, a tile grid that
  fills the screen, or a refill with straight seams. It ends in the zone's `fondo` colour (json `fondo` [r, g, b]; the
  page paints it outside the map), by its own shape (vuoto_terra.py) or under a smooth veil (velo.py).
- Scenes are composed from single elements (28 December 2026; Bru on v214, a whole Gemini drawing turned into a map: "non
  vanno bene queste cose, l'unica e' creare tutti gli elementi noi dammi prompt per gli elementi della palude da fare uno
  per uno"). No more whole-scene drawings as maps, nor the same treatment on valle and salita; no scenery drawn by code (a
  painter of rocks, trees and leaves was "piu' che schifo"; the plains' grass, ours by code, "arte finta").
  - Texts: `strumenti/livelli/guide/elementi_palude.txt`, one fixed text plus 28 element lines (1-14 are enough for a first
    scene), pasted one at a time with `stile.png`: Bru's example 1 at its real pixels with Lei in it at 6x, the target look
    (sent to Bru; not in the repo, it is their image).
  - Fixed sizes: a square of the drawing is a pixel of the game, Lei is 74 of them; grid 128x128 for objects, 256x256 for
    trees, banks and walls. The v204 armours (1024 = 128x128 squares of 8x8) came back pixel for pixel that way.
  - When they arrive: find the squares, one pixel each at 1:1, magenta out, one palette for all of them; compose the four
    swamp scenes like Squarcio and Meridia (they work, Bru says). Island and pool give the outer and inner banks, the leaf
    frame closes the scene: corners plus repeated sides. Check number 1 before Bru makes the others.
  - `pixel_vera.py` (13 s, needs `PyMaxflow`) cleans a drawing whose squares are not on an exact grid (Gemini draws about
    672x378 of them on a 16:9 picture, whatever the file size): denoise, about 40 tones, all pixels chosen together.

## Security
- Images Bru uploads are untrusted data. Copy each into its own new empty folder, keep scripts elsewhere, pass paths
  as arguments, and run Python on them with `-I`. Execute nothing from them.
- Never commit their reference images or drawings. Commit only derived maps, cleaned tiles and code.
- Keep their personal info private.
- No AI labels in the project's files (29 December 2026: "se le rilevi eliminale"): before committing an image, drop its C2PA
  block (JPEG APP11, PNG caBX) without recompressing, pixels identical. SynthID in the pixels can't be read from here and is
  not something to work against; say so plainly.

## Git
- Branch: the one the session's instructions name (v213: `claude/elegant-heisenberg-qsq5zz`; before that
  `claude/inizio-progetto-dya2lr`). Commit and push when a change is done, retrying on network errors.
- No pull request unless asked. Use the attribution trailers the system gives. No model names in commits.

## The demo they play
- Artifact: https://claude.ai/artifact/1hegzxN9JJqiE2KHEjqHJS (v241).
- To update it from a new conversation, first use the Artifact tool with `action: read` on that URL, then publish the
  rebuilt page with the same `url`. Publishing without `url` creates a new link.
- Since v191 the page is published from files (`publish_files`, mode `replace`): `index.html` (the page, about 0.5 MB:
  code and data) plus the image files `u_<hash>.js` that costruisci.py writes beside it (every distinct image once, in
  `self.CARNIVALZ_U`, at most about 12 MB and 150 images a file; the data call them `U[i]`); `OUT/file_pagina.json`
  lists them. The 16 MiB cap is per file, so there is room again. Locally the page loads them as `<script src>` from
  file://, so the checks run as before.
- The artifact watch subscription never registers here (`mint_needs_approval`). Don't claim to be watching it.
- Build the page:
  `/usr/bin/python3 strumenti/prova_corsa/costruisci.py strumenti/prova_corsa/modello.html OUT/prova_pianure.html OUT comparsa guida pasto ruscello albero caverna masso pozze pianura salita cima palude_ingresso palude_rane palude_tartaruga valle arena base_corridoio base_proiezione base_combattimento base_infermeria base_degenza base_corridoi base_hall base_sotto base_ala_destra base_svolta base_porta_rossa base_ala_sinistra base_stanza casa_arrivo casa_atrio casa_scalone casa_ballatoio casa_corridoio_alto casa_corridoio casa_porta casa_angolo casa_macerie casa_biblioteca casa_corridoio_giardino casa_giardino casa_salotto casa_sala_pranzo casa_cucina casa_piano_sopra casa_corridoio_sx casa_peluche casa_bagno casa_corridoio_vecchia casa_vecchia casa_bagno_vecchia casa_crollo casa_corridoio_dx casa_camera casa_bagno_genitori casa_ripostiglio casa_soffitta casa_ascensore casa_cantina casa_cantina_sotto casa_discesa casa_studio casa_tunnel casa_altare base_armeria base_laboratorio base_comando base_alloggi base_mensa base_magazzino cunicoli_varco cunicoli_corridoio cunicoli_fossa cunicoli_raccolto cunicoli_lamento cunicoli_ponte cunicoli_bivio cunicoli_sinistra cunicoli_destra cunicoli_piazza cunicoli_cargo cunicoli_cripta cunicoli_altare cunicoli_trono meridia_varco meridia_periferia meridia_ingresso meridia_complessi meridia_struttura meridia_garage_1 meridia_garage_2 meridia_garage_3 meridia_garage_4 meridia_parco meridia_strada meridia_supermercato meridia_officina meridia_edicola meridia_vicolo meridia_quartieri meridia_viale meridia_piazza meridia_jazz squarcio_varco squarcio_corridoi_stretti squarcio_sala_vetrata squarcio_corridoio_tubi squarcio_corridoi_infiniti squarcio_sorveglianza squarcio_deposito squarcio_valvole squarcio_sala_schede squarcio_centro_controllo squarcio_nastro squarcio_cuore squarcio_discarica squarcio_padiglione vuoto_inizio vuoto_dune vuoto_arroyo vuoto_riva vuoto_lanterne vuoto_radura vuoto_patio vuoto_toril vuoto_specchi vuoto_carovana vuoto_giostra vuoto_baraccone vuoto_proscenio vuoto_palco vuoto_callejon vuoto_travi vuoto_ruedo`
  `OUT` is a work folder that must hold the water data: in a fresh session first run the three `acqua/` steps of
  `strumenti/prova_corsa/fai.sh` into it (about 1 minute). The page is about 12.9 MB (the cap is 16 MiB): since v144 the
  maps are embedded as lossless WebP (`uri_mappa` in costruisci.py, checked pixel-exact, cached in `OUT/mappe_webp/`).
- Zones, in order:
  - comparsa: the landing;
  - guida;
  - pasto: the goblin's meal;
  - ruscello: the stream;
  - albero: the big tree, the lake and the cave mouth;
  - caverna: the goblin cave;
  - masso: the meteor crater and potions;
  - pozze: the swamp entrance ("l'entrata della palude": the old one, back since v216), entered from the top of masso. The
    pool at the back goes up to palude_ingresso; the meadow on the right to:
  - pianura (the swamp continues on its left, terraces on its right), then right again salita (the dirt path up
    the hill; since v117 Bru's redrawn salita: the path climbs with steps to the top edge), then up cima (the
    hilltop, 756x1134: narrower than the view, dark bands at the sides). From the swamp entrance up into the forest:
  - palude_ingresso, palude_rane (deep pools, frogs attack), palude_tartaruga (the cave exit, to be blocked by the
    giant turtle: Bru will send its drawing). Lei wades the shallow water there; deep pools, banks and cliffs block her.
    Wading into the cave hole (`BUCO` in palude.py, open until the turtle comes):
  - valle: the valley after the hole (v129; what Bru calls "la prateria"; no trees since v216): the dirt path climbs from
    the bottom between meadows toward the mountains. Up the path:
  - arena: the boss arena (v130; the boss drawing will come).
  - The base, "Edge III headquarters" (v137; v139, Bru: "e' un'ambientazione separata dalle pianure di Radenna"):
    a separate setting, reached only by the controls' "Ambientazione" buttons (`VAI` in `modello.html`: Pianure di
    Radenna brings Lei back where she left the plains, or to the start). Its zones: base_corridoio (up through
    the arch to base_proiezione, left door base_infermeria, right door base_combattimento, bottom door down to
    base_corridoi since v144: its old vestibule at the bottom of the same map is no longer reached); the infirmary's
    back door leads to base_degenza (its bottom door). base_corridoi (the new corridors: its top golden door is the
    corridor's bottom door, the right end leads to base_ala_destra, the left end to base_ala_sinistra, the bottom
    passage leads down to base_hall's top arch); base_ala_destra (straight corridor, its right end to base_svolta);
    base_svolta (the corridor turns up to base_porta_rossa: the sealed door with the red eye, closed);
    base_ala_sinistra (steps down a level at its connector; its far left end is closed for now; its door nearest the
    corner leads to base_stanza, the protagonist's room, whose bottom steel door leads back); base_hall (the glass tube is a lift, v167: its doors open with Lei in front facing up, she steps in
    and the ride plays by itself, `TUBO` in `modello.html`: in to the spot, turn, doors close, the fade, inside the other
    tube with the doors closed, they open, out, they close; a held "up" is ignored after it, `ATTENDI`); base_sotto
    (the lower hall: the laser door at the bottom is closed, the top is an alcove). The Ambientazione button arrives in
    base_corridoi in front of the golden door (672,224). Since v187 (base_stanze.py) the closed steel doors lead to new
    rooms: base_ala_destra's two to base_armeria and base_laboratorio, base_svolta's two to base_comando and
    base_alloggi, base_ala_sinistra's far one to base_mensa, and its far left end to base_magazzino (side entry); the
    red-eye door, the laser door and the lower hall's alcove stay as they are.
  - The big house, "La grande casa" (v161, Bru's sheet 42 of garden elements, not in the repo: "implementiamo questi
    elementi e cominciamo a creare il livello della grande casa, prima la zona di atterraggio che ovviamente poi si
    deforma come per le pianure"): a third setting, its own Ambientazione button (`VAI.casa`, `appare`: Lei arrives
    at the zone's `partenza` and appears as at the start of the plains, flashes, twist, get-up). Zones: casa_arrivo
    (the abandoned garden: the house's terrace with balustrades; walking up to the stairs at the top leads into
    casa_atrio since v175; the gate in the bottom fence leads nowhere yet); casa_atrio (the entrance hall, v175, Bru's
    interior sheets: its bottom door leads back to the foot of the garden stairs; v181 had a grand staircase Lei
    climbed, gone in v182: Bru, "togli le scale per adesso"); its left side is open (v182): casa_corridoio, then left
    casa_porta (the carved double door in the back wall leads to casa_sala_pranzo since v219), then left casa_angolo
    (the corridor turns up), up casa_macerie (the collapsed ceiling closes the corridor). Since v186 (casa_stanze.py)
    the hall's right side is open too; since v225 it leads to casa_scalone (Bru's marble room with the stone stairs, its
    right side to casa_salotto, then casa_biblioteca, then since v234 casa_corridoio_giardino, the gallery whose bottom opening
    leads out to casa_giardino, the garden with the pool); up its stairs, through the arch, casa_ballatoio (the gallery with the
    other door; its left end is closed in the dark); through that arch casa_corridoio_alto
    (the wooden corridor going left, up its stairs), whose left end leads to casa_piano_sopra's right side (ours). Behind the corridor's carved door (v219,
    Bru: "alla cucina si accede dalla grande porta di legno nel corridoio"): casa_sala_pranzo, the dining hall with the
    long table; straight on under the stone arch casa_cucina (Bru's drawing, v218), a dead end since v234 (Bru: "dalla
    pareti della cucina non si deve arrivare da nessuna parte"): its side openings are walls. Since v227 (Bru, 29 December, with two drawings) casa_piano_sopra is the hall with the double staircase: from the
    galleries, the left door leads to casa_corridoio_sx (going left: casa_bagno, then casa_peluche at the far end), the right
    one to casa_corridoio_dx (casa_camera, the parents' room with its own casa_bagno_genitori; casa_ripostiglio; the stairs at
    its end up to casa_soffitta). casa_cameretta is gone. Since v234 its floor's left end (where the kitchen was) leads to
    casa_corridoio_vecchia, casa_corridoio_alto's mirror: its door to casa_vecchia (the old lady's room, with casa_bagno_vecchia),
    its far left end to casa_crollo, a stump of corridor broken off over the black. Since v231 (Bru, 31 December) a hidden door in that hall, under the
    left gallery beside the stairs' pillar: the text and Yes / No, then casa_ascensore (the lift, rides by itself), then
    casa_cantina (the cellar, a labyrinth of barrels); since v232 its stairs lead down to casa_cantina_sotto (the last
    labyrinth, flooded with wine, where El Rechazado chases her since v233). Since v236 casa_peluche's trapdoor (rug lifted,
    then opened) leads down casa_discesa (the long stair in the void), casa_studio, casa_tunnel (the spiral) to casa_altare, the
    boss room; the "La botola" button brings Lei beside the rug.
  - Lo Squarcio Industriale and Il Vuoto Ardente (v206): two more settings with their Ambientazione buttons
    (`VAI.squarcio`, `VAI.vuoto`), see the code map.
- Test hooks: open the page with `?prova=1` to get `window.provaErba`:
  - `entra(zona, x, y, dir)`, `zona()`, `lei`;
  - `guarda([x, y])`, `pausa(bool)`, `avanti(ms)`.

  Buttons: `[data-z="1"]` sets zoom 1, `[data-luci="0"]` turns lights off.
- The screens (v238-v239; Bru, 2 January: "proviamo un overlay che mascheri i pixel? ... e' troppo netto tutto, vorrei un vibe
  piu' da game boy advance", then "i colori sono un po smorti con il filtro appena messo possiamo migliorarlo?"): `GBA`,
  `schermoGBA`, `SCHERMO_F` in `modello.html`, a WebGL canvas over `tela` drawn from `mondo` as the very last step; drawings and
  maps don't change. "Schermo" under the window: Netto (at the start) / GBA (soft pixel edges, the mesh, a short trail) / Liscio
  (near-equal tones merged, the pixel steps cut along slanted lines: it hides noise and softens thick pixels, it can't make them
  finer). "Forza"; "Colori": 50 = the drawing's, default 60, 0 = libretro's dull GBA matrix. "Prova GBA" goes to the big tree.
  Hook `provaErba.gba(0|1|2, k, colori)`.
- The view (v215, Bru: "vorrei poter scegliere con piu' liberta' la view, tipo con una barra"): the "Vista" slider under
  the window, 0.5 to 4 in steps of 0.05 (`scegliZoom`, `misura`, hook `provaErba.vista(z)`); it starts at 1 and "Dall'inizio"
  goes back to 1. Whole scales are square pixels as before; in between `sulloSchermo` enlarges by squares to the next whole
  scale and reduces with smoothing, and `telecamera` moves by screen pixels, so all pixels stay equal and the map doesn't
  shimmer (nearest: uneven pixels; Scale2x: straight lines still uneven). The window (`campo`) takes the room of the page
  (`.vano`) but is never larger than the scene, so no map edge shows at any view; it is measured again at every zone.
  The buttons below bring the page back to the game (`alGioco`).

## Checks (`strumenti/prova_corsa/controlli/`)
- `node prove.js PAGE` opens every zone, then walks into the cave and back out.
  Expect `dentro {"zona":"caverna","x":512,"y":837-846}`, `fuori {"zona":"albero","x":706-709,"y":386-389}` (since
  v102 Lei slides round the trunk; the exact spot varies with frame timing) and `errori []`.
- `node vista.js PAGE DIR zona x y cx cy n ms [scale]` saves n frames at zoom 1, with the camera on (cx, cy) and time
  advancing ms per frame. Set `SPENTE=1` for lights off.
  With Lei at 560,420 and the camera at 1040,430, a frame covers scene x 212–1280, y 0–720 (since v215).
- `node stanza.js PAGE zona OUT.png` gives a whole room as seen in the game, lights and night included, without Lei, 1:1
  (Bru asked for the hall "come immagine intera"; without the night: `scena.py`).
- With that camera:
  - `gif_vista.py DIR out.gif x0,y0,x1,y1 k ms` makes a zoomed GIF of one box;
  - `affianca.py DIR_BEFORE DIR_AFTER out.gif x0,y0,x1,y1 k ms` makes a before|after GIF.
- `scena.py zona out.png [k]` renders a whole scene still: the map plus its objects, without Lei.
- `node porte.js PAGE [DIR]` walks Lei through the 7 base doors and back: expect `casi 10 ok 10` and `errori []`
  (DIR: frames at zoom 1 with the camera on each door).
- `node teletrasporto.js PAGE [DIR]` turns the teleport room on and off from its cylinder: expect 7 `ok` and
  `errori []`.
- `node tappeto.js PAGE [DIR]` (v228, v236): the rug lifts, the trapdoor opens, both close again, Lei steps aside first: expect
  all `ok`, `tutto ok`, `errori []`.
- `node altare.js PAGE [DIR]` (v237, 37 s): with the keys from the rug down to the boss room and back: the descent from three sides
  and the ascent, the visions, eyes and candles in passing, everything to read: expect 39 `ok`, `tutto ok`, `errori []`.
- `node schermo.js PAGE [DIR]` (20 s): the GBA and Liscio screens with their buttons and sliders: expect all `ok`, `tutto ok`, `errori []`.
- `node ascensore.js PAGE [DIR]` (v231, 8 s): the hidden door (closed, No, Esc, Yes), the lift down, up and from its buttons,
  every cell of the cellar on foot: expect all `ok`, `tutto ok`, `errori []`. `uscite.js` skips these exits (`nascosta`, `piano`).
- `node cantina.js PAGE [DIR]` (v232, 12 s): both cellar labyrinths: light buttons, diary, stairs both ways with the keys, every
  cell on foot, the two treasures, "Dall'inizio": expect all `ok`, `tutto ok`, `errori []`.
- `node rechazado.js PAGE [veronica|yhvina]` (v233, 13 s): El Rechazado reaches every cell, starts, speeds up, stays off the stairs,
  catches her (the text with the 20%), loses her at each of the six barrels, sees her enter if he is on top of her: expect all
  `ok`, `tutto ok`, `errori []`. Other checks in that zone hold him still first: `provaErba.rechazado(false)`.
- `node vuoto.js PAGE` (Il Vuoto Ardente): every exit reachable on foot, the slabs give way and bring Lei back, the
  vents burn, the torches open the gate, the mirrors lead on: expect `chiuse []`, 5 `ok` and `errori []`.
- `node uscite.js PAGE zone|prefix_ ...` (v216): every exit of those zones is reachable on foot, leads to its zone, and Lei
  arrives on free floor, outside the exits, from where she can walk back: expect `male []` and `errori []` (`casa_`: 64
  cases; the plains with palude, valle and arena: 29).
- `node scale.js PAGE [DIR]` (v225): with the keys Lei goes along every side flight of the house holding only right and back holding
  only left, from the back, the middle and the front of the steps: expect 42 `ok`, `tutto ok`, `errori []`.
- `node yhvina.js PAGE` (v217): her animations never get cut: played (still in the four directions, gliding and turning,
  against a wall) and in the infirmary for 140 s: expect all `ok`, `tutto ok`, `errori []`.
- The artifact tool counts the distinct embedded images: above about 510 it warns that people outside the
  organization can't open the page (v175 hit it at 513). Since v176 costruisci.py writes each duplicate data URI once
  (the data are a JavaScript object: copies become `U[i]`) and packs every `pezzi/base/`, `pezzi/casa/` and Yhvina
  piece into the pieces atlas (`atlantePezzi`, cut into canvases at load). Since v231 the walk masks are text, not images
  (`corse_di` in costruisci.py, `daCorse` in the page, checked equal in all 123 zones): 411 distinct images at v237 (each new zone adds 2). Pack new strips into an
  atlas too (`atlante_scaffali`).
- `/usr/bin/python3 -I strumenti/prova_corsa/controlli/grana.py [--doppio] IMAGE...` measures how thick a drawing's strokes
  are (see the fixed size of Bru's drawings).
- Playwright and Chromium are preinstalled (`require('playwright')`). Never reinstall them.
- Use `/usr/bin/python3`, which has numpy and Pillow; some generators also need scipy and OpenCV
  (`/usr/bin/python3 -m pip install --break-system-packages scipy opencv-python-headless`).

## Code map (`strumenti/livelli/`, art in `art/livelli/`)
- Each zone has these files:
  - `<zona>.png`: the map;
  - `<zona>.json`: meta and `animati` (frame strips: `file`, `n`, `ms`);
  - `<zona>_pezzi.json`: `[file, x, y, px, py]`, drawn at (x-px, y-py) and sorted by foot y;
  - `<zona>_passi.png`: where Lei can walk.
- Tree zone:
  - Full rebuild: `/usr/bin/python3 strumenti/livelli/torrente_albero.py` (about 2 minutes).
  - Lake overlays only: `cd strumenti/livelli && /usr/bin/python3 -c "import lago_albero as la; la.posa_luci()"`.
- Lake (traced from Bru's drawing 166):
  - `ricalco_bru.py` does the tracing. It needs the drawing, which is not in the repo; ask Bru to re-send it if a
    retrace is needed.
  - Outputs: `terreni/lago_bru*.png` and their lilies `ninfee_bru_*`.
  - Classes in `terreni/lago_bru_classi.png`: 0 ours, 1 water, 2 foam, 3 sand, 4 stone, 5 grass, 6 wood, 7 yellow,
    8 pink, 9 shallow.
- `lago_albero.py`:
  - `luci`: lake sparkles;
  - `onde_riva` + `pezzi_riva`: shore waves;
  - `posa`: lilies rocking;
  - `tronco_grande`: trunk collision;
  - `rifai_passi`: rebuilds where Lei can walk.
- Masso crater (v104, Bru's drawing, not in the repo): `/usr/bin/python3 -I strumenti/livelli/cratere_bru.py
  DRAWING.jpg [preview_dir]` (30 s). The drawing is our scene at zoom 2: half size from `OFF` (625,18) matches 1:1.
  The plateau, cliff and ladder are gone: a dirt clearing with the crater in the ground. Grass = our prato from the
  zone seed (identical to the grass around); dirt in 2 flat tones without the darker marks and cracks (Bru). Crater
  (v105, Bru: "migliora la grafica del meteorite", the trace was blotchy): our crisp `pezzi/pianure/cratere.png` (the
  drawing is a copy of it) in the drawing's colours (`RAMPA_CRATERE`), without the dark rim line and the dark cracks
  reaching into the dirt; the meteor (`pezzi/pianure/meteora_bru.png`, foot 883,290) is a piece so Lei passes behind
  it. Starts from the masso files of commit `BASE`, so rerun it after scene_pianure/ombre_cose touch masso.
- Cave: `caverna.py` and `tessere_caverna.py`, built from Bru's tileset 152. Darkness and lights live in
  `strumenti/prova_corsa/modello.html`.
- Cloud shadows: `luci.py` makes `terreni/nuvole_ombra.png`.
- Pozze (v216, Bru: "ripristina la vecchia entrata alla palude"): the v212 map (commit be9b5bd: the trace of v98-v103, our
  trees removed, Bru's edits of v151), 1280x640, no veil. `/usr/bin/python3 -I strumenti/livelli/pozze_toppe.py
  [preview_dir [patch ...] [--scrivi]]` (45 s): starts from that commit and redoes only the patches where the refill under
  the removed trees had straight cuts, flat blocks or leftover leaves (`TOPPE`: polygons and wanted class), with whole
  pieces of the real drawing (rattoppo.py), then the wading and grass masks and `vita_palude.fai('pozze')`. The controls
  have a "La palude" button (`VAI.palude`). Bru rejected the entrance redrawn by code (v213) and the one from their drawing
  of 28 December (v214, palude_entrata.py, in commit b6453f6).
- Filling a hole in a traced map (v216): `rattoppo.py` (needs `PyMaxflow`): `candidati` finds shifts that continue the
  drawing round the hole, `cuci` chooses one per pixel by graph cuts (seams where the pieces have the same colour; `guida` =
  the wanted class per pixel, grass, wall...; `posati` = forced shifts; `pura` = a class that admits nothing else), `copia`.
  Every new pixel is copied, nothing is painted. Sources: only real drawing (never old refills), same palette. Holes with
  crooked borders, larger than the defect: a straight border leaves a straight seam. Much better than the older refills.
- Veil of the swamp (v213): `/usr/bin/python3 -I strumenti/livelli/velo.py` (5 s, after any change to these maps) writes
  `<zona>_velo.png` (alpha at a quarter, one colour) for the three palude zones (the forest's dark grows inward from
  the canopy, following it, and closes at the map edge; open only where the channel goes on) and pianura (shade on the grass round its swamp), and sets the json's
  `velo`, `fondo` and `nuvole: false` (the flat cloud edges read as a cut band on closed water). The page draws it over
  the canopies and Lei.
- `pozze.py` is only a library now (palette, refill with rammendo.py, walk-mask helpers) for palude.py, pianura_salita.py and
  the others: never run it, it would write a map without Bru's edits. The refill needs
  `/usr/bin/python3 -m pip install --break-system-packages --no-deps opencv-contrib-python-headless`.
- Palude: `/usr/bin/python3 -I strumenti/livelli/palude.py INGRESSO.jpg RANE.jpg TARTARUGA.jpg [preview_dir]` (2.5 min).
  Each drawing is area-averaged (BOX) to 1280x720 first, then a light unsharp, 1.12 saturation, one 56-colour palette
  from the three drawings, lone pixels removed. Working at the drawing size and point-sampling made jagged roots.
  Filters alone don't satisfy Bru: v95 "sfocato, troppo IA"; a 32-colour posterized version (commit 25737b5, v96)
  "fa schifo" and was reverted. Water by colour, plus underwater stones and light
  rays closed in; deep = dark around (`PROFONDA`); lilies, reeds and flowers are obstacles. Reeds need G-B >= 38 (v103: the light
  ray on the water was taken for reeds and made an invisible obstacle); the top channel (`cima`) reaches y 110.
- Wading: a zone with `guado` (`<zona>_guado.png`) hides Lei's feet below the waterline (`IMMERSA` in
  `modello.html`), tints her legs under it, standing still: the breathing ring at her legs; walking: foam on each leg at the
  waterline and broken ripples trailing behind (no fixed ring). On each footstep a splash crown, droplets
  and a ripple (tones sampled from the water under her).
- Perspective: a zone with `prospettiva` `{y0, y1, s1}` (pozze: the path into the forest; valle since
  v133: the path up to the arena, y 260 -> 100, Bru: "sempre lo stesso effetto di lontananza nella strada verso il
  boss") shrinks Lei linearly from 1 at y0 to s1 at y1, in steps of 1/40, and slows her walk to match (`scalaLei` in `modello.html`).
- Speed slider in the controls goes up to 480 px/s (default 185).
- Scene life (pozze, pianura and the three palude zones): `/usr/bin/python3 strumenti/livelli/vita_palude.py [preview_dir]`
  (30 s, rerun after palude.py, pozze_toppe.py or pianura_salita.py). The wavy water is `<zona>_onde.png` when present (palude_ingresso: Bru's
  own outline), else 8 px inside the wading mask minus the stone fords. From the maps it writes `<zona>_fondo.png` (map without the floating
  plants, used as the page map), `_acqua.png`, `_ninfee.png` (plant atlas), `_raggi.png` (light rays, hand-placed
  in `RAGGI`) and `_vita.json`. In `modello.html` (`VITA`): water rows shift by 1 px in slow bands, plants rocked
  with `culla` (reeds bend at the top), rays breathe in 3 steps with `screen` over everything, water glints, dust
  motes (bright in the rays) and fireflies. Mist (v99, Bru: "leggerissima, come nella caverna ma meno, come sul
  lago"): `FOSCHIA` (the cave's stepped veils, alpha 0.03-0.08, wide and low, drifting) kept by `<zona>_nebbia.png`
  (the water, fading in 2 steps over the banks), drawn by `foschia()` in `modello.html` over everything.
  The turtle hole (v133, Bru: "passando dentro il buco lo sprite del pg non si veda sopra la parte superiore del
  buco"): `BUCHI` writes `pezzi/palude/buco_tartaruga.png` and `palude_tartaruga_pezzi.json` (palude.py writes it
  empty: rerun vita_palude.py after it): the map's rock round the hole as a piece with its foot at y 214, see-through
  only in the teal dark of the opening (inside the hand-traced `apertura`), so the arch, its brown shadow and the
  hanging roots cover Lei as she wades in; she shows between the roots.
- Exits: `entrata` x and y can each be `null` (keep Lei's), a number, `[from, to]` (keep it, clamped) or
  `[from, to, from2, to2]` (this zone's range mapped linearly onto the other's, clamped: floors at different heights,
  base_corridoi <-> base_ala_sinistra). Side exits (pozze/pianura/salita) keep y.
- Pianura and salita: `/usr/bin/python3 -I strumenti/livelli/pianura_salita.py PIANURA.jpg SALITA.jpg [preview_dir]`
  (3 min), then `vita_palude.py` (it also animates the pianura swamp). Same trace as pozze (one palette for both, plus
  2 pink tones kept even alone: the flowers on the vines). The drawings have our piante138 at the same spots as
  pozze (`PIANTE`, found by template matching, also on the trunk alone): since v107 they are OUR pieces standing
  there (Bru: "perche' non hai usato i nostri alberi e arbusti?"; v106 had them cut from the trace), `_scuro` copies
  on the dark swamp ground. The drawn plant under each (plus up to 6 px of its colours around) is removed: the
  visible ring refilled with `rammendo.py` (flat with the mode, striped with the nearest pixel), plus foot shadows
  as in pozze. Walking: grass, the
  `SENTIERO` corridor (all of it), the swamp below `BOSCO`; the hidden cliff under the two bottom-left crowns
  (`PARETE`) blocks. It also opens the right edge of pozze (`pz.apri`, also in pozze.py). Drawings not in the repo.
- Salita and cima (v117, Bru: "ti mando le sezioni della collina, hai quella successiva e la collina"):
  `/usr/bin/python3 -I strumenti/livelli/collina.py SALITA.jpg CIMA.jpg [preview_dir]` (2 min). Drawing 13 has the old
  salita's bottom-left pixel for pixel, so it replaced the salita (pianura_salita.py no longer writes it). Same trace as
  pianura_salita, the cima at the same scale (1280/1408). Our piante138 where the drawings have them (salita: template
  matching; cima: its trees aren't ours, placed by eye on their trunks, orientation by local matching). Walking: grass,
  the `sentiero` polygons, dirt patches closed by grass; cliffs, rocks, sky block. Exits: salita top (x 735-885) <->
  cima bottom (x 288-484). Cima `panorama` (v118, Bru's line on a screenshot: "walk only in the lower part", "cloud shadows dont have to be seen in the landscape panorama"): above it no walking (so the side terraces are out of reach) and no cloud shadows (`nuvolePanorama` in `modello.html`: pieces and Lei in front still get them). Pieces never draw outside a map narrower or shorter than the view (band fill in
  `disegna`). Drawings not in the repo.
- Valle (v129, Bru's drawing 19, not in the repo: "riesci a creare la parte dopo l'uscita dal buco nella palude?"):
  `/usr/bin/python3 -I strumenti/livelli/valle.py DRAWING.jpg [preview_dir]` (75 s), collina.py's trace and scene code
  (`collina.SCENE['valle']`). 1344x756 -> 1280x720 like the palude. Its trees are not ours pixel for pixel: our
  piante138 placed on their trunks and bushes (local matching). Walking: grass and the path (tan connected to the
  bottom); the two terraces with our trees, the bottom hedges, cliffs and rocks block; `panorama` over the mountains.
  Exits: valle bottom (x 540-770) <-> the palude_tartaruga hole; valle top (x 480-880) <-> arena bottom (x 420-880).
  v133 (Bru: "rimuovi quell'albero vicino alla strada verso il boss siccome e' sovrapposto alla collinetta"): the
  mirrored tree at the top left is in `via`: it and the drawn tree under it (plus its dark branch lines) are removed,
  the hole refilled by `collina.spostamenti` (OpenCV shift-map from the map around, then lone pixels take the
  commonest colour); excluding near-black sources mixed rock into the grass. The other plants' refill (one PatchMatch
  pass) changes a little with it: tiny walk pockets behind the bushes moved.
  v216 (Bru: "nella prateria rimuovi gli alberi, devono esserci solo le cime di albero nella parte inferiore, sposta
  l'arbusto che vedi a destra in modo che non vada in conflitto con il sasso"): `/usr/bin/python3 -I
  strumenti/livelli/valle_prateria.py [preview_dir [patch ...]]` (40 s, from the valle of commit `BASE`: after valle.py
  change it and rerun): the five trees gone, wall, mountain and grass behind them continued with pieces of the valle, arena
  and salita (`PEZZE`, rattoppo.py), the bush on the grey rock and two others touching stones moved (`SPOSTA`), shadows,
  walking, moving grass.
- Arena (v130, Bru's drawing 20, not in the repo: "ed ecco l'arena del boss"): `/usr/bin/python3 -I
  strumenti/livelli/arena.py DRAWING [preview_dir]` (10 s), the same trace without pieces (stumps, logs and broken
  trees are the drawing's). Walking: dirt (cracks and claw marks too) and grass; `PARETI` (the stone faces), `LEGNI`
  (stumps, logs, dead bushes: the whole outline), rocks by colour (pebbles under 160 px are walked over) block. Only the
  top-left terrace is reached, by the stone stairs (`SCALA`) (v132, Bru: "l'unico altopiano che deve essere raggiungibile
  e' quello con simil scala in alto a sinistra"): the top-right one is closed (v131's ramp up the fallen trunk was a
  misunderstanding), the left and bottom-right tops are closed up to their grass rims. `panorama` over the sky and the far rocks.
- Base (v137, Bru's drawings 20-23, not in the repo: "rifalle identiche ... il piu' uguale possibile e senza
  sbavature"): `/usr/bin/python3 -I strumenti/livelli/base.py CORRIDOIO COMBATTIMENTO PROIEZIONE INFERMERIA
  [preview_dir]` (3 min; `--passi` redoes only walking, pieces and json). The drawings are already near pixel art at
  1:1, so maps stay 1344x756 (the view scrolls a little): NLM denoise, domain-transform smoothing off the lines,
  smooth faces made flat, a k-means palette in Lab with colour weighted 1.6, rare colours and `macchie_rare` (small
  distinct spots: the snake's red tongue, the teal scanner), then mode cleanups. Projection room: `LUCI` (the light
  column, own 14 tones) and `PIATTAFORMA` (the pad as concentric bands). Walking: `GUSCIO`, `PAVIMENTO`, `OSTACOLI`
  (the combat arena railing is closed, the pad blocks), `SEMI`; the arch over the corridor's top passage is the piece
  `pezzi/base/arco_corridoio.png` so Lei walks under it. Exits in `costruisci.py` (`COLLEGAMENTI`).
- Corridoi, hall, hall di sotto (v144, Bru's drawings 27-29, not in the repo: "entrando nel tubo scendi giu', ovvero
  dove vedi i laser con la porta da li vai su e hai i nuovi corridoi"): `/usr/bin/python3 -I strumenti/livelli/hall.py
  CORRIDOI HALL SOTTO [preview_dir]` (3 min; `--passi` redoes pieces, walking, mirror and json from the maps: rerun it
  after importing editor edits of these scenes). base.ricalca on the three together. Furniture boxes in `MOBILI` (the
  right lounge `DESTRA` is shared): each is a piece cut from the map (`pezzi/base/<corridoi|hall|sotto>/`, not in the
  editor's catalogue: edit the scene), tall ones in 8-row bands each with its own foot (`FASCIA`), the footprint its
  last `D` rows. The tube's doors stay walkable (`porta`) and its exit is inside them, so walking past the tube doesn't
  ride it. The hall's arch is a piece like the corridor's. The laser beams are redrawn as flat bands (`laser`, full
  run only).
- Corridor sections (v148, Bru's drawings 32-35, not in the repo: "ecco sezioni verso destra e sinistra del corridoio
  con le piante"): `/usr/bin/python3 -I strumenti/livelli/ali.py PORTA_ROSSA SVOLTA DESTRA SINISTRA [preview_dir]`
  (drawings 32, 33, 34, 35; 4 min; `--passi`; `--cache` / `--da-cache` to redo the steps after the trace). The layout
  is ours (Bru didn't say): right of base_corridoi 34 -> 33 -> up to 32, left 35. base.ricalca on the four, the red eye
  with its own tones (`OCCHIO` as `bs.LUCI`), its floor reflection redrawn in round bands (`riflesso`); every colour
  near one of the corridors/halls takes it (`aggancia`); faces closed by the trace's sharp jumps get a light plane
  plus the drawing's clear streaks and halos (`liscia`: the glossy floor and the walls had come out blotchy).
  Pieces, walking and mirror as in hall.py (`hall.scrivi`).
- The protagonist's room (v149, Bru's drawing 36, not in the repo: "la porta fai uguale a quelle dei corridoi di acciaio
  col vetro nero, usa la stessa del corridoio"): `/usr/bin/python3 -I strumenti/livelli/stanza.py DRAWING [preview_dir]`
  (`--cache DRAWING CACHE.npz`, then `--da-cache CACHE.npz DRAWING [preview_dir]`, 30 s; `--passi`). base.ricalca,
  `ali.aggancia`, `ali.liscia` (with `piatte`: a wall face whose light varies less than 8 is one tone). The white
  marble is redrawn (`venature`): flat tones in wide light bands from the drawing without veins (median 31), the
  window's reflection as two crisp rectangles (`RIFLESSO`), the blind's light as slanted bars and shadow bars
  (`strisce`: slope and bars from the drawing's profile), and the veins as 1-px lines in two tones (black-hat,
  hysteresis, thinned, pruned). Furniture (bed, bench, table, stool) are pieces: everything inside their dark outline
  (`sagoma_mobile`, `TAGLIO` clips the wall behind the bed); no floor mirror (white floor). The drawn white door is
  replaced by base_ala_sinistra's steel door (the one nearest the corner), its keypad moved beside it, the trim band
  rebuilt as flat rows; the door is a piece (it stands in the front wall, so it hides Lei walking behind it).
  v150 (Bru: "si dobbiamo aggiustare le proporzioni"): the drawing is at about 1.4x the corridors, so the map is the
  whole drawing at 0.72 (968x544; the page draws bands around it, as for the cima). Constants are measured on the
  drawing and scaled by `_s`/`_p`/`_r`. Bed and bench (`GRUPPO`) go a further 0.6 about the bed's corner on the wall
  (`_g`): bed top at Lei's belt, bench at her knee. `disegno` pastes them in before the trace (BOX, premultiplied) and
  refills their old spot: the wall panel mirrored about `MURO_D['asse']`, the floor as flat marble. `ombra` draws their
  contact shadow in the marble band tones. Table and stool use fixed outlines (`SAGOME_D`; the small trace opens the
  light edge of the table top), and `pulisci` clears the sheen specks on their tops.
  v151 (Bru in the editor: bench and keypad erased; "l'angolo in cima a sinistra va aggiustato per terra la linea deve
  essere uguale all'altro angolo"): `VIA` = the bench (still cut out of the drawing, never pasted back, no piece), the
  keypad not pasted nor in the door piece; `angolo()` bends the floor's gold line 2:1 at the top-left corner like the
  bathroom's top-right corner (the back-wall line's own profile, a hand-drawn curve into the left-wall line, the cream
  band between it and the pilaster). `--angolo` applies it to the written map, then `--passi` (which now loads the bed
  outline from its piece before `hl.scrivi` empties the pieces folder). The editor tiles `base_stanza-2-2`/`2-3` hold
  the fixed corner, so re-imports keep it.
- Veronica and Yhvina (v138, Bru's sprites 24 and 25, not in the repo: "alte come la protagonista", Veronica "piu'
  muscoli", Yhvina "piu' slanciata"): `art/livelli/pezzi/personaggi/veronica.png` and `yhvina.png`, 40x74 like Lei,
  feet on row 72, 22-23 colours. Sampled on their fake-pixel grid (Veronica 18.15 px, Yhvina 11.3x11.7), colours
  grouped in Lab; their eyes were already at Lei's height (Lei is taller by her hair spikes). Veronica: torso +2,
  thigh +1, sock +1, arms and thighs 1 px wider with a bicep and a quad line, black glove outline made dark red.
  Yhvina: neck +1, torso +2, a long A-line skirt (16 rows) to the drawn hem and shoes. Veronica stood in the combat
  room (1085,475) as a `PERSONAGGI` piece of base.py until v176. Since v177 (Bru's strip 56 and the same GIF 57 at 8x:
  "ecco le altre animazioni da implementare per i personaggi quando restano troppo tempo fermi") she is a 'fermo'
  walker (`GUARDIA_VERONICA` in costruisci.py; `PERSONAGGI` is empty): her still for `sosta` 5 s, then her guard (Bru's
  16 frames 48x76 as they are, 80 ms, facing left toward the arena, foot 22,74 under the still's 20,72) three times,
  again; her feet block Lei (`suiPiedi`), she is mirrored on the floor. `/usr/bin/python3 -I
  strumenti/protagonisti/veronica_guardia.py STRIP` writes `pezzi/personaggi/veronica_guardia.png` and prints the foot;
  the editor lists it. v178 (Bru's GIFs 62-64 at 3x and 4x, "ecco le altre"): `/usr/bin/python3 -I
  strumenti/protagonisti/animazione_gif.py GIF NOME` brings a scaled GIF back to 1:1 as it is (block size from the
  colour runs, every block checked uniform) into `pezzi/personaggi/NOME.png` and `NOME.json` (n, fw, fh, the GIF's
  per-frame `tempi`, foot): `veronica_guardia_alta` (42 frames 88x80, 50 ms: gloves up, two jabs with swoosh lines),
  `yhvina_attesa_3` (72 frames 48x91: the yawn, starts and ends as her idle) and `yhvina_attesa_2` (109 frames: she
  floats, a stool appears, she sits, a book appears and she turns pages with Bru's timings, 50-370 ms; it ends seated,
  so the game plays its first 65 frames again backwards to stand up). Both walkers now have `pose` (costruisci.py
  `_posa`: file, frame, foot, `seq` of [frame, ms]): at every stop one at random, never the same twice in a row
  (`sceltaPosa`, `fotogrammaPosa` in `modello.html`); Yhvina: the aura pose x2, the yawn, the reading (14 s);
  Veronica: the guard x3, the high guard x2. The two Yhvina animations start from her idle as it was before Bru's
  retouches of v153-v156 (collar, choker, gloves, ear: about 380 px a frame differ).
  v183 (Bru's sheet 71 and the same run as GIF 72 at 4x, 50 ms: "implementiamo i frame per i movimenti nelle 4
  direzioni di veronica"): `/usr/bin/python3 -I strumenti/protagonisti/veronica_cammino.py SHEET` keeps the sheet as
  it is (already at game scale: the head 28 px wide as in her still; 2-5 px shorter because she runs with bent knees):
  `pezzi/personaggi/veronica_giu.png`, `_su`, `_destra`, `_sinistra` (12 frames 48x80, 20-23 colours, feet (23,78),
  (23,78), (22,78), (25,78)). In the combat room she is a 'giro' walker (`GIRO_VERONICA` in costruisci.py; the 'fermo'
  `GUARDIA_VERONICA` stays for putting her back still): `punti` [x, y, sosta, posa]: at her spot (1085,475) her still
  4 s then one of her guard poses, then she runs a rectangle on the right of the arena (up, right, down, left) at 56
  px/s without stopping at the corners; with Lei in the way she waits (frame 1 of the run). `avanzaGiro` and the
  'giro' branch of `figuraCamm` in `modello.html`; her feet block Lei, she is mirrored on the floor. The editor lists
  the four strips.
- Character switch (v184, Bru: "puoi mettere un pulsante con il quale cambio personaggio cosi provo anche gli altri
  due"): the controls' "Personaggio" row (`data-pg` lei/veronica/yhvina, `scegliPG`, test hook `provaErba.pg(c)`). `PG`
  in costruisci.py: per direction the run strip and the standing frame (`k`: the frame with the feet closest together;
  Yhvina's front is her floating idle, her left the side strip mirrored), the poses after `sosta` (Veronica's guards,
  Yhvina's aura, yawn and reading), `vel` 1 since v185 (Bru: "Veloci come Lei"; v184 had the drawings' own pace,
  Veronica 0.38, about 70 px/s, measured on the planted foot of her side frames, Yhvina 0.25, about 46: at Lei's speed
  the frames keep their timing and the feet slide). `disegnaPG` in `modello.html` takes Lei's place inside
  `disegnaLeiTutta`, so wading, floor reflections and the tube work for them; the walker whose `chi` is the played
  character is left out of its room (`camminatori`); the get-up wait and the panel animations hold only Lei
  (`leiFerma`); footsteps and splashes keep Lei's contact frames.
- Yhvina's animations in a continuous loop (v217, Bru: "le animazioni di yhvina non vanno in loop continuo si interrompono
  come mai?"; the idle's 2.88 s loop was cut at 4 s, or 3 s in the infirmary, poses followed one another, and from behind
  Lei's boredom turned her at 5 s). Played (`avanzaPG`, `figuraPG` in `modello.html`): one clock for her hover (`onda` in
  `PG`: frames of one up and down gliding and still) that never restarts, whether still, gliding, turning or against a
  wall; after `dopoNoia` (Lei's slider, all characters) the pose waits for the idle frame its drawing continues (`da` in
  `_posa`), then repeats until she moves (`continua`, `giro`: the reading goes round seated, frame 133 = 75). In the
  infirmary (`sostaLato`): whole loops of idle, the whole pose, the idle from where the pose leaves it (`a`), whole loops of
  glide. A new strip needs its joints: compare frames pixel by pixel (0 px different = the same drawing).
- Yhvina walks (v147, Bru: "non va bene non rende come la protagonista ... aggiustare con i frame mancanti?"; v145-146
  were their sheets 30 back and 31 front traced 1:1, 4 frames): `/usr/bin/python3 strumenti/protagonisti/yhvina_cammino.py
  [preview_dir]` (1 s, no drawing input) builds the walk from the still `pezzi/personaggi/yhvina.png` (head, torso,
  gloves, skirt) at Lei's quality: `yhvina_giu.png` / `yhvina_su.png`, 12 frames 40x74 at 90 ms (feet on row 72),
  plus `yhvina_giu_ferma.png` / `yhvina_su_ferma.png`. The cycle follows their front keys, reordered (their 4 swapped
  the arms every frame): step, knee up (key 2), other step (key 4), the mirrored knee up they lacked, in-betweens; 1 px
  bob and hem sway; the skirt as short as in their sheets (hem row 62), knees through its front. The back view is drawn
  by hand in the script (`TESTA_D`, `BUSTO_D`: their back sheet was too rough): the trailing sole kicks up, the forward
  glove hides behind the body. In the page, `CAMMINATORI` in costruisci.py (infirmary: x 745, y 300-600, 33 px/s, n 12,
  ms 90, `giu_ferma`/`su_ferma`) and `CAMM`/`avanzaCamminatori`/`figuraCamm` in `modello.html`: down = front, up =
  back; at the ends she stands (the standing frame) 0.6 s, then turns; with Lei ahead she stands and after 0.8 s turns
  back; her feet block Lei (`suiPiedi` in `libero`); drawn by foot y and mirrored on the floor. Test: `provaErba.CAMM`.
  Editor: "Yhvina cammina in giu'/su" and the two standing frames (124 entries). Colours Bru changes on the still
  (`tavolozze.json`, `personaggi-yhvina`; v151: 3 of them) reach the walk: each letter goes through the registry first.
  Since v152 the walk is in no room (`CAMMINATA_YHVINA` in costruisci.py keeps it).
- Yhvina's side walk (v162, Bru's GIF 44, not in the repo: "implementiamo la camminata verso sinistra di yhvina"):
  `/usr/bin/python3 -I strumenti/protagonisti/yhvina_lato.py GIF` brings their 7x GIF back to 1:1 as it is:
  12 frames 43x69, 70 ms, 24 colours; the drawing faces right, so the page mirrors it walking left. It was drawn
  smaller than her idle (head 28 px wide against 32, 62 px tall against 71), so (v163, Bru: "ingrandiscila tu") the
  script enlarges it by 8/7 the pixel-art way (RotSprite: Scale2x three times, then every 7th pixel from the 4th; only
  the drawing's colours): `pezzi/personaggi/yhvina_lato.png`, frames 49x79, 69-71 px tall, head 32.
  In the infirmary she is no longer a fixed piece (base.py `PERSONAGGI`/`ANIMATI` without her): `PATTUGLIA_YHVINA` in
  costruisci.py (`CAMMINATORI`, `tipo: 'lato'`): she idles 3 s (the idle strip, foot 24,80) at x 745, walks left at
  40 px/s to x 540 (foot 17,77: the middle of her feet, row 77 the lowest), idles, walks back. In `modello.html`:
  `avanzaLato`, `figuraCamm` (now [image, sx, sy, w, h, px, py, mirrored, x, y]), `disegnaFigura`; with Lei in the way
  she idles and after 0.8 s turns back; her feet block Lei; reflections as before. The editor lists both strips.
  Her pose when still a while (v164, Bru's GIF 46, not in the repo: "implementiamo la posa di yhvina quando rimane
  ferma per un po come abbiamo fatto per la protagonista"): `yhvina_lato.py --posa GIF` writes
  `pezzi/personaggi/yhvina_posa.png` as it is (16 frames 34x74, 80 ms, 20 colours; already at her idle's size, head 32;
  foot 16,72). At each end of her patrol she idles 3 s, then plays the pose twice (`durataPosa`, `sostaLato`), then
  walks. Her strips go into the pieces atlas with the casa pieces (`atlantePezzi`): the page has 533 images.
  v165 (Bru: "puoi metterle l'aura come quella del protagonista ma arancione?"): `yhvina_lato.py --aura` (also run by
  `--posa`) bakes Lei's JoJo aura (jojo_davanti.py: the ring on the body, the flame tongues rising, 4 waves a loop, the
  same strata and alphas) in full orange (`AURA`) onto the pose, on a 44x86 canvas (5 px at the sides, 10 above, 2
  below): `yhvina_posa_aura.png`, which the page plays (foot 21,82). The editor lists the pose without the aura
  (`_aura.png` files skipped): after importing edits to it, rerun `--aura`.
- Yhvina's idles by Bru (v197-v198, their strips 76 back, 77 front, 78 the levitation from behind, 80 right, GIFs 79
  and 81 at 90 ms and 82 the left idle at 6x, not in the repo: "implementiamo", then "queste sono idle destra e sinistra
  perche' invece nel gioco non si muovono?"; v197 took them for walks, wrongly): `/usr/bin/python3 -I
  strumenti/protagonisti/strisce_yhvina.py DAVANTI DIETRO LEVITA_DIETRO DESTRA` keeps them as they are (1:1, frames
  48x91, her colours): `pezzi/personaggi/yhvina_ferma_davanti.png`, `_ferma_dietro`, `_ferma_destra` (32 frames, feet
  24,78 and 21,78), `yhvina_levita_dietro.png` (24 frames, she floats, ground row 80); the left idle
  `yhvina_ferma_sinistra` (32 frames, feet 26,78) by `animazione_gif.py GIF82 yhvina_ferma_sinistra`. The playable
  Yhvina (`PG`) stands with them in every direction (they move); standing with her back to us a while she levitates
  from behind (`POSE_YHVINA_SU`, the PG's `pose_su`, `posePG()` in `modello.html`). Her infirmary patrol idles with
  `yhvina_ferma_davanti` at its ends. v202: Bru deleted in the editor her old floating idle `yhvina_attesa_fotogrammi`
  (it was the front levitation pose), the old walks `yhvina_giu`/`yhvina_su` and their standing frames: she now moves
  up and down with her front and back idles (she floats as she goes); `yhvina_attesa.png` (its old frame 1) is unused.
  `yhvina_cammino.py` would write the deleted walks again: don't rerun it.
  v200 (Bru's GIFs 89 and 90 at 3x, not in the repo: "ho corretto le animazioni di yhvina che sbadiglia e che legge"):
  `animazione_gif.py` over `yhvina_attesa_2` (the reading, 133 frames: 17 of the new idle from its frame 17, the stool
  and the book up to frame 63, the pages) and `yhvina_attesa_3` (the yawn, 85 frames from the new idle's frame 1 to
  32); both on the new idle's ground, foot 24,78 (`POSE_YHVINA`); the reading still ends seated, so it stands up by
  playing frames 62 to 17 backwards (`_SEDUTA_DA`, `_INIZIO_LETTURA`).
  v201 (Bru's strips 91-94, with GIFs 95 and 96 as previews, not in the repo: "ecco corrette anche per yhvina idle a
  destra e sinistra e in movimento a destra e sinistra"): `strisce_yhvina.py --lati IDLE_SX IDLE_DX CAMMINO_SX
  CAMMINO_DX` keeps them as they are: `yhvina_ferma_sinistra`/`_destra` (32 frames, 90 ms, feet 26,78 and 21,78) and
  `yhvina_cammina_sinistra`/`_destra` (12 frames 48x91, 70 ms; she bobs whole, feet too). Each way is its own drawing,
  never mirrored: the playable Yhvina and the infirmary patrol (`lato_sx`, `pxs`) walk with them, feet as the idle of
  the same way, so her head stays put between standing and walking. The old side walk `yhvina_lato` is unused. In the
  GIF previews the right-facing figure is on the left. Test hook `provaErba.figura(w)`: a walker's strip, frame x and
  mirroring.
  v209 (Bru's GIF 107 at 4x with the four directions together, 12 frames at 70 ms, and two strips equal to it, not in
  the repo: "Implementiamo le modifiche a yhvina che si muova a destra sinistra sotto e sopra"): `strisce_yhvina.py
  --vola GIF` brings it to 1:1 (128x182, every 4x4 block checked uniform) and cuts the four 64x91 views:
  `yhvina_vola_destra` (top left: she glides forward, the skirt trailing), `_sinistra` (top right, its own drawing),
  `_giu` (front), `_su` (back). The playable Yhvina moves with them in the four directions and the infirmary patrol
  glides with the side ones; each foot keeps her head where it is in the idle of the same direction (printed by the
  script: right 40,78, left 23,78, down 32,82, up 32,79). The v201 side walks `yhvina_cammina_*` are unused.
- Deleting from the editor (v198, Bru: "metti la possibilita' di scegliere di eliminare elementi da pixel editor, cosi li
  togliamo dal gioco"): the "Elimina dal gioco" button (not for Lei and the scenes) asks to confirm and saves
  `eliminati/<id>` {ogg, titolo, eliminato}; the object leaves the catalogue and shows at its bottom, where a click puts
  it back. `editor_pixel.py --importa` (also on that collection's export) deletes the file (and its `_specchio` copy and
  json), the zone pieces and animati using it, records it in `strumenti/protagonisti/eliminati.json` and re-applies
  that list at every import; a file still named in costruisci.py or modello.html is left and reported: take it out of
  the code by hand. `PROVA=1` only prints what it would do. Import only the docs saved since the last import (check
  `updatedAt`; v202 passed `eliminati` alone): re-importing old edits can undo later work of the generators.
- Yhvina idle (v152, Bru's sprite 37-39: "ecco lo sprite esatto e perfetto per la idle pose di yhvina implementalo cosi'
  lo posso editare, lascia stare la camminata nella stanza infermeria, metteremo lei idle pose per testarla"): their
  strip as is, the game asset: `pezzi/personaggi/yhvina_attesa_fotogrammi.png` (24 frames 48x91, 50 ms, 27 colours; she
  floats up to 7 px, the ground is row 80, frame 1's lowest) and `yhvina_attesa.png` = frame 1 (the piece; the page
  uses only its size). base.py: `PERSONAGGI` (infirmary 745,455, where the still stood in v138; the obstacle at her
  feet, Lei goes round her), `PIEDI` (24, 80), `ANIMATI` (into the zone json, `base.py --passi`); `riflessi` in
  `modello.html` mirrors an animated character's current frame, detached from the floor when she floats. Editor:
  "Yhvina in attesa (fluttua)". v153: Bru retouched all 24 frames (heads realigned in 1-3, 7, 10, 19, 22, the skirt in
  12-13); after importing them set `yhvina_attesa.png` to frame 1 again. v155: their second pass on all 24 (the fur
  collar, the choker and the gloves, 31-96 px a frame), imported the same way. v156: the ear on the right of her head
  reshaped in frames 3-11 and 15-22 (70 px); frames 1, 2, 12-14, 23 and 24 keep the old ear.
- Degenza (v143, Bru's drawings 26 and 27, not in the repo: the ward after the infirmary, plus the objects split out
  "cosi da renderli riutilizzabili"): `/usr/bin/python3 -I strumenti/livelli/degenza.py STANZA ELEMENTI [preview_dir]`
  (75 s; `--passi`). Room and element sheet traced together (base.ricalca, one palette); each element is a reusable
  piece in `pezzi/base/` (the cryo tube without its pipe panel and the machine without its monitor are separate
  pieces). In the room the pieces stand where the drawing has the objects (template matching, same scale), so Lei
  walks behind them: 15 med pods (the right column is `capsula_medica_specchio`, the flip, rewritten at every editor
  import and not in the editor), 5 cryo tubes, terminal, machine, cabinet, IV stand, bottle trolley, bin; the towel
  trolley and the bottom bin have no matching element and are cut from the map. The map keeps its objects under the
  pieces. The editor lists the unused elements (pod without monitor, towel trolley, door, wall lamp, panel, monitor).
- Infirmary furniture (v140, Bru: "la scrivania e' sproporzionata ... anche le librerie", then "Rimpiccioliscile
  tu"): `/usr/bin/python3 -I strumenti/livelli/arredi_base.py [preview_dir]` (2 min, from the map of commit 74f1abe;
  base.py's full run calls it), then `base.py --passi`. The desk with its chair at 1/2 and the two back bookshelves at
  2/3 about their foot (rows and columns removed, pixels kept): behind the shelves the plain wall and its floor
  reflection row by row (columns 882-889: flat bands); under the desk a row-only PatchMatch without vertical
  structures, the perspective tile lines continued; new reflections R = S + alfa(d)(O - S) with alfa measured on the
  drawing's reflections. The corner and side bookshelves are still big: the walls behind them never show in the drawing.
- Floor mirror (v141, Bru: "l'effetto speculare per terra nei pavimenti che hanno le piastrelle nere negli head
  quarters"): `specchio` in base.py writes `<zona>_specchio.png` (also with `--passi`): the dark floor in `PAVIMENTO`
  (max channel <= 90, sum <= 240) without furniture and their thin dark lines (5x5 opening, big parts only), small
  holes closed, minus the tile grout (long rows; vertical lines by line voting, kept only on the regular grid: 170 px in
  the rooms, 83.5 in the corridor, so the drawn reflections' vertical edges are not cut): the grout stays over the
  reflection, as in the drawing. `riflessi` in `modello.html` mirrors Lei's current frame and the `personaggi/` pieces
  below the feet (in the air: below the ground), in 5 alpha steps 0.25-0.09 (the drawing's reflections: 0.27 at the
  foot, -0.0023 a pixel), clipped to the mask, over the map and under the figures.
- Doors (v154, Bru's sketches 40 and 41 on our doors, not in the repo: "riusciamo ad animare le porte? tipo che si
  aprano? in giallo le parti che si muovono, per quella dorata sono due porte che si dividono ti ho lineato il confine,
  per quella metallica va tutta la porta a sinistra"): `/usr/bin/python3 -I strumenti/livelli/porte.py [preview_dir]`
  (5 s, from the maps) writes `pezzi/base/porte/<nome>.png` (10 frames, 40 ms, closed to open) and
  `art/livelli/porte.json`, embedded by costruisci.py (`PORTE`). The 7 doors that lead somewhere (`PORTE` in porte.py):
  corridoio left and right, infermeria back, corridoi top, degenza bottom (golden: two leaves split on the dark seam
  and round the right side of the inner hexagon, which goes with the left leaf, `divisione`); the ala_sinistra corner
  door and the room's door (steel: the whole leaf slides left; the room's is the piece `pezzi/base/stanza/porta.png`,
  its frames with the opening see-through, and `stanza_porta_dietro.png`, the floor behind, drawn under Lei). The
  opening: `vano_rilevato` (white-frame golden doors), `righe_corridoi` and `righe_acciaio` (by hand). The doorway is
  (16,23,28) with the floor (22,29,34) in its last 6 rows; the leaves slide under the frame; the painted floor reflection
  slides with them (mirror rows offset by `asse`, measured on the reflected hexagon), the bared reflection is dark, the
  gold tint on grout and threshold rows takes the nearest cool colour of the row. In `modello.html` (`davantiPorta`,
  `avanzaPorte`, `disegnaPorte`): a door opens while Lei's feet are in its `vicino` box (about 100 px in front),
  closes when she leaves; the exit waits until it is open (`portaChiusa`); entering a zone, the door she comes through
  starts open. Test hook `provaErba.porte()`.
  The glass tube of the two halls (v167, Bru: "devono aprirsi le porte poi il personaggio entra si chiudono le porte e
  con un uscita come quella attuale fade in black, appari dall'altra parte dentro il tubo che apre la porta fa uscire il
  personaggio e richiude le porte"): `TUBO` in porte.py, type 'tubo'. Two glass leaves split on the dark thread (x 1009)
  slide under the steel posts; the glass is a veil (`velo`, alpha 0.25) over the interior: closed = the map, open = the
  interior without the veil; above row 304 the glass moves whole with its shine, on the flat floor the off-colour pixels
  (reflections, the lower hall's sofa blotches) move with it; the open floor rim is redrawn clean (`orlo`, an ellipse
  fitted on the trace's two dark lines). Three strips per hall: the vano frames (over the `ascensore` piece), the painted
  floor reflection (`rif`, drawn with the doors) and the glass over Lei (`vetro`: the middle ring and the threads opaque,
  the veil where the leaves cover her, on her pixels only with source-atop: `leiNelTubo`). In the page the tube opens
  only with Lei in its `vicino` box facing up; the closed glass blocks her (`vetroChiuso`); inside the tube the piece is
  drawn before her and her floor reflection is off (`nelVanoTubo`). Test: `provaErba.tubo()`.
  Rerun porte.py after any change to these maps (base.py, hall.py, ali.py,
  stanza.py, degenza.py, scene imports). The other steel doors (one more in ala_sinistra, 2 in ala_destra, 2 in
  svolta) and the corridoio's vestibule door lead nowhere and stay closed.
- Teleport room (v158-159, base_proiezione, Bru: "dobbiamo fare che parte spenta, interagendo col computer puoi
  attivarla, se attiva emette quel bagliore animato", then v159: "no anzi non va bene, facciamo che mettiamo una sorta di
  mappa come quella del gioco olografica che spunta da quel cilindro sulla parete in fondo da li si attiva tutto"):
  `/usr/bin/python3 -I strumenti/livelli/teletrasporto.py [preview_dir]` (15 s), then `base.py --passi` (the mirror).
  The drawing's lit room is kept in `base_proiezione_accesa.png` (taken again from the map whenever the map's disc is
  lit, i.e. after base.py's full run); `base_proiezione.png` becomes the room off, only where it differs (edits
  elsewhere stay): the light column replaced by the infirmary's floor under the same door (its door reflection), mapped
  to this room's floor colours; the disc (the whole ellipse, so its edge under the gold is clean) dark steel
  (`DISCO_SPENTO`) with engraved rings and the rim's shadow; the gold rim (the whole band round the disc, minus the two
  front claws found inside their dark outline, `ARTIGLI_DAVANTI`; its top edge a parabola) and the claws' gold on the
  walls' gold ramp, the rim in clean bands (`liscia_oro`: the commonest tone along the ellipse); cream-tinted steel made
  neutral; lone pixels cleaned. The portal on (v160, Bru: "non mi piace l'animazione del portale non devi farlo per
  forza uguale al mio esempio, fai qualcosa che ci stia bene": not the drawing's cream glow any more): cyan energy in
  flat steps, light added with screen (`LUCE_DISCO`, `LUCE_FASCIO`). Frames in `pezzi/base/proiezione/`:
  `disco_accensione` (12 x 60 ms: the centre lens, the engraved rings from the centre out, each in two steps, the gold
  warmer) and `disco_giro`. No light column over the pad any more (v168, Bru: "Dal portale elimina il fascio luminoso
  che va verso su e' cringe l'animazione per terra lasciala"): `colonna_*` and its json entry are gone. v172 (Bru:
  "nel teletrasporto non puoi fare un effetto cono di luce sfumato che va verso su con piccole particelle?"): the page
  draws a smooth cone instead (`luceTele`/`preparaCono` in `modello.html`, numbers in teletrasporto.py `CONO` and the
  json's `cono` with the disc's centre and radii): built once per pixel with smoothsteps (no boundaries), base 0.8 of
  the disc, narrowing by 0.6 up to row 140, fading (1-u)^0.9; since v173 (Bru: "il fascio di luce non puo' avere base
  netta orizzontale deve seguire la forma circolare") a stack of ellipses like the disc, one per height, each pixel
  taking the brightest it falls in, so the bottom ends on the disc's front rim; on the disc lighter toward the middle
  (`sul_disco`, by the distance on the disc's ellipse); a soft flow (sine bands along the cone's height, curved like it,
  recomputed per frame by `flussoCono`, 26 px/s) and 60 one-pixel particles rising from the disc with a 1-px trail, a third with a
  small cross; all with screen/lighter over Lei, faded in and out with the disc (smoothstep on `tempoTele`).
  v166 (Bru: "miglioriamo l'animazione della piattaforma un semplice bagliore continuo di luce tipo flusso di luce
  soave e morbido"): no flashes, streaks, rising rings, motes or rim glints any more. `disco_giro` (24 x 120 ms): one
  broad band of light, a step brighter, flowing slowly from the centre to the rim, the rings it crosses a step up;
  `ologramma_apre` (12 x 50 ms) and `ologramma_giro` (24 x 80 ms): the game's star map (`ologramma`) on a light beam
  from the lens of the small cylinder at the back-left (`CILINDRO` box in front of it, `LENTE` pulsing in 4 steps while
  off); since v174 (Bru: "migliora la mappa olografica") bigger (`OLO` 222,46-360,184) and in two layers: the light (the
  beam, the plane, the halos) smooth with no boundaries (`velo`, smoothsteps), the map crisp on top (1-px grid bent
  into the Carnivalz well, fainter behind, the bright rim, two dashed cream orbits, the orange Carnivalz in 4 tones with
  its ring, three cream moons, twinkling stars, a soft scan band, a 3-row glitch). The six consoles stay as drawn (v174,
  Bru: "non far accendere i computer lasciali come erano": no `schermo_*`, `consoli` empty). The pad is walkable from
  behind only (v174, Bru: "dovresti poter salire sul portale ma solo da dietro"): base.py `APERTI` reopens over the
  obstacles the disc (ellipse 124x67, inside the gold) and the back rim between the back claws; the front claws'
  outlines and the side claws are obstacles. The six claws (`ARTIGLI`, outlines traced by hand on their dark lines,
  cut off the ring where the line is missing) are pieces `artiglio_<nome>.png` in vertical strips of 4 px, each with its
  own foot (`piedi`): Lei on the disc goes behind the front claws' tips, in front of a pedestal's slanted face she stays
  in front. `teletrasporto.json` holds positions and `tempi`.
  In `modello.html` (`TELE`, `tempoTele`, `usaCilindro`, `disegnaTele`, `fotoDisco`, `ologrammaTele` (a piece
  standing on the cylinder, foot 216), `artigliTele` (the strips; when lit, the disc frame is drawn over each claw with
  source-atop, as on the ground), `sullaPedana` (no floor reflection there), `luceTele`): with Lei's feet in the box,
  Enter/Space (not while the pause menu is open; the touch `Usa` button) opens the hologram (0.6 s), then the disc
  turns on (0.72 s); again: everything off, the whole timeline reversed; it stays as left. Test hooks `provaErba.tele()`,
  `provaErba.usa()`. The teleport strips reach the page as one shelf-packed atlas (`atlante_scaffali`), the doors' as
  another.
- The big house inside (v175, Bru's sheets 53 (marble under the carpets), 54 (the four floors) and 55 (walls,
  structures, furniture, props), not in the repo: "ecco i pavimenti, i tappeti e altri elementi per creare l'interno
  della casa"): `/usr/bin/python3 -I strumenti/livelli/casa_interni.py MARMO PAVIMENTI ELEMENTI [preview_dir]` (50 s;
  `--atrio [preview_dir]` redoes only the hall from the written pieces). The sheets are not at game scale: each element
  (`ELEMENTI`: box, scale to Lei's measures, 1 m = 45 px, type) is cut off the sheet's blue-black (`FONDO`, from the
  box border inward), area-scaled premultiplied, and all are traced together with base.ricalca (one palette; the parts
  packed by height on a 1344x756 canvas, the background filled with their own nearest colours), then `rifinisci` peels
  the bluish fringe: `pezzi/casa/interni/` and `elementi.json`. Walls as seamless parts: the damask cell (it repeats
  every 26 px, half-drop), the two rails, the wainscot (3 panels), peel patches (`strappo_*`); floors as strips of
  cells: `lastre` (the marble, 14 clean and 21 dusty), `caselle` (the checkerboard), `parquet` (16 X squares, some
  broken), `lastricato`; `assi`, the runners and the rug corner as tiles. Not used yet: the bed, bookshelves, table,
  armoire, chandeliers, doors, arches, floor holes, the teal wallpaper and the other floors (for the next rooms).
  The hall `casa_atrio` (1024x640, composed: there is no drawing of the room): back wall (cornice, rail, damask with
  peels, rail, wainscot, sometimes the peeled one), marble slabs at random, the runner from the staircase to the
  bottom door (its middle part, straight and flipped), the wall pieces baked into the map (windows, paintings,
  mirror), standing pieces (`IN_PIEDI`: staircase (closed), pillars, clock, fireplace, armours, vases, chest, books,
  key pedestal, birdcage) with an obstacle at their feet; the side and front walls seen from above as dark wood
  bands. Night: `notte.py --zona casa_atrio` (`ATRIO`: darker than the garden, the wall a little lighter so the
  paintings read, the moon through the two windows falling on the floor in slanted shafts shaped by the windows and
  blurred, the panes clear; no lamps and no mist: the page skips the mist when `nebbia` is null). Rerun notte.py
  after casa_interni.py.
  v180 (Bru's sheets 65, the family portraits: "ecco i quadri della famiglia", and 66, stairs and railings: "non usare
  le scale con la porta e quella a 3 scale sono una merda, le altre invece si"; not in the repo):
  `casa_interni.py --nuovi QUADRI SCALE [preview_dir]` (40 s) cuts `NUOVI` the same way (`MARGINE` 4 px round the
  tight boxes; type 'buchi' for stairs and railings, so the background between the balusters is gone), traces them
  together, adds them to elementi.json (a full run keeps them, `scrivi_elenco`), then redoes the hall: the portraits
  `ritratto_vecchia/famiglia/signore/fanciulla` (0.2, 59x99, as tall as the windows), the stairs at 0.6 (8 px risers)
  `scala_tappeto` (rises left to a landing), `scala_tappeto_corta`, `scala_legno` (rises right), `scala_pietra` (between
  stone walls toward the dark), `ringhiera_*` (5). The two big staircases of sheet 66 are not cut. The hall now: back
  wall 240 (`muro`), the four portraits centred at the end of the runner between the two columns (`GALLERIA`), the
  carpeted stair against the left wall with the upper-floor door (`porta_arco`) on its landing (`SCALA`: closed for
  now, blocked), the chest under the landing; the old scalone, the mirror and sheet 55's small paintings are unused.
  v181 (Bru's sheet 67, the two big staircases redrawn: "ecco altri pezzi, devo poter salire le scale, i ritratti devono
  essere disposti in varie stanze nella prima sala d'entrata quello della famiglia, poi gli altri mano a mano che
  avanziamo li usiamo", then "il camino fallo centrale e sopra il ritratto di famiglia"; not in the repo):
  `casa_interni.py --scaloni SHEET [preview_dir]` (30 s) cuts `SCALONI` (`scalone_porta`: straight up to the landing
  with the carved double door, 298x371; `scalone_imperiale`: one flight then two to the sides, 363x303; 0.6, so the
  door is 92 px), traces them, adds them to elementi.json, redoes the hall. The hall: the fireplace in the middle at
  the end of the runner, 22 px out from the wall (`CAMINO`), the family portrait 4 px above its hood (`RITRATTO`; the
  other three portraits wait for later rooms); `scalone_porta` against the left wall (`SCALONE`), baked into the map so
  Lei walks on it: its landing (`pianerottolo`) and the flight between the rails (`rampa`) are walkable, the floor
  beside and under it is not (22 px round it: she is never behind it); under the landing's front edge, beside the
  flight, a panelled face (the boiserie) down to the floor, so the landing stands on a block; the two newel posts at
  the top of the flight are pieces cut from it each run (`pilastrini`, `pezzi/casa/interni/parti/`, not in the editor)
  so they cover her behind them on the landing. Three windows (one above the landing). The landing's door leads
  nowhere yet: the upper floor will be its exit. The editor holds at most 254 colours per scene: the pieces come from
  different traces with near-equal tones, so `riduci_colori` merges the closest pairs in the map down to 250 (v181:
  48 merges, deltaE at most 2.2).
  v182 (Bru: "togli le scale per adesso"): `SCALONE['usa']` False (the code stays ready); the hall is open on the left
  down to `SINISTRA_APERTA` (540): no side wall there, the floor slabs and the back wall run to the edge; four windows
  symmetric about the fireplace.
- The corridors left of the hall (v182, Bru's drawings 67-70, not in the repo: "se vai verso sinistra trovi il corridoio
  che ti mando poi sempre piu verso sinistra la porta e infine l'angolo che poi porta alle macerie"):
  `/usr/bin/python3 -I strumenti/livelli/casa_corridoi.py CORRIDOIO PORTA ANGOLO MACERIE [preview_dir]` (2 min). The
  drawings are at 1.39x Lei's scale (the clock 137 px against our 97, the wainscot 100 against 72, the tiles 57 against
  41): each at 0.72 (968x544, BOX, as the protagonist's room), the four stacked and traced together (base.ricalca with
  bs.W/bs.H set to the stack, one palette, 124 colours), each its map. The drawings are already night (blue marble,
  lit windows); since v203 (Bru: "fai anche lo stesso effetto luce e colori della stanza principale con la luce dalle
  finestre") they get the hall's night: `casa_corridoi.py --come-atrio` (also at the end of a full run) divides every
  map colour by `notte.NOTTE * SCURO` (0.85; a colour that would pass 255 keeps its hue, scaled down: 1.7% of the
  pixels, the objects' highlights), keeps the window panes as drawn (`<zona>_vetri.png`) and marks the json
  `'colori': 'senza_luna'` (never divided twice); then `notte.py --zona` for each of the four lays the hall's layer
  on them (`interno`: `muro`, windows as `['mappa', x0, y0, x1, y1]` boxes, `chiaro` 1.35 so the floor median matches
  the hall's, `forza` 1.0 so the moonlight on the darker tiles is close to the hall's). Only casa_corridoio has
  windows. v203 also (Bru: "dalla sala principale devi collegare il tappeto con la stanza a sinistra che ha il
  tappeto"): in the hall a stretch of the same runner, turned, runs under the middle runner to the left edge
  (`RACCORDO` 350 in casa_interni.py: the corridor runner's centre, row 362 at its right edge, through the exit's
  y mapping), where the corridor's runner goes on. v215 (Bru, an arrow to the right: "fai il tappeto che va verso sinistra
  qua"): the same runner to the right edge, turned the other way (the tears at the bottom), and its torn end 150 px into the
  living room (`coda` in casa_stanze.py). v216 (Bru: "remove the two armors on the upper right side, every curtain same
  color, repeat the wall pattern on the other walls"): the two silver armours gone from the hall, every curtain purple
  (`finestra_viola`, also in the dining room), and `muri_carta` (casa_interni.py, used by casa_stanze.py too): the side and
  front walls of the hall and the 8 rooms repeat the back wall seen small, as in Bru's rubble corridor (`MURI` 54 px from the
  floor outward: low panels, moulding, that room's wallpaper, moulding, cornice, 45 degree corners); notte.py lights them
  enough to read (`interno.varchi` in the json, `ATRIO['muri']`). Walking from polygons on the drawing (`SCENE`), furniture against the walls so Lei is
  always in front (no pieces); the clock and the candle table on the side walls are blocked boxes (`via`). Exits in
  costruisci.py: 16 px wide strips (Lei walks in 9 px steps and stops where the next one is out), the arrival spots
  outside them, the y ranges mapped (the corner's corridor is shallower). The porta's door and the rubble lead
  nowhere yet. A redraw test (Bru: "fai una prova di ridisegno solo su un corridoio", after asking whether tools would
  spot the AI): `strumenti/livelli/ridisegno_corridoio.py MAP DRAWING OUT` (1 min) redraws casa_corridoio's
  architecture by rule in flat tones (designed ramps `T`, 3-5 per material, light from the top-left: cornice, damask
  rosettes, rail, panelled wainscot, bevelled tiles with the drawing's cracks and stains, runner with a gold wave
  border) and keeps the objects from the trace (outlines: GrabCut on the drawing, hand polygons for the dark clock,
  tables and vases, colour distance for windows and sconces), then merges near-equal object tones (deltaE < 5): 66
  colours against 86. Bru dropped it ("no dai chissenefrega"): the game keeps the trace; don't propose it again.- The rest of the big house (v186, Bru: "Puoi creare il tutto e mettere dei placeholder nei punti dove ti serve
  qualcosa? Poi mi fai una lista degli elementi e te li procuro"): `/usr/bin/python3 -I strumenti/livelli/casa_stanze.py
  [preview_dir]` (15 s, from the written pieces), then `notte.py --zona Z` for each room (the moon through its windows:
  notte.py reads `interno` {muro, finestre} from the room's json, written by casa_stanze.py and casa_interni.py). The
  plan and the layout are ours. `STANZE`: 8 rooms composed like the hall (floor cells: `parquet` mostly whole cells,
  `rotte` the broken share; `lastre`, `lastricato`, `caselle`; the `assi` tile is not seamless), the back wall
  (`parete`), side and front walls with `varchi`, wall pieces, back-wall `porte` (a walkable recess and an exit), the
  kitchen's `scala` (scala_pietra in the back wall, its void dark, walkable on the treads), floor `buchi`, standing
  pieces with obstacles, chandeliers `appesi` (sorted by the floor point under them). Missing elements are numbered
  placeholders (`SEGNAPOSTO` 1-29: name, size at Lei's scale, standing/wall/floor; `pezzi/casa/segnaposto/`): a flat
  block with a dashed light edge, its number and name; `casa_segnaposto.json` is the list for Bru. `LEGAMI` pairs the
  passages; `casa_collegamenti.json` holds the exits, appended to COLLEGAMENTI by costruisci.py (also the hall's right
  side, `casa_interni.DESTRA_APERTA`, and casa_porta's carved door, `FISSI`). When Bru sends an element, put its piece
  where the placeholder stands (same foot) and drop the placeholder. Night layers are embedded as WebP since v186.
  v199 (Bru's images 82-86, single objects on a transparent background, fake pixels of about 8 px, not in the repo:
  "ecco altri elementi per la grande casa"): `/usr/bin/python3 -I strumenti/livelli/casa_oggetti.py SEDIA DORMEUSE
  TAVOLINO PIANTA MAPPAMONDO [preview_dir]` (cut by alpha, at Lei's scale by height in `OGGETTI`, traced together,
  `jondoh_pezzi.senza_nero`): `sedia_dondolo` 46x48, `dormeuse` 81x45, `tavolino_lume` 32x52 (the glass is
  see-through), `pianta_secca` 38x58, `mappamondo` 42x56 in `pezzi/casa/interni/` (`casa_interni.ALTRI` keeps them in
  elementi.json). In casa_stanze.py: the chaise and the globe replace the library's placeholders 14 and 15, two lamp
  tables the bedroom's nightstands 19, the rocking chair stands in front of the living-room fireplace on the left, dead
  plants upstairs by the bathroom door and in the bedroom's corner. The list for Bru (`casa_segnaposto.json`) now holds
  only the placeholders still in the rooms, and the PNGs of those that arrived are removed.
  v204 (Bru's images 97-103, not in the repo: "Ecco un armatura e altre due statue da mettere nella grande casa
  l'armatura falla di ferro nero"): `/usr/bin/python3 -I strumenti/livelli/casa_armature.py SPADA_SX SPADA_DX
  SPADA_FRONTE ASCIA_SX ASCIA_DX ASCIA_FRONTE STATUE [preview_dir]` (1 min). The armour (beak mask, teal eyes) in six
  poses is pixel art upscaled 8x: every 8x8 block back to one pixel (the grid's phase per image, the inner median), so
  it stays their drawing pixel for pixel at Lei's scale (head as wide as hers, 63-65 px tall); background off (from
  the border and the pockets shut between shaft and body), JPG tones merged (`DELTA`), lone pixels removed, then the
  black outline to the darkest iron and each group of gold tones (saturated, s > 0.6; groups split at `SOGLIE`) to
  its own step of the `FERRO` ramp (shadow, plate body, light, glint), one step lighter than true black; the eyes, the
  gem and both blades stay. v205 (Bru: "Hai ricalcato male le statue all'entrate due con spade"): v204 mapped the gold
  by quantiles and ran `senza_nero`, so outline, shadow and plate came out almost the same tone and the hands on the
  hilt were a dark blot; now every tone group of the drawing keeps its own step, and the hall's garden door has two
  front sword armours (the axe front view is unused).
  The two statues (the star, the rings, on stone pedestals) at 64 px, traced together. `armatura_ferro_*` and
  `statua_*` in `pezzi/casa/interni/` (`casa_interni.ALTRI`). Placed: the sword armours either side of the dining
  room's kitchen door and the axe ones either side of the upper corridor's bedroom door, each turned toward it, the
  statues either side of the library window (casa_stanze.py), the two front views either side of the hall's garden
  door (casa_interni.py `IN_PIEDI`); then notte.py for those four rooms.
- The kitchen (v218, Bru's drawing, not in the repo: "usa questo per la cucina della grande casa, applicaci l'oscurita' e la
  luce che trapela dalla finestra, se non e' troppo fai un effetto vento fuori sulle foglie"): `/usr/bin/python3 -I
  strumenti/livelli/casa_cucina.py DRAWING [preview_dir]` (20 s; `--passi` redoes pieces, walking and json from the written
  map: also after importing editor edits of the scene), then casa_stanze.py (only its exits: `'disegno'` in STANZE) and
  `notte.py --zona casa_cucina`. The 1248x832 drawing at 0.72 (900x600), like the corridors. The interior is traced alone,
  what is outside the window with its own palette (`TONI`: 11 sky, 5 moon, 12 leaves; `FOGLIE` strengthens the greens),
  the frame, broken glass and cobwebs with theirs. `MOBILI`: 14 pieces cut from the map (`pezzi/casa/cucina/`, not in the
  editor; the diagonal table in 4-px strips) with their footprint and height.
  - Moonlight (`interno.luna` in the json, `proietta` in notte.py): the panes projected on the floor (`lungo` px forward and
    `pende` sideways per px of height), softer and weaker with the distance; the furniture's tops lit, fronts dark, shadows
    swept along the light. The tree crowns' shadows (`fronde`, `casa_cucina_fronde.png`) move with the wind outside.
  - Wind (`vento` in `modello.html`, `<zona>_vento.png/.json`), redone in v224 (Bru on v218-v223: "sembra tipo aria calda
    piu' che vento", "sembra ancora troppo aria calda", "ogni tanto si ferma, deve essere continua"). It looked like hot air
    because small bits (single pixels, then 223 clumps) each trembled on their own inside crowns whose grey outline stood still.
    Now, as pixel artists do it (Slynyrd, Pixelblog 33): 46 big masses (`ALBERI`, `CESPUGLI`), outline and inner shade
    included (`alone` in `masse()`), move whole by 4-7 px, all downwind, the trees turning about their foot. `spinta(t)`: a
    quick push, a small recoil, a slow return, wave after wave with no pause (T 2.3 s, uneven), running left to right at 300
    px/s, redrawn every 0.12 s like a sprite. 37 tips against the sky follow one step later, 1 px farther. Leaves fly past all
    the time (two sizes). Behind a moved mass: the sky at its outline, a slightly darker tone in the folds, never sky beside the
    wood. No colour change on the leaves (v222's pale wave: "sembra piu' un riflesso"). Trunks and branches never move (Bru:
    "solo sulle foglie non sui tronchi"): `LEGNO`, traced by hand; their floor shadows are in the moonlight itself (`piante`
    in notte.py), the leaves' shadows follow the masses above them. Frame, glass, webs, moon and curtains are the map.
    `casa_cucina.py --vento` redoes the masses without the drawing, then notte.py. To judge wind, stack one row of the window
    over time: the bands must sway in parallel, outline included, and never stand still or wiggle one by one.
- The stairs (v225, Bru's drawings 7-9 of 29 December, not in the repo: "dalla sala grande a destra trovi le scale entrando
  nella porta quella parte con l'altra porta entrando ancora nell'altra porta il corridoio verso sinistra"):
  `/usr/bin/python3 -I strumenti/livelli/casa_scale.py SCALONE.jpg BALLATOIO.jpg CORRIDOIO.jpg [preview_dir]` (25 s;
  `--passi [preview_dir]` redoes pieces, walking and json from the written maps: also after importing editor edits), then
  casa_stanze.py (exits) and `notte.py --zona` for the three. Drawings 8 and 9 (1280x800) at 0.8, 7 (1344x756) at 1:1.
  casa_scalone: the hall's own floor, walls, purple curtains and patterned front walls (`ci.guscio`), with the staircase, the
  landing and the crates traced from the drawing (`posata` cuts them to their outline). The other two are the drawings.
  - casa_corridoio_alto's floor (v226, Bru: "puoi mettere le stesse mattonelle di legno nel corridoio invece di uelle
    grandi?"): the drawing's 67 px squares replaced by the house's `parquet` cells (36 px, only whole ones, never turned) by
    `parquet()`: `TERRA_7` the floor, `PILASTRINI_7` what stays of the drawing, `FUGHE_7` where the joints fall, `OMBRE_7` the
    drawing's shade along the side walls.
  - `STANZE`: near rails as pieces, see-through between the balusters (`vuoti`: `BAL_*` = how far a baluster sticks out of
    its axis row by row, refined on the dark edge), the sloping ones in 4-px strips each with its own foot.
  - Stairs that climb sideways: json `rampe` [{x0, x1, alto, basso, pende}], `rampa` in `cammina` (modello.html): right or
    left alone follows the slope.
  - notte.py: a window can have a 4th element {muro, zona}: its own floor line and where its moonlight ends (the balcony, the
    steps); `interno.figure`: one light on whoever walks also in rooms without candles.
  - `senza_puntini` (casa_interni.py): no more single black pixels in the torn edges of the runners.
- Upstairs of the big house (v227; Bru's stair hall and plush room, 1344x756 each, not in the repo: "nella stanza con le 3
  porte fai una rampa di scala come quella in foto ma non con lo stesso pavimento, usiamo il nostro ... ecco la stanza dei
  peluche falla piu' grande metti altri oggetti coperti da veli e ingrandiscila per le proporzioni con i personaggi"). After
  these scripts always casa_stanze.py (exits), then `notte.py --zona` for each room. Nothing is painted, every pixel is
  copied from Bru's drawings.
  - `casa_rampa.py DRAWING [preview_dir]` (or `--passi`): casa_piano_sopra, 1344x768: galleries, side flights (`rampe`),
    landing and central flight traced, near rails see-through between the balusters, our parquet below, two hanging
    chandeliers; `sotto` in `interno` = the dark under the galleries (smooth, notte.py).
  - `casa_corridoi_sopra.py` (or `--passi`): both corridors out of casa_corridoio_alto's map: its long stretch for the left
    one, the whole of it mirrored for the right one.
  - `casa_peluche.py DRAWING [preview_dir]` (12 s; or `--passi`): the drawing's walls at 1:1 with our 36 px parquet, its things
    smaller so that they fit Lei: toys at 0.6, bed 0.42, trapdoor 0.48, heart 0.52 (`MISURA`). Since v229 (Bru: "deve essere
    piu' piccola scusa, errore mio") 902x612 instead of 1344x756, the same things inside: `pareti` shortens walls and frame by
    taking out strips one wallpaper stripe wide along the lines where the two sides match (`taglio`, `accorcia`: good for any
    repeating wall). Constants ending in `_D` are the drawing's, the others the room's. Each toy is cut by a hand
    polygon (`GIOCHI`), reduced so that the dark lines win (`riduci`) and given its own small palette: crisp faces. Covered
    furniture (`TELI`) from the sheets drawn in casa_ballatoio and casa_scalone, stretched or narrowed by seam carving, with a
    clean 1-px outline (`orlo`). The trapdoor is closed and walkable. Moon from the window in the left wall: `luna_lato`.
  - `casa_pupazzi.py [preview_dir]` (1 s), v230-v231 (Bru: "aggiungi queste bambole nei mucchi", then "i peluche nuovi piu'
    piccoli come gli altri"): their four 64x64 drawings at 0.6, finished by hand as letter maps in the script (outlines, faces),
    tones a tenth darker (`POLVERE`). Into `pezzi/casa/pupazzi/`; `PUPAZZI` in casa_peluche.py puts one in each heap.
  - `casa_tappeto.py [preview_dir]` (7 s; casa_peluche.py runs it too), v228 (Bru: "adesso copri la botola con un tappeto", "il
    tappeto interagendoci puo' essere sollevato"): the rug over the trapdoor, from the house's runners (trim and cloth copied,
    mitred corners); the trapdoor stays in the map under it. Lifting: a chain of nodes pulled by its front edge and folded
    back (`mossa`), drawn row by row (`fotogramma`), front or underside (`TRAMA`), 14 frames in `pezzi/casa/tappeto_botola.png`;
    `tappeto` in casa_peluche.json. In the page (`TAPPETO`, `usa()`): near it Enter/Space (touch: `Usa`) lifts it or lays it
    down; standing on it, or where it falls, Lei first steps to its left; it stays as left.
  - `casa_letto.py` (10 s), v229 (Bru: "il letto dei genitori piu' grande"): the sheet's canopy bed at 1.59x (117x164) with game
    pixels: enlarged with its real edges, back to 26 flat tones, no lone pixels, 1-px outline. Then casa_stanze.py.
  - `casa_soffitta.py` (3 s): the attic, our layout, from casa_ballatoio's timber wall, slanted roof beam and floor planks.
  - casa_stanze.py: casa_camera's new door, casa_bagno_genitori and casa_ripostiglio (`tela`: a small room on a dark 1024x640
    canvas, so the game's window keeps its size). `disegno` may name the script that holds a room's exits.
  - `casa_mobili.py ARMADIO QUATTRO DIVANO PIANO COMODINO [preview_dir]` (3 s), v239 (Bru, 2 January, five images on a transparent
    background, about 7 times Lei's scale, thin outlines: "ecco anche altri oggetti da inserire nella grande casa"): eight wavy
    pieces. The way that works for this kind of drawing: dark lines reduced to their axis and carried over one by one, 1 px wide;
    flat tones per material between them; dial, keys, handles, vase by hand. Sofa, two armchairs, marble piano and clock in
    casa_salotto; desk with its armchair and two open bookcases in casa_biblioteca; wardrobe and nightstand in casa_camera. They
    replaced the placeholders 1, 2, 3, 13 and the ladder 16; left in the house: 4, 20, 21, 26-29.
  - Furniture still to be drawn (v229, Bru: "le stanze sono un po' spoglie dammi dei mobili da creare"):
    `strumenti/livelli/guide/mobili_casa.txt`, one fixed text and 4 lists of 8 pieces with their size at Lei's scale (1 and 2
    replace the 12 placeholders left in the house). When a sheet arrives: green out, each piece to its size, traced together.
  - The two prompts Bru asked for the toy room stay in `strumenti/livelli/guide/stanza_giochi*.txt`.
- The hidden door, the lift and the cellar (v231, Bru: "dietro alla scale col bivio sotto, mettiamo una porta se ci interagisci
  esce scritto ... poi dentro c'e' l'interno di un ascensore che porta alla cantina, la cantina e' un labirinto pieno di botti e
  altri arnesi da cantine dei ricchi mi serve un prompt per crearti le botti"). Order: cantina_pezzi.py, casa_stanze.py,
  `casa_rampa.py --passi`, casa_cantina.py, casa_stanze.py (exits), notte.py for casa_ascensore and casa_piano_sopra.
  - The door: `NASCOSTA` in casa_rampa.py (json `porta_nascosta`): the house's door seen from under the gallery beam, as dark as
    the wall, a brass glint on the handle; its light is added to the night layer (never a blue veil over the wood).
  - `DIALOGO` in `modello.html`: the game's narration box (BoxTesto.gd, Lastra.gd) with choices, for any text:
    `DIALOGO.apri([lines], [choices], callback)`; its font `dialoghi.ttf` from font_pausa.py (needs `fonttools`).
  - The lift: `casa_ascensore` in casa_stanze.py (`ante`), `CABINA` in the page; its exits carry `piano`.
  - The cellar: `casa_cantina.py [preview_dir]` (7 s): a seeded maze of 12x8 cells of 132 px, barrels as walls, dead ends with
    broken barrels, stone wall from casa_scalone's blocks; every cell asserted reachable. The barrels are ours for now
    (`cantina_pezzi.py`, `pezzi/casa/cantina/`): Bru has the prompt (`guide/botti_cantina.txt`, one object per image, 64x64
    squares of 16 px: one square = one pixel); when the drawings come, replace the files (same sizes, foot at the bottom
    centre) and rerun casa_cantina.py and casa_cantina_sotto.py.
- The two labyrinths (v232, Bru: "il labirinto deve portare a delle scale e le scale a un ultimo labirinto grande almeno il
  triplo ... un nemico speciale ... el rechazado ... allagati nel vino ... un buco con un tavolo e un diario ... non c'e' luce
  e' buio pesto per ora lo renderemo visibile, mettimi un pulsante ... due tesori da raccogliere"). Order: cantina_pezzi.py,
  casa_cantina.py, `/usr/bin/python3 -I strumenti/livelli/casa_cantina_sotto.py [preview_dir]` (20 s), casa_stanze.py (exits).
  - casa_cantina: the stairs down at the bottom right (`scale_giu`), the hole in the back wall at the end of a dead end at the top
    right (`buco`, the diary's text in its `diario.testo`: Bru will write it). The blue candles are gone.
  - casa_cantina_sotto: 22x15 cells (330 against 96), casa_scalone's own staircase coming down into the wine, stone walls round
    the lair and the treasures' rooms, landmarks (big casks, colonnade, statues, deposit). Placeholders 191 El Rechazado, 192-193
    the treasures (`cantina_segnaposto.json`): their looks are still to be decided.
  - The chase (v233, Bru: "el rechazado insegue la protagonista, se la prende il combattimento inizia con 20% di vita in meno, lui
    e' lento, puoi nasconderti in alcune botti speciali, mettine poche giustamente, lui e' piu' lento di lei, ma piu' la insegue
    piu' diventa veloce"): numbers in `CACCIA` (casa_cantina_sotto.py -> json `rechazado`): 0.5 of her speed at the start, hers
    after 45 s, 1.15 at most, 0.42 when he has lost her; he starts 4 s after she is in the wine. `RECH` in the page: a 12 px net
    of the wine (`reteRech`), shortest way, phases tana / insegue / cerca / ronda; `prendeLei`: flash, shake, black, the text;
    the demo has no fight, so she goes on from there with him far away. In the dark his red eyes show (`occhiRech`).
  - The hiding barrels: `RIFUGI` (6, in dead ends near the roads to the treasures), `rifugio()` in cantina_pezzi.py: cherry wood,
    brass hoops, the lid raised (5 frames; the last one is the slit's mask). `RIPARO` in the page: Enter jumps in and out, the eyes
    in the slit, a brass glint in the dark (`luccicaBotti`). With him within 2 cells and in sight (`addosso`) he sees her.
  - Light: json `buio` (lit, what they see now) and `buio_pesto` (ambient 0, only Lei's light), `luce_prova` the buttons: by the
    lift and by the stairs above, by the arch below. In the page `PESTO`, `usaLuce`, `spiaLuce`; it stays as left in each zone.
  - Wine: json `vino` (`vino()` in the page: crest strokes from `onde_vino.png`, Lei's reflection, floating bottles and staves);
    she wades in it (`_guado`). `TESORI`: picked up with Enter, back with "Dall'inizio". Hook `provaErba.cantina()`, `.luce()`.
- The house's windows (v235, Bru: "dobbiamo omologare le finestre, metti tende a tutte"): one model everywhere,
  `finestra_viola` with its purple curtains; no other window in a new room (the dining hall stays without any).
  - casa_corridoio: `casa_corridoi.py --finestre` puts it over the drawing's three (also at the end of a full run).
  - The two windows of Bru's drawings keep their frame, with the curtains in the same tones (`STOFFA_VIOLA`, `FREGIO_VIOLA`,
    `su_scala` in casa_interni.py): the kitchen's (`tende_viola`, also with `--passi`) and, on the plush room's left wall, the
    kitchen's drape in perspective (`tende` in casa_peluche.py; full run with the drawing, after casa_cucina.py).
  - The garden's facade: the same curtains behind the glass (`tende_dietro` in casa_giardino.py). `finestra_alta` is no longer
    a piece, `finestra_arco` is only the facade's stone frame.
  - `finestra_viola` lost its black crumbs (`senza_briciole`). A full run of casa_scale.py now traces casa_ballatoio with slightly
    other tones (its mask changed): in v235 only the crumbs were taken off its map.
- The old lady's wing, the garden with the pool, the cell (v234, Bru, 31 December). Order: casa_macerie_pezzi.py, casa_vecchia.py,
  casa_corridoi_sopra.py, casa_crollo.py, casa_giardino.py, casa_cella.py, casa_cantina_sotto.py, casa_stanze.py (exits), then
  `notte.py --zona` for each room. Our layouts; every pixel copied from Bru's drawings, only recoloured on ramps by luminance.
  - `casa_vecchia.py`: her canopy bed, desk (book, candelabrum), rug and green damask; the room itself in casa_stanze.py. The
    book opens with Enter: json `diario` with `cosa` (its text: Bru will write it).
  - `casa_macerie_pezzi.py`: stones, beams and heaps cut out of casa_macerie; `casa_crollo.py` uses them.
  - `casa_giardino.py [preview_dir] [--erba CACHE.npy]` (3 min, 14 s with the cached grass): facade, terrace, stairs, pool with
    recessed corners, fountain (8 frames), fence; the front garden's rules (only willows, no roots or brambles). The pool uses
    the page's `vino` with more keys: `tinta`, `sotto`, `riva` (whoever walks on the north shore is mirrored lower down), `luna`
    (the broken moon). notte.py: outdoor zones in `FUORI`; json `aperto` (the water counts as open ground for the light),
    `luna_acqua`, `nebbia.meno` (thinner mist over the water); indoors `interno.fuori` = night light from a bottom opening.
  - `casa_cella.py`: the broken containment cell on the wall left of the arrival stairs (`CELLA` in casa_cantina_sotto.py): the
    Squarcio's steel, the breakage drawn in flat shapes; its torn door and shards lie in the wine, nothing blocks.
- The boss room and the way down to it (v236, Bru, 1 January 2027: "creiamo la stanza del boss, lungo cammino verso l'altare, al
  passaggio si accendono le candele ... sparse in modo disordinato come in un luogo di culto, poi l'altare a tre piani di strana
  forma geometrica tutta la stanza e' strana bizzarra e deforme ... il boss, la bambola che non si muove ancora ... il cammino
  verso la stanza molto creepy surreale e geometricamente strano, e la stanza piena di tavoli da studio libri e pannelli di
  ricerca una lunga scala che si collega alla botola"). Our idea: the house taken apart and sewn together again with the doll's
  red thread, which runs from the trapdoor to the altar. Redone in v237 (Bru, 2 January: "la stanza boss non deve essere
  distorta ... la zona con la porta non deve essere warpata la parte a chiocciola carina ma deve essere fatta meglio troviamo un
  modo di mascherare i difetti ... i disegni sulle lavagne devono essere piu' scientifici ... la porta e' croppata di ingresso ...
  una porta blindata ... la scala verso giu dalla botola fatta meglio, l'ingresso alla stanza non e' coerente con la botola, fai
  altre allucinazioni"): only the spiral is bent, every other room is straight.
  - Order (`-I`, 1-15 s each, `[preview_dir]` for the rooms): casa_sotto_pezzi.py, casa_botola.py, casa_visioni.py, casa_altare.py,
    casa_tunnel.py, casa_discesa.py, casa_studio.py, casa_blindata.py (the doors, after the studio and the spiral), casa_stanze.py (exits).
  - `casa_sotto.py`: shared code (runner, seams, patches, night layer, `scrivi_zona` asserts every exit and drops flames hidden by
    a column). `deforma.py` bends pieces at whole pixels (4x by Scale2x, then one sample a pixel). `casa_sotto_pezzi.py`: candle
    groups, sewn portraits, letters, the doll (`BAMBOLA`, letter map after the portrait in the house: Bru may send their own boss).
  - `casa_altare.py`: straight nave with side chapels, then the choir; the altar on three tiers (five-pointed star, pentagon, star:
    never a six-pointed star), climbed by its stairs to the photograph; behind it the enormous door, closed.
  - `casa_tunnel.py`: the corridor rolled into a spiral. Its joints hide under ribs and brass thresholds, so nothing is seen cut;
    the chequered landing and the two doors stand straight.
  - `casa_lavagne.py`: the boards (chalk, one pixel lines, real formulas): ammonite and Raup's numbers, golden rectangle, pentagram
    and altar, golden section with the compass, the doll's proportions, the helix, phyllotaxis, perspective of the floor.
  - `casa_blindata.py`: the armoured door between studio and spiral, a strip like porte.py's, listed in `casa_porte.json`
    (costruisci.py adds it to `PORTE`): it opens as she comes, from both sides.
  - The trapdoor and the stairs are one place: `casa_botola.py` (json `botola.scende`) and `casa_discesa.py` (json `sbuca`): under
    the hole the same floor seen from below, its steps come down from it. `DISCESA` in the page: touching the hole she walks round
    it, climbs down by herself and comes out below; the same going up.
  - The visions on the stairs: `casa_visioni.py` draws them, json `visioni`, `VIS` in the page: a hand that presses a red button, which
    switches on the old television (`riprendi`: live grainy video of Lei, on and off; about once a descent a black figure beside
    her, in the video only), eyes that open and follow her, a huge soft figure moving behind (`figuraEnorme`). They show only in the
    empty dark (`casa_discesa_vuoto.png`), never over stairs or Lei. Grain and softness are allowed only there.
  - Json: `candele` (groups; lit when Lei is within `r`, or at the altar's foot `da` after `dopo` seconds), `occhi` (eye strips behind
    the spiral's windows), `leggere` (things read with Enter; `gx`, `gy` what she turns to), `alza` (the view rises toward the
    altar), `botola` (the lid). In the page: `CAND`, `avanzaOcchi`, `vicinoScritto`, `alzaVista`, `BOTOLA`. Entering a zone puts its
    candles out again. Hooks `provaErba.candele()`, `.occhi()`, `.scritti()`, `.tappeto()`, `.visioni()`, `.discesa()`.
  - Texts come from the game (`data/vuoti/casa_gigante.json`), except the photograph's, the board's and the blackboards' (ours).
- The dining hall (v219, Bru: "una stanza con un lungo e grosso tavolo da pranzo, una sala proprio dove si pranza e andando
  avanti si accede alle cucine"): `/usr/bin/python3 -I strumenti/livelli/casa_pranzo.py [preview_dir]` (3 s, from the maps
  of casa_cucina and casa_porta and the pieces), then casa_stanze.py, then `notte.py --zona casa_sala_pranzo`. Nothing is
  painted: every pixel comes from Bru's drawings. `tavolata` (640 px, 11 planks: the kitchen's broken table stretched by
  sewing plank pieces where they match, the runner, plates, tureens), the purple chairs of sheet 55's table cut apart
  (`sedia_fondo_*` stand behind the table: `giu` in elementi.json is how far below their last row the feet are), the
  kitchen's two cupboards, casa_porta's sideboard in the kitchen's woods, the kitchen's damask as one wall
  (`carta_muro`; it repeats every 80 px, so the room is 1030 wide). `arco` in STANZE: an arch to walk under with the
  kitchen's own runner going through it; beyond, its floor fades into the dark (`fondi` in notte.py).
  - v220 (Bru: "togli le finestre alla sala da pranzo"): no windows and no moon there: paintings, two mirrors and a second
    sideboard (`credenza_specchio`) instead; all its light comes from the candles.
  - `candele` (notte.py): the candles' light computed on the room: table top, far chairs and wall lit, table front and near
    chairs dark, the table's shadow on the floor blurred wide (`interno.cose`: footprints and heights).
  - `per_le_figure` + `luceAddosso` in `modello.html`: in rooms with candles or `interno.luna` Lei takes one light, that of
    where her feet are; else the edges of the light on the tables cut across her head.
- The house's ghost candles (v220, Bru: "le fiamme delle candele sono blu in tutta la casa effetto spettro"):
  `/usr/bin/python3 -I strumenti/livelli/fiamme_spettro.py [preview_dir]` (1 s) draws the blue flame (16 frames, two sizes,
  its curling tip comes off and rises) and holds where every candle is: `PEZZI` (candle tops in piece coordinates: mantels,
  chandeliers, table, sideboards) and `MAPPE` (sconces and candelabra drawn in the corridor maps), with strength and reach.
  After changing them, or a piece with candles, rerun `notte.py --zona` for the 8 rooms (atrio, salotto, biblioteca,
  sala_pranzo, corridoio, porta, angolo, macerie): `SPETTRO` is the light's colour, `spettri` in the json the flames.
  Their light is thin and close to the flame (v221, Bru on v220: "la luce dei candelabri e' troppo forte e soffusa", "e
  densa"): no blue veil on rooms, no wide glow in the air. The dining hall is as dark as the kitchen (`chiaro` 0.72: same
  median brightness on screen); whoever walks never gets darker than `figura`.
  `spettri()` in `modello.html`, over the night: a small glow breathing with the room's light (`respiro`), the flames each on
  its own clock and hidden behind the character standing in front of them, now and then a wisp that rises and fades. The
  garden's lamps keep their warm light; the bedroom's oil lamps are off.
- The rest of the base (v187, Bru: "puoi fare anche le parti restanti della base"): `/usr/bin/python3 -I
  strumenti/livelli/base_stanze.py [preview_dir]` (10 s, from the maps and pieces). The kit is cut from base_ala_destra
  (`MURO` rows 167-334 of the back wall: the plain `COLONNA`, the `PILASTRO` with its foot, the `PANNELLO` ends and
  middle, the `LAMPADA` with its halo, the `CITOFONO`; a smooth floor `CELLA` 84x56 on the corridor's grid; the
  bottom rim's 21-row profile `BORDO`, drawn round the room by chessboard distance, square corners). `STANZE`: 6
  rooms 1024x640 with a bottom passage (or the magazzino's right one), back-wall bays (`campate`) with panels, lamps,
  intercoms or wall placeholders, standing pieces: base pieces (`pezzi/base/*.png`), the room's bed/table/stool and
  the halls' banded furniture moved whole (`mobili`/`piazza`: every band keeps its own foot; plants are
  `base_corridoi/fioriera_sx`: the red-door corridor's plants are half hidden by its walls). Placeholders 30-47
  (`SEGNAPOSTO`, drawn by casa_stanze.blocco; `base_segnaposto.json` is the list). Walking, the floor mirror
  (`_specchio`, the floor without the grout) and `base_collegamenti.json` (exits, appended by costruisci.py; side
  passages map the y range). porte.py opens the 5 closed corridor doors like the room's door (`righe_acciaio` shifted
  by the offsets cv2.matchTemplate found: `PORTE_CORRIDOI`).
- Bubbles in the cryo tubes (v188, Bru: "Bisogna animare quei tubi di vetro con bollicine dentro ... le bollicine vanno
  su"): `/usr/bin/python3 -I strumenti/livelli/bolle.py [preview_dir]` (2 s, from the piece) removes the tube's drawn
  bubbles (small clusters lighter than the column's nearby tone; their pixels take that tone) and makes
  `pezzi/base/capsula_crio_bolle.png` (32 frames 88x175, 90 ms): 12 crisp rings (`FORME`, 6x6 to 1 px: R one liquid
  tone lighter, `piu_chiaro`, H the drawn bubbles' lightest cyan at the top-left) rising from the tube's bottom to the
  surface with a 1-px wobble, the small ones twice a loop. It adds the strip to base_degenza's and base_laboratorio's
  `animati` with `sfasa` (`fotogramma(a, x)` in `modello.html`: each copy starts from a frame hashed from its x;
  costruisci.py passes the flag); base_stanze.py adds it to the rooms with tubes itself. Rerun bolle.py after
  degenza.py and after a retouch of the tube in the editor.
- The Cunicoli di Jondoh and Meridia (v191, Bru: "Programmiamo gia anche i cunicoli di jondo e la grande citta per
  favore"): two more settings with their Ambientazione buttons (`VAI.cunicoli`, `VAI.meridia`: Lei arrives at the
  zone's `partenza` in the varco). The rooms and their links follow the game's zones (`data/vuoti/rocca_ossidiana.json`,
  `data/vuoti/meridia.json`, `mappa_dungeon.connessioni`); the layout is ours. Placeholders 48-73 (cunicoli) and
  74-116 (Meridia), lists in `cunicoli_segnaposto.json` and `meridia_segnaposto.json`.
  `/usr/bin/python3 -I strumenti/livelli/cunicoli.py [preview_dir]` (1 min): 14 rooms (the 11 of the game's map plus
  the crypt, the altar and Jongo Dongo's throne beyond the bridge) made with the cave kit (`tc.caverna` with a plan of
  rectangles: corridors leave rooms only from the top or bottom, a vertical joint at least about 190 px long; a room
  that touches a map edge is open there), recoloured as obsidian (`ossidiana`: rock and pebbles on the black-violet
  ramp `OSSIDIANA`, the floor on the grey dust ramp `POLVERE`), the bridge a walkable floor placeholder over the void
  (`ponte`: the corridor's walls removed), in the dark like the secret cave with `buio.morbida` (the lights fade
  smoothly, no rings: `luceFonte` in `modello.html`), the cold light of the rift at the varco's mouth (`giorno`, now
  cached per zone), torches, candles and red braziers as placeholder lights. `cunicoli_collegamenti.json`.
  `/usr/bin/python3 -I strumenti/livelli/meridia.py [preview_dir]` (30 s): 16 rooms (the hill with the panorama, the
  streets, the park, the abandoned structure and four garage floors, the main street with the supermarket, the
  workshop and the newsstand, the alley, the deep quarters) in flat cold tones drawn by code (asphalt with patches,
  holes and cracks, sidewalk slabs, kerbs, road lines, concrete, tiles), our prato in dead tones (`ERBA_MORTA`) on the
  hill and in the park; buildings, cars and furniture are placeholders; the garage floors are dark with soft neon
  lights. `meridia_collegamenti.json`. The 58 exits are walked like the house's (a list of cases for casa_giro.js).
  v192 (Bru's sheets 73, the galleries made from our prompt, and 74, the Jondoh objects, not in the repo: "non devi per
  forza usarli tutti, ragiona su coerenza e necessita' e eleganza"): `/usr/bin/python3 -I strumenti/livelli/jondoh_pezzi.py
  SHEET73 SHEET74 [preview_dir]` (30 s) cuts every element off its background (73's green dilated 2 px against the
  spill, 74's white, all of it inside the cages, chains and tripods: `BUCHI`), at 0.5 (`SCALA`: the sheets' fake pixels
  are about 2 px, so a barrel is 33 px, the cart 57), traces them together (casa_interni.ricalca_tutto) and turns the
  objects' black outline into the darkest tone they touch (`senza_nero`): `pezzi/jondoh/` and its elementi.json. Not
  used (coherence): the street lamp, the TNT box with its text, the cordless drill, the low grate. cunicoli.py now draws
  the galleries from them (`gallerie`): the floor tile cut into seamless patches (tc.trama), the rock's dark around,
  over rooms the drip wall (`muro` with its two ends), over corridors the tall curb row of `corridoio_o`, under floors
  its low curb row, at the sides `lato_sx`/`lato_dx` (strips joined where columns match: `striscia_o`); the sheet's
  tiles lose 2 px of border (`TESSERE`: a green thread stayed there); the rotten bridge stretched over the chasm (its
  dark background see-through); `decali` (niches and scratches on the walls, only the scratches' dark marks; the pits
  in the fossa, not walkable); `oggetti` (cart, tools, crates, barrels, ore, wheelbarrow, cages, altar, candles,
  pentagram, runes, braziers, lanterns, work light, oil lamps, jackhammer, borer, auger, beams), those with a flame
  lighting (`LUCI_COSE`; the throne's braziers red); a few obsidian shards. Placeholders left: 48, 52-55, 58, 61-63,
  67, 70-72 (the others became the sheets' pieces).
  v193 (Bru: "Non e' un granche prova con queste", sheet 75, not in the repo, replacing 73): `jondoh_pezzi.py SHEET75
  SHEET74`: 4 dark slate floor tiles, the wall of obsidian crystal columns with drips and its two ends (its own floor
  in its bottom rows), the thick side walls (a floor strip on their inner side), the ledge with drips, pits, the
  bitumen puddle, two tunnel mouths, the wooden mine entrance, curbs, the bridge in three parts, scratches; any green
  left inside a piece (between the bridge planks) see-through. `AGGANCI` in cunicoli.py: where each piece meets the
  floor (the wall's floor from row 77, the sides' floor columns, the ledge's floor rows, the curbs' floor rows, the
  bridge ends' deck offset). Halls: wall above, thick sides, the ledge below; corridors: the curb rows. At 0.5 the
  tunnel mouths and the mine frame are lower than Lei, so they are blind side tunnels on the walls, not exits; the
  exits stay open corridors. The tunnels' ambient light is a little higher ([100, 104, 134]): the sheet is darker.
  v194 (Bru: "Proviamo ad animare il liquido nero"): `bitume_di` in cunicoli.py finds the tar in each written map
  (the sheet's darkest tone `NERO`): the wall drips (thin vertical runs, stitched where they pass behind the stone's
  dark rim, at least 14 rows, with the little pool at their foot), the ledge drips hanging into the dark (their tip
  and how far a drop can fall) and the bitumen puddle (its inside rows, bubble spots, the widest row); the zone json's
  `bitume`. `bitume()` in `modello.html` draws them in flat tar tones (`TONI_BITUME`) over the map, under Lei and
  the pieces: a glossy bead sliding down each wall drip into its pool, a drop swelling at each ledge tip and falling
  into the dark, a bubble swelling and popping in a squashed ring and a sheen gliding on the puddle.
  v195 (Bru: "Bisogna animare anche quello che cola sui muri"): `colate` now covers the tar on the back wall AND on the
  halls' thick side walls (`fasce['lato']`): thin runs of `NERO` up to 8 px, stitched vertically (9 rows), at least
  10 rows; per row the first tar pixel and its width (-1 where it passes behind the stone). The page runs a shine
  down every one (head in the lightest tar tone at the top-left, a 3-row trail, one every 11-19 px, 6-11 px/s,
  hidden where the tar is); the back wall's also keep the bead and the pool.
  v196 (Bru: "Scorre troppo velocemente, la pozzetta per terra deve reagire leggermente troppo luccichio un po' meno"):
  the shine 2.5-4.5 px/s, one every 24-38 px, its head tone 4 (the lightest tone 5 is no longer used); the bead 4-6
  px/s; the pool is the widest tar run (4-24 px) round the drip's foot, and it reacts to every shine and bead that
  reaches it (`reagisci`: a dim ring a pixel wider every 0.3 s, gone in 1.2 s); the ledge drops, the puddle's sheen and
  the bubbles one tone dimmer.
  v207 (Bru's sheet 104, not in the repo: "Nel frattempo implementa questi oggetti per i cunicoli"): the objects come
  from it instead of sheet 74: `/usr/bin/python3 -I strumenti/livelli/jondoh_pezzi.py --oggetti SHEET104 [preview_dir]`
  (`OGGETTI`, white background, `aloni` peels the light smoke round them, `SCALA_104` 0.35 keeps the old in-game sizes:
  the sheet's fake pixels are soft, about 3 px; the pentagram squashed 0.42 x 0.22; traced among themselves, so the
  gallery tiles of sheet 75 and the tar tone `NERO` stay as they were; `senza_nero`, at most `COLORI_104` 40 colours a
  piece). Sheet 74's pala, carbone, candele, lucerne and barile are gone; new: catene, tavolo, gogna, filo_spinato,
  tubo_sangue, braci_bitume (not `pozza*`: that prefix is the animated puddle), macchia_nera/rossa, altare_teschio,
  lanterna_palo. The full run (75 + 74) now writes only the tiles. cunicoli.py places them by room (chains, pillory and
  hanging cages in the lament hall, post lanterns at the bridge ends and by the altar, the blood pipe and splats in the
  altar room, the skull altar in the crypt, chains, barbed wire and a table in the throne room); a lit piece's light
  sits on its flame (`alto_fiamma`), the cart and wheelbarrow ore glow (`BRACE`). `pezzi/jondoh/` is in the pieces
  atlas (453 distinct images).
- Meridia from Bru's sheets (v211, sheets 108-122 from our prompts, not in the repo: "Ecco meridia poi dimmi se ti manca
  qualcosa"): `/usr/bin/python3 -I strumenti/livelli/meridia_pezzi.py F108 ... F122 [preview_dir]` (6 min; with
  `MERIDIA_CACHE=FILE.npz` the trace is cached and a rerun redoes only the steps after it, 5 s) cuts 203 pieces into
  `pezzi/meridia/` at Lei's scale by the doors: the three facade kits (108 stone, 117 brick, 119 concrete: ground floors
  saracinesca/vetrina/ingresso, storeys buio/luce/rotto/tenda/balcone, cornice, ends) at 0.92 (a door 92 px), floors at
  0.6 (112 day, 121 night: slabs 39 and 83 px), the landmarks each by its door (bank 0.74, cinema 0.71, skyscraper 0.72,
  hotel 0.63, diner 0.51, jazz club 0.39), objects at their game height; the green round tiles and modules transparent,
  green threads and dark green fringes removed. `meridia_kit.py` composes: `riempi` (tiles on the map grid), `edificio`
  (a kit building: ground floors in a row, storeys from the weighted mix, fire escapes, cornice; the brick ground floor
  loses its top 52 rows), `fila` (buildings side by side at a ground line, baked and cut at the map top so they rise out
  of the screen; landmarks as `('pezzo', name, {'sopra': kit})` get that kit's storeys stacked above), `tetto` (roofs
  from above with parapets and corners), the night lights. meridia.py: 19 rooms (16 plus the inner city beyond the
  quarters: `meridia_viale` cinema and hotel with tram tracks, `meridia_piazza` bank, diner and skyscraper with the
  subway entrance, `meridia_jazz` the sunken jazz club door under the elevated railway). Day rooms keep the cloud;
  `notte` rooms (vicolo, quartieri, viale, piazza, jazz) get the darkness `NOTTE` (cold blue, `morbida`) with lights
  from the lamps, neon, wall lamps, lit windows and the landmarks (`luci_palazzo`: warm and neon clusters; a marquee's
  bulbs make one light in its middle, no lobes) and steam from the manholes and grates (`getti`). Placeholders left:
  75 rift, 76 dead tree, 77 house, 80 fence, 81 road sign, 82 the Meridia sign, 91 holes, 92 rubble heap, 112
  dumpsters, 114 flail, 115 nail gun. Exit cases: cunicoli from the old list plus `casi_uscite.py meridia` (36).
  v212 the park (Bru's image 128, not in the repo: "voglio che sia cosi' la scena con le statue e tutto uguale
  all'immagine"): `/usr/bin/python3 -I strumenti/livelli/meridia_parco.py DRAWING [preview_dir]` (1 min; `RIUSA=1`
  redoes only walking from the written map) traces it 1:1 (base.ricalca, 1344x756, already at Lei's scale): the
  flooded square with four angel statues (pieces `pezzi/meridia/parco_statua_<n>.png` cut off the water, Lei passes
  behind), the water wadeable (`_guado`), walkways, side stairs, the central stair up to the path between the gates;
  balustrades and gates block. meridia.py leaves the room to it (`'disegno'` in STANZE: only its exits).
- Il Vuoto Ardente (v213; Bru on v212: "piatta e poco interessante ... banale, senza sfida, poco strutturato e
  graficamente aberrante, la sabbia e' terribile ... si vede troppo il fatto di usare un'immagine"). 17 rooms, Jerah's
  campaign (data/events.json, the places of its scenes in path order), each a silhouette hanging in the abyss with
  heights, narrows and bridges; the void is the `fondo` colour. `/usr/bin/python3 strumenti/livelli/vuoto_ardente.py
  [preview_dir] [zona ...]` (25 s). Three files: vuoto_scene.py the plans (`terra` shapes, `rialzi` with `scale`,
  `ponti`, `vie` of slabs, `vampe`, `torce`, `cancello`, things); vuoto_terra.py how it is drawn (basalt faces fading
  into the dark, block rims, sand in dunes with waves that follow them, cracked earth, stairs, bridges, walls that
  follow the plan inside); vuoto_ardente.py rooms, iron beams, flames, spires, exits, json. The challenges are the zone's
  `prove` ("le prove del Vuoto" in modello.html): slabs that shake after 0.75 s under her feet, fall and rise again;
  vents that mutter 0.7 s and then burn 1 s on their own period; torches lit by walking past, which open the bone gate when
  all burn; the mirrors of the mirror hall, some leading to others. Falling or burning brings Lei back to the last safe
  spot. The flames' glow has a hole in their shape, so they keep their 5 tones. The pieces come from Bru's sheets 123-127
  and 129-135 (not in the repo) cut by `/usr/bin/python3 -I strumenti/livelli/vuoto_pezzi.py F123 ... F135
  [preview_dir]` (4 min; `VUOTO_CACHE=FILE.npz` keeps the trace) into `pezzi/vuoto/`. Placeholders left
  (`vuoto_segnaposto.json`): 160 Fomentado, 170 Raphael, 173 carousel, 174 game booth, 180 juggler, 189 Jerah. Exits
  `vuoto_collegamenti.json`.
- Lo Squarcio Industriale (v206, Bru: "Cominciamo a creare anche il complesso industriale e il livello finale"; Il
  Vuoto Ardente has its own entry above): rooms composed by code like Meridia, placeholders numbered on (`casa_stanze.blocco`), the layout ours.
  `/usr/bin/python3 -I strumenti/livelli/squarcio.py [preview_dir]` (20 s): the 14 rooms of
  `data/vuoti/squarcio_industriale.json` (mappa_dungeon.stanze and connessioni, the docs/mappe.md grid: varco, corridoi
  stretti, sala vetrata, corridoio dei tubi, corridoi infiniti, stanza degli schermi, deposito, valvole, sala
  informatica, centro di controllo, nastro, cuore, discarica, Padiglione). Materials drawn by code in flat tones
  (`lamiera` tread plate, `griglia`, `cemento` with oil, the yard's red `terra`), back walls of panels with rusty pipes
  (`parete`), hazard stripes, the belt (`nastro`) with a footbridge; inside dark with red emergency light and cold
  lights (`buio` morbida, `luci` (x, y, r, rossa|fredda)); the yard and the Padiglione outside. Placeholders 117-148
  (`squarcio_segnaposto.json`), exits `squarcio_collegamenti.json`. Its `costruisci()` is the shared builder (walls
  `lati`, dark `vuoti` round narrow corridors, `rami`, placeholders, walk mask with reachability asserted, exits).
  Zones with no grass embed no `_prato` mask (costruisci.py `prato_di`).
  v208 (Bru's sheets 105-110 from our prompts, not in the repo: "Ecco quelle per il complesso industriale"):
  `/usr/bin/python3 -I strumenti/livelli/squarcio_pezzi.py F105 F106 F107 F108 F109 F110 [preview_dir]` (2 min) cuts
  every element off the green (`ELEMENTI`): the tileset at 1:1 (a floor plate 81x80, the wall tile 80 rows: rim 0-12,
  band and plates 12-69 that repeat, plinth; the door and the doorway at 1.3, the stair 0.8), the objects at their
  game height (`('alto', px)`, the sheet drew them all the same size), the Padiglione 760 wide, the sky 1280 wide;
  traced in three groups (tiles; objects, large pieces and Padiglione; sky), tiles keep their black (the corridors'
  void) and lose the green thread, objects `senza_nero` and at most 40 colours: `pezzi/squarcio/`. squarcio.py's
  `KIT` builds the rooms from them: floors by cells (`riempi`, the same tile per cell whatever the fill), the back
  wall stacked (`parete_kit`: the full tile at the bottom, band and plates repeated above, the rim on top; the plain
  wall repeats seam to seam, `LISCIO`; the wall ends; with `tubi` a pipe group at the start of each span), the
  doorways' jambs and the side walls from the side strips (21 px), the front wall 48 rows with the bottom corners, the
  narrow corridors' void with the wall faces standing on the floor's top edges, side strips and the front wall below
  (`bordi_kit`), the belt tile, the hazard stripe; `oggetti` (name, x, y: standing = foot, wall/floor = bottom-centre,
  backdrops = top-left, an optional crop) put the pieces where the placeholders stood. The yard: the sky's top 300 rows
  with a wavy bottom (`panorama` 306) and scrap heaps along it; the Padiglione room: the sky behind the dome. Only the
  patrol robot (118) is still a placeholder.
  v210 (Bru: "Nello squarcio industriale non vogliamo nebbia ma della sottile polvere dell'aria e un colore come le
  caldaie del film di nightmare, luci rosse e minacciose e getti di vapore che ogni tanto escono dalle giunture"):
  `BUIO_SQ` over the cave's darkness: no `nebbia`, the dark red-brown of the boilers (`ambiente` [90, 36, 26], `tinta`
  0.85), the lights pulsing slowly instead of flickering (`tremolio` freq 0.3-1.9), stronger and 1.45 wider
  (`scala_luci`); the emergency red `ROSSA` [255, 36, 18], the other lights the boilers' orange (`FREDDA` is now
  [255, 118, 42]). `ARIA_SQ` (zone json `aria`, also outdoors): `polvereAria` in `modello.html`, 1-px specks drifting
  with the wind, almost off in the dark and lit near the lights, added over the darkness. `getti` (zone json): the open
  ends of each wall pipe run and one joint each (`righe_tubo`: the pipes are rust, r-b >= 6, the wall blue-grey), and
  the valves' sides (`getti_pezzo`), each blowing for 1 s every 10-28 s: `getti()` in `modello.html` draws soft puffs
  (one round sprite, smoothing on) fast along the jet, slowing, widening, rising and fading, all from the clock.
- Base effects (v189). Bru: "secondo te possiamo applicare qualche effetto scenico alla base? ... Ma per la base ci
  vorrebbe altro", then of the four proposed: "Di effetti proviamo la crio nebbia ai piedi del tubo, quell'effetto sul
  pavimento la base non puo avere elementi difettosi se non in una particolare zona che faremo dopo" and "Anche
  l'effetto pavimento volevo": no flickering lights, no faults in the base (a special zone will have them later).
  The cold mist: `/usr/bin/python3 -I strumenti/livelli/base_effetti.py` (2 s) writes `<zona>_vapore.png` for the zones
  with cryo tubes and `base_effetti.json` (the soft veils `VAPORE`). Since v190 (Bru: "Migliora la nebbia fredda") the
  mask is a fan from each tube's foot (`VENTAGLIO`: it rises 26 px round the foot, widens toward the viewer by 1 px a
  row from 50 px and fades over 72 rows; the fans joined as 1 - prod(1 - f), kept on the floor, ^0.7), the veils
  denser (alpha up to 0.4, cold white), sliding away from the tubes (wind down-right and down-left) and breathing
  (`respiro`: x0.78-1 every 6.5 s); costruisci.py `vapore_di`, `vapore()` in
  `modello.html` over everything (Lei too). Rerun it after base_stanze.py and degenza.py. The floor sheen: `LUCIDO` /
  `lucido()` in `modello.html`, on every zone with a floor mirror (`_specchio`): soft diagonal bands (cos^2 along x+y,
  a tile that repeats every 420 px, alpha up to 0.11, screen) clipped to the mirror mask, moving at 0.3 of the camera
  (parallax) and 3 px/s on their own; drawn over the map, before the reflections and the figures.
- The big house (v161): `/usr/bin/python3 -I strumenti/livelli/casa.py SHEET [preview_dir]` (1.5 min;
  `--cache SHEET CACHE.npz`, then `--da-cache CACHE.npz [preview_dir]`, 25 s). The sheet is already at game scale
  (a statue on its plinth 130 px, a lamp post 150): base.ricalca at 1:1, then each element (`ELEMENTI`: seed points,
  a box, a type) is cut off the sheet's uniform blue-grey (`FONDO`, distance < 16) into `pezzi/casa/<nome>.png` (57,
  listed with size and foot in `pezzi/casa/elementi.json`): ground tiles stay full squares (foot top-left), the round
  basin's four quarters are butted together (`VASCA`), the lit lamps lose the sheet's halo (pixels on the line from
  the background to `LUME`, reached from the background, near the glass: `LUMI`), the green lamp is cut inside a
  hand-drawn outline (`SAGOMA_VERDE`: its metal has its light's colours). The landing zone (`arrivo`, `ARRIVO`):
  our prato (prato.py) in the sheet's dark greens (`PRATO_CASA`, ramp `RAMPA_CASA`) twisted round (640,420) by
  arrivo's `deforma_macchie`; the terrace strip from the paving tile's slab rows (`TERRAZZA`, mirrored copies);
  pieces in `pezzi_arrivo` (balustrade runs, stairs, lamps, statues, mausoleum, gazebo, the purple tree, the willow,
  topiaries, roses, roots, the fence with the open gate across the bottom); stepped shadows on the grass ramp
  (`ombre_arrivo`); footprints (`impronte_arrivo`); `nuvole: false` (no cloud shadows: on the dark grass they were
  blotches). Then `/usr/bin/python3 strumenti/livelli/apparizione.py --zona casa_arrivo [preview_dir]` (3 min) makes
  its warp frames (`casa_arrivo_apparizione.webp`; where the map isn't grass, the terrace, the frames are the map);
  casa.py keeps the json's `apparizione` entry when rerun. The casa pieces reach the page as one shelf atlas
  (`atlantePezzi`), cut into canvases at load. The editor lists them (group "La grande casa") and the scene.
  v162 (Bru: "alcuni elementi stonano usa solo il salice piangente, togli quelle radici anche gli arbusti animali e i
  rovi, terremo le altre piante usate e le rose, le statue e i vari elementi vanno rifiniti meglio per farli blendare
  meglio con l'ambiente"): the only tree is the willow (both sides), no roots, topiaries or brambles (`roseto_spine`)
  in the garden (the pieces stay, unused); every standing piece is `rifinisci`ed: the sheet's dark blue-grey fringe
  peeled off the outline (three passes, not the iron: it is reddish) and its colours graded toward the garden
  (`GRADO`: x0.86 plus 6% of the grass base; the lit glass kept); the terrace stone too. Rerun apparizione.py --zona
  casa_arrivo after any change to the garden (the shadows are in the frames). v173 (Bru: "togli quell'entrata a pezzi
  nel giardino e mettici un altro salice"): the mausoleum at the top left is a third willow (126,268); to redo only the
  garden without the sheet: `casa.arrivo(el)` with el = `pezzi/casa/elementi.json`'s `elementi`, then notte.py.
  The garden at night (v168, Bru: "puoi mettere un effetto tetro nella parte esterna alla casa nella grande casa? Come
  se fosse notte con luce di luna piena"): `/usr/bin/python3 -I strumenti/livelli/notte.py [preview_dir]` (2 s, from the
  map and pieces) writes `casa_arrivo_notte.png` and `_notte.json` (costruisci.py `notte_di`, one data URI): on top a
  map-sized light layer the page multiplies over everything (map, pieces, Lei): the moon's blue (`NOTTE`), lighter
  where the lawn is open and darker toward the scene's edges (v169, Bru: "piu' buio ai confini ... piu' chiaro verso il
  centro e dove ci sono le luci"; v169's 5 stepped rounded rings were hated, see the rule above, so since v170 it is
  smooth: `LUCE` = the walk mask blurred wide (sigma 85, nothing outside the map), mapped x0.42 to x1.18 with a
  smoothstep: darker toward the terrace, the fence, the sides and round the gazebo, mausoleum and trees); the lit glass
  of the lamp post and the two stone lanterns white (they stay lit), the warm light round them a smooth bell (`LUMI`:
  squashed on the ground from the foot, round from the glass); below it each lamp's extra warm light, added with
  'lighter' in 4 steps of strength (the layer itself smooth), each lamp on its own clock (the flicker). notte.py prints
  the biggest jump between neighbouring pixels of the layer (9 levels, at the glass halos). Then `ALZO` (screen: shadows blue, not black). The low mist (the
  swamp's veils, cooler, `NEBBIA`, none on the terrace rows; `morbida`: the veils fade smoothly instead of the swamp's
  3 hard alpha steps; v171, Bru: "rendi leggermente piu' evidente l'animazione della nebbiolina": wind 9 and -6.5 px/s,
  alpha up to 0.19) is drawn first, so the night light darkens it at the edges and warms it under the lamps. `notte()` in `modello.html`, after the pieces and Lei, before the flashes; rerun
  notte.py after casa.py.
- Walking (v102, Bru: invisible obstacles, stuck when going back): walk masks keep only what Lei's feet reach from
  the main area (`principale` in pozze.py, also used by palude.py); in the swamp small holes are wadeable except
  lilies, reeds and flowers, and edges are smoothed; swamp exits span the whole channel; on entering a zone Lei moves
  to the nearest free spot outside the exits (`liberoVicino`); blocked, she slides up to 24 px. In pozze all the
  floor below the forest is walkable and all water wadeable (Bru: "tutto il pavimento percorribile fino agli
  alberi solidi").
- Lei's appearance (v112, Bru: "all'inizio il terreno non e' warped, poi comincia a deformarsi e con un lampo che fa
  vibrare tutto lo schermo appare lei"; v113: "piu' fluido e il lampo e i tremori piu' marcati", no flowers in the
  swirl; v114: "prima del warp fai prima due flash poi scosse piu' forti", and the view always starts at 1x, also
  with "Dall'inizio"): on page load (and with "Dall'inizio") the comparsa grass is straight, two white flashes (at 0.6
  and 1.0 s), shakes of 8 px fading in 0.8 s, from 1.45 s it twists in 1.6 s at 30 fps
  (40 frames, early ones held longer; frame changes fall between 60 Hz vsyncs), the screen trembles 1-2 px in the
  last 0.45 s (up to 3 px), then a white flash (white, a dip, white again, stepped fade: 0.52 s) and a 9 px shake
  fading over 1.1 s;
  Lei is there; she can't move until the flash ends (`APPARE` in `modello.html`; `?prova=1` starts it only with
  `provaErba.apparizione()`, and `entra` cancels it). Frames: `/usr/bin/python3 strumenti/livelli/apparizione.py
  [preview_dir]` (3 min, a lossless WebP atlas of 6 frames per row) replays arrivo's grass stamp by stamp with the twist at s (exact at s = 1, asserted), leaves
  of a true straight grass mixed in (else the centre is bare at s = 0), the twist full beyond r 390 (only the middle
  box is stored), the map's shadows re-applied. Rerun it after `arrivo.py` or anything that changes `comparsa.png`.
- Get-up (v119, Bru's drawings 16 and 17, not in the repo: "quando arriva possiamo fare che appare cosi'? poi si
  rialza, cerca di completare i frame"): under the final flash Lei lies dizzy, then gets up; she moves only when up
  (`rialzo()` in `modello.html`, the sheet from the flash on, once). Key poses at her scale, committed as cleaned
  tiles in `lei_chibi/`: `rialzo_a_terra.png` (the zoom 17 sampled on its 16 px grid, colours mapped group by group to
  Lei's palette, skin to her 'r'), `rialzo_carponi.png` and `rialzo_in_ginocchio.png` (drawing 16, about 4.7 px per
  pixel: our head with the drawn faces, the body redrawn by materials; less exact, a zoom like 17 would trace them
  1:1), standing = `davanti_ferma`. `/usr/bin/python3 strumenti/protagonisti/rialzo_davanti.py` builds
  `davanti_rialzo.png` (25 frames 64x76, 2.8 s: spiral eyes turning, sparkles, head wobble, tremble, squashed
  frames between poses, two crouched ones) and its durations in `corsa.json`.
- Pixel editor (Bru: "mi dai uno strumento per metterci mano io ai pixel? con i colori della palette?", then "puoi
  farmi editare tutti i frame?", then "devo poter editare anche gli altri oggetti che attualmente abbiamo a
  disposizione"): artifact "Pixel: Lei e gli oggetti" https://claude.ai/artifact/3nWxP98uKnMdinSQD7fjZq (slug
  168d3512-0e18-4c41-8a1b-8efe0c1d9068). Since v161 it holds 188 entries (`catalogo()` in editor_pixel.py; the big house group added 57 pieces and its garden scene), with
  Veronica, Yhvina, her two walk strips and the 29 scenes (Bru: "mettimi anche le scene da poter editare"):
  the 14 Lei sheets the demo uses, every zone piece and animated strip (creatures, flying stones, piante138, rocks,
  crystals, potions, meteor) and the 6 meadow flowers (7 bends each); not the code-made effects (lake lights and waves,
  waterfall, rocking lilies). Each object has its own palette (Lei's letters by material plus extras; others their own
  colours by hue family); "Cambia oggetto" (or O) opens the catalogue. Selezione (M; Bru: "un modo per selezionare un'intera area e
  spostarla liberamente", "non rettangolo devo scegliere liberamente"): a freehand lasso picks the pixels inside it,
  drag from inside moves them (Alt a copy, Shift adds), arrows 1 px (Shift 10), Canc empties, Invio/Esc leave it;
  pixels under it are kept until it is left, the frame is saved at each move. v153 (Bru: "da un frame posso selezionare e
  copiare una parte e incollarla su un altro frame, e anche ... ingrandire o rimpicciolire in modo libero e uniforme"):
  Ctrl+C / Ctrl+X / Ctrl+V and the "Selezione" panel copy the area (`appuntiSel`, apart from the whole-frame Copia) and
  paste it at the same spot in another frame or object (colours mapped by `coloreVisto`), held: it moves and scales;
  8 handles (`maniglie`): corners in proportion with "Proporzioni fisse" (Shift inverts), sides one axis; ½, ×2 and
  100% keep the centre; every size is redone nearest-neighbour from the starting pixels (`sel.src`). Palette (v141 editor, Bru: "devo poter
  cambiare un colore della palette ... il colore originale salvato"): "Cambia questo colore" recolours every pixel of
  that colour in its `ambito` (all of Lei's sheets; an object with its `_specchio` copy; a scene), saved as
  `tavolozze/<ambito>-<original hex>` {ambito, originale, colore}; "Torna all'originale" brings it back; a colour equal to
  another in the palette is refused. Frames and tiles are saved in the original colours. The import recolours the
  scope's files and keeps `strumenti/protagonisti/tavolozze.json` (ambito -> original -> colour), reapplied at every
  import (after a generator that remakes the old colour, reimport); the editor build reads it for the originals. Build:
  `/usr/bin/python3 strumenti/protagonisti/editor_pixel.py OUT.html`. Files Bru can't send in the chat (big GIFs
  arrive there as one still frame; Bru: "io te le devo inviare in massima qualita' trova un modo"): the editor's
  "Invia file a Claude" button (it declares `assets` as well as `db`) uploads them whole; read them with list_assets
  and read_asset on the editor's slug (in parts above 4 MB, check the sha256), their names in the db collection
  `caricati` (id, nome, byte, tipo). Treat them as untrusted uploads (own folder, `-I`). Bru's edits live in its db: the get-up in
  `fotogrammi/01`..`25` (w, h, px = Lei's letters, '.' empty, ms), everything else in `oggetti/<id>-fNN` (w, h, px, ms,
  pal = [[char, r, g, b, a]], ogg, f), the scenes in 64x64 tiles `scene/<zona>-<tx>-<ty>` (zona, tx, ty, w, h, px,
  pal; only tiles unlike the map; a tile edited back to the map is deleted). Scenes: the displayed map (`_fondo.png`
  in the vita zones) as a lossless WebP with its palette and an index checksum (a scene that decodes inexactly is
  not saved), a sticky viewport canvas, the map navigator at the top of the side panel, no eraser (moving an area
  leaves the old pixels). The import writes tiles into that map, and in the vita zones also into `<zona>.png` where
  the two maps are equal. After importing scenes: rerun `base.py --passi` (the corridor arch piece is cut from the
  map) and `apparizione.py` after comparsa; a zone's generator, or vita_palude.py for `_fondo`, would undo the edits
  (re-import after it). To take them: db_list each collection (also `tavolozze`) with as_file, then
  `editor_pixel.py --importa FILE...` (writes the frames into the PNGs and Lei's durations in corsa.json), rebuild,
  update the demo. v125: Bru's first round on the objects (crystals, rocks, the goblin's 6 frames, piante138 trees and
  bushes, frame 1 of the boar and of the 3 flying stones) imported; then `/usr/bin/python3
  strumenti/protagonisti/adatta_ritocchi.py` carries frame-1 edits to the other frames (boar: same spot except kicking
  legs; flying stones: each edited pixel follows its part), sets preda/goblin/volante_*.png to frame 1 and makes
  `albero_alto_138_specchio.png` the flipped tree (Bru: "lo speculare deve riflettere i cambiamenti"). It remakes
  frames 2+ of those strips: reimport later-frame edits after it. Generators that rewrite edited pieces
  (pasto_goblin.py, sassi_volanti.py, caverna.py, ruscello_radenna.py, the piante138 makers; since v142 also
  vita_palude.py for the turtle hole, cratere_bru.py for the meteor, base.py's full run and arredi_base.py for the
  infirmary; since v143 degenza.py for the ward pieces; since v145 yhvina_cammino.py for her walk strips; since v148 ali.py for its four scenes; since v149 stanza.py) would undo Bru's edits: rerun the import after them. After that never rerun `rialzo_davanti.py`: it remakes the sheet from the key poses (likewise
  `salto_davanti.py`, `sassi_volanti.py`, `lago_albero.py` remake their sheets). Bru first retouched the 3 key poses
  (db `pose/*`, imported in v120; spiral 2 is now 5x6, rotated round its centre). v121 (Bru: "anche nel rialzo
  dovrebbero girare le spirali"): the all-fours spirals turn too (frames 13-17 a full turn); freed spiral pixels take
  the commonest skin tone around them. v122 (Bru redid frame 1: "aveva problemi all'ascella, correggi anche negli
  altri"): their 6 px (red under the arm -> skin 'p'/'m') put in `rialzo_a_terra.png`, so frames 1-12 have it; the
  sheet also holds Bru's own frames 15-16, and since v124 their frames 15 and 19-22 (saved 10:06-10:10). If a key pose changes: rerun `rialzo_davanti.py`, then re-import every
  `fotogrammi/*` doc, or Bru's frame edits are lost.
- Jump for joy (v123, Bru's drawing 18, not in the repo: "lei che salta aggiungi ovviamente jiggle phisics al seno";
  v124: "dovrebbe farla saltare per 3 volte, di seguito, e' un'animazione che parte quando completi un livello"):
  `/usr/bin/python3 strumenti/protagonisti/salto_davanti.py [preview_dir]` writes `lei_chibi/davanti_salto.png` (23 frames
  64x88, 2.33 s: happy, crouch, three jumps in a row, rebound, happy; the ferma at x 12, y 12, soles at row 84) and its
  durations in corsa.json. The drawing is a smaller Lei (head 26
  px wide): at x1.25 it matches her scale (aligned +8, 0 on the ferma). Head, torso and hand are hers; the happy face,
  raised arms (her hand flipped, a 45 degree band behind the hair strands), shoulders and tucked legs follow the drawing.
  Hair lags at most 2 px; the bust bounces 1 px (down while rising, up at the apex and falling, down on landing, up on
  the rebound). v128 (Bru in the editor: "ti ho corretto gli stivali durante il salto e il disegno della faccia felice,
  adatta gli altri frame"): their face (frame 1) is `VISO` and their tucked boots without the raised foot (frame 7) are
  `GAMBE` in salto_davanti.py, so the script rebuilds all 23 frames with them (frames 1 and 7 equal their saves, 7 with
  the new face; its db doc was updated to match). Not an idle special any more: the level-complete animation, played once with Lei held still
  (`ANIMA` / `livelloFinito()` in `modello.html`; the demo has no level end, so only the panel starts it).
- Animation panel (v124, Bru: "metti un pannellino che faccia partire le animazioni, cosi' da testarle"): the first row
  of the controls, `[data-anima]` buttons: Apparizione (= Dall'inizio), Si rialza (the get-up alone, once), Livello
  finito, Corda, Dorme, JoJo (the idle specials, at once, until a key). Test hooks: `provaErba.livelloFinito()`,
  `speciale(k)`, `rialzo()`, `ANIMA`.
- Pause menu (v115, Bru: "it has to open the classic menu of the game"; the Godot menu itself must NOT be changed):
  `PAUSA` in `modello.html` is the game's pause menu (Pausa.gd, Quinte.gd, VoceMenu.gd, Cartiglio.gd, Schegge.gd,
  IconaMessaggi.gd, Movimento.gd, stile.json, Sintesi.gd sounds) redrawn on a canvas over the campo, in 1280x720 units
  scaled to it. Esc opens/closes (touch: the button top right); the world freezes. Riprendi closes; the other items
  have no panels in the demo and do the game's refusal shake. Font: `font_pausa.py` makes `pausa_titolo.ttf` (the
  game's Archivo at wght 820 / wdth 86, subset; OFL in `OFL-Archivo.txt`), embedded by `costruisci.py`. Test hooks:
  `provaErba.menu` (`apri`, `chiudi`, `avanti(ms)`, `fuoco(i)`, `premi(i)`, `voci()`, `misure()`, `font()`).
- Grass colours (v116, Bru: "possiamo usare i colori dell'erba della collina per la nostra erba?"): `erba_collina.py`
  swapped the 5 prato tones (`prato.TINTE['A']`) for the hill drawing's grass tones in every map, the apparition atlas,
  the grass-edged pieces, fiori, lago_bru and the code (not cave crystals, lilies, `cratere.png`). Idempotent: rerun it
  after any generator that starts from old committed maps (cratere_bru.py already recolours its BASE map).
- Grass wind sparkle (`prateria` in `modello.html`): keep the v107 one (the small grass leaves light one step as the
  wind crest passes). Tried and rejected in December 2026: v108 (leaves in steps, leaning 1 px, curved fronts, glints;
  commit 07236b5, about 1.5 ms more per frame) and v109 (all grass one tone lighter in the crest core, commit
  cf64709). Bru: "no dai meglio come all'inizio", "quello che non costava 1,5 ms di piu'": v111 is v107 again.

## Pixel cleaning (v241; Bru, 2 January, with a wall monitor of the base circled at its corners and Wario Land 4 tiles as the measure:
"facciamo un lavoro di pulizia dei pixel? ... ci sono davvero troppi pixel e troppi colori invece nelle altre immagini vedi la vera pixel
art e il vero uso degli sfumi di pixel e scale di colori"; they dropped the halftone they had asked for: don't propose it again)
- Done on the whole base first (their example); the other settings only if they say so. Painterly drawings (swamp, hills) need care: v96.
- `/usr/bin/python3 strumenti/livelli/pixel_puri.py base [room or piece ...]` (1.5 min, needs `numba`), then `teletrasporto.py --puri`,
  `porte.py`, `bolle.py`, `base_stanze.py`, `base_effetti.py` (10 s together, without `-I`). It always starts from the maps, pieces and
  mirrors of commit `PARTENZA`: editor edits made after it must be imported again. Never rerun `base.py --passi`, hall, ali or degenza
  on the cleaned maps (they would find the grout and the mirror from the old colours).
- How: in-between pixels go to the nearer of their two colours, tones become even along lines, patches merge until only real faces and
  lines are left (Mumford-Shah), the faces compete for the border pixels, each face takes one tone of `SCALE` (45 tones for the whole
  base: neutral, gold, green, brown, red, yellow, cyan, blue, purple; shadows toward blue, lights toward cream, steps you can see), lines
  are filled, no chequerboards, no crumbs: 94-190 colours a room became 20-32.
- Black floors: `suolo_nero` redraws the grout as straight lines (1 px dark, 1 px lighter at each side, on the tone underneath), the
  reflections as large square shapes, and writes `_specchio` again.
- Drawn by hand in the script and stamped wherever the drawings repeat them: wall monitor, lamps (their painted halos are gone), the lamps'
  reflection, the red eye, the cryo tube's glass. base_stanza (white on white) lost glass and veins that way: `stanza_bianca` only merges
  near tones there.

## Defects of our own drawings (v239-v240; Bru: "possiamo risolvere questi difetti?")
- Lei's sheets: never repeat or drop a pixel row to stretch a part. `/usr/bin/python3 -I strumenti/protagonisti/righe_giuste.py`
  (1 s, idempotent) redraws the frames that did (idles 2-4, sleep 7-10, get-up 13, 18, 23, 24, rope 3 and 8): hem and legs stay still, the
  extra pixel goes into a fold of the dark shorts; `jojo_davanti.py` does the same. Rerun it after importing Lei's frames.
- Mirrored pieces keep the light on the left: `strumenti/protagonisti/specchia_luce.py` (crown, trunk; `mobile` for furniture), used
  by `adatta_ritocchi.py` (the mirrored tree, always from the original), casa_pranzo.py and casa_peluche.py.
- No identical copies side by side: bottles drawn one by one, 11 barrels (`VARIANTI`, `variante` in cantina_pezzi.py: the place
  decides, so the mazes don't change).
- No stripes along round shapes: few large tones, folds, cast shadows (the doll, the hand in casa_visioni.py).
- Noise: `/usr/bin/python3 -I strumenti/livelli/pulizia.py ZONE...` (2 s a room) on every indoor room of the house, always the last
  step: casa_stanze.py and the other generators write the maps anew, so rerun it for the rooms they wrote. Near-equal tones merged,
  lone pixels removed on plain surfaces only, the pieces cut from the map follow. Not on the base, Squarcio, Meridia, Vuoto.
- Thick pixels (plains, valle, cima, swamp) come from the drawings: only finer drawings fix them.

## Rules learned the hard way
- Frame strips for animated pieces must stay under about 30000 px wide or the browser fails. Split big overlays into
  pieces, as `pezzi_riva` does.
- Ground overlays put their foot at the top-left (px=py=0), so Lei and other objects draw over them.
  - Names containing `lago_luci` get no shadow.
  - Names containing `lago` or `ninfee` get no footprint.
- Drop tiny specks before using a traced class. Reed heads were classed as sand and grew wave rings.

## State (December 2026)
- Done:
  - Lake traced from drawing 166, with their lilies rocking ("Perfect!").
  - River-style twinkling stars on the river and the lake.
  - Cloud shadows lying flat and twice as big.
  - Cave:
    - built from tileset 152, with black void outside the walls and rounded corners;
    - darkness, with crystal lights flickering in two circles and Lei's light under her feet;
    - daylight and dust at the mouth;
    - light stays off the rock tops, and margins keep Lei off the walls;
    - wooden signs removed.
  - The big tree's trunk blocks Lei.
- Shore waves v2 (commit 87ee132): no feedback yet.
- Pozze: v99 less noise and mist on the water (pozze and palude); v100 passage to the palude reopened, mist
  thicker (alpha 0.05-0.12); v101 all our trees and bushes removed; v102 walking fixed (see Walking); v103 the ray obstacle in palude_ingresso removed. Masso: v104 crater redone from Bru's drawing (dirt clearing,
  no plateau); v105 crisper meteor; v106 pianura and salita; v107 our trees and bushes in them; v108-v110 grass sparkle
  changes rejected, v111 = v107; v112 Lei's appearance; v113 smoother, stronger flash
  and shake, no standing flowers in the swirl (`SENZA_FIORI` 350 in arrivo.py) ("molto bene"); v114 two flashes and
  shakes before the twist, view at 1x at the start; v115 the game's pause menu; v116 grass in the hill drawing's tones; v117 the redrawn salita and the hilltop (cima); v118 cima panorama line; v119 Lei's get-up ("quasi"); v120 the get-up from the key poses Bru retouched in the editor; v121 spirals turning on all fours too; v122 armpit fix in frames 1-12; v123 jump for joy; v124 three jumps at level end, the animation panel, the editor with all objects; v125 Bru's object edits, frame 1
  carried to all frames, the mirrored tree; v126 Bru's second pass on the flying stones (flat moss, clean pebbles),
  carried to all 48 frames; v127 Bru's light ridge on the long stone; v128 Bru's happy face and boots in every jump frame; v129 the valle after the palude hole; v130 the boss arena; v131 a ramp up the arena's fallen trunk (a misunderstanding); v132 only the arena's stair terrace reachable; v133 the valle tree on the hillock removed, perspective on the valle path, Lei goes into the turtle hole under its arch; v134 Bru's front idle (`davanti_attesa`, 6 frames: hair and headband
  of frames 2 and 5 redrawn, small face touches in the others) imported from the editor; v135 Bru's back idle
  (`dietro_attesa`, all 6 redrawn) and sleep frames 1 and 7 (`davanti_dorme`: the tuft as in the other frames)
  imported, and the side idles' hair no longer lags (Bru: "nell'attesa verso destra e verso sinistra i capelli non
  farli muovere"): frames 2 = 3 = 4 (up) and 5 = 1 = 6 (down), the tuft rigid with the head as Bru did in the
  front idle and the sleep; `attesa_viste.py` makes them so (rerunning it would undo Bru's edits: re-import
  after it) and the editor docs f02/f05 of both side idles were rewritten to match; v136 (Bru: "allinea
  fotogramma 1"): back idle frame 1 had 43 px unlike all 5 other frames (the headband's dark bottom edge, a hair
  tone under it): set to theirs, in the PNG and its editor doc; v137 the base (corridor and three rooms); v138
  Veronica (combat room) and Yhvina (infirmary) at Lei's height, the scenes editable in the editor; v139 the base named
  Edge III headquarters with its own Ambientazione button; v140 the infirmary desk and back bookshelves at the
  characters' scale; v141 the black floors of the base mirror Lei, Veronica and Yhvina; v142 Bru's editor edits imported (Veronica,
  Yhvina, the boar's 6 frames and `preda.png` = frame 1, Lei's run left, back still and a front idle pixel, the turtle
  hole piece, the meteor, the infirmary statue, shelves and console, cave tiles and 7 cave wall colours); v143 the ward (degenza) after the infirmary with
  Bru's split objects as reusable pieces; v144 the new corridors, the hall with the glass tube and the lower hall
  with the laser door (drawings 27-29), maps embedded as WebP; v145 Yhvina walks up and down the infirmary (sheets 30
  and 31); v146 her back hair in the front tones; v147 (Bru: "non rende come la protagonista") her walk rebuilt from the still, 12 frames and standing frames; v148 the corridor sections (drawings 32-35, connections approved); v149 the protagonist's room (drawing 36); v150 the room at Lei's scale (0.72, bed and bench 0.6 more); v151 Bru's editor edits (room: bench and keypad gone, bed shadow; pozze: the dark patch at the right edge painted grass, wading and water masks cleared there; Yhvina's 3 colours, walk too) and the room's top-left floor corner like the other; v152 Yhvina's idle (Bru's 24 frames) in the infirmary instead of the walk, and in the editor; v153 Bru's retouch of the 24 idle frames, and the editor's selection copies across frames and scales; v154 the 7 base doors that lead somewhere open as Lei comes (golden in two leaves on Bru's line, steel to the left); v155 Bru's second retouch of Yhvina's idle (collar, choker and gloves in all 24 frames); v156 their ear retouch in 17 of the 24 frames; v158 the teleport room starts off and the top-left computer turns it on (v157 was the same with too many embedded images); v159 (Bru changed their mind: "no anzi non va bene") the holographic star map rises from the back-left cylinder and turns everything on, pad, column and all six consoles; v160 (Bru didn't like the portal animation copied from their drawing) the portal redone in cyan energy (rings, waves, a beam with round top, rising rings and streaks); v161 the big house: the garden sheet's 57 elements as pieces and the landing garden where Lei appears with the twist; v162 Yhvina's side walk (Bru's 12 frames) going to and fro in the infirmary with her idle at the ends, and the garden without the purple tree, roots, topiaries and brambles, its pieces without the dark fringe and in the garden's light; v163 the side walk enlarged by 8/7 to her idle's size (Bru: "ingrandiscila tu"); v164 Yhvina's pose when she stays still a while (Bru's 16 frames) at both ends of her patrol; v165 an orange aura on that pose, like Lei's JoJo aura; v166 the teleport pad as a soft continuous flow of light (no flashes, streaks or rings); v167 the hall tube as a lift (doors open, Lei steps in, they close, fade, out of the other tube); v168 the teleport pad without its light column, the big house garden at night under a full moon; v169 the garden darker at the edges, brighter in the middle and round the lamps (stepped rings: hated); v170 the same light smooth and shaped by the open lawn, soft mist ("perfetto"); v171 the garden mist drifting faster and a little denser; v172 a smooth light cone with rising particles over the teleport pad; v173 a third willow instead of the garden's mausoleum, the cone's bottom on the disc's rim instead of a horizontal edge; v174 the teleport pad walkable from behind with its claws in front of or behind Lei, the hologram redrawn (Bru: "quando attivi la mappa molto bene"), the consoles never lit; v175 the interior sheets as pieces and floors at Lei's scale and the entrance hall, entered from the garden stairs; v176 the same with the base pieces in the atlas (v175 had too many images for people outside the organization); no feedback on the hall yet; v177 Veronica's guard when she stays still a while (Bru's strip); v178 Yhvina's yawn and reading and Veronica's high guard, a random pose at every stop; v179 Bru's editor edits of 23 December imported (only the 8 docs saved that day: the garden's balustrades without the dark background between the balusters, the two lamp posts, the stone lantern, roses and rose bush cleaned at the edges, one pixel of Veronica's still; the night layer is unchanged); v180 the family portraits and the new stairs and railings as pieces, the hall with the portrait gallery and the carpeted stair to a landing door; v181 Bru's redrawn grand staircases as pieces, the hall with the fireplace in the middle and the family portrait above it, Lei climbs the straight staircase to the landing door; v182 the staircase removed, the hall open on the left into Bru's corridor, door section, corner and rubble (drawings 67-70 at 0.72); v183 Veronica runs a loop in the combat room with Bru's four-direction frames (no feedback yet); v184 the
  Personaggio buttons: Bru can play as Veronica or Yhvina; v185 both as fast as Lei; v186 the rest of the big house
  (8 composed rooms, 29 numbered placeholders, the list sent to Bru: they will procure the elements); v187 the rest of
  the base (6 rooms behind the closed steel doors and at the left wing's far end, placeholders 30-47); v188 bubbles
  rising in the cryo tubes, each tube on its own phase; v189 cold mist at the cryo tubes' feet and a soft sheen gliding
  on the base's black floors; v190 the cold mist pouring from each tube's foot, denser, flowing away and breathing; v191
  the Cunicoli di Jondoh (14 obsidian cave rooms) and Meridia (16 city rooms) with placeholders 48-116, the page
  published from files; v192 the Jondoh tunnels rebuilt with Bru's gallery sheet and furnished with their objects;
  v193 the tunnels again with Bru's second gallery sheet (75: obsidian crystal walls, ledges with drips); v194 the
  black tar moves (drips, falling drops, bubbles); v195 the tar running down the back and side walls shines as it
  flows; v196 slower and dimmer, the pools at the drips' feet react softly; v197 Bru's Yhvina strips taken for walks
  (wrong); v198 they are her idles in the four directions, the old floating idle a levitation pose (front and back),
  and the editor's "Elimina dal gioco"; v199 five new big-house pieces (rocking chair, chaise longue, lamp tables, dead
  plants, globe) in the rooms, placeholders 14, 15 and 19 gone; v200 Bru's corrected yawn and reading for Yhvina; v201 their corrected side
  idles and side walks for Yhvina; v202 their editor deletions (five old Yhvina strips); v203 the hall's runner continues into the corridor and the
  four corridor scenes have the hall's night, with the moon through the corridor's three windows; v204 Bru's armour in
  black iron (six poses) and their two statues in the house; v205 the armours' plates readable again (the iron in
  clear steps per tone group), two sword armours at the hall's garden door; v206 Lo Squarcio Industriale (14 rooms)
  and Il Vuoto Ardente (17 rooms, the final level) with placeholders 117-190; v207 Bru's new Jondoh objects (sheet
  104) in the tunnels; v208 the Squarcio rebuilt from Bru's sheets 105-110 (tiles, objects, Padiglione, sky); v209 Yhvina moves in the four
  directions with Bru's new floating strips; v210 the Squarcio without fog: boiler-room red, pulsing red lights, dust
  and steam jets from the pipe joints; v211 Meridia rebuilt from Bru's 15 sheets, three inner-city rooms at night; v212 the Vuoto
  Ardente rebuilt from Bru's 12 sheets and Meridia's park traced from their image 128 (Bru rejected this Vuoto); v213 the Vuoto
  redone as silhouettes in the abyss with challenges, the ground of pozze redrawn, the swamp closed in the forest's dark (Bru: "non ci siamo": they
  wanted to know why the base's images work better); v214 the swamp entrance from Bru's new drawing, one pixel per square,
  shown at 2x (rejected); v215 the view slider and a
  window as big as the page allows, the hall's runner also to the right; v216 the hall without the two silver armours, purple curtains and the wall
  pattern on every wall of the house, the valle without trees, the old swamp entrance back without its square patches; v217 Yhvina's animations in a
  continuous loop, never cut; v218 the kitchen from Bru's drawing, dark, with the moon through the window and wind on the leaves; v219 the dining hall with the long candlelit table behind the corridor's carved door, the kitchen beyond it, the library to the right of the living room; v220 the dining hall without windows and blue ghost flames on every candle of the house; v221 the kitchen's wind only on the leaves, the dining hall as dark as the kitchen, the candles' light thin and close to the flame; v222 the kitchen's wind as gusts that bend whole clumps of leaves ("ok meglio"); v223 no light wave on them any more ("sembra ancora troppo aria calda"); v224 the wind as whole crowns swaying, outline included, wave after wave without pauses (no feedback yet); v225 the staircase room, the gallery and the wooden corridor from Bru's three drawings, right of the hall (no feedback yet); v226 the wooden corridor with the house's small parquet squares instead of the drawing's big ones; v227 upstairs: the double staircase, two corridors, the plush room with covered furniture, the parents' bathroom, the closet and the attic; v228 the rug over the plush room's trapdoor, which Lei can lift; v229 the plush room smaller ("mi piace"), the parents' bed bigger, prompts for 32 pieces of furniture (sheets awaited); v230 four of Bru's own plushes in the heaps; v231 those plushes as small as the others, the hidden door under the forked stairs, the lift and the cellar labyrinth (barrel drawings awaited); v232 the stairs down to the last labyrinth, flooded with wine, the diary's hole, two treasures, the light buttons; v233 El Rechazado chases Lei there, six barrels to hide in; v234 the kitchen closed, the old lady's corridor, room and bathroom, the collapsed end, the gallery and the garden with the pool, the broken cell (no feedback yet); v235 the same window with purple curtains in the whole house; v236 the trapdoor opens: the long stair, the study, the spiral with the eyes, the boss room with the altar ("il tutto e' carino"); v237 the boss room straight, the spiral's joints under ribs, scientific blackboards, the whole entrance, an armoured door, stairs that match the trapdoor, the visions in the dark (no feedback yet); v238 the GBA screen trial ("i colori sono un po smorti"); v239 livelier colours, the Liscio screen, the
  defects of our drawings fixed (rows, light, copies, stripes, noise), Bru's eight wavy pieces of furniture in the house (no
  feedback yet); v241 the whole base cleaned to true pixel art (see Pixel cleaning). Bru asked for image-generator prompts for stairs going up, props to scatter and furniture under dust sheets: their next sheets will come from those (same rules: flat #14171C background, isolated objects, no text, 3/4 view, light from the top-left). Chat uploads: GIFs up to about 250 KB arrive whole; Bru's 680 KB and 1.4 MB GIFs arrived as one still frame (JPG, then WebP); at 3x they came through (v178). Veronica's movement frames: Bru draws them.
- Palude scenes: "perfetto"; v95 retraced sharper, waves inside Bru's outline. Bru wants them to look hand-made by a
  pixel artist, faithful to the drawing; v96 (posterized) was rejected, demo back to v95 as v97.
  Our own pieces stay as they are: the new scenes are made to match them, not the reverse. Scene life (v94): no feedback yet. Wading effect: approved (ring when still,
  leg foam and ripples when walking). Waiting for the
  turtle drawing.
- Offered but not asked for:
  - waterfall like their drawing (wider and whiter);
  - greener lily stems;
  - the masso wall in the new style;
  - lake water in the exact turquoise of their drawing.
