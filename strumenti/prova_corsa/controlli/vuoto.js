// le prove del Vuoto Ardente: ogni uscita si raggiunge a piedi (col piede vero di Lei), le lastre cedono e riportano al
// punto sicuro ma di corsa si passano, le vampe scottano, le torce accese aprono il cancello
// uso: node vuoto.js pagina      attesi: 'chiuse' vuoto, tutti ok, errori []
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1100, height: 860 } });
  const err = []; p.on('pageerror', (e) => err.push(String(e)));
  await p.goto('file://' + process.argv[2] + '?prova=1'); await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.click('#campo');
  const r = await p.evaluate(() => {
    const E = window.provaErba, chiuse = []; E.pausa(true);
    const Z = window.provaErba.zone();
    for (const n of Object.keys(Z).filter((k) => k.startsWith('vuoto_'))) {
      const z = Z[n], U = z.uscite, W = z.limiti[2], H = z.limiti[3], q = 4, w = Math.ceil(W / q), h = Math.ceil(H / q);
      E.entra(n, z.partenza[0], z.partenza[1], z.verso); if (z.prove && z.prove.cancello) E.PROVE.apre = 1;
      const v = new Uint8Array(w * h), semi = [[E.lei.x, E.lei.y]].concat(U.filter((u) => u.zona === n).map((u) => u.entrata));
      const f = []; for (const [x, y] of semi) { const i = Math.floor(y / q) * w + Math.floor(x / q); f.push(i); v[i] = 1; }
      while (f.length) { const i = f.pop(), x = i % w, y = (i / w) | 0;
        for (const [a, c] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + a, Y = y + c, j = Y * w + X;
          if (X < 0 || Y < 0 || X >= w || Y >= h || v[j] || !E.libero(X * q + 2, Y * q + 2)) continue; v[j] = 1; f.push(j); } }
      for (const u of U) { let ok = false; for (let y = u.rett[1]; y < u.rett[3]; y += 2) for (let x = u.rett[0]; x < u.rett[2]; x += 2)
        if (v[((y / q) | 0) * w + ((x / q) | 0)]) ok = true; if (!ok) chiuse.push(n + ' -> ' + u.zona); }
    }
    E.pausa(false); return chiuse; });
  console.log('chiuse', JSON.stringify(r));
  const st = () => p.evaluate(() => { const E = window.provaErba; return { z: E.zona(), x: Math.round(E.lei.x), y: Math.round(E.lei.y), f: E.PROVE.fine && E.PROVE.fine.tipo, sicuro: E.PROVE.sicuro }; });
  const va = (z, x, y) => p.evaluate(([z, x, y]) => window.provaErba.entra(z, x, y, [0, 1]), [z, x, y]);
  const tasti = async (k, ms) => { for (const t of k) await p.keyboard.down(t); await p.waitForTimeout(ms); for (const t of k) await p.keyboard.up(t); };
  // la lastra: ferma sopra, cade
  await va('vuoto_lanterne', 450, 1230); await p.waitForTimeout(200);
  const L = await p.evaluate(() => window.provaErba.PROVE.lastre.map((l) => [l.x, l.y]));
  const s0 = await st();
  await p.evaluate(([x, y]) => { window.provaErba.lei.x = x; window.provaErba.lei.y = y; }, L[1]);
  await p.waitForTimeout(1000); const s1 = await st(); await p.waitForTimeout(1500); const s2 = await st();
  console.log('cade', s1.f === 'cade' && !s2.f && Math.abs(s2.x - s0.x) < 6 ? 'ok' : JSON.stringify([s0, s1, s2]));
  // di corsa lungo una fila (le travi: tre lastre in orizzontale)
  await va('vuoto_travi', 445, 540); await tasti(['ArrowRight'], 1500); const c = await st();
  console.log('corsa', c.x > 650 && !c.f ? 'ok' : JSON.stringify(c));
  // la vampa
  await va('vuoto_inizio', 700, 700); await p.waitForTimeout(100);
  await p.evaluate(() => { window.provaErba.lei.x = 700; window.provaErba.lei.y = 640; });
  let f = null; for (let i = 0; i < 80 && !f; i++) { await p.waitForTimeout(50); f = (await st()).f; }
  await p.waitForTimeout(1300); const d = await st();
  console.log('vampa', f === 'brucia' && d.y > 660 ? 'ok' : JSON.stringify([f, d]));
  // il cancello
  await va('vuoto_lanterne', 600, 330); await tasti(['ArrowUp'], 1200); const g0 = await st();
  const T = await p.evaluate(() => window.provaErba.zone().vuoto_lanterne.prove.torce);
  for (const [x, y] of T) { await p.evaluate(([x, y]) => { window.provaErba.lei.x = x; window.provaErba.lei.y = y + 14; }, [x, y]); await p.waitForTimeout(90); }
  await p.evaluate(() => { window.provaErba.lei.x = 600; window.provaErba.lei.y = 330; }); await p.waitForTimeout(1300);
  await tasti(['ArrowUp'], 2300); await p.waitForTimeout(900); const g1 = await st();
  console.log('cancello', g0.y >= 262 && g1.z === 'vuoto_radura' ? 'ok' : JSON.stringify([g0, g1]));
  // lo specchio
  await va('vuoto_specchi', 750, 760); await tasti(['ArrowUp'], 700); await p.waitForTimeout(800); const m = await st();
  console.log('specchio', m.z === 'vuoto_specchi' && m.y < 500 ? 'ok' : JSON.stringify(m));
  console.log('errori', JSON.stringify(err)); await b.close();
})();
