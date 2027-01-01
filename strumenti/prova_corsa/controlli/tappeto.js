// il tappeto sulla botola (la stanza dei peluche): vicino, Invio o Spazio lo solleva, poi apre la botola, poi chiude e stende; lontano non fa niente; se
// Lei ci sta sopra, o dove ricade, prima si sposta; resta come lo si lascia. Con una cartella: i fotogrammi (zoom 1).
const { chromium } = require('playwright');
(async () => {
  const [pagina, cartella] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1400, height: 1000 } });
  const err = []; p.on('pageerror', (e) => err.push(String(e)));
  p.on('console', (m) => { if (m.type() === 'error' && !/fonts/.test(m.text())) err.push(m.text()); });
  await p.goto('file://' + pagina + '?prova=1');
  await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.click('[data-z="1"]'); await p.click('#campo');
  const el = await p.$('#tela');
  let tutto = true, n = 0;
  const st = () => p.evaluate(() => { const g = window.provaErba; return Object.assign(g.tappeto(), { x: Math.round(g.lei.x), y: Math.round(g.lei.y),
    verso: g.lei.verso, corre: g.lei.corre, testo: document.getElementById('stato').textContent }); });
  const metti = (x, y, d) => p.evaluate(([x, y, d]) => { const g = window.provaErba; g.entra('casa_peluche', x, y, d); g.pausa(true); g.guarda([648, 416]); g.avanti(17); }, [x, y, d]);
  const passa = async (ms, foto) => {
    for (let k = 0; k < Math.round(ms / 55); k++) {
      await p.evaluate(() => window.provaErba.avanti(55));
      if (foto && cartella) await el.screenshot({ path: `${cartella}/${foto}_${String(n++).padStart(3, '0')}.png` });
    }
  };
  const ok = (v, nome, s) => { tutto = tutto && v; console.log(v ? 'ok ' : 'NO ', nome, JSON.stringify(s)); };
  let s;
  await metti(500, 440, [1, 0]); await p.keyboard.press('Enter'); await passa(300);
  s = await st(); ok(!s.su && !s.fase && !s.vicino && s.k === 0, 'lontano non fa niente', s);
  await metti(624, 502, [0, -1]);
  s = await st(); ok(s.vicino && !s.su, 'di fianco: vicino', s);
  await p.keyboard.press('Enter'); await passa(110, 'su');
  s = await st(); ok(s.fase === 'muove' && s.verso === 'destra', 'Invio: si solleva, Lei girata verso il tappeto', s);
  await p.keyboard.down('ArrowRight'); await passa(330, 'su');
  s = await st(); ok(s.x === 624, 'mentre si muove Lei sta ferma', s);
  await p.keyboard.up('ArrowRight'); await passa(550, 'su');
  s = await st(); ok(s.su && s.k === 1 && !s.fase && s.x === 624, 'sollevato', s);
  await p.keyboard.press('Space'); await passa(1300, 'apre');
  s = await st(); ok(s.su && s.botola === 1 && !s.fase && s.x === 603, 'Spazio: la botola si apre, Lei si scosta da dove cade l\'anta', s);
  await p.keyboard.press('Space'); await passa(1700, 'giu');
  s = await st(); ok(!s.su && s.k === 0 && s.botola === 0 && !s.fase && s.x === 603, 'Spazio: la botola si chiude e il tappeto torna steso', s);
  await metti(718, 486, [0, -1]); await p.keyboard.press('Enter'); await passa(110, 'sopra');
  s = await st(); ok(s.fase === 'scosta' && s.k === 0, 'Lei sopra: prima si sposta', s);
  await passa(1500, 'sopra');
  s = await st(); ok(s.su && s.x === 629 && s.verso === 'destra', 'poi si solleva', s);
  await metti(718, 401, [0, 1]); s = await st();
  ok(s.su && s.botola === 0, 'uscita e rientrata: resta sollevato', s);
  await metti(718, 526, [0, 1]); await p.keyboard.press('Enter'); await passa(1700, 'sopra_apre');
  s = await st(); ok(s.su && s.botola === 1 && s.y === 541 && s.verso === 'su', 'Lei sulla botola: si sposta davanti e si apre', s);
  await metti(782, 496, [0, -1]); await p.keyboard.press('Enter'); await passa(110, 'destra');
  s = await st(); ok(s.fase === 'chiude' && s.verso === 'sinistra', 'da destra: si chiude', s);
  await passa(1600, 'destra');
  s = await st(); ok(!s.su && s.botola === 0 && !s.fase && s.x === 782, 'da destra: steso', s);
  const libero = await p.evaluate(() => { const g = window.provaErba; let n = 0; for (let y = 376; y < 540; y += 8) for (let x = 636; x < 778; x += 8) if (!g.libero(x, y)) n++; return n; });
  ok(libero === 0, 'ci si cammina sopra dappertutto', libero);
  console.log(tutto ? 'tutto ok' : 'NON VA', 'errori', JSON.stringify(err));
  await b.close();
})();
