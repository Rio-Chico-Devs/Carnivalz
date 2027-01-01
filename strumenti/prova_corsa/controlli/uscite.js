// le uscite di una o piu' zone (o di tutte quelle che cominciano cosi'): ognuna si raggiunge a piedi dal punto di
// partenza, porta nella zona giusta, e di la' Lei arriva sul pavimento, fuori dalle uscite, da dove si torna indietro
// uso: node uscite.js pagina zona|inizio_ [...]      attesi: 'male' vuoto, errori []
const { chromium } = require('playwright');
(async () => {
  const [, , pag, ...nomi] = process.argv;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 700, height: 600 } });
  const err = []; p.on('pageerror', (e) => err.push(String(e)));
  await p.goto('file://' + pag + '?prova=1'); await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  const zone = await p.evaluate((nomi) => Object.keys(window.provaErba.zone()).filter((k) => nomi.some((n) => k === n || (n.endsWith('_') && k.startsWith(n)))), nomi);
  let casi = 0; const male = [];
  for (const n of zone) {
    const r = await p.evaluate((n) => {
      const E = window.provaErba, Z = E.zone(), q = 4; E.pausa(true);
      const lago = (n, x, y) => {                    // dove si arriva a piedi da (x, y) nella zona di adesso
        const w = Math.ceil(Z[n].limiti[2] / q), h = Math.ceil(Z[n].limiti[3] / q), v = new Uint8Array(w * h), f = [];
        const i0 = Math.floor(y / q) * w + Math.floor(x / q); v[i0] = 1; f.push(i0);
        while (f.length) { const i = f.pop(), X0 = i % w, Y0 = (i / w) | 0;
          for (const [a, c] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = X0 + a, Y = Y0 + c, j = Y * w + X;
            if (X < 0 || Y < 0 || X >= w || Y >= h || v[j] || !E.libero(X * q + 2, Y * q + 2)) continue; v[j] = 1; f.push(j); } }
        return (x, y) => !!v[Math.floor(y / q) * w + Math.floor(x / q)]; };
      const dentro = (u, x, y) => x >= u.rett[0] && x < u.rett[2] && y >= u.rett[1] && y < u.rett[3];
      const male = []; let casi = 0;
      for (const u of Z[n].uscite) {
        if (u.zona === n || u.tubo || u.nascosta || u.piano || u.botola) continue;       // la porta nascosta e la cabina: ascensore.js; la botola: altare.js
        casi++;
        E.entra(n, Z[n].partenza[0], Z[n].partenza[1], Z[n].verso); E.TRANS.fase = null; E.avanti(50);
        const va = lago(n, E.lei.x, E.lei.y); let qui = null;
        const cx = (u.rett[0] + u.rett[2]) / 2, cy = (u.rett[1] + u.rett[3]) / 2; let d0 = 1e9;
        for (let y = u.rett[1]; y < u.rett[3]; y += 2) for (let x = u.rett[0]; x < u.rett[2]; x += 2) {
          const d = Math.abs(x - cx) + Math.abs(y - cy); if (d < d0 && va(x, y) && E.libero(x, y)) { d0 = d; qui = [x, y]; } }
        if (!qui) { male.push([n, u.zona, 'non si raggiunge']); continue; }
        E.lei.x = qui[0]; E.lei.y = qui[1]; E.avanti(1800);
        if (E.zona() !== u.zona) { male.push([n, u.zona, 'si resta in ' + E.zona()]); continue; }
        const [x, y] = [E.lei.x, E.lei.y];
        if (!E.libero(x, y)) { male.push([n, u.zona, 'arriva sul chiuso', x, y]); continue; }
        if (Z[u.zona].uscite.some((t) => dentro(t, x, y))) { male.push([n, u.zona, 'arriva dentro un uscita', x, y]); continue; }
        const di = lago(u.zona, x, y);
        const indietro = Z[u.zona].uscite.filter((t) => t.zona === n);
        if (indietro.length && !indietro.some((t) => { for (let y = t.rett[1]; y < t.rett[3]; y += 2) for (let x = t.rett[0]; x < t.rett[2]; x += 2) if (di(x, y)) return true; return false; }))
          male.push([n, u.zona, 'non si torna', x, y]);
      }
      return { casi, male }; }, n);
    casi += r.casi; male.push(...r.male);
  }
  console.log('zone', zone.length, 'casi', casi, 'male', JSON.stringify(male));
  console.log('errori', JSON.stringify(err)); await b.close();
})();
