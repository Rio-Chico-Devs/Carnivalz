// El Rechazado e le botti dove ci si nasconde (casa_cantina_sotto): arriva in ogni casella, parte quando Lei e' nel vino, e'
// piu' lento di lei e diventa sempre piu' svelto, sulle scale non sale, prendendola la fa cominciare col 20% di vita in meno
// (il testo) e torna lontano; da ogni botte speciale la perde, ma se le e' addosso la vede entrare.
// uso: node rechazado.js pagina [lei|veronica|yhvina]        attesi: tutti ok, tutto ok, errori []
const { chromium } = require('playwright');
(async () => {
  const [pagina, chi] = process.argv.slice(2);
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 900, height: 700 } });
  const err = []; p.on('pageerror', (e) => err.push(String(e)));
  p.on('console', (m) => { if (m.type() === 'error' && !/fonts/.test(m.text())) err.push(m.text()); });
  await p.goto('file://' + pagina + '?prova=1'); await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  let tutto = true;
  const ok = (v, nome, s) => { tutto = tutto && !!v; console.log(v ? 'ok ' : 'NO ', nome, v ? '' : JSON.stringify(s)); };
  const Q = await p.evaluate((chi) => { const g = window.provaErba; if (chi) g.pg(chi); const Z = g.zone().casa_cantina_sotto; return { ...Z.rechazado, posti: Z.nascondigli.posti, limiti: Z.limiti }; }, chi);
  const st = () => p.evaluate(() => { const g = window.provaErba; return { ...g.rechazado(), lx: Math.round(g.lei.x), ly: Math.round(g.lei.y), zona: g.zona(), d: g.dialogo().on, t: document.getElementById('stato').textContent }; });
  const av = (ms) => p.evaluate((ms) => { for (let k = 0; k < ms; k += 100) window.provaErba.avanti(Math.min(100, ms - k)); }, ms);
  // Lei in (x, y), lui (se dato) in rx, ry che la insegue da `caccia` secondi
  const metti = (x, y, d, lui) => p.evaluate(([x, y, d, lui]) => { const g = window.provaErba; g.rechazado(false); g.entra('casa_cantina_sotto', x, y, d); g.pausa(true); g.avanti(34);
    if (lui) Object.assign(g.RECH, { x: lui[0], y: lui[1], fase: 'insegue', caccia: lui[2] || 0, t: 0 }); g.rechazado(true); }, [x, y, d, lui]);
  const invio = async (ms) => { await p.keyboard.press('Enter'); await av(ms); };
  let s, q;
  // ---- ogni casella
  await metti(1440, 300, [0, 1]);
  q = await p.evaluate(() => { const g = window.provaErba, R = g.RECH.rete, { w, m } = R, D = new Int32Array(m.length).fill(-1), c = [Math.floor(g.RECH.y / 12) * w + Math.floor(g.RECH.x / 12)]; D[c[0]] = 0;
    for (let n = 0; n < c.length; n++) for (const k of [c[n] - 1, c[n] + 1, c[n] - w, c[n] + w]) if (m[k] && D[k] < 0) { D[k] = D[c[n]] + 1; c.push(k); }
    const Z = g.zone().casa_cantina_sotto, P = 132, NX = Math.round((Z.limiti[2] - 108) / P), M = Z.limiti[3] - 54 - 15 * P, male = [];
    const scala = (i, j) => Z.rampe.some((r) => 54 + (i + 0.5) * P > r.x0 - 40 && 54 + (i + 0.5) * P < r.x1 + 220) && !j;    // lo scalone: li' non sale
    for (let j = 0; j < 15; j++) for (let i = 0; i < NX; i++) { let n = 0; if (scala(i, j)) continue;
      for (let y = M + j * P + 6; y < M + (j + 1) * P; y += 12) for (let x = 54 + i * P + 6; x < 54 + (i + 1) * P; x += 12) if (D[Math.floor(y / 12) * w + Math.floor(x / 12)] >= 0) n++;
      if (n < 6) male.push([i, j, n]); }
    return [NX * 15, male]; });
  ok(!q[1].length, 'arriva in tutte le caselle tranne lo scalone', q[1]);
  // ---- parte quando lei e' nel vino
  await metti(1702, 210, [0, 1]); await av(8000); s = await st(); ok(s.fase === 'tana', 'lei in cima alle scale: sta fermo', s);
  await metti(1440, 320, [0, 1]); await av(2500); s = await st(); ok(s.fase === 'tana', 'appena nel vino: ancora fermo', s);
  await av(3000); s = await st(); ok(s.fase === 'insegue' && s.vel > 0.49 && s.vel < 0.56 && /ti insegue/.test(s.t), 'poi la insegue, alla meta\' della sua velocita\'', s);
  // ---- sempre piu' svelto: lei scappa da un angolo all'altro
  q = await p.evaluate(() => { const g = window.provaErba, v = []; let k = 0; const A = [[1440, 320], [2900, 2160], [120, 2160], [2900, 380]];
    g.lei.x = A[0][0]; g.lei.y = A[0][1];
    for (let t = 0; t < 700; t++) { const r = g.rechazado(); if (r.presa) return [t, r]; if (r.lontano < 700) { k = (k + 1) % 4; g.lei.x = A[k][0]; g.lei.y = A[k][1]; } g.avanti(100); if (t % 50 === 0) v.push([Math.round(r.caccia), +r.vel.toFixed(3), r.fase]); }
    return v; });
  const V = q.filter((a) => a[2] === 'insegue');
  ok(V.length === q.length && V.every((a, i) => !i || a[1] >= V[i - 1][1]) && V.every((a) => a[0] > 40 || a[1] < 0.96) && V.at(-1)[1] > 1.1 && V.at(-1)[1] <= Q.massimo, 'piu\' insegue, piu\' e\' svelto: ' + V.filter((a, i) => i % 3 === 0).map((a) => a[0] + ' s ' + Math.round(a[1] * 100) + '%').join(', '), q);
  // ---- le scale
  await metti(1430, 292, [1, 0], [1440, 560, 10]); await p.keyboard.down('ArrowRight'); await av(1700); await p.keyboard.up('ArrowRight'); await av(6000);
  s = await st(); ok(!s.presa && (s.fase === 'cerca' || s.fase === 'ronda') && s.lx > 1500 && s.ly < 290, 'lei sale le scale: lui resta giu\' e la perde', s);
  // ---- la presa
  await metti(1440, 740, [0, 1], [1900, 740, 12]); let n = 0; for (; n < 80 && !(s = await st()).presa; n++) await av(100);
  ok(s.presa === 'colpo' && s.lx === 1440, 'la prende dopo ' + (n / 10).toFixed(1) + ' s', s);
  await av(2600); s = await st(); q = await p.evaluate(() => { const d = window.provaErba.dialogo(); return JSON.stringify(d); });
  ok(s.d && s.presa === 'testo', 'il buio e il testo', s); ok(q.includes(Q.vita + '% di vita in meno') && Q.vita === 20, 'il combattimento inizia con il 20% di vita in meno', q);
  for (let k = 0; k < 4 && (await st()).d; k++) await invio(300); await av(500);
  s = await st(); ok(!s.d && !s.presa && s.fase === 'tana' && s.lontano > 1500 && Math.abs(s.lx - 1440) < 4, 'poi si continua da li\', con lui lontano', s);
  await p.keyboard.down('ArrowLeft'); await av(500); await p.keyboard.up('ArrowLeft'); s = await st(); ok(s.lx < 1400, 'e lei si muove', s);
  // ---- le botti
  for (const [i, [x, y]] of Q.posti.entries()) {
    // lui a 3-6 caselle di strada
    const lui = await p.evaluate(([x, y]) => { const g = window.provaErba, R = g.RECH.rete, { w, m } = R, D = new Int32Array(m.length).fill(-1), a = Math.floor((y + 24) / 12) * w + Math.floor(x / 12), c = [];
      for (let j = 0; j < 5 && !c.length; j++) for (const k of [-1, 0, 1]) if (m[a + j * w + k] && !c.length) { c.push(a + j * w + k); D[c[0]] = 0; }
      for (let n = 0; n < c.length; n++) { if (D[c[n]] * 12 > 560) return [(c[n] % w) * 12 + 6, Math.floor(c[n] / w) * 12 + 6]; for (const k of [c[n] - 1, c[n] + 1, c[n] - w, c[n] + w]) if (m[k] && D[k] < 0) { D[k] = D[c[n]] + 1; c.push(k); } }
      return null; }, [x, y]);
    await metti(x, y + 30, [0, -1], [...lui, 15]); s = await st(); const vede = /nasconditi nella botte/.test(s.t);
    await invio(1500); s = await st(); const dentro = s.riparo === 'dentro' && !s.presa;
    let perso = false, preso = false; for (let k = 0; k < 24; k++) { await av(500); s = await st(); perso = perso || s.fase === 'cerca'; preso = preso || !!s.presa; if (s.fase === 'ronda') break; }
    const via = s.fase === 'ronda';
    await p.evaluate(() => window.provaErba.rechazado(false)); await invio(1200); s = await st();
    ok(vede && dentro && perso && via && !preso && !s.riparo && Math.abs(s.lx - x) < 6 && s.ly > y, 'la botte ' + (i + 1) + ': dentro, lui la perde e se ne va, fuori', { vede, dentro, perso, via, preso, lui, s });
  }
  // ---- con lui addosso
  { const [x, y] = Q.posti[2]; await metti(x, y + 30, [0, -1], [x, y + 170, 20]); await invio(900); for (n = 0; n < 20 && !(s = await st()).presa; n++) await av(100);
    ok(s.presa && s.vista, 'lui le e\' addosso: la vede entrare e la prende', s); await av(2600); q = await p.evaluate(() => JSON.stringify(window.provaErba.dialogo()));
    ok(/vista entrare nella botte/.test(q), 'il testo lo dice', q); for (let k = 0; k < 4 && (await st()).d; k++) await invio(300); await av(500);
    s = await st(); ok(!s.riparo && !s.presa && s.ly > y, 'poi e\' fuori, in piedi davanti alla botte', s); }
  // ---- fuori e di nuovo dentro la zona
  await metti(1440, 500, [0, 1], [1900, 740, 30]); await p.evaluate(() => { const g = window.provaErba; g.entra('casa_cantina', 290, 300, [0, 1]); g.avanti(100); g.entra('casa_cantina_sotto', 1702, 210, [0, 1]); g.avanti(100); });
  s = await st(); ok(s.fase === 'tana' && Math.abs(s.x - Q.x) < 30 && Math.abs(s.y - Q.y) < 30, 'uscendo e tornando e\' di nuovo nella tana', s);
  console.log(tutto ? 'tutto ok' : 'NON VA', 'errori', JSON.stringify(err)); await b.close();
})();
