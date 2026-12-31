// il tappeto sulla botola (la stanza dei peluche): vicino, Invio o Spazio lo solleva e lo stende; lontano non fa niente; se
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
  const metti = (x, y, d) => p.evaluate(([x, y, d]) => { const g = window.provaErba; g.entra('casa_peluche', x, y, d); g.pausa(true); g.guarda([1090, 560]); g.avanti(17); }, [x, y, d]);
  const passa = async (ms, foto) => {
    for (let k = 0; k < Math.round(ms / 55); k++) {
      await p.evaluate(() => window.provaErba.avanti(55));
      if (foto && cartella) await el.screenshot({ path: `${cartella}/${foto}_${String(n++).padStart(3, '0')}.png` });
    }
  };
  const ok = (v, nome, s) => { tutto = tutto && v; console.log(v ? 'ok ' : 'NO ', nome, JSON.stringify(s)); };
  let s;
  await metti(900, 560, [1, 0]); await p.keyboard.press('Enter'); await passa(300);
  s = await st(); ok(!s.su && !s.fase && !s.vicino && s.k === 0, 'lontano non fa niente', s);
  await metti(1066, 646, [0, -1]);
  s = await st(); ok(s.vicino && !s.su, 'di fianco: vicino', s);
  await p.keyboard.press('Enter'); await passa(110, 'su');
  s = await st(); ok(s.fase === 'muove' && s.verso === 'destra', 'Invio: si solleva, Lei girata verso il tappeto', s);
  await p.keyboard.down('ArrowRight'); await passa(330, 'su');
  s = await st(); ok(s.x === 1066, 'mentre si muove Lei sta ferma', s);
  await p.keyboard.up('ArrowRight'); await passa(550, 'su');
  s = await st(); ok(s.su && s.k === 1 && !s.fase && s.x === 1066, 'sollevato', s);
  await p.keyboard.press('Space'); await passa(990, 'giu');
  s = await st(); ok(!s.su && s.k === 0 && !s.fase, 'Spazio: di nuovo steso', s);
  await metti(1160, 630, [0, -1]); await p.keyboard.press('Enter'); await passa(110, 'sopra');
  s = await st(); ok(s.fase === 'scosta' && s.k === 0, 'Lei sopra: prima si sposta', s);
  await passa(1500, 'sopra');
  s = await st(); ok(s.su && s.x === 1071 && s.verso === 'destra', 'poi si solleva', s);
  await metti(1160, 545, [0, 1]); s = await st();
  ok(s.su, 'uscita e rientrata: resta sollevato', s);
  await metti(1160, 560, [0, 1]); await p.keyboard.press('Enter'); await passa(1700, 'ricade');
  s = await st(); ok(!s.su && s.k === 0 && s.x === 1071, 'Lei dove ricade: si sposta e lo stende', s);
  await metti(1224, 640, [0, -1]); await p.keyboard.press('Enter'); await passa(110, 'destra');
  s = await st(); ok(s.fase === 'muove' && s.verso === 'sinistra', 'da destra', s);
  await passa(880, 'destra');
  s = await st(); ok(s.su && !s.fase, 'da destra: sollevato', s);
  const libero = await p.evaluate(() => { const g = window.provaErba; let n = 0; for (let y = 520; y < 684; y += 8) for (let x = 1078; x < 1220; x += 8) if (!g.libero(x, y)) n++; return n; });
  ok(libero === 0, 'ci si cammina sopra dappertutto', libero);
  console.log(tutto ? 'tutto ok' : 'NON VA', 'errori', JSON.stringify(err));
  await b.close();
})();
