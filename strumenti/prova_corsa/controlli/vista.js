// la scena a zoom 1, telecamera puntata su (cx, cy), Lei ferma in (x, y); poi avanti a passi di ms
// uso: node vista.js pagina cartella zona x y cx cy passi ms [scala]
const { chromium } = require('playwright');
(async () => {
  const [pagina, cartella, zona, x, y, cx, cy, passi, ms, scala] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1100, height: 1100 }, deviceScaleFactor: +(scala || 1) });
  const errori = [];
  p.on('pageerror', (e) => errori.push(String(e)));
  p.on('console', (m) => { if (m.type() === 'error') errori.push(m.text()); });
  await p.goto('file://' + pagina + '?prova=1');
  await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.click('[data-z="1"]'); if (process.env.SPENTE) await p.click('[data-luci="0"]');
  await p.click('#campo');
  await p.evaluate(([z, a, b_]) => window.provaErba.entra(z, a, b_, [0, 1]), [zona, +x, +y]);
  await p.waitForTimeout(900);
  await p.evaluate(([a, b_]) => { window.provaErba.guarda([a, b_]); window.provaErba.pausa(true); window.provaErba.avanti(17); }, [+cx, +cy]);
  const el = await p.$('#tela');
  const box = await el.boundingBox();
  console.log('tela', JSON.stringify(box));
  for (let k = 0; k < +passi; k++) {
    await el.screenshot({ path: cartella + '/f' + String(k).padStart(3, '0') + '.png' });
    await p.evaluate((d) => window.provaErba.avanti(d), +ms);
  }
  console.log('errori', JSON.stringify(errori));
  await b.close();
})();
