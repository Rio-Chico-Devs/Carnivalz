// una stanza intera come si vede nel gioco (luci e notte comprese), senza Lei, un pixel per pixel del gioco:
//   node stanza.js PAGINA zona USCITA.png [vista]
// (Bru: "dammi la stanza come immagine intera"; senza il buio della notte: scena.py)
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [, , pag, zona, uscita, vista] = process.argv;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1 });
  const errori = []; p.on('pageerror', (e) => errori.push(e.message));
  await p.goto('file://' + pag + '?prova=1');
  await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  const url = await p.evaluate(async ([zona, z]) => {
    const q = window.provaErba, [a, b, c, d] = q.zone()[zona].limiti, x = (a + c) / 2 | 0, y = (b + d) / 2 | 0;
    q.pausa(true); q.entra(zona, x, y, [0, 1]);
    const { sc } = q.vista(z), v = document.getElementById('vano').style;
    v.width = (c - a) * sc + 'px'; v.height = (d - b) * sc + 'px';
    await new Promise((ok) => setTimeout(ok, 300));
    q.guarda([x, y]); q.lei.x = q.lei.y = -900; q.vista(z); q.avanti(700);
    return document.getElementById('tela').toDataURL('image/png');
  }, [zona, +(vista || 1)]);
  fs.writeFileSync(uscita, Buffer.from(url.split(',')[1], 'base64'));
  console.log(zona, 'errori', JSON.stringify(errori)); await b.close();
})();
