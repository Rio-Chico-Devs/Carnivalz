// la sala teletrasporto: spenta all'inizio; davanti al computer Invio la accende, di nuovo la spegne; lontano non fa
// niente. Con una cartella: i fotogrammi (zoom 1, telecamera sulla piattaforma) per le GIF.
const { chromium } = require('playwright');
(async () => {
  const [pagina, cartella] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1100, height: 1100 } });
  const err = []; p.on('pageerror', e => err.push(String(e)));
  p.on('console', (m) => { if (m.type() === 'error' && !/fonts/.test(m.text())) err.push(m.text()); });
  await p.goto('file://' + pagina + '?prova=1');
  await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
  await p.click('[data-z="1"]');
  await p.click('#campo');
  const el = await p.$('#tela');
  const st = () => p.evaluate(() => Object.assign(window.provaErba.tele(), { z: window.provaErba.zona(),
    x: Math.round(window.provaErba.lei.x), y: Math.round(window.provaErba.lei.y), stato_testo: document.getElementById('stato').textContent }));
  const passi = async (ms, foto, nome, da) => {
    for (let k = 0; k < Math.round(ms / 40); k++) {
      if (foto && cartella) await el.screenshot({ path: `${cartella}/${nome}_${String(da + k).padStart(3, '0')}.png` });
      await p.evaluate(() => window.provaErba.avanti(40));
    }
  };
  // lontano dal computer: Invio non fa niente
  await p.evaluate(() => { window.provaErba.entra('base_proiezione', 672, 640, [0, -1]); window.provaErba.pausa(true); window.provaErba.guarda([620, 380]); window.provaErba.avanti(17); });
  let s = await st();
  console.log('entrata', JSON.stringify(s));
  await p.keyboard.press('Enter'); await passi(200);
  s = await st();
  console.log(s.stato === 'spento' ? 'ok ' : 'NO ', 'lontano Invio non accende:', s.stato);
  // davanti al computer
  await p.evaluate(() => { window.provaErba.entra('base_proiezione', 290, 238, [0, -1]); window.provaErba.pausa(true); window.provaErba.guarda([600, 340]); window.provaErba.avanti(17); });
  s = await st();
  console.log(s.vicino ? 'ok ' : 'NO ', 'davanti al cilindro', JSON.stringify(s));
  await passi(400, true, 'a', 0);                       // spenta, lo schermo che brilla
  await p.keyboard.press('Enter');
  s = await st();
  console.log(s.stato === 'accende' ? 'ok ' : 'NO ', 'Invio: accende', s.stato);
  await passi(1400, true, 'a', 10);                     // l'accensione (1,32 s)
  s = await st();
  console.log(s.stato === 'acceso' ? 'ok ' : 'NO ', 'dopo 1,4 s:', s.stato, '|', s.stato_testo);
  await passi(2000, true, 'a', 45);                     // il giro
  await p.keyboard.press('Space');
  s = await st();
  console.log(s.stato === 'spegne' ? 'ok ' : 'NO ', 'Spazio: spegne', s.stato);
  await passi(1400, true, 'a', 95);
  s = await st();
  console.log(s.stato === 'spento' ? 'ok ' : 'NO ', 'dopo 1,4 s:', s.stato);
  // accesa, poi Lei esce e rientra: resta accesa
  await p.keyboard.press('Enter'); await passi(1500);
  await p.evaluate(() => { window.provaErba.entra('base_corridoio', 672, 300, [0, 1]); window.provaErba.avanti(100); window.provaErba.entra('base_proiezione', 672, 640, [0, -1]); window.provaErba.avanti(100); });
  s = await st();
  console.log(s.stato === 'acceso' ? 'ok ' : 'NO ', 'uscita e rientrata: resta', s.stato);
  // dietro la piattaforma, nella colonna di luce: Lei passa sotto la luce (la si vede, schiarita)
  await p.evaluate(() => { window.provaErba.entra('base_proiezione', 672, 250, [0, 1]); window.provaErba.guarda([672, 300]); window.provaErba.avanti(17); });
  if (cartella) await el.screenshot({ path: `${cartella}/dietro.png` });
  console.log('errori', JSON.stringify(err));
  await b.close();
})();
