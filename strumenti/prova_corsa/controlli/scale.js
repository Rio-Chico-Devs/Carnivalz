// le scale che salgono di lato (json 'rampe'): coi tasti Lei sale tenendo solo destra e scende tenendo solo sinistra, da
// dietro, dal mezzo e dal davanti degli scalini, segue il pendio e non si ferma
// (la buca della cantina, che finisce in un'uscita, la prova cantina.js)
// uso: node scale.js pagina [cartella]      attesi: ogni riga 'ok', errori []     (cartella: fotogrammi a zoom 1)
const { chromium } = require('playwright');
(async () => {
  const [, , pag, cart] = process.argv;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: cart ? { width: 1500, height: 1000 } : { width: 640, height: 560 } });
  const err = []; p.on('pageerror', (e) => err.push(String(e)));
  await p.goto('file://' + pag + '?prova=1'); await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.click('#campo'); const el = await p.$('#tela'); let tutto = true;
  const zone = await p.evaluate(() => Object.entries(window.provaErba.zone()).filter(([, z]) => z.rampe && z.rampe.length).map(([k, z]) => [k,
    z.rampe.filter((r) => { const q = r.pende * (r.x1 - r.x0);
      return !(z.uscite || []).some(({ rett: [a, b, c, d] }) => a < r.x1 && c > r.x0 && b < r.basso + Math.max(0, q) && d > r.alto + Math.min(0, q)); })]));
  for (const [z, rampe] of zone) for (const [i, r] of rampe.entries()) for (const [nome, k] of [['dietro', 0.12], ['mezzo', 0.5], ['davanti', 0.88]]) {
    const giro = async (tasto, x, y, fine, foto) => {
      await p.evaluate(([z, x, y, d]) => { const E = window.provaErba; E.pausa(true); E.entra(z, x, y, [d, 0]); E.TRANS.fase = null; E.avanti(17); E.lei.x = x; E.lei.y = y; }, [z, x, y, tasto === 'ArrowRight' ? 1 : -1]);
      await p.keyboard.down(tasto); let fermo = 0; const via = [];
      for (let n = 0; n < 160; n++) {
        const [a, q] = await p.evaluate(() => { const E = window.provaErba, a = [E.lei.x, E.lei.y]; for (let k = 0; k < 2; k++) E.avanti(17); return [a, [E.lei.x, E.lei.y]]; });
        via.push(q); if (Math.abs(q[0] - a[0]) < 0.5) fermo++;
        if (cart && foto && n % 6 === 3) await el.screenshot({ path: `${cart}/${z}_${i}_${nome}_${foto}_${String(n).padStart(3, '0')}.png` });
        if (fine(q[0]) || fermo > 8) break;
      }
      await p.keyboard.up(tasto); await p.evaluate(() => window.provaErba.avanti(17)); return { via, fermo };
    };
    const y0 = await p.evaluate(([z, r, k]) => {              // dal pavimento che c'e' davvero ai piedi della scala
      const E = window.provaErba, v = []; E.entra(z, r.x0 - 14, (r.alto + r.basso) / 2, [1, 0]); E.TRANS.fase = null; E.avanti(17);
      for (let y = Math.ceil(r.alto); y <= r.basso; y++) if (E.libero(r.x0 - 14, y) && E.libero(r.x0 + 6, y + r.pende * 6)) v.push(y);
      return v[Math.round((v.length - 1) * k)]; }, [z, r, k]);
    const su = await giro('ArrowRight', r.x0 - 14, y0, (x) => x > r.x1 + 8, 'su');
    const f = su.via[su.via.length - 1], giu = await giro('ArrowLeft', f[0], f[1], (x) => x < r.x0 - 8, 'giu');
    const g = giu.via[giu.via.length - 1], sale = r.pende * (r.x1 - r.x0);
    const ok = f[0] > r.x1 && g[0] < r.x0 && Math.abs(f[1] - y0 - sale) < 14 && Math.abs(g[1] - f[1] + sale) < 14;
    tutto = tutto && ok;
    console.log(ok ? 'ok' : 'NO', z, i, nome, 'da', r.x0 - 14, Math.round(y0), 'su a', f.map(Math.round).join(','), 'fermi', su.fermo, 'giu a', g.map(Math.round).join(','), 'fermi', giu.fermo);
  }
  console.log(tutto ? 'tutto ok' : 'QUALCOSA NO', 'errori', JSON.stringify(err)); await b.close();
})();
