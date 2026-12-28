// le animazioni di Yhvina girano di continuo: niente e' tagliato a meta' giro (dicembre 2026, Bru: "non vanno in loop
// continuo si interrompono"). Giocata: ferma nei quattro versi, in volo girandosi, contro un muro; e il suo giro
// nell'infermeria. Un cambio di striscia, o un salto di fotogrammi, vale solo dove i disegni si continuano (GIUNTE)
// uso: node yhvina.js pagina      atteso: tutti 'ok', errori []
const { chromium } = require('playwright');
const D = 'pezzi/personaggi/yhvina_', N = { ferma_davanti: 32, ferma_dietro: 32, ferma_destra: 32, ferma_sinistra: 32, vola_giu: 12, vola_su: 12,
  vola_destra: 12, vola_sinistra: 12, posa_aura: 16, attesa_3: 85, attesa_2: 133, levita_dietro: 24 };
const LARGO = { posa_aura: 44, vola_giu: 64, vola_su: 64, vola_destra: 64, vola_sinistra: 64 };
const corto = (f) => f.replace(D, '').replace('.png', '');
const ferma = (f) => f.startsWith('ferma_'), vola = (f) => f.startsWith('vola_');
function giunta([f, k], [g, j]) {                 // si puo' passare dal fotogramma k di f al j di g?
  if (f === g && (j === k || j === (k + 1) % N[f])) return true;
  if (ferma(f) && !ferma(g) && !vola(g)) return j === 0 && k === (g === 'attesa_2' ? 15 : 31);       // idle -> posa
  if (f === 'attesa_2' && g === f) return (k === 132 && (j === 75 || j === 62)) || (j === k - 1 && k <= 62);   // da seduta; si alza
  if (f === 'attesa_2' && ferma(g)) return k === 17 && j === 2;
  if (!ferma(f) && !vola(f)) return k === N[f] - 1 && j === 0;                                    // posa -> idle, o volo
  if (vola(f) && vola(g)) return j === k || j === (k + 1) % 12;                                             // girandosi
  const onda = (n, i) => (n.startsWith('vola') ? i / 12 : i % 16 / 16), d = Math.abs(onda(f, k) - onda(g, j)); // la stessa altezza
  return (vola(f) || vola(g)) && (ferma(f) || ferma(g)) && Math.min(d, 1 - d) < 0.2;
}
(async () => {
  const pag = process.argv[2], err = []; const b = await chromium.launch(); let male = 0;
  const apri = async () => { const p = await b.newPage({ viewport: { width: 420, height: 420 } }); p.on('pageerror', (e) => err.push(String(e)));
    await p.goto('file://' + pag + '?prova=1'); await p.waitForFunction(() => window.provaErba, null, { timeout: 60000 }); return p; };
  const di = (nome, L, in_piu) => {
    const tagli = []; let cambi = 0;
    for (let i = 1; i < L.length; i++) { const a = [corto(L[i - 1][0]), L[i - 1][1]], c = [corto(L[i][0]), L[i][1]];
      if (a[0] !== c[0]) cambi++; if (!giunta(a, c)) tagli.push(`${i}: ${a[0]} ${a[1] + 1} -> ${c[0]} ${c[1] + 1}`); }
    const visti = [...new Set(L.map((q) => corto(q[0])))], bene = !tagli.length && (!in_piu || in_piu(visti, L));
    if (!bene) male++;
    console.log(bene ? 'ok ' : 'NO ', nome, '| strisce:', visti.join(' '), '| cambi', cambi, tagli.length ? '| tagli ' + tagli.length + ': ' + tagli.slice(0, 5).join('; ') : '');
  };
  const giocata = async () => {
    const p = await apri();
    const passi = (n) => p.evaluate((n) => { const E = window.provaErba, L = []; for (let i = 0; i < n; i++) { E.avanti(33); L.push(E.figuraPG()); } return L; }, n);
    const metti = (z, x, y, v) => p.evaluate(([z, x, y, v]) => { const E = window.provaErba; E.pausa(true); E.pg('yhvina'); E.entra(z, x, y, v); E.TRANS.fase = null; }, [z, x, y, v]);
    for (const [nome, v] of [['ferma di fronte', [0, 1]], ['ferma di spalle', [0, -1]], ['ferma verso destra', [1, 0]], ['ferma verso sinistra', [-1, 0]]]) {
      await metti('base_magazzino', 512, 420, v);
      di(nome + ' 30 s', await passi(900), (q) => (v[1] < 0 ? q.join() === 'ferma_dietro,levita_dietro' : q.length === 2));
    }
    // ogni posa di fronte: si ferma piu' volte finche' non le ha fatte tutte e tre
    let viste = new Set(), L = [];
    await metti('base_magazzino', 512, 420, [0, 1]);
    for (let i = 0; i < 9 && viste.size < 4; i++) {
      await p.keyboard.down(i % 2 ? 'ArrowUp' : 'ArrowDown'); await passi(3); await p.keyboard.up(i % 2 ? 'ArrowUp' : 'ArrowDown');
      await p.keyboard.down('ArrowDown'); await passi(2); await p.keyboard.up('ArrowDown');
      const q = await passi(720); q.forEach((u) => viste.add(corto(u[0]))); L = q; di('sosta ' + (i + 1) + ' 24 s', L);
    }
    if (viste.size < 4) { male++; console.log('NO  pose viste', [...viste]); }
    // in volo: i quattro versi di fila, poi si ferma; poi contro il muro di fondo
    await metti('base_magazzino', 400, 420, [1, 0]); L = await passi(20);
    for (const [t, n] of [['ArrowRight', 40], ['ArrowDown', 22], ['ArrowLeft', 40], ['ArrowUp', 22], ['ArrowRight', 17]]) { await p.keyboard.down(t); L.push(...await passi(n)); await p.keyboard.up(t); }
    L.push(...await passi(40)); di('in volo, girandosi', L, (q) => q.length === 5);
    await p.keyboard.down('ArrowUp'); await passi(120); const y0 = await p.evaluate(() => window.provaErba.lei.y); L = await passi(120);
    const y1 = await p.evaluate(() => window.provaErba.lei.y); await p.keyboard.up('ArrowUp');
    di('contro il muro (y ' + Math.round(y0) + ' e ' + Math.round(y1) + ')', L, (q, L) => y0 === y1 && new Set(L.map((u) => u[1])).size === 12);
    await p.close();
  };
  const infermeria = async () => {
    const p = await apri();
    const L = await p.evaluate(() => { const E = window.provaErba, L = []; E.pausa(true); E.entra('base_infermeria', 300, 640, [0, 1]); E.TRANS.fase = null;
      const w = E.CAMM.find((q) => q.c.chi === 'yhvina'); for (let i = 0; i < 4200; i++) { E.avanti(33); const f = E.figura(w); L.push([f[0], f[1]]); } return L; });
    di('nell\'infermeria 140 s', L.map(([f, sx]) => [f, sx / (LARGO[corto(f)] || 48)]), (q) => q.length === 6);
    await p.close();
  };
  await Promise.all([giocata(), infermeria()]);
  console.log(male ? 'MALE ' + male : 'tutto ok'); console.log('errori', JSON.stringify(err)); await b.close();
})();
