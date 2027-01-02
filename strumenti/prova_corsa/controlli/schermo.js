// Lo schermo GBA (v238) e lo schermo liscio (v239), coi tasti e coi pulsanti veri: «Prova GBA» porta al grande albero a 2x, Netto,
// GBA e Liscio alla stessa vista, le barre Forza e Colori, le viste di mezzo, la pausa, l'uscita col buio, «Dall'inizio», un
// computer senza WebGL. Uso: node schermo.js PAGINA [CARTELLA]
const { chromium } = require('playwright');
(async () => {
  const [pagina, cartella] = process.argv.slice(2);
  const b = await chromium.launch(); const righe = []; let male = 0;
  const ok = (v, che, altro) => { if (!v) male++; righe.push((v ? 'ok  ' : 'NO  ') + che + ' ' + (altro === undefined ? '' : JSON.stringify(altro))); };
  const err = [];
  const apri = async (opz, prima) => {
    const c = await b.newContext(opz); const p = await c.newPage(); p.on('pageerror', (e) => err.push(String(e)));
    if (prima) await p.addInitScript(prima);
    await p.goto('file://' + pagina + '?prova=1'); await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 }); return p;
  };
  const stato = (p) => p.evaluate(() => { const g = window.provaErba, s = g.gba(), t = document.querySelectorAll('#campo canvas'), v = [...t].find((c) => c !== document.getElementById('tela') && !c.classList.contains('pausa'));
    return { zona: g.zona(), on: s.on, liscio: !!s.liscio, k: s.k, colori: s.colori, zoom: s.zoom, rotto: s.rotto, sopra: !!v && !v.hidden, tasto: [...document.querySelectorAll('[data-schermo]')].map((o) => o.getAttribute('aria-pressed')).join(' ') }; });
  // quanto e' liscia e quanto e' chiara l'immagine in mezzo alla finestra
  const guarda = async (p, nome) => {
    const f = await (await p.$('#tela')).screenshot(cartella && nome ? { path: `${cartella}/${nome}.png` } : {});
    return p.evaluate(async (d) => { const i = new Image(); i.src = 'data:image/png;base64,' + d; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0);
      const q = x.getImageData(c.width / 2 - 150, c.height / 2 - 100, 300, 200).data; let min = 255, somma = 0, vivi = 0; for (let j = 0; j < q.length; j += 4) { const l = (q[j] + q[j + 1] + q[j + 2]) / 3; min = Math.min(min, l); somma += l; vivi += Math.max(q[j], q[j + 1], q[j + 2]) - Math.min(q[j], q[j + 1], q[j + 2]); }
      return { piuScuro: Math.round(min), chiaro: Math.round(somma / (q.length / 4)), vivi: Math.round(vivi / (q.length / 4)) }; }, f.toString('base64'));
  };
  const p = await apri({ viewport: { width: 1400, height: 900 } });
  let s = await stato(p); ok(!s.on && !s.sopra && s.zoom === 1 && s.tasto === 'true false false', "all'inizio lo schermo e' netto e la vista e' 1x", s);
  await p.click('[data-vai="gba"]'); await p.waitForFunction(() => window.provaErba.zona() === 'albero' && !window.provaErba.TRANS.fase, null, { timeout: 15000 }); await p.waitForTimeout(500);
  s = await stato(p); ok(s.zona === 'albero' && s.on && s.sopra && s.zoom === 2 && s.tasto === 'false true false', 'Prova GBA: il grande albero a 2x con lo schermo GBA', s);
  await p.evaluate(() => { window.provaErba.pausa(true); window.provaErba.avanti(300); });
  const g1 = await guarda(p, 'gba');
  await p.click('[data-schermo="0"]'); s = await stato(p); const n1 = await guarda(p, 'netto');
  ok(!s.on && !s.sopra && s.zoom === 2, 'Netto lo spegne e la vista resta', s);
  ok(g1.vivi > n1.vivi && Math.abs(g1.chiaro - n1.chiaro) < 25, 'GBA: colori piu\' vivi del disegno, luce quasi uguale', [g1, n1]);
  await p.focus('#colori'); await p.keyboard.press('Home'); s = await stato(p); const g0 = await guarda(p, 'gba_spento'); ok(s.on && s.colori === 0 && g0.vivi < n1.vivi, 'la barra Colori a 0: GBA acceso, colori spenti', [s, g0]);
  await p.focus('#colori'); await p.keyboard.press('End'); s = await stato(p); const g2 = await guarda(p, 'gba_vivo'); ok(s.colori === 1 && g2.vivi > g1.vivi, 'la barra Colori al 100%: piu\' vivi', [s, g2]);
  await p.click('[data-schermo="2"]'); s = await stato(p); ok(s.on && s.liscio && s.sopra && s.zoom === 2 && s.tasto === 'false false true', 'Liscio: acceso alla stessa vista', s); await guarda(p, 'liscio');
  await p.evaluate(() => window.provaErba.gba(2, 0.65, 0.6)); for (const z of [1, 3]) { await p.evaluate((z) => { window.provaErba.vista(z); window.provaErba.avanti(50); }, z); const q = await guarda(p, 'liscio_' + z); ok(q.chiaro > 30, 'liscio, vista ' + z, q); }
  await p.evaluate(() => window.provaErba.vista(2));
  await p.click('[data-schermo="1"]'); s = await stato(p); ok(s.on && !s.liscio && s.sopra, 'GBA lo riaccende', s);
  await p.focus('#gba'); await p.keyboard.press('End'); s = await stato(p); ok(s.k === 1 && s.on, 'la barra Forza arriva al 100%', s); await guarda(p, 'gba_100');
  await p.evaluate(() => window.provaErba.gba(true, 0.65));
  for (const z of [0.5, 1, 1.35, 2.35, 3, 4]) { await p.evaluate((z) => { window.provaErba.vista(z); window.provaErba.avanti(50); }, z); const q = await guarda(p, 'vista_' + z); ok(q.chiaro > 30, 'vista ' + z, q); }
  await p.evaluate(() => { window.provaErba.vista(2); window.provaErba.pausa(false); });
  await p.click('#campo'); await p.keyboard.down('ArrowLeft'); await p.waitForTimeout(700);
  const x = await p.evaluate(() => window.provaErba.lei.x); await guarda(p, 'corsa'); await p.keyboard.up('ArrowLeft'); ok(x < 600, 'Lei corre', Math.round(x));
  await p.keyboard.press('Escape'); await p.waitForTimeout(700); await guarda(p, 'pausa'); await p.keyboard.press('Escape'); await p.waitForTimeout(500);
  s = await stato(p); ok(s.on && s.sopra, 'la pausa si apre e si chiude sopra lo schermo GBA', s);
  await p.setViewportSize({ width: 820, height: 640 }); await p.waitForTimeout(300);
  const m = await p.evaluate(() => { const t = document.getElementById('tela').getBoundingClientRect(); return [...document.querySelectorAll('#campo canvas')].filter((c) => !c.hidden && !c.classList.contains('pausa')).map((c) => { const r = c.getBoundingClientRect(); return Math.abs(r.x - t.x) + Math.abs(r.y - t.y) + Math.abs(r.width - t.width) + Math.abs(r.height - t.height); }); });
  ok(m.length === 2 && m.every((v) => v < 1), 'la finestra cambia misura: le due tele restano una sopra l’altra', m);
  await p.click('#inizio'); await p.waitForTimeout(400); s = await stato(p); ok(s.zona === 'comparsa' && s.zoom === 1, "Dall'inizio: la comparsa a 1x", s);
  const t = await apri({ viewport: { width: 400, height: 800 }, deviceScaleFactor: 3, hasTouch: true, isMobile: true });
  await t.tap('[data-vai="gba"]'); await t.waitForFunction(() => window.provaErba.zona() === 'albero', null, { timeout: 15000 }); await t.waitForTimeout(500); s = await stato(t); await guarda(t, 'telefono');
  ok(s.on && s.sopra && !s.rotto, 'sul telefono', s);
  const w = await apri({ viewport: { width: 1000, height: 700 } }, () => { const f = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (n, ...r) { return n === 'webgl' ? null : f.call(this, n, ...r); }; });
  await w.click('[data-schermo="1"]'); await w.waitForTimeout(200); s = await stato(w); ok(!s.on && !s.sopra && s.tasto === 'true false false', 'senza WebGL resta lo schermo netto', s);
  console.log(righe.join('\n')); console.log(male ? 'NON VA' : 'tutto ok', 'errori', JSON.stringify(err)); await b.close();
})();
