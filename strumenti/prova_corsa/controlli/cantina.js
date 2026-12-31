// i due labirinti della cantina (casa_cantina, casa_cantina_sotto): il pulsante della luce, il diario nel buco, le scale giu'
// e su coi tasti, i due tesori, "Dall'inizio" che rimette tutto; ogni casella dei due labirinti si raggiunge a piedi. Con
// una cartella: i fotogrammi (zoom 1).
// uso: node cantina.js pagina [cartella]        attesi: tutti ok, tutto ok, errori []
const { chromium } = require('playwright');
(async () => {
  const [pagina, cartella] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1400, height: 1000 } });
  const err = []; p.on('pageerror', (e) => err.push(String(e)));
  p.on('console', (m) => { if (m.type() === 'error' && !/fonts/.test(m.text())) err.push(m.text()); });
  await p.goto('file://' + pagina + '?prova=1');
  await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.evaluate(() => window.provaErba.rechazado(false));       // lui sta fermo: ha il suo controllo (rechazado.js)
  await p.click('[data-z="1"]'); await p.click('#campo');
  const el = await p.$('#campo');
  let tutto = true, n = 0;
  const st = () => p.evaluate(() => { const g = window.provaErba, d = g.dialogo(); return { zona: g.zona(), x: Math.round(g.lei.x), y: Math.round(g.lei.y),
    c: g.cantina(), d: d.on, testo: document.getElementById('stato').textContent }; });
  const metti = (z, x, y, d) => p.evaluate(([z, x, y, d]) => { const g = window.provaErba; g.entra(z, x, y, d); g.pausa(true); g.avanti(17); }, [z, x, y, d]);
  const passa = async (ms, foto, ogni = 100) => {
    for (let k = 0; k < Math.round(ms / ogni); k++) {
      await p.evaluate((o) => window.provaErba.avanti(o), ogni);
      if (foto && cartella) await el.screenshot({ path: `${cartella}/${foto}_${String(n++).padStart(3, '0')}.png` });
    }
  };
  const tieni = async (tasto, ms, foto) => { await p.keyboard.down(tasto); await passa(ms, foto); await p.keyboard.up(tasto); await passa(100); };
  const invio = async (ms) => { await p.keyboard.press('Enter'); await passa(ms); };
  const chiudi = async () => { for (let k = 0; k < 4 && (await st()).d; k++) await invio(300); return st(); };
  const ok = (v, nome, s) => { tutto = tutto && v; console.log(v ? 'ok ' : 'NO ', nome, v ? '' : JSON.stringify(s)); };
  const giro = (zona) => p.evaluate((zona) => {                    // a piedi, casella per casella
    const g = window.provaErba, Z = g.zone()[zona], w = Z.limiti[2] >> 2, h = Z.limiti[3] >> 2, v = new Uint8Array(w * h), P = 132;
    const NX = (Z.limiti[2] - 108) / P, NY = zona === 'casa_cantina' ? 8 : 15, M = Z.limiti[3] - 54 - NY * P;
    const f = [(g.lei.y >> 2) * w + (g.lei.x >> 2)]; v[f[0]] = 1;
    while (f.length) { const i = f.pop(), X = i % w, Y = (i / w) | 0;
      for (const [a, d] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = X + a, y = Y + d, j = y * w + x;
        if (x < 0 || y < 0 || x >= w || y >= h || v[j] || !g.libero(x * 4 + 2, y * 4 + 2)) continue; v[j] = 1; f.push(j); } }
    const male = [];
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
      let n = 0;
      for (let y = M + j * P + 14; y < M + (j + 1) * P - 10; y += 4) for (let x = 54 + i * P + 26; x < 54 + (i + 1) * P - 26; x += 4) if (v[(y >> 2) * w + (x >> 2)]) n++;
      if (n < 30) male.push([i, j, n]);
    }
    return [NX * NY, male]; }, zona);
  let s, q;
  // ---- il primo labirinto
  await metti('casa_cantina', 290, 196, [0, -1]); await passa(100);
  s = await st(); ok(s.c.luce && !s.c.buio && /spegni la luce/.test(s.testo), 'accanto all\'ascensore: il pulsante, luce accesa', s);
  await invio(500); await passa(100, 'buio');
  s = await st(); ok(s.c.buio && s.c.k === 1 && /accendi la luce/.test(s.testo), 'Invio: buio pesto', s);
  await invio(500); s = await st(); ok(!s.c.buio && s.c.k === 0, 'Invio: di nuovo la luce', s);
  q = await giro('casa_cantina'); ok(!q[1].length, 'il primo labirinto: tutte le ' + q[0] + ' caselle a piedi', q);
  await metti('casa_cantina', 1428, 178, [0, -1]); await passa(100, 'diario');
  s = await st(); ok(s.c.diario && /leggi il diario/.test(s.testo), 'nel buco: il diario', s);
  await invio(1500); await passa(100, 'diario'); s = await st(); ok(s.d, 'Invio: il testo', s);
  s = await chiudi(); ok(!s.d, 'Invio: si chiude', s);
  await metti('casa_cantina', 1602, 1100, [-1, 0]); await tieni('ArrowLeft', 900, 'giu');
  await passa(700); s = await st(); ok(s.zona === 'casa_cantina_sotto' && Math.abs(s.x - 1702) < 12, 'le scale: giu\' tenendo sinistra', s);
  // ---- il labirinto allagato
  ok(s.c.luce && s.c.restano === 2, 'all\'arrivo: il pulsante e due tesori', s);
  await tieni('ArrowLeft', 2600, 'scendi'); s = await st(); ok(s.x < 1440 && s.y > 262, 'giu\' dallo scalone fin nel vino tenendo sinistra', s);
  await tieni('ArrowRight', 2600); s = await st(); ok(s.x > 1650 && s.y < 280, 'e di nuovo su tenendo destra', s);
  q = await giro('casa_cantina_sotto'); ok(!q[1].length, 'il labirinto allagato: tutte le ' + q[0] + ' caselle a piedi', q);
  await metti('casa_cantina_sotto', 1730, 220, [0, -1]); await passa(100, 'buio2');
  s = await st(); ok(s.c.luce && !s.c.buio, 'il suo pulsante, luce accesa', s);
  await invio(500); await passa(100, 'buio2'); s = await st(); ok(s.c.buio && s.c.k === 1, 'Invio: buio pesto', s);
  const T = await p.evaluate(() => window.provaErba.zone().casa_cantina_sotto.tesori.map((t) => [t.x + t.w / 2, t.zona]));
  for (const [i, [x, z]] of T.entries()) {
    await metti('casa_cantina_sotto', x + 4, z[3] - 14, [0, -1]); await passa(100, 'tesoro');
    s = await st(); ok(s.c.tesoro && s.c.buio && /raccogli il tesoro/.test(s.testo), 'il tesoro ' + (i + 1) + ' (al buio, come lasciato)', s);
    await invio(300); await passa(300, 'tesoro'); s = await st(); ok(s.d && s.c.restano === 1 - i, 'raccolto', s);
    s = await chiudi(); ok(!s.d && !s.c.tesoro, 'non c\'e\' piu\'', s);
  }
  await metti('casa_cantina_sotto', 1702, 200, [0, -1]); await tieni('ArrowUp', 700); await passa(600);
  s = await st(); ok(s.zona === 'casa_cantina', 'su per l\'arco: il primo labirinto', s);
  await tieni('ArrowRight', 700); s = await st(); ok(s.x > 1585 && s.zona === 'casa_cantina', 'fuori dalla buca tenendo destra', s);
  await p.click('#inizio'); await passa(200); await metti('casa_cantina_sotto', 1702, 210, [0, 1]);
  s = await st(); ok(!s.c.buio && s.c.restano === 2, 'Dall\'inizio: luce e tesori come prima', s);
  // ---- il libro della vecchia, su al primo piano: lo stesso gesto del diario
  await metti('casa_vecchia', 160, 448, [0, -1]); await passa(100, 'libro');
  s = await st(); ok(/leggi il libro/.test(s.testo), 'sulla scrivania della vecchia: il libro', s);
  await invio(1500); await passa(100, 'libro'); s = await st(); ok(s.d, 'Invio: il testo', s);
  s = await chiudi(); ok(!s.d, 'Invio: si chiude', s);
  console.log(tutto ? 'tutto ok' : 'NON VA', 'errori', JSON.stringify(err));
  await b.close();
})();
