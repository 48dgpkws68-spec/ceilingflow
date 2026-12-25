/* Rekenhulp (aantal, kosten naast airco), projectofferte en bestektekst. Draait na shop.js en gebruikt dezelfde rekenregel. */
(function () {
  const {getal, units, heel, woord, link, meet, KWH, STAFFEL, MAX_M2, MAX_RUIMTES, eur} = CF, EX = CF.C.PRICE_EX;
  const q = new URLSearchParams(location.search);
  const zet = (el, t) => { el.textContent = t; };
  const nl = (n, d) => n.toLocaleString('nl-NL', {maximumFractionDigits: d == null ? 1 : d});

  /* verdeelt n units over rijen, zo vierkant mogelijk per unit */
  function verdeling(n, L, B) {
    let best = 1, score = 1e9;
    for (let r = 1; r <= n; r++) { const k = Math.ceil(n / r), s = Math.abs(Math.log((L / k) / (B / r))) + (r * k - n) * .12; if (s < score) { score = s; best = r; } }
    const uit = [], basis = Math.floor(n / best), extra = n % best;
    for (let i = 0; i < best; i++) { const k = basis + (i < extra ? 1 : 0); for (let j = 0; j < k; j++) uit.push([(j + .5) / k * L, (i + .5) / best * B]); }
    return uit;
  }
  function tekening(L, B, n, deel) {
    const S = 600 / L, H = B * S, stap = .6 * S, t = Math.max(stap, 14), f = x => x.toFixed(1);
    let lijn = '';
    if (stap > 5) { for (let x = stap; x < 600 - .5; x += stap) lijn += `M${f(x)} 0V${f(H)}`; for (let y = stap; y < H - .5; y += stap) lijn += `M0 ${f(y)}H600`; }
    const snap = v => (Math.floor(v * S / stap) + .5) * stap, halfL = deel ? L / 2 : L;
    const fans = verdeling(n, halfL, B).map(([x, y]) => {
      const cx = Math.min(600 - t / 2, snap(x)), cy = Math.min(H - t / 2, snap(y)), a = t / 2;
      return `<g transform="translate(${f(cx)} ${f(cy)})"><rect x="${f(-a)}" y="${f(-a)}" width="${f(t)}" height="${f(t)}" rx="${f(t * .14)}" fill="currentColor"/><circle r="${f(a * .68)}" fill="none" stroke="#ff5a1f" stroke-width="${f(Math.max(1.5, t * .09))}"/><circle r="${f(a * .2)}" fill="#ff5a1f"/></g>`;
    }).join('');
    const zone = deel ? `<rect width="300" height="${f(H)}" fill="#ff5a1f" opacity=".16"/>` : '';
    return `<svg viewBox="-1 -1 602 ${f(H + 2)}" role="img" aria-label="Plafondplattegrond met ${woord(n, 'unit', 'units')}"><rect width="600" height="${f(H)}" rx="4" fill="none" stroke="currentColor" stroke-opacity=".5" stroke-width="1.5"/>${zone}<path d="${lijn}" stroke="currentColor" stroke-opacity=".16" fill="none"/>${fans}</svg>`;
  }

  /* ---------- 1. aantal ---------- */
  const A = document.getElementById('aantal');
  let naarAirco = null;
  if (A) {
    const f = A.querySelector('form'), v = n => f.elements[n], d = n => A.querySelector('[data-' + n + ']'), tel = meet('rekenhulp-aantal');
    ['lengte', 'breedte', 'm2', 'hoogte', 'ruimtes'].forEach(n => { if (getal(q.get(n)) > 0) v(n).value = q.get(n); });
    if (q.get('m2')) v('maat').value = 'm2';
    if (q.get('deel') === '1') v('zone').value = 'deel';
    const reken = () => {
      const opM2 = v('maat').value === 'm2', deel = v('zone').value === 'deel';
      d('lb').hidden = opM2; d('m2').hidden = !opM2;
      const l = getal(v('lengte').value), b = getal(v('breedte').value), h = getal(v('hoogte').value), r = Math.floor(getal(v('ruimtes').value));
      const m2 = Math.round((opM2 ? getal(v('m2').value) : l > 0 && b > 0 ? l * b : 0) * 10) / 10;
      const goed = m2 > 0 && h > 0 && r > 0, laag = goed && h <= 2.3, groot = goed && !laag && (m2 > MAX_M2 || r > MAX_RUIMTES), kan = goed && !laag && !groot;
      d('kan').hidden = !kan; d('niet').hidden = kan;
      if (groot) {
        d('niet').innerHTML = 'Voor zo\'n groot project rekenen we graag met je mee. Vraag een <a href="/projectofferte/">projectofferte</a> aan of bel <a href="tel:+31634333809">+31 6 34 33 38 09</a>.';
        return;
      }
      if (!kan) {
        zet(d('niet'), laag ? 'Ceilingflow moet hoger dan 2,3 meter boven de vloer hangen. Bij dit plafond past hij dus niet. Heb je ook ruimtes met een hoger plafond? Vul die maten in.' : 'Vul de maten van je ruimte, de plafondhoogte en het aantal ruimtes in.');
        return;
      }
      const per = units(deel ? m2 * .5 : m2), n = per * r;
      zet(d('units'), heel(n)); zet(d('unitswoord'), n === 1 ? 'unit' : r > 1 ? `units, ${per} per ruimte` : 'units');
      zet(d('prijs'), '€' + heel(n * EX)); zet(d('incl'), `excl. btw · ${eur(n * CF.C.PRICE_INC)} incl. btw`);
      zet(d('uitleg'), `${nl(m2)} m² per ruimte${deel ? ', waarvan je ongeveer de helft wilt bereiken' : ''}. ${n >= STAFFEL ? 'Dit is de prijs zonder staffel. Vanaf 25 units rekenen we in de offerte met een staffelprijs.' : 'Verzending komt er één keer bij: €9,50 in Nederland, €18,50 in België.'}`);
      const buiten = h < 2.5 || h > 2.8;
      d('let').hidden = !buiten;
      if (buiten) zet(d('let'), `Een plafond van ${nl(h, 2)} meter valt buiten het fabrikantadvies voor dit model, dat geldt van 2,5 tot 2,8 meter. Gebruik dit aantal als startpunt en laat ons meekijken.`);
      const L = opM2 ? Math.sqrt(m2 * 1.4) : l, B = m2 / L, kort = Math.min(L, B), lang = Math.max(L, B), toon = per <= 60 && kort >= .6 && lang / kort < 8;
      d('plan').hidden = !toon;
      if (toon) { d('tek').innerHTML = tekening(lang, kort, per, deel); zet(d('schaal'), (opM2 ? `Voorbeeld van een ruimte van ${nl(m2)} m²` : `Jouw ruimte van ${nl(lang, 2)} bij ${nl(kort, 2)} meter`) + ', elk vakje is een plafondplaat van 60×60 cm. De plek kies je zelf, tussen de lampen en roosters.'); }
      d('mee').href = link(r, m2, per, deel);
      d('deel').dataset.url = 'https://ceilingflow.nl/rekenhulp/?' + new URLSearchParams({...(opM2 ? {m2} : {lengte: l, breedte: b}), hoogte: h, ruimtes: r, ...(deel ? {deel: 1} : {})});
      if (naarAirco) naarAirco(r, per);
    };
    f.addEventListener('input', () => { tel(); reken(); });
    f.addEventListener('submit', e => { e.preventDefault(); A.querySelector('.rk-uit').scrollIntoView({behavior: 'smooth', block: 'start'}); });
    d('deel').addEventListener('click', async e => { const b = e.currentTarget; if (await kopie(b.dataset.url)) { zet(b, 'Link gekopieerd'); setTimeout(() => zet(b, 'Kopieer link naar deze berekening'), 2500); } });
    A.reken = reken;
  }

  /* ---------- 2. kosten naast airco ---------- */
  const K = document.getElementById('airco');
  if (K && K.querySelector('form')) {
    const f = K.querySelector('form'), v = n => f.elements[n], d = n => K.querySelector('[data-' + n + ']'), tel = meet('rekenhulp-airco');
    const aangeraakt = new Set();
    const reken = () => {
      const r = Math.floor(getal(v('ruimtes').value)), per = Math.floor(getal(v('units').value)), uren = getal(v('uren').value), dagen = getal(v('dagen').value), tarief = getal(v('tarief').value);
      const goed = r > 0 && per > 0 && uren > 0 && uren <= 24 && dagen > 0 && dagen <= 366 && v('tarief').value.trim() !== '' && tarief >= 0;
      d('goed').hidden = !goed; d('leeg').hidden = goed;
      if (!goed) return;
      const n = r * per, koop = n * EX + 9.5, kwh = n * KWH * uren * dagen, rest = [0, 1800, 3600, 4500][r % 4], vanaf = Math.floor(r / 4) * 4500 + rest;
      zet(d('koop'), eur(koop)); zet(d('koopuitleg'), `${woord(n, 'unit', 'units')} en één keer verzending, excl. btw` + (n >= STAFFEL ? ', nog zonder staffelprijs' : ''));
      zet(d('stroom'), eur(kwh * tarief)); zet(d('stroomuitleg'), `stroom per jaar op de hoogste stand, ${nl(kwh)} kWh`);
      zet(d('wand'), 'vanaf €' + heel(vanaf)); zet(d('wanduitleg'), r < 3 ? `${r === 1 ? 'één wandunit' : 'twee wandunits'}, inclusief installatie, excl. btw` : 'waar het kan 3 of 4 ruimtes op één buitenunit, inclusief installatie, excl. btw');
      zet(d('cassette'), 'vanaf €' + heel(r * 2650)); zet(d('cassetteuitleg'), 'met een cassette in het plafond, inclusief installatie, excl. btw');
      zet(d('conclusie'), koop < vanaf ? 'In aanschaf is Ceilingflow hier voordeliger dan de laagste vanafprijs voor airco. De ruimte wordt er alleen niet kouder van.' : 'In aanschaf is Ceilingflow hier niet voordeliger dan de laagste vanafprijs voor airco. Het verschil zit dan in het stroomverbruik, de buitenunit en het onderhoud. Kijk ook eens wat het wordt als je een deel van elke ruimte uitrust.');
    };
    f.addEventListener('input', e => { aangeraakt.add(e.target.name); tel(); reken(); });
    f.addEventListener('submit', e => e.preventDefault());
    naarAirco = (r, per) => { if (!aangeraakt.has('ruimtes')) v('ruimtes').value = r; if (!aangeraakt.has('units')) v('units').value = per; reken(); };
    reken();
  }
  if (A) A.reken();

  /* ---------- 3. projectofferte ---------- */
  const P = document.getElementById('project');
  if (P) {
    const lijst = P.querySelector('[data-lijst]'), t = P.querySelector('template'), d = n => P.querySelector('[data-' + n + ']'), MAX = 20;
    const veld = (rij, n) => rij.querySelector('[data-v=' + n + ']');
    /* zonder JavaScript hebben de vaste regels een naam, met JavaScript gaat alles als leesbare tekst in één veld */
    lijst.querySelectorAll('[name]').forEach(e => e.removeAttribute('name'));
    const nieuw = () => { const rij = t.content.firstElementChild.cloneNode(true); lijst.append(rij); return rij; };
    [...lijst.children].slice(1).forEach(r => r.remove());
    const reken = () => {
      const rijen = [...lijst.children]; let tot = 0; const tekst = [];
      rijen.forEach((rij, i) => {
        const r = Math.max(0, Math.floor(getal(veld(rij, 'ruimtes').value))), m2 = Math.max(0, getal(veld(rij, 'm2').value)), u = veld(rij, 'units');
        const groot = m2 > MAX_M2 || r > MAX_RUIMTES, deel = !!rij.dataset.deel;
        if (!u.dataset.zelf) u.value = m2 > 0 && !groot ? units(deel ? m2 / 2 : m2) : '';
        const per = groot ? 0 : Math.max(0, Math.floor(getal(u.value))), n = r * per; tot += n;
        zet(rij.querySelector('[data-nr]'), 'Locatie ' + (i + 1));
        zet(rij.querySelector('[data-som]'), n ? `${woord(n, 'unit', 'units')} · €${heel(n * EX)}${deel ? ' · voor een deel van de ruimte' : ''}` : groot ? 'we rekenen met je mee' : 'nog geen maten');
        rij.querySelector('[data-weg]').hidden = rijen.length === 1;
        const kort = k => veld(rij, k).value.trim();
        tekst.push(`${i + 1}. ${kort('naam') || 'Locatie ' + (i + 1)}${kort('plaats') ? ', ' + kort('plaats') : ''}: ${n ? `${woord(r, 'ruimte', 'ruimtes')}${m2 > 0 ? ' van ' + nl(m2) + ' m²' : ''}, ${per} per ruimte${deel ? ' voor een deel van de ruimte' : ''}, samen ${n}` : groot ? `${woord(r, 'ruimte', 'ruimtes')} van ${nl(m2)} m², aantal units volgt` : r ? woord(r, 'ruimte', 'ruimtes') + ', maten volgen' : 'maten volgen'}, ${veld(rij, 'maand').value.toLowerCase()}`);
      });
      const loc = woord(rijen.length, 'locatie', 'locaties'), naam = tot ? `Projectofferte: ${woord(tot, 'unit', 'units')}, ${loc}` : `Projectofferte: ${loc}, maten volgen`;
      zet(d('units'), heel(tot)); zet(d('unitswoord'), `${tot === 1 ? 'unit' : 'units'} voor ${loc}`); zet(d('bedrag'), '€' + heel(tot * EX));
      zet(d('staffel'), tot >= STAFFEL ? 'Dit is de prijs zonder staffel. Je zit op 25 units of meer, dus we rekenen in de offerte met een staffelprijs.' : tot ? `Vanaf 25 units rekenen we in de offerte met een staffelprijs. Je zit nu ${woord(STAFFEL - tot, 'unit', 'units')} onder die grens.` : 'Vul per locatie het aantal ruimtes en de grootte in. Weet je de maten nog niet, verstuur de aanvraag dan gerust zonder.');
      P.elements.formulier.value = P.elements._subject.value = naam;
      P.elements.regels.value = tekst.join('\n') + (tot ? `\nSamen ${woord(tot, 'unit', 'units')}, €${heel(tot * EX)} excl. btw zonder staffel en verzending` : '');
      d('bij').hidden = rijen.length >= MAX; d('vol').hidden = rijen.length < MAX;
    };
    P.addEventListener('input', e => { const w = e.target.dataset.v, rij = e.target.closest('.pr-rij');
      if (w === 'units') { e.target.dataset.zelf = e.target.value ? 'getypt' : ''; delete rij.dataset.deel; }
      /* een aantal uit de link hoort bij de grootte uit de link: andere grootte, opnieuw rekenen */
      if (w === 'm2' && veld(rij, 'units').dataset.zelf === 'link') veld(rij, 'units').dataset.zelf = '';
      reken();
    });
    P.addEventListener('click', e => {
      const weg = e.target.closest('[data-weg]');
      if (weg) { weg.closest('.pr-rij').remove(); reken(); lijst.lastElementChild.querySelector('input').focus(); }
      if (e.target.closest('[data-bij]') && lijst.children.length < MAX) { const vorige = lijst.lastElementChild, rij = nieuw(); veld(rij, 'maand').value = veld(vorige, 'maand').value; reken(); veld(rij, 'naam').focus(); }
    });
    const eerste = lijst.children[0];
    if (getal(q.get('ruimtes')) > 0) veld(eerste, 'ruimtes').value = Math.floor(getal(q.get('ruimtes')));
    if (getal(q.get('m2')) > 0) veld(eerste, 'm2').value = getal(q.get('m2'));
    if (q.get('deel') === '1') eerste.dataset.deel = 1;
    const uL = Math.floor(getal(q.get('units'))), mL = getal(q.get('m2'));
    if (uL > 0 && !(mL > 0 && uL === units(eerste.dataset.deel ? mL / 2 : mL))) { veld(eerste, 'units').value = uL; veld(eerste, 'units').dataset.zelf = 'link'; }
    if (mL > 0) d('over').hidden = false;
    reken();
  }

  /* ---------- 4. bestektekst kopiëren ---------- */
  async function kopie(tekst) {
    try { await navigator.clipboard.writeText(tekst); return true; } catch (e) {}
    const a = document.createElement('textarea'); a.value = tekst; a.style.cssText = 'position:fixed;left:-9999px'; document.body.append(a); a.select();
    let ok = false; try { ok = document.execCommand('copy'); } catch (e) {} a.remove(); return ok;
  }
  const bk = document.getElementById('bestekKopie');
  if (bk) bk.addEventListener('click', async () => {
    const ok = await kopie(document.getElementById('bestekTekst').value), was = bk.dataset.was || (bk.dataset.was = bk.textContent);
    zet(bk, ok ? 'Gekopieerd' : 'Kopiëren lukt niet, download het bestand'); setTimeout(() => zet(bk, was), 2800);
  });
})();
