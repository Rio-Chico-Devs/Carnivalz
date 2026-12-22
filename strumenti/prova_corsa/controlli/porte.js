// le porte che si aprono: Lei cammina verso ogni porta; la porta deve essere chiusa all'inizio, aprirsi prima che Lei
// passi (l'uscita aspetta: niente buio con la porta non ancora aperta), e nella zona dopo la porta da cui arriva e'
// aperta e si richiude quando lei si allontana. Con una cartella: i fotogrammi (zoom 1, telecamera sulla porta).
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
  const st = () => p.evaluate(() => ({ z: window.provaErba.zona(), x: Math.round(window.provaErba.lei.x),
    y: Math.round(window.provaErba.lei.y), porte: window.provaErba.porte(), tr: window.provaErba.TRANS.fase,
    cam: window.provaErba.camera() }));
  // nome della porta di partenza (o null), zona, x, y, tasti fino all'altra zona, l'altra zona, tasti dopo, telecamera
  // di qua e di la'
  const casi = [
    ['corridoio_sinistra', 'base_corridoio', 97, 450, [['ArrowUp', 200]], 'base_infermeria', [], [97, 330], null],
    ['corridoio_destra', 'base_corridoio', 1247, 450, [['ArrowUp', 200]], 'base_combattimento', [], [1247, 330], null],
    ['infermeria_fondo', 'base_infermeria', 672, 330, [['ArrowUp', 200]], 'base_degenza', [['ArrowUp', 50]], [672, 200], [672, 640]],
    ['corridoi_alto', 'base_corridoi', 672, 330, [['ArrowUp', 200]], 'base_corridoio', [], [672, 200], null],
    ['degenza_basso', 'base_degenza', 670, 590, [['ArrowDown', 200]], 'base_infermeria', [['ArrowDown', 50]], [672, 640], [672, 200]],
    ['ala_sinistra_stanza', 'base_ala_sinistra', 700, 250, [['ArrowRight', 15], ['ArrowUp', 200]], 'base_stanza', [['ArrowUp', 50]], [809, 200], [484, 420]],
    ['stanza_porta', 'base_stanza', 484, 350, [['ArrowDown', 200]], 'base_ala_sinistra', [['ArrowLeft', 50]], [484, 420], [809, 200]],
    [null, 'base_corridoio', 672, 470, [['ArrowDown', 200]], 'base_corridoi', [['ArrowDown', 50]], null, [672, 230]],
    [null, 'base_infermeria', 672, 690, [['ArrowDown', 200]], 'base_corridoio', [['ArrowDown', 50]], null, [97, 330]],
    [null, 'base_combattimento', 672, 690, [['ArrowDown', 200]], 'base_corridoio', [['ArrowDown', 50]], null, [1247, 330]],
  ];
  const giu = async (t) => { await p.keyboard.down(t); }, su = async (t) => { await p.keyboard.up(t); };
  const tutti = [];
  for (const [nome, z, x, y, tasti, dopo, tasti2, cam, cam2] of casi) {
    await p.evaluate(([z, x, y]) => { window.provaErba.entra(z, x, y, [0, 1]); window.provaErba.pausa(true); }, [z, x, y]);
    await p.evaluate((c) => { window.provaErba.guarda(c); window.provaErba.avanti(17); }, cam || [x, y]);
    const s0 = await st();
    const porta0 = nome ? s0.porte.find((d) => d.nome === nome) : null;
    let massimo = 0, primaAperta = -1, cambio = -1, nelVuoto = 0, n = 0;
    const etichetta = nome || ('arrivo_' + dopo);
    const camere = {};
    // fino all'altra zona
    fuori: for (const [tasto, passi] of tasti) {
      await giu(tasto);
      for (let k = 0; k < passi; k++, n++) {
        if (cartella && nome && n < 70) {
          await el.screenshot({ path: `${cartella}/${etichetta}_a${String(n).padStart(3, '0')}.png` });
          if (!camere.a) camere.a = (await st()).cam;
        }
        await p.evaluate(() => window.provaErba.avanti(40));
        const s = await st();
        if (s.z === z && nome) {
          const d = s.porte.find((q) => q.nome === nome);
          massimo = Math.max(massimo, d.t);
          if (d.t >= 1 && primaAperta < 0) primaAperta = n;
          if (s.tr && d.t < 1) nelVuoto++;
        }
        if (s.z !== z) { cambio = n; await su(tasto); break fuori; }
      }
      await su(tasto);
    }
    // nell'altra zona: finito il buio, la porta da cui arriva; poi Lei si allontana
    for (let k = 0; k < 20; k++) {
      const s = await st();
      if (!s.tr) break;
      await p.evaluate(() => window.provaErba.avanti(40));
    }
    let s = await st();
    if (cam2) { await p.evaluate((c) => { window.provaErba.guarda(c); window.provaErba.avanti(17); }, cam2); s = await st(); }
    const d0 = s.porte.find((q) => q.davanti || q.t > 0);
    const arrivo = { x: s.x, y: s.y, porta: d0 ? d0.nome : null, t: d0 ? +d0.t.toFixed(2) : null };
    let chiusaDopo = -1, m = 0;
    for (const [tasto, passi] of tasti2) {
      await giu(tasto);
      for (let k = 0; k < passi; k++, m++) {
        if (cartella && arrivo.porta && m < 50) {
          await el.screenshot({ path: `${cartella}/${etichetta}_b${String(m).padStart(3, '0')}.png` });
          if (!camere.b) camere.b = (await st()).cam;
        }
        await p.evaluate(() => window.provaErba.avanti(40));
        const q = (await st()).porte.find((q) => q.nome === arrivo.porta);
        if (q && q.t === 0 && chiusaDopo < 0) chiusaDopo = m;
      }
      await su(tasto);
    }
    const ok = (!nome || (porta0 && porta0.t === 0 && massimo >= 1 && primaAperta >= 0 && cambio > primaAperta && nelVuoto === 0)) &&
      cambio >= 0 && (s.z === dopo) && (!tasti2.length || (arrivo.porta && arrivo.t === 1 && chiusaDopo > 0));
    tutti.push(ok);
    console.log(ok ? 'ok ' : 'NO ', etichetta, z, '->', s.z, 'chiusa all\'inizio', porta0 ? porta0.t : '-', 'aperta al passo',
      primaAperta, 'cambio zona al passo', cambio, 'buio con la porta chiusa', nelVuoto, 'arrivo', JSON.stringify(arrivo),
      'si richiude dopo', chiusaDopo, 'camere', JSON.stringify(camere));
  }
  console.log('casi', tutti.length, 'ok', tutti.filter(Boolean).length);
  console.log('errori', JSON.stringify(err));
  await b.close();
})();
