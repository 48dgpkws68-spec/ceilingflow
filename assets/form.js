/* Pagina's zonder winkelmandje (en, fr) en de dealerpagina's: menu, formulieren, rekenhulp, aanvraag per locatie, tekst kopiëren.
   Alle zichtbare teksten komen uit het JSON-blok #tekst op de pagina zelf. */
(function () {
  const S = JSON.parse(document.getElementById('tekst').textContent), root = document.documentElement;
  const EIGEN = 'https://formulier.1v1battles.com/sn/ceilingflow', RESERVE = 'https://formsubmit.co/ajax/nick@gnc-systems.com';
  const zet = (el, t) => { if (el) el.textContent = t; };
  const vul = (t, o) => t.replace(/\{(\w+)\}/g, (_, k) => k in o ? o[k] : '');
  const meet = naam => { try { umami.track(naam, {taal: S.taal}); } catch (e) {} };
  const eenmaal = naam => { let al; return () => { if (!al) { al = 1; meet(naam); } }; };
  const getal = v => { const n = parseFloat(String(v == null ? '' : v).replace(',', '.')); return isFinite(n) ? n : 0; };
  const num = (n, d) => n.toLocaleString(S.locale, {maximumFractionDigits: d == null ? 1 : d});
  const units = m2 => Math.max(1, Math.ceil(m2 / 12 - .35)); /* zelfde regel als units() in build.py */
  const woord = (n, w) => num(n, 0) + ' ' + S[w][n === 1 ? 0 : 1];
  const MAX_M2 = 5000, MAX_RUIMTES = 999, KWH = .041;
  const q = new URLSearchParams(location.search);

  /* ---------- menu, kleur en scroll-effect (op de Nederlandse pagina's doet shop.js dit) ---------- */
  if (!window.CF) {
    const mb = document.getElementById('menuBtn'), mn = document.getElementById('menu');
    const open = aan => { mn.hidden = !aan; mb.setAttribute('aria-expanded', aan); mb.setAttribute('aria-label', aan ? S.menuDicht : S.menu); };
    mb.addEventListener('click', () => open(mn.hidden));
    document.addEventListener('click', e => { if (!mn.hidden && (e.target.closest('#menu a') || !e.target.closest('nav.main'))) open(false); });
    addEventListener('keydown', e => { if (e.key === 'Escape' && !mn.hidden) { open(false); mb.focus(); } });
    matchMedia('(min-width:1000px)').addEventListener('change', e => { if (e.matches) open(false); });
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), {rootMargin: '0px 0px -8% 0px'});
    document.querySelectorAll('.rv').forEach(el => io.observe(el));
    const kleur = k => {
      root.dataset.kleur = k; try { localStorage.setItem('cf_kleur', k); } catch (e) {}
      const m = document.querySelector('meta[name=theme-color]'); if (m) m.content = k === 'zwart' ? '#0b0c0d' : '#eef0ee';
      document.querySelectorAll('[data-set-kleur]').forEach(b => b.setAttribute('aria-pressed', b.dataset.setKleur === k));
      document.querySelectorAll('select[name=kleur]').forEach(s => { if (!s.dataset.touched) s.value = k === 'zwart' ? 'Zwart' : 'Wit'; });
    };
    document.querySelectorAll('select[name=kleur]').forEach(s => s.addEventListener('change', () => s.dataset.touched = 1));
    kleur(root.dataset.kleur === 'zwart' ? 'zwart' : 'wit');
    document.addEventListener('click', e => { const b = e.target.closest('[data-set-kleur]'); if (b) kleur(b.dataset.setKleur); });
  }

  /* ---------- formulieren: eerst de eigen ontvanger, dan FormSubmit, anders een kant-en-klare e-mail ---------- */
  async function post(url, body) {
    const st = new AbortController(), t = setTimeout(() => st.abort(), 12000);
    try {
      const res = await fetch(url, {method: 'POST', headers: {Accept: 'application/json'}, body, signal: st.signal});
      const j = await res.json();
      return res.ok && String(j.success) === 'true';
    } catch (x) { return false; } finally { clearTimeout(t); }
  }
  /* de aanvraag in de taal van de bezoeker, voor als versturen niet lukt */
  const leesbaar = f => [...f.querySelectorAll('label')].map(l => {
    const e = l.querySelector('input:not([type=hidden]),select,textarea'); if (!e || !e.name || e.name[0] === '_') return '';
    const v = e.tagName === 'SELECT' ? (e.value ? e.selectedOptions[0].textContent : '') : e.value.trim();
    return v ? l.firstChild.textContent.trim() + ': ' + v : '';
  }).filter(Boolean).join('\n');
  document.querySelectorAll('form[data-form]').forEach(f => {
    const b = f.querySelector('[type=submit]'), fout = f.querySelector('[data-fout]'), was = b.textContent, dealer = f.dataset.form === 'dealer';
    const land = f.elements.land, noten = f.querySelectorAll('[data-landnoot]');
    if (land && noten.length) { const kijk = () => noten.forEach(n => { n.hidden = land.value !== n.dataset.landnoot; }); land.addEventListener('change', kijk); kijk(); }
    f.addEventListener('submit', async e => {
      e.preventDefault();
      if (b.disabled) return;
      b.disabled = true; b.textContent = S.bezig; fout.hidden = true;
      if (dealer) f.elements.formulier.value = f.elements._subject.value = 'Dealeraanvraag ' + land.value + ': ' + f.elements.organisatie.value.trim();
      const d = new URLSearchParams(new FormData(f));
      let ok = await post(EIGEN, d);
      if (!ok) { const d2 = new URLSearchParams(d); d2.set('_template', 'table'); d2.set('_autoresponse', dealer ? S.autoDealer : S.autoOfferte); ok = await post(RESERVE, d2); }
      if (ok) { meet(dealer ? 'dealeraanvraag-klaar' : 'projectofferte-klaar'); await new Promise(k => setTimeout(k, 250)); location.href = f.elements._next.value; return; }
      const regels = f.elements.regels ? '\n\n' + (f.dataset.regels || '') : '';
      fout.innerHTML = S.fout.replace('{mailto}', 'mailto:nick@gnc-systems.com?subject=' + encodeURIComponent(dealer ? S.onderwerpDealer : S.onderwerpOfferte) + '&amp;body=' + encodeURIComponent(leesbaar(f) + regels));
      fout.hidden = false; b.disabled = false; b.textContent = S.opnieuw;
    });
    addEventListener('pageshow', e => { if (e.persisted) { b.disabled = false; b.textContent = was; } });
  });

  /* ---------- korte rekenhulp ---------- */
  const naar = (rooms, m2, per, deel) => S.offerteUrl + '?rooms=' + rooms + '&m2=' + m2 + '&units=' + per + (deel ? '&part=1' : '');
  document.querySelectorAll('[data-kort]').forEach(s => {
    const m = s.querySelector('[name=m2]'), r = s.querySelector('[name=rooms]'), uit = s.querySelector('[data-uit]'), sub = s.querySelector('[data-sub]'), a = s.querySelector('[data-mee]'), tel = eenmaal('rekenhulp-snel');
    const reken = () => {
      const m2 = getal(m.value), n = Math.floor(getal(r.value));
      if (!(m2 > 0 && n > 0)) { zet(uit, S.vulIn); zet(sub, S.vulInSub); a.href = S.offerteUrl; return; }
      if (m2 > MAX_M2 || n > MAX_RUIMTES) { zet(uit, S.groot); zet(sub, S.grootSub); a.href = S.offerteUrl; return; }
      const per = units(m2); zet(uit, woord(per * n, 'unit')); zet(sub, n > 1 ? vul(S.perRuimteSub, {n: num(per, 0)}) : S.adviesSub); a.href = naar(n, m2, per);
    };
    s.addEventListener('input', () => { tel(); reken(); });
    s.querySelector('form').addEventListener('submit', e => { e.preventDefault(); location.href = a.href; });
    reken();
  });

  /* ---------- rekenhulp met plattegrond ---------- */
  function verdeling(n, L, B) {
    let best = 1, score = 1e9;
    for (let r = 1; r <= n; r++) { const k = Math.ceil(n / r), s = Math.abs(Math.log((L / k) / (B / r))) + (r * k - n) * .12; if (s < score) { score = s; best = r; } }
    const uit = [], basis = Math.floor(n / best), extra = n % best;
    for (let i = 0; i < best; i++) { const k = basis + (i < extra ? 1 : 0); for (let j = 0; j < k; j++) uit.push([(j + .5) / k * L, (i + .5) / best * B]); }
    return uit;
  }
  function tekening(L, B, n, deel) {
    const s = 600 / L, H = B * s, stap = .6 * s, t = Math.max(stap, 14), f = x => x.toFixed(1);
    let lijn = '';
    if (stap > 5) { for (let x = stap; x < 599.5; x += stap) lijn += `M${f(x)} 0V${f(H)}`; for (let y = stap; y < H - .5; y += stap) lijn += `M0 ${f(y)}H600`; }
    const snap = v => (Math.floor(v * s / stap) + .5) * stap;
    const fans = verdeling(n, deel ? L / 2 : L, B).map(([x, y]) => {
      const cx = Math.min(600 - t / 2, snap(x)), cy = Math.min(H - t / 2, snap(y)), a = t / 2;
      return `<g transform="translate(${f(cx)} ${f(cy)})"><rect x="${f(-a)}" y="${f(-a)}" width="${f(t)}" height="${f(t)}" rx="${f(t * .14)}" fill="currentColor"/><circle r="${f(a * .68)}" fill="none" stroke="#ff5a1f" stroke-width="${f(Math.max(1.5, t * .09))}"/><circle r="${f(a * .2)}" fill="#ff5a1f"/></g>`;
    }).join('');
    return `<svg viewBox="-1 -1 602 ${f(H + 2)}" role="img" aria-label="${vul(S.planAlt, {n: woord(n, 'unit')})}"><rect width="600" height="${f(H)}" rx="4" fill="none" stroke="currentColor" stroke-opacity=".5" stroke-width="1.5"/>${deel ? `<rect width="300" height="${f(H)}" fill="#ff5a1f" opacity=".16"/>` : ''}<path d="${lijn}" stroke="currentColor" stroke-opacity=".16" fill="none"/>${fans}</svg>`;
  }
  const A = document.getElementById('calc');
  if (A) {
    const f = A.querySelector('form'), v = n => f.elements.namedItem(n), d = n => A.querySelector('[data-' + n + ']'), tel = eenmaal('rekenhulp-aantal');
    ['length', 'width', 'm2', 'height', 'rooms'].forEach(n => { if (getal(q.get(n)) > 0) v(n).value = q.get(n); });
    if (q.get('m2')) v('size').value = 'm2';
    if (q.get('part') === '1') v('zone').value = 'part';
    const reken = () => {
      const opM2 = v('size').value === 'm2', deel = v('zone').value === 'part';
      d('lb').hidden = opM2; d('m2').hidden = !opM2;
      const l = getal(v('length').value), w = getal(v('width').value), h = getal(v('height').value), r = Math.floor(getal(v('rooms').value)), uren = getal(v('hours').value), dagen = getal(v('days').value);
      const m2 = Math.round((opM2 ? getal(v('m2').value) : l > 0 && w > 0 ? l * w : 0) * 10) / 10;
      const goed = m2 > 0 && h > 0 && r > 0, laag = goed && h <= 2.3, groot = goed && !laag && (m2 > MAX_M2 || r > MAX_RUIMTES), kan = goed && !laag && !groot;
      d('kan').hidden = !kan; d('niet').hidden = kan;
      if (!kan) { zet(d('niet'), laag ? S.laag : groot ? S.grootSub : S.vulInCalc); return; }
      const per = units(deel ? m2 * .5 : m2), n = per * r;
      zet(d('units'), num(n, 0)); zet(d('unitswoord'), S.unit[n === 1 ? 0 : 1] + (r > 1 ? vul(S.perRuimteKort, {n: num(per, 0)}) : ''));
      const stroomOk = uren > 0 && uren <= 24 && dagen > 0 && dagen <= 366;
      zet(d('kwh'), stroomOk ? num(n * KWH * uren * dagen, 0) + ' kWh' : ''); zet(d('kwhuitleg'), stroomOk ? vul(S.kwh, {uren: num(uren), dagen: num(dagen, 0)}) : S.kwhFout);
      zet(d('uitleg'), vul(deel ? S.uitlegDeel : S.uitleg, {m2: num(m2)}));
      const buiten = h < 2.5 || h > 2.8; d('let').hidden = !buiten; if (buiten) zet(d('let'), vul(S.buiten, {h: num(h, 2)}));
      const L = opM2 ? Math.sqrt(m2 * 1.4) : l, B = m2 / L, kort = Math.min(L, B), lang = Math.max(L, B), toon = per <= 60 && kort >= .6 && lang / kort < 8;
      d('plan').hidden = !toon;
      if (toon) { d('tek').innerHTML = tekening(lang, kort, per, deel); zet(d('schaal'), opM2 ? vul(S.schaalM2, {m2: num(m2)}) : vul(S.schaal, {l: num(lang, 2), b: num(kort, 2)})); }
      d('mee').href = naar(r, m2, per, deel);
      d('deel').dataset.url = S.calcUrl + '?' + new URLSearchParams({...(opM2 ? {m2} : {length: l, width: w}), height: h, rooms: r, ...(deel ? {part: 1} : {})});
    };
    f.addEventListener('input', () => { tel(); reken(); });
    f.addEventListener('submit', e => { e.preventDefault(); A.querySelector('.rk-uit').scrollIntoView({behavior: 'smooth', block: 'start'}); });
    d('deel').addEventListener('click', async e => { const b = e.currentTarget, was = b.dataset.was || (b.dataset.was = b.textContent); if (await kopie(b.dataset.url)) { zet(b, S.linkKopie); setTimeout(() => zet(b, was), 2500); } });
    reken();
  }

  /* ---------- aanvraag per locatie ---------- */
  const P = document.getElementById('project');
  if (P && P.querySelector('[data-lijst]')) {
    const lijst = P.querySelector('[data-lijst]'), t = P.querySelector('template'), d = n => P.querySelector('[data-' + n + ']'), MAX = 20;
    const veld = (rij, n) => rij.querySelector('[data-v=' + n + ']');
    lijst.querySelectorAll('[name]').forEach(e => e.removeAttribute('name'));
    [...lijst.children].slice(1).forEach(r => r.remove());
    const reken = () => {
      const rijen = [...lijst.children]; let tot = 0; const nl = [], eigen = [];
      rijen.forEach((rij, i) => {
        const r = Math.max(0, Math.floor(getal(veld(rij, 'rooms').value))), m2 = Math.max(0, getal(veld(rij, 'm2').value)), u = veld(rij, 'units'), deel = !!rij.dataset.deel;
        const groot = m2 > MAX_M2 || r > MAX_RUIMTES;
        if (!u.dataset.zelf) u.value = m2 > 0 && !groot ? units(deel ? m2 / 2 : m2) : '';
        const per = groot ? 0 : Math.max(0, Math.floor(getal(u.value))), n = r * per; tot += n;
        zet(rij.querySelector('[data-nr]'), S.locatie[0] + ' ' + (i + 1));
        zet(rij.querySelector('[data-som]'), n ? woord(n, 'unit') + (deel ? ' · ' + S.deel : '') : groot ? S.samen : S.geenMaten);
        rij.querySelector('[data-weg]').hidden = rijen.length === 1;
        const kort = k => veld(rij, k).value.trim(), plek = (kort('name') || S.locatie[0] + ' ' + (i + 1)) + (kort('city') ? ', ' + kort('city') : '');
        nl.push(`${i + 1}. ${plek}: ${r || '?'} ruimtes van ${m2 || '?'} m², ${per || '?'} per ruimte${deel ? ' (deel van de ruimte)' : ''}, samen ${n || 'volgt'}`);
        eigen.push(`${i + 1}. ${plek}: ${r || '?'} x ${m2 || '?'} m², ${n ? woord(n, 'unit') : S.geenMaten}`);
      });
      zet(d('units'), num(tot, 0)); zet(d('unitswoord'), vul(S.voorLocaties, {unit: S.unit[tot === 1 ? 0 : 1], loc: num(rijen.length, 0) + ' ' + (w => S.taal === 'de' ? w : w.toLowerCase())(S.locatie[rijen.length === 1 ? 0 : 1])}));
      P.elements.formulier.value = P.elements._subject.value = `Projectofferte ${S.taal.toUpperCase()}: ` + (tot ? tot + ' units, ' : 'maten volgen, ') + rijen.length + (rijen.length === 1 ? ' locatie' : ' locaties');
      P.elements.regels.value = nl.join('\n') + (tot ? '\nSamen ' + tot + ' units' : ''); P.dataset.regels = eigen.join('\n');
      d('bij').hidden = rijen.length >= MAX; d('vol').hidden = rijen.length < MAX;
    };
    P.addEventListener('input', e => { const w = e.target.dataset.v, rij = e.target.closest('.pr-rij');
      if (w === 'units') { e.target.dataset.zelf = e.target.value ? 'getypt' : ''; delete rij.dataset.deel; }
      if (w === 'm2' && veld(rij, 'units').dataset.zelf === 'link') veld(rij, 'units').dataset.zelf = '';
      if (w) reken();
    });
    P.addEventListener('click', e => {
      const weg = e.target.closest('[data-weg]');
      if (weg) { weg.closest('.pr-rij').remove(); reken(); lijst.lastElementChild.querySelector('input').focus(); }
      if (e.target.closest('[data-bij]') && lijst.children.length < MAX) { const rij = t.content.firstElementChild.cloneNode(true); lijst.append(rij); reken(); veld(rij, 'name').focus(); }
    });
    const eerste = lijst.children[0], uL = Math.floor(getal(q.get('units'))), mL = getal(q.get('m2'));
    if (getal(q.get('rooms')) > 0) veld(eerste, 'rooms').value = Math.floor(getal(q.get('rooms')));
    if (mL > 0) { veld(eerste, 'm2').value = mL; d('over').hidden = false; }
    if (q.get('part') === '1') eerste.dataset.deel = 1;
    if (uL > 0 && !(mL > 0 && uL === units(eerste.dataset.deel ? mL / 2 : mL))) { veld(eerste, 'units').value = uL; veld(eerste, 'units').dataset.zelf = 'link'; }
    reken();
  }

  /* ---------- kopiëren ---------- */
  async function kopie(tekst) {
    try { await navigator.clipboard.writeText(tekst); return true; } catch (e) {}
    const a = document.createElement('textarea'); a.value = tekst; a.style.cssText = 'position:fixed;left:-9999px'; document.body.append(a); a.select();
    let ok = false; try { ok = document.execCommand('copy'); } catch (e) {} a.remove(); return ok;
  }
  const bk = document.getElementById('kopieKnop');
  if (bk) bk.addEventListener('click', async () => {
    const ok = await kopie(document.getElementById('kopieTekst').value), was = bk.dataset.was || (bk.dataset.was = bk.textContent);
    zet(bk, ok ? S.gekopieerd : S.kopieFout); setTimeout(() => zet(bk, was), 2800);
  });
})();
