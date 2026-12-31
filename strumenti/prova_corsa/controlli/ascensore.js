// la porta nascosta sotto la scala (casa_piano_sopra), la cabina dell'ascensore e la cantina: chiusa non si passa, Invio fa
// la domanda, Esc e No la lasciano chiusa, Yes la apre; la cabina scende e risale da sola, i pulsanti la richiamano; nella
// cantina ogni vicolo cieco si raggiunge a piedi. Con una cartella: i fotogrammi (zoom 1).
// uso: node ascensore.js pagina [cartella]        attesi: tutti ok, tutto ok, errori []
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
  const el = await p.$('#campo');
  let tutto = true, n = 0;
  const st = () => p.evaluate(() => { const g = window.provaErba, d = g.dialogo(); return { zona: g.zona(), x: Math.round(g.lei.x), y: Math.round(g.lei.y),
    verso: g.lei.verso, porta: g.nascosta(), d: { on: d.on, scritte: d.scritte, lettere: d.lettere, fuoco: d.fuoco }, cab: [g.CABINA.fase, g.CABINA.piano, +g.CABINA.s.toFixed(2)],
    pausa: g.menu.aperta(), testo: document.getElementById('stato').textContent }; });
  const metti = (z, x, y, d) => p.evaluate(([z, x, y, d]) => { const g = window.provaErba; g.entra(z, x, y, d); g.pausa(true); g.avanti(17); }, [z, x, y, d]);
  const passa = async (ms, foto, ogni = 100) => {
    for (let k = 0; k < Math.round(ms / ogni); k++) {
      await p.evaluate((o) => window.provaErba.avanti(o), ogni);
      if (foto && cartella) await el.screenshot({ path: `${cartella}/${foto}_${String(n++).padStart(3, '0')}.png` });
    }
  };
  const ok = (v, nome, s) => { tutto = tutto && v; console.log(v ? 'ok ' : 'NO ', nome, v ? '' : JSON.stringify(s)); };
  let s;
  await metti('casa_piano_sopra', 300, 420, [0, -1]); await p.keyboard.press('Enter'); await passa(200);
  s = await st(); ok(!s.d.on && !s.porta.vicino, 'lontano non fa niente', s);
  await metti('casa_piano_sopra', 474, 366, [0, -1]); await passa(200, 'a');
  s = await st(); ok(s.porta.vicino && /guarda nel buio/.test(s.testo), 'vicino: il suggerimento', s);
  await p.keyboard.down('ArrowUp'); await passa(700); await p.keyboard.up('ArrowUp');
  s = await st(); ok(s.zona === 'casa_piano_sopra' && s.y > 326 && s.y < 336, 'chiusa: non si passa', s);
  await p.keyboard.press('Enter'); await passa(600, 'b', 200);
  s = await st(); ok(s.d.on && s.d.scritte > 5 && s.d.scritte < s.d.lettere, 'Invio: il testo si scrive', s);
  await p.keyboard.down('ArrowLeft'); await passa(300); await p.keyboard.up('ArrowLeft');
  let q = await st(); ok(q.x === s.x && q.y === s.y, 'mentre legge Lei sta ferma', q);
  await passa(2600); s = await st(); ok(s.d.scritte === s.d.lettere, 'il testo e\' intero', s);
  await passa(400, 'c', 200);
  await p.keyboard.press('ArrowDown'); await passa(100, 'c');
  s = await st(); ok(s.d.fuoco === 1, 'freccia: No', s);
  await p.keyboard.press('Enter'); await passa(400);
  s = await st(); ok(!s.d.on && !s.porta.aperta && !s.porta.apre, 'No: resta chiusa', s);
  await p.keyboard.press('Space'); await passa(100); await p.keyboard.press('Escape'); await passa(400);
  s = await st(); ok(s.d.on && s.d.scritte === s.d.lettere && !s.pausa, 'Esc completa il testo, la pausa non si apre', s);
  await p.keyboard.press('Escape'); await passa(400);
  s = await st(); ok(!s.d.on && !s.porta.aperta && !s.pausa, 'Esc: No', s);
  await p.keyboard.press('Enter'); await passa(100); await p.keyboard.press('Enter'); await passa(300); await p.keyboard.press('Enter'); await passa(150);
  await passa(800, 'd');
  s = await st(); ok(s.porta.aperta && s.zona === 'casa_piano_sopra', 'Yes: si apre', s);
  await p.keyboard.down('ArrowUp'); await passa(700); await p.keyboard.up('ArrowUp'); await passa(400, 'e');
  s = await st(); ok(s.zona === 'casa_ascensore' && s.cab[0], 'dentro la cabina', s);
  const viaggio = async (piano, foto) => {
    let k = 0; const visti = new Set();
    for (; k < 60; k++) { await passa(200, k % 2 ? null : foto, 200); s = await st(); visti.add(s.cab[0]); if (!s.cab[0]) break; }
    ok(k < 60 && s.cab[1] === piano && s.x === 512 && s.y === 382 && ['gira', 'chiude', 'corsa', 'ferma', 'apre'].every((f) => visti.has(f)), 'il viaggio fino a ' + (piano ? 'la cantina' : 'su') + ' (' + (k * 0.2).toFixed(1) + ' s)', s);
  };
  await viaggio(1, 'f');
  await p.keyboard.down('ArrowDown'); await passa(1300); await p.keyboard.up('ArrowDown'); await passa(500, 'g');
  s = await st(); ok(s.zona === 'casa_cantina', 'fuori: la cantina', s);
  // la cantina: dove si arriva a piedi, casella per casella
  const c = await p.evaluate(() => {
    const g = window.provaErba, Z = g.zone().casa_cantina, w = Z.limiti[2] >> 2, h = Z.limiti[3] >> 2, v = new Uint8Array(w * h);
    const f = [(g.lei.y >> 2) * w + (g.lei.x >> 2)]; v[f[0]] = 1;
    while (f.length) { const i = f.pop(), X = i % w, Y = (i / w) | 0;
      for (const [a, d] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = X + a, y = Y + d, j = y * w + x;
        if (x < 0 || y < 0 || x >= w || y >= h || v[j] || !g.libero(x * 4 + 2, y * 4 + 2)) continue; v[j] = 1; f.push(j); } }
    const male = [];
    for (let j = 0; j < 8; j++) for (let i = 0; i < 12; i++) {
      let n = 0;
      for (let y = 158 + j * 132 + 14; y < 158 + (j + 1) * 132 - 10; y += 4) for (let x = 54 + i * 132 + 26; x < 54 + (i + 1) * 132 - 26; x += 4) if (v[(y >> 2) * w + (x >> 2)]) n++;
      if (n < 60) male.push([i, j, n]);
    }
    return male; });
  ok(c.length === 0, 'la cantina: tutte le 96 caselle si raggiungono', c);
  await p.keyboard.down('ArrowUp'); await passa(900); await p.keyboard.up('ArrowUp'); await passa(300);
  s = await st(); ok(s.zona === 'casa_ascensore' && s.cab[1] === 1, 'di nuovo in cabina', s);
  await viaggio(0);
  await metti('casa_ascensore', 550, 336, [0, -1]);
  s = await st(); ok(/scendi in cantina/.test(s.testo), 'i pulsanti: il suggerimento', s);
  await p.keyboard.press('Enter'); await passa(200); await viaggio(1);
  await metti('casa_ascensore', 550, 336, [0, -1]); s = await st(); ok(/torna su/.test(s.testo), 'i pulsanti: torna su', s);
  await p.keyboard.press('Enter'); await passa(200); await viaggio(0);
  await p.keyboard.down('ArrowDown'); await passa(1300); await p.keyboard.up('ArrowDown'); await passa(400);
  s = await st(); ok(s.zona === 'casa_piano_sopra' && s.x === 474 && s.y >= 350 && s.porta.aperta, 'fuori: la sala con la rampa, porta aperta', s);
  console.log(tutto ? 'tutto ok' : 'NON VA', 'errori', JSON.stringify(err));
  await b.close();
})();
