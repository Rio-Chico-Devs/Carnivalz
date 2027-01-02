// la strada della botola (Bru: "creiamo la stanza del boss ... una lunga scala che si collega alla botola"), coi tasti: il tappeto,
// la botola che si apre e si richiude, la discesa, la stanza di studio, il cammino con gli occhi, l'altare con le candele che si
// accendono al passaggio; le cose da leggere; e ritorno fino alla stanza dei peluche. Aspettati tutti ok, tutto ok, errori [].
const { chromium } = require('playwright');
(async () => {
  const [pagina, cartella] = process.argv.slice(2);
  const b = await chromium.launch();
  let tutto = true;
  const ok = (v, nome, s) => { tutto = tutto && !!v; console.log(v ? 'ok ' : 'NO ', nome, s === undefined ? '' : JSON.stringify(s)); };
  const err = [];
  const apri = async () => {
    const p = await b.newPage({ viewport: cartella ? { width: 1400, height: 1000 } : { width: 640, height: 560 } });
    p.on('pageerror', (e) => err.push(String(e)));
    p.on('console', (m) => { if (m.type() === 'error' && !/fonts/.test(m.text())) err.push(m.text()); });
    await p.goto('file://' + pagina + '?prova=1');
    await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 });
    await p.click('[data-z="1"]'); await p.click('#campo');
    const g = {
      p, el: await p.$('#tela'),
      st: () => p.evaluate(() => { const g = window.provaErba; return { z: g.zona(), x: Math.round(g.lei.x), y: Math.round(g.lei.y), verso: g.lei.verso, t: g.tappeto(),
        testo: document.getElementById('stato').textContent, dialogo: g.dialogo ? g.dialogo() : null }; }),
      entra: (z, x, y, d) => p.evaluate(([z, x, y, d]) => { const g = window.provaErba; g.entra(z, x, y, d); g.pausa(true); g.avanti(17); }, [z, x, y, d]),
      avanti: (ms) => p.evaluate((ms) => window.provaErba.avanti(ms), ms),
      // cammina coi tasti verso un punto, per la strada piu' corta nella maschera dei passi
      va: (x, y, zona) => p.evaluate(([X, Y, zona]) => {
        const g = window.provaErba, z0 = g.zona(), K = { '1,0': 'ArrowRight', '-1,0': 'ArrowLeft', '0,1': 'ArrowDown', '0,-1': 'ArrowUp' }, P = 8;
        const nodo = (x, y) => Math.round(x / P) + ',' + Math.round(y / P), meta = nodo(X, Y), da = nodo(g.lei.x, g.lei.y);
        const prima = new Map([[da, null]]), coda = [da];
        for (let i = 0; i < coda.length && !prima.has(meta); i++) {
          const [a, b] = coda[i].split(',').map(Number);
          for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const n = (a + dx) + ',' + (b + dy); if (!prima.has(n) && g.libero((a + dx) * P, (b + dy) * P)) { prima.set(n, coda[i]); coda.push(n); } }
        }
        if (!prima.has(meta)) return 'niente strada';
        const via = []; for (let n = meta; n; n = prima.get(n)) via.unshift(n.split(',').map((v) => v * P));
        const premi = (k, giu) => window.dispatchEvent(new KeyboardEvent(giu ? 'keydown' : 'keyup', { key: k, code: k, bubbles: true }));
        let giu = new Set(), ms = 0, i = 1, fermo = 0;
        const tasti = (v) => { for (const k of giu) if (!v.has(k)) premi(k, false); for (const k of v) if (!giu.has(k)) premi(k, true); giu = v; };
        while (i < via.length && ms < 60000) {
          if (g.zona() !== z0) break;
          const [x, y] = via[i], dx = x - g.lei.x, dy = y - g.lei.y;
          if (Math.hypot(dx, dy) < 6) { i++; continue; }
          if (i + 2 < via.length && Math.hypot(via[i + 2][0] - g.lei.x, via[i + 2][1] - g.lei.y) < 20) { i++; continue; }
          const v = new Set(); if (Math.abs(dx) > 2.5) v.add(dx > 0 ? K['1,0'] : K['-1,0']); if (Math.abs(dy) > 2.5) v.add(dy > 0 ? K['0,1'] : K['0,-1']);
          if (fermo > 10 && v.size === 2) { const t = [...v]; v.delete(t[(fermo >> 3) & 1]); }        // contro uno spigolo: un asse per volta
          tasti(v); const a = g.lei.x, c = g.lei.y; g.avanti(17); ms += 17;
          fermo = Math.hypot(g.lei.x - a, g.lei.y - c) < 0.2 ? fermo + 1 : 0;
          if (fermo > 120) { tasti(new Set()); return 'bloccata a ' + Math.round(g.lei.x) + ',' + Math.round(g.lei.y); }
        }
        tasti(new Set());
        if (zona) { let t = 0; while (g.zona() !== zona && t < 3000) { g.avanti(17); t += 17; } g.avanti(400); }
        return g.zona();
      }, [x, y, zona]),
      tasto: async (k) => { await p.keyboard.press(k); await p.evaluate(() => window.provaErba.avanti(17)); },
    };
    g.foto = async (n) => { if (cartella) await g.el.screenshot({ path: `${cartella}/${n}.png` }); };
    return g;
  };
  const chiudi = async (g) => { for (let i = 0; i < 14 && await g.p.evaluate(() => window.provaErba.dialogo().on); i++) { await g.avanti(3500); await g.tasto('Enter'); await g.avanti(500); } };
  // ------------------------------------------------ la botola
  const botola = async () => {
    const g = await apri(); let s;
    await g.entra('casa_peluche', 624, 502, [0, -1]);
    s = await g.va(720, 490); await g.avanti(500); ok((await g.st()).z === 'casa_peluche', 'col tappeto steso sopra la botola non si scende');
    await g.va(624, 502);
    await g.tasto('Enter'); await g.avanti(1000); s = await g.st(); ok(s.t.su && !s.t.fase && s.t.botola === 0, 'Invio: il tappeto si solleva', s.t); await g.foto('botola_1');
    await g.va(720, 490); await g.avanti(500); ok((await g.st()).z === 'casa_peluche', 'con la botola chiusa non si scende');
    await g.tasto('Enter'); s = await g.st(); ok(s.t.fase === 'scosta', 'Lei sopra: prima si sposta', s.t);
    await g.avanti(900); s = await g.st(); ok(s.t.fase === 'apre' || s.t.botola === 1, 'poi la botola si apre', [s.x, s.y, s.verso, s.t]); await g.foto('botola_2');
    await g.avanti(1200); s = await g.st(); ok(s.t.botola === 1 && !s.t.fase, 'aperta', s.t); await g.foto('botola_3');
    await g.tasto('Enter'); await g.avanti(2600); s = await g.st(); ok(!s.t.su && s.t.botola === 0 && !s.t.fase, 'Invio: si richiude e il tappeto torna steso', s.t);
    await g.tasto('Enter'); await g.avanti(1000); await g.tasto('Enter'); await g.avanti(1600); s = await g.st(); ok(s.t.su && s.t.botola === 1, 'riaperta', s.t);
    for (const [x, y, da] of [[636, 488, 'da sinistra, sull\'anta'], [792, 488, 'da destra'], [720, 544, 'da davanti']]) {      // appena tocca il vano va da sola: gira attorno, e scende dalla parte di dietro
      await g.entra('casa_peluche', x, y, [0, -1]); await g.p.evaluate(() => { const g = window.provaErba; window._via = []; const a = g.avanti; window._avanti = a; g.avanti = (ms) => { for (let t = 0; t < ms - 1e-6; t += 17) { a(17); window._via.push([g.zona(), g.discesa(), Math.round(g.lei.x), Math.round(g.lei.y), g.lei.verso]); } }; });
      s = await g.va(720, 492, 'casa_discesa'); await g.avanti(1700);
      const via = await g.p.evaluate(() => { window.provaErba.avanti = window._avanti; return window._via; }), fasi = via.map((v) => v[1]).filter((f, i, a) => f !== a[i - 1]);
      const sul = via.filter((v) => v[1] === 'gira' && v[2] > 696 && v[2] < 745 && v[3] > 464 && v[3] < 515).length, giu = via.filter((v) => v[1] === 'scende'), q = await g.st();
      ok(s === 'casa_discesa' && !sul && giu.every((v) => v[2] === 720 && v[4] === 'giu') && ['gira', 'scende', 'sbuca'].every((f) => fasi.includes(f)) && q.x === 933 && q.y === 406, da + ': gira attorno al vano, scende dai gradini, sbuca di sotto', [fasi, q.x, q.y, sul]);
      if (x === 636) await g.foto('discesa');
    }
    s = await g.va(933, 270, 'casa_peluche'); await g.avanti(1500); const q = await g.st(); ok(s === 'casa_peluche' && q.t.botola === 1 && q.t.su && q.x === 720 && q.y === 452 && await g.p.evaluate(() => window.provaErba.discesa()) === null, 'risale: spunta dal vano, la botola e\' ancora aperta', [s, q.x, q.y]); await g.foto('botola_4');
    await g.p.close();
  };
  // ------------------------------------------------ giu' fino all'altare, e ritorno
  const strada = async () => {
    const g = await apri(); let s;
    await g.entra('casa_discesa', 933, 430, [0, 1]);
    s = await g.va(933, 2050, 'casa_studio'); ok(s === 'casa_studio', 'la lunga scala scende nella stanza di studio', s);
    s = await g.va(1186, 226, 'casa_tunnel'); ok(s === 'casa_tunnel', 'dalla porta blindata il cammino', s);
    const o0 = await g.p.evaluate(() => window.provaErba.occhi()); ok(o0.length > 10 && o0.filter((o) => o.aperto === 0).length > 8, 'gli occhi lontani sono chiusi', o0.length);
    s = await g.p.evaluate(() => { const g = window.provaErba; window._aperti = new Set(); const a = g.avanti; window._avanti = a; g.avanti = (ms) => { a(ms); g.occhi().forEach((o, i) => { if (o.aperto === 1) window._aperti.add(i); }); }; return true; });
    s = await g.va(750, 1006, 'casa_altare');
    const aperti = await g.p.evaluate(() => { window.provaErba.avanti = window._avanti; return window._aperti.size; });
    ok(s === 'casa_altare', 'in fondo alla spirale la porta, e l\'altare', s); ok(aperti === o0.length, 'passando si aprono tutti gli occhi', [aperti, o0.length]);
    let c = await g.p.evaluate(() => window.provaErba.candele()); const tot = c.length, n0 = c.filter((q) => q.accesa).length;
    ok(n0 <= 6, 'entrando le candele sono spente (salvo le prime)', [n0, tot]);
    await g.va(720, 1900); await g.avanti(900); c = await g.p.evaluate(() => window.provaErba.candele());
    const dietro = c.filter((q) => q.y > 1950 && Math.abs(q.x - 720) < 200), avanti = c.filter((q) => q.y < 1700); ok(dietro.length && dietro.every((q) => q.accesa) && avanti.every((q) => !q.accesa), 'si accendono al passaggio: dietro accese, davanti spente', [dietro.length, avanti.length]); await g.foto('navata');
    await g.va(720, 1000); await g.avanti(7500); c = await g.p.evaluate(() => window.provaErba.candele()); ok(c.every((q) => q.accesa), 'ai piedi dell\'altare si accendono tutte', [c.filter((q) => q.accesa).length, tot]); await g.foto('altare');
    for (const cosa of ['la bambola', 'la fotografia', 'le lettere', 'la porta enorme']) {
      const q = await g.p.evaluate((c) => { const z = window.provaErba.scritti(); return z.find((q) => q.cosa === c); }, cosa);
      const dove = await g.p.evaluate((q) => { const g = window.provaErba; let m = null; for (let dy = -40; dy <= 60; dy += 8) for (let dx = -48; dx <= 48; dx += 8) { const x = Math.round((q.x + dx) / 8) * 8, y = Math.round((q.y + dy) / 8) * 8, d = Math.hypot(x - q.x, y - q.y); if (d < q.r - 10 && g.libero(x, y) && (!m || d < m[2])) m = [x, y, d]; } return m; }, q);
      s = dove ? await g.va(dove[0], dove[1]) : 'nessun posto'; const t = await g.st();
      await g.tasto('Enter'); await g.avanti(300); const d = await g.p.evaluate(() => window.provaErba.dialogo().on);
      ok(t.testo.includes('guarda ' + cosa) && d, 'si guarda ' + cosa, [s, t.x, t.y]); await g.foto('leggi_' + cosa.replace(/ /g, '_'));
      await chiudi(g);
    }
    s = await g.va(720, 2772, 'casa_tunnel'); ok(s === 'casa_tunnel', 'ritorno: il cammino', s);
    s = await g.va(312, 208, 'casa_studio'); ok(s === 'casa_studio', 'lo studio', s);
    s = await g.va(366, 172, 'casa_discesa'); ok(s === 'casa_discesa', 'la scala', s);
    s = await g.va(933, 270, 'casa_peluche'); const q = await g.st(); ok(s === 'casa_peluche' && q.t.botola === 1, 'e di nuovo la stanza dei peluche', [s, q.x, q.y]);
    await g.entra('casa_altare', 720, 2640, [0, -1]); c = await g.p.evaluate(() => window.provaErba.candele()); ok(c.filter((q) => q.accesa).length <= 6, 'rientrando nell\'altare le candele sono di nuovo spente');
    await g.p.close();
  };
  // ------------------------------------------------ le visioni lungo la scala: la mano preme, il video va e viene, la sagoma una volta sola, gli occhi, la figura
  const visioni = async () => {
    const g = await apri(); let s;
    for (const [rara, giro] of [[[0, 1], 'scendendo'], [[1, 0], 'scendendo di nuovo']]) {
      await g.entra('casa_discesa', 933, 430, [0, 1]);
      await g.p.evaluate((rara) => { const g = window.provaErba, a = g.avanti, V = window._V = { preme: [0, 0], accesi: [0, 0], spenti: [0, 0], sagome: [], occhi: new Set(), fig: [], y: [] }; window._avanti = a; g.visioni(rara); let prima = null;
        g.avanti = (ms) => { a(ms); const v = g.visioni(); if (!v) return; v.mani.forEach((m, i) => { if (m[1] === 2 && prima && prima.mani[i][1] !== 2) V.preme[i]++; });
          v.video.forEach((q, i) => { if (q.acceso) V.accesi[i]++; else if (q.s > 0) V.spenti[i]++; if (q.sagoma && !(prima && prima.video[i].sagoma)) V.sagome.push([i, q.n]); });
          v.occhi.forEach((k, i) => { if (k === 1) V.occhi.add(i); }); V.fig.push(v.figura); prima = v; }; }, rara);
      s = await g.va(933, 2050, 'casa_studio');
      const V = await g.p.evaluate(() => { window.provaErba.avanti = window._avanti; const V = window._V, f = V.fig; return { preme: V.preme, accesi: V.accesi, spenti: V.spenti, sagome: V.sagome, occhi: V.occhi.size, quanti: window.provaErba.zone().casa_discesa.visioni.occhi.length, scende: Math.round(f[f.length - 1][1] - f[0][1]), secondi: +(f.length * 0.017).toFixed(1) }; });
      ok(s === 'casa_studio' && V.preme.every((n) => n > 0) && V.accesi.every((n) => n > 60) && V.spenti.every((n) => n > 5), giro + ': le due mani premono, i due televisori vanno e vengono', [V.preme, V.accesi, V.spenti, V.secondi]);
      ok(V.sagome.length === 1 && V.sagome[0][0] === rara[0] && V.sagome[0][1] === rara[1], giro + ': la sagoma nel video una volta sola', V.sagome);
      ok(V.occhi >= V.quanti - 3 && V.scende > 900, giro + ': si aprono gli occhi, la figura la segue', [V.occhi, V.quanti, V.scende]);
    }
    await g.p.close();
  };
  // ------------------------------------------------ cosa si legge nello studio, e il tasto "La botola"
  const studio = async () => {
    const g = await apri(); let s;
    await g.entra('casa_studio', 366, 290, [0, 1]);
    for (const cosa of ['il fascicolo', 'il pannello', 'la lavagna']) {
      const q = await g.p.evaluate((c) => window.provaErba.scritti().find((q) => q.cosa === c), cosa);
      const dove = await g.p.evaluate((q) => { const g = window.provaErba; let m = null; for (let dy = -56; dy <= 56; dy += 8) for (let dx = -56; dx <= 56; dx += 8) { const x = Math.round((q.x + dx) / 8) * 8, y = Math.round((q.y + dy) / 8) * 8, d = Math.hypot(x - q.x, y - q.y); if (d < q.r - 8 && g.libero(x, y) && (!m || d < m[2])) m = [x, y, d]; } return m; }, q);
      s = dove ? await g.va(dove[0], dove[1]) : 'nessun posto'; const t = await g.st();
      await g.tasto('Enter'); await g.avanti(300); const d = await g.p.evaluate(() => window.provaErba.dialogo().on);
      ok(t.testo.includes('guarda ' + cosa) && d, 'si guarda ' + cosa, [s, t.x, t.y]); await g.foto('leggi_' + cosa.replace(/ /g, '_'));
      await chiudi(g);
    }
    await g.entra('comparsa', 640, 420, [0, 1]); await g.p.click('[data-vai="botola"]'); await g.avanti(900); s = await g.st(); ok(s.z === 'casa_peluche', 'il tasto La botola porta accanto al tappeto', [s.z, s.x, s.y]);
    await g.p.close();
  };
  await Promise.all([botola(), strada(), studio(), visioni()]);
  console.log(tutto ? 'tutto ok' : 'NON VA', 'errori', JSON.stringify(err));
  await b.close();
})();
