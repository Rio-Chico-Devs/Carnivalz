// prove: ogni zona si apre senza errori e il tempo va avanti; il ruscello ha l'acqua che si muove; dall'albero si entra
// nella caverna camminando in su nella bocca, e dalla caverna si torna all'albero camminando in giu'
// uso: node prove.js pagina
const { chromium } = require('playwright');
(async () => {
  const [pagina] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1100, height: 860 }, deviceScaleFactor: 1 });
  const errori = [];
  p.on('pageerror', (e) => errori.push(String(e)));
  p.on('console', (m) => { if (m.type() === 'error') errori.push(m.text()); });
  await p.goto('file://' + pagina + '?prova=1');
  await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.click('#campo');
  const stato = () => p.evaluate(() => ({ zona: window.provaErba.zona(), x: Math.round(window.provaErba.lei.x), y: Math.round(window.provaErba.lei.y) }));
  for (const [z, x, y] of [['comparsa', 640, 600], ['guida', 640, 500], ['pasto', 640, 700], ['ruscello', 640, 650],
    ['albero', 640, 650], ['caverna', 512, 1096], ['masso', 500, 650],
    ['pozze', 503, 600]]) {
    await p.evaluate(([z_, a, b_]) => window.provaErba.entra(z_, a, b_, [0, -1]), [z, x, y]);
    await p.waitForTimeout(400);
    await p.evaluate(() => window.provaErba.avanti(2000));
    console.log('zona', JSON.stringify(await stato()));
  }
  // dall'albero alla caverna: su dentro la bocca
  await p.evaluate(() => window.provaErba.entra('albero', 760, 318, [0, -1]));
  await p.waitForTimeout(400);
  await p.keyboard.down('ArrowUp'); await p.waitForTimeout(1800); await p.keyboard.up('ArrowUp');
  await p.waitForTimeout(900);
  console.log('dentro', JSON.stringify(await stato()));
  await p.keyboard.down('ArrowDown'); await p.waitForTimeout(2500); await p.keyboard.up('ArrowDown');
  await p.waitForTimeout(900);
  console.log('fuori', JSON.stringify(await stato()));
  // dal masso alle pozze: su in cima alla strada; e giu' si torna
  await p.evaluate(() => window.provaErba.entra('masso', 510, 130, [0, -1]));
  await p.waitForTimeout(400);
  await p.keyboard.down('ArrowUp'); await p.waitForTimeout(1500); await p.keyboard.up('ArrowUp');
  await p.waitForTimeout(900);
  console.log('pozze', JSON.stringify(await stato()));
  await p.keyboard.down('ArrowDown'); await p.waitForTimeout(1500); await p.keyboard.up('ArrowDown');
  await p.waitForTimeout(900);
  console.log('masso', JSON.stringify(await stato()));
  console.log('errori', JSON.stringify(errori));
  await b.close();
})();
