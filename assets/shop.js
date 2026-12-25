/* Ceilingflow · kleurthema, scroll-animaties, winkelmandje (Shopify cart-permalink) en offerteformulier */
const CEILINGFLOW = {
  SHOP: 'https://5wkm0h-xs.myshopify.com',
  VARIANT_WIT: '66312769339741',     // vul hier het Shopify variant-id van Wit in (alleen cijfers)
  VARIANT_ZWART: '66312769372509', // vul hier het Shopify variant-id van Zwart in (alleen cijfers)
  PRICE_EX: 299,
  PRICE_INC: 361.79,
  FORM_EIGEN: 'https://formulier.1v1battles.com/sn/ceilingflow', // eigen ontvanger: bewaart, stuurt push en mail
  FORM_RESERVE: 'https://formsubmit.co/ajax/nick@gnc-systems.com', // als de eigen ontvanger niet "ontvangen" teruggeeft
  NEXT: 'https://ceilingflow.nl/bedankt/'
};

(function () {
  const C = CEILINGFLOW;
  const BASE = document.currentScript.src.replace(/assets\/shop\.js.*$/, '');
  const COLORS = [
    {k: 'wit', n: 'Wit', v: C.VARIANT_WIT, sw: '#f4f4f2'},
    {k: 'zwart', n: 'Zwart', v: C.VARIANT_ZWART, sw: '#151617'}
  ];
  const byK = Object.fromEntries(COLORS.map(c => [c.k, c]));
  /* producten in het mandje: de twee Ceilingflow-kleuren + luchtreinigers (prijzen incl. btw) */
  const ITEMS = Object.fromEntries([
    ...COLORS.map(c => [c.k, {k: c.k, v: c.v, nm: 'Ceilingflow', sub: c.n, inc: C.PRICE_INC, img: c.k}]),
    ['lr600', {k: 'lr600', v: '65752934711645', nm: 'Luchtreiniger Groot', sub: 'H13 HEPA · 42 tot 74 m²', inc: 359, img: 'lr600'}],
    ['lr125', {k: 'lr125', v: '65752934482269', nm: 'Luchtreiniger Klein', sub: 'H13 HEPA · 8 tot 15 m²', inc: 132, img: 'lr125'}]
  ]);
  ITEMS.wit.inc = ITEMS.zwart.inc = C.PRICE_INC;
  const exOf = i => Math.round(i.inc / 1.21 * 100) / 100;
  const READY = COLORS.every(c => /^\d+$/.test(String(c.v)));
  const eur = n => '€' + n.toLocaleString('nl-NL', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const root = document.documentElement;

  /* ---------- kleurthema ---------- */
  function getKleur() {
    const p = new URLSearchParams(location.search).get('kleur');
    if (byK[p]) return p;
    try { const s = localStorage.getItem('cf_kleur'); if (byK[s]) return s; } catch (e) {}
    return 'wit';
  }
  function setKleur(k) {
    if (!byK[k]) return;
    root.dataset.kleur = k;
    try { localStorage.setItem('cf_kleur', k); } catch (e) {}
    const m = document.querySelector('meta[name=theme-color]'); if (m) m.content = k === 'zwart' ? '#0b0c0d' : '#eef0ee';
    document.querySelectorAll('[data-set-kleur]').forEach(b => b.setAttribute('aria-pressed', b.dataset.setKleur === k));
    document.querySelectorAll('[data-kleur-naam]').forEach(s => s.textContent = byK[k].n);
    document.querySelectorAll('select[name=kleur]').forEach(s => { if (!s.dataset.touched) s.value = byK[k].n; });
    document.dispatchEvent(new CustomEvent('cf:kleur', {detail: k}));
  }
  setKleur(getKleur());
  document.addEventListener('click', e => { const b = e.target.closest('[data-set-kleur]'); if (b) setKleur(b.dataset.setKleur); });
  document.querySelectorAll('select[name=kleur]').forEach(s => s.addEventListener('change', () => s.dataset.touched = 1));

  /* ---------- menu op mobiel ---------- */
  const mb = document.getElementById('menuBtn'), mn = document.getElementById('menu');
  if (mb && mn) {
    const zet = aan => { mn.hidden = !aan; mb.setAttribute('aria-expanded', aan); mb.setAttribute('aria-label', aan ? 'Menu sluiten' : 'Menu'); };
    mb.addEventListener('click', () => zet(mn.hidden));
    document.addEventListener('click', e => { if (!mn.hidden && (e.target.closest('#menu a') || !e.target.closest('nav.main'))) zet(false); });
    addEventListener('keydown', e => { if (e.key === 'Escape' && !mn.hidden) { zet(false); mb.focus(); } });
    matchMedia('(min-width:1000px)').addEventListener('change', e => { if (e.matches) zet(false); });
  }

  /* ---------- scroll-reveal ---------- */
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), {rootMargin: '0px 0px -8% 0px'});
  document.querySelectorAll('.rv').forEach(el => io.observe(el));

  /* ---------- formulier ---------- */
  /* Eerst de eigen ontvanger, dan FormSubmit. Alleen bij een duidelijk "ontvangen" volgt de bedanktpagina.
     Lukt geen van beide, dan ziet de bezoeker dat en staat de aanvraag klaar als e-mail. */
  const AUTO = 'Bedankt voor je offerteaanvraag bij Ceilingflow. Je krijgt binnen 1 werkdag antwoord met de aantallen per ruimte en de prijs. Heb je een plattegrond bij de hand? Beantwoord dan deze mail of bel +31 6 34 33 38 09. Met vriendelijke groet, Ceilingflow · https://ceilingflow.nl';
  async function post(url, body) {
    const st = new AbortController(), t = setTimeout(() => st.abort(), 12000);
    try {
      const res = await fetch(url, {method: 'POST', headers: {Accept: 'application/json'}, body, signal: st.signal});
      const j = await res.json();
      return res.ok && String(j.success) === 'true';
    } catch (x) { return false; } finally { clearTimeout(t); }
  }
  document.querySelectorAll('form[data-offerte]').forEach(f => {
    const el = n => f.querySelector('[name=' + n + ']');
    f.addEventListener('submit', async e => {
      e.preventDefault();
      const b = f.querySelector('[type=submit]'), fout = f.querySelector('[data-fout]');
      if (b.disabled) return;
      b.disabled = true; b.textContent = 'Bezig met versturen'; fout.hidden = true;
      const d = new URLSearchParams(new FormData(f));
      let ok = await post(C.FORM_EIGEN, d);
      if (!ok) {
        const d2 = new URLSearchParams(d); d2.set('_template', 'table'); d2.set('_autoresponse', AUTO);
        ok = await post(C.FORM_RESERVE, d2);
      }
      if (ok) {
        if (f.dataset.klaar) { try { umami.track(f.dataset.klaar); } catch (x) {} await new Promise(k => setTimeout(k, 250)); }
        location.href = C.NEXT; return;
      }
      const tekst = [...d].filter(([k, v]) => v && k[0] !== '_').map(([k, v]) => k.replace(/_/g, ' ') + ': ' + v).join('\n');
      fout.innerHTML = 'Versturen lukte niet. <a href="mailto:nick@gnc-systems.com?subject=' + encodeURIComponent(d.get('_subject') || 'Offerteaanvraag Ceilingflow') + '&body=' + encodeURIComponent(tekst) + '">Stuur je aanvraag als e-mail</a>, alles staat al ingevuld. Bellen kan ook: <a href="tel:+31634333809">+31 6 34 33 38 09</a>.';
      fout.hidden = false; b.disabled = false; b.textContent = 'Opnieuw proberen';
    });
    /* advies: 1 unit per 12 m² (fabrikant). Vult het aantal units in zolang de bezoeker dat zelf niet deed. */
    const adv = f.querySelector('[data-advies]'), a = el('aantal'), pr = el('product');
    if (!adv) return;
    a.addEventListener('input', () => a.dataset.touched = a.value ? 1 : '');
    const reken = () => {
      const r = parseInt(el('ruimtes').value), m = parseFloat(el('m2_per_ruimte').value), lr = pr.value === 'Luchtreiniger';
      el('kleur').disabled = lr; f.querySelector('[data-kleurveld]').hidden = lr;
      adv.hidden = lr || !(r > 0 && m > 0);
      if (adv.hidden) { if (!a.dataset.touched) a.value = ''; return; }
      const per = Math.max(1, Math.ceil(m / 12 - .35)), n = per * r;
      adv.textContent = `Advies bij 1 unit per 12 m²: ${per} ${per === 1 ? 'plafondventilator' : 'plafondventilatoren'} per ruimte, samen ${n} ${n === 1 ? 'unit' : 'units'}.` + (n < 25 ? ` Dat is €${(n * C.PRICE_EX).toLocaleString('nl-NL')} excl. btw, zonder verzending.` : ' Vanaf 25 units rekenen we met een staffelprijs.');
      if (!a.dataset.touched) a.value = n;
    };
    ['ruimtes', 'm2_per_ruimte', 'product'].forEach(n => el(n).addEventListener('input', reken));
    reken();
  });
  addEventListener('pageshow', e => { if (e.persisted) document.querySelectorAll('form[data-offerte] [type=submit]').forEach(b => { b.disabled = false; b.textContent = 'Offerte aanvragen'; }); });
  document.addEventListener('click', e => { const x = e.target.closest('[data-locatie]'); if (x) document.querySelectorAll('form[data-offerte] select[name=locatie]').forEach(l => l.value = x.dataset.locatie); });
  /* plakbalk weg zolang het formulier in beeld is */
  const off = document.getElementById('offerte');
  if (off) new IntersectionObserver(([e]) => root.classList.toggle('bij-offerte', e.isIntersecting), {rootMargin: '0px 0px -20% 0px'}).observe(off);
  function toOfferte(k, q) {
    const f = document.querySelector('form[data-offerte]');
    if (!f) { location.href = BASE + '?kleur=' + k + '&aantal=' + q + '#offerte'; return; }
    const p = f.querySelector('select[name=product]'); if (p.value === 'Luchtreiniger') { p.value = 'Plafondventilator'; p.dispatchEvent(new Event('input')); }
    const s = f.querySelector('select[name=kleur]'); if (s) { s.value = byK[k].n; s.dataset.touched = 1; }
    const a = f.querySelector('[name=aantal]'); if (a && q) { a.value = q; a.dataset.touched = 1; }
    f.closest('section').scrollIntoView({behavior: 'smooth'});
    setTimeout(() => { const i = f.querySelector('input[name=naam]'); if (i) i.focus({preventScroll: true}); }, 700);
  }
  const qp = new URLSearchParams(location.search).get('aantal');
  if (qp) document.querySelectorAll('form[data-offerte] [name=aantal]').forEach(a => { a.value = Math.max(1, parseInt(qp) || 1); a.dataset.touched = 1; });

  /* ---------- winkelmandje ---------- */
  let cart = [];
  try { cart = JSON.parse(localStorage.getItem('cf_cart') || '[]').filter(l => ITEMS[l.k] && l.q > 0); } catch (e) {}
  const save = () => { try { localStorage.setItem('cf_cart', JSON.stringify(cart)); } catch (e) {} render(); };
  const count = () => cart.reduce((s, l) => s + l.q, 0);
  /* locale: zonder dit opent de kassa in het Engels. Volgt de taal van de pagina. */
  const checkoutUrl = lines => C.SHOP + '/cart/' + lines.map(l => ITEMS[l.k].v + ':' + l.q).join(',') + '?locale=' + (root.lang || 'nl').slice(0, 2);
  function add(k, q) {
    if (!ITEMS[k]) return;
    if (!READY && byK[k]) { toOfferte(k, q); return; }
    const l = cart.find(x => x.k === k);
    if (l) l.q = Math.min(99, l.q + q); else cart.push({k, q: Math.min(99, q)});
    save(); open();
  }
  function setQ(k, q) { cart = cart.map(l => l.k === k ? {...l, q} : l).filter(l => l.q > 0); save(); }

  const css = `
  .cfc-ov{position:fixed;inset:0;z-index:200;background:rgba(5,6,7,.5);backdrop-filter:blur(4px);opacity:0;pointer-events:none;transition:opacity .5s}
  .cfc-ov.open{opacity:1;pointer-events:auto}
  .cfc{position:fixed;top:0;right:0;bottom:0;z-index:201;width:min(440px,100%);background:#f6f7f5;color:#0d0f10;display:flex;flex-direction:column;transform:translateX(105%);transition:transform .7s cubic-bezier(.16,1,.3,1),visibility 0s .7s;visibility:hidden;font-family:'Inter Tight',Inter,system-ui,sans-serif}
  .cfc.open{transform:none;visibility:visible;transition:transform .7s cubic-bezier(.16,1,.3,1);box-shadow:-30px 0 80px -30px rgba(0,0,0,.4)}
  .cfc-h{display:flex;justify-content:space-between;align-items:center;padding:calc(20px + env(safe-area-inset-top)) 24px 18px;border-bottom:1px solid rgba(0,0,0,.1)}
  .cfc-h b{font-size:26px;letter-spacing:-.04em}
  .cfc-h button{background:none;border:0;font-size:30px;line-height:1;cursor:pointer;opacity:.6}
  .cfc-l{flex:1;overflow:auto;padding:6px 24px}
  .cfc-i{display:grid;grid-template-columns:76px 1fr auto;gap:14px;align-items:center;padding:18px 0;border-bottom:1px solid rgba(0,0,0,.08)}
  .cfc-i img{width:76px;height:76px;border-radius:16px;object-fit:contain;background:#e6e8e5}
  .cfc-i .nm{font-weight:600}
  .cfc-i .cl{font-size:13px;opacity:.65}
  .cfc-q{display:inline-flex;align-items:center;margin-top:8px;border-radius:999px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.18)}
  .cfc-q button{width:44px;height:40px;border:0;background:none;cursor:pointer;font-size:16px}
  .cfc-q span{min-width:24px;text-align:center;font-weight:600;font-size:14px}
  .cfc-i .pr{text-align:right;font-weight:600}
  .cfc-i .rm{display:block;margin-top:8px;font-size:12px;opacity:.55;background:none;border:0;cursor:pointer;text-decoration:underline}
  .cfc-e{padding:60px 0;text-align:center;opacity:.7}
  .cfc-f{padding:20px 24px calc(24px + env(safe-area-inset-bottom));border-top:1px solid rgba(0,0,0,.1);background:#fff}
  .cfc-row{display:flex;justify-content:space-between;font-size:15px;margin-bottom:6px}
  .cfc-row.t{font-size:22px;font-weight:600;margin:10px 0 4px}
  .cfc-s{font-size:12px;opacity:.6;margin-bottom:14px}
  .cfc-go{display:flex;align-items:center;justify-content:center;width:100%;padding:18px;border-radius:999px;background:#ff5a1f;color:#fff;font-weight:600;font-size:15px;text-decoration:none}
  .cfc-go[aria-disabled=true]{opacity:.35;pointer-events:none}
  .cfc-bump{animation:cfcb .6s cubic-bezier(.16,1,.3,1)}
  @keyframes cfcb{40%{transform:scale(1.35)}}
  [data-cart-count]:empty{display:none}`;
  document.head.insertAdjacentHTML('beforeend', `<style>${css}</style>`);
  document.body.insertAdjacentHTML('beforeend', `
    <div class="cfc-ov" id="cfcOv"></div>
    <aside class="cfc" id="cfc" aria-label="Winkelmandje" aria-hidden="true">
      <div class="cfc-h"><b>Je mandje</b><button type="button" aria-label="Sluiten" data-cart-close>×</button></div>
      <div class="cfc-l" id="cfcL"></div>
      <div class="cfc-f">
        <div class="cfc-row"><span>Subtotaal excl. btw</span><span id="cfcEx">€0</span></div>
        <div class="cfc-row t"><span>Incl. btw</span><span id="cfcInc">€0</span></div>
        <div class="cfc-s">Verzending per bestelling: Nederland €9,50, België €18,50. Je ziet de kosten in de kassa voordat je betaalt. Je rekent af in de Shopify-kassa van onze eigen webwinkel, daar staat een andere winkelnaam.</div>
        <a class="cfc-go" id="cfcGo" href="#">Veilig afrekenen</a>
      </div>
    </aside>`);
  const el = document.getElementById('cfc'), ov = document.getElementById('cfcOv'), L = document.getElementById('cfcL');
  function render() {
    const n = count();
    document.querySelectorAll('[data-cart-count]').forEach(b => { const o = b.textContent; b.textContent = n || ''; if (n && o !== String(n)) { b.classList.remove('cfc-bump'); void b.offsetWidth; b.classList.add('cfc-bump'); } });
    L.innerHTML = cart.length ? cart.map(l => { const c = ITEMS[l.k]; return `
      <div class="cfc-i"><img src="${BASE}img/${c.img}.webp" alt="">
        <div><div class="nm">${c.nm}</div><div class="cl">${c.sub}</div>
          <div class="cfc-q"><button type="button" data-q="${l.k}" data-d="-1" aria-label="Minder">−</button><span>${l.q}</span><button type="button" data-q="${l.k}" data-d="1" aria-label="Meer">+</button></div></div>
        <div class="pr">${eur(exOf(c) * l.q)}<button type="button" class="rm" data-rm="${l.k}">Verwijder</button></div></div>`; }).join('')
      : '<div class="cfc-e">Je mandje is nog leeg.</div>';
    document.getElementById('cfcEx').textContent = eur(cart.reduce((s, l) => s + exOf(ITEMS[l.k]) * l.q, 0));
    document.getElementById('cfcInc').textContent = eur(cart.reduce((s, l) => s + ITEMS[l.k].inc * l.q, 0));
    const go = document.getElementById('cfcGo'); go.href = cart.length ? checkoutUrl(cart) : '#'; go.setAttribute('aria-disabled', !cart.length);
  }
  L.addEventListener('click', e => {
    const q = e.target.closest('[data-q]'), r = e.target.closest('[data-rm]');
    if (q) { const l = cart.find(x => x.k === q.dataset.q); setQ(l.k, Math.min(99, l.q + +q.dataset.d)); }
    if (r) setQ(r.dataset.rm, 0);
  });
  function open() { el.classList.add('open'); ov.classList.add('open'); el.setAttribute('aria-hidden', 'false'); }
  function close() { el.classList.remove('open'); ov.classList.remove('open'); el.setAttribute('aria-hidden', 'true'); }
  ov.addEventListener('click', close);
  document.addEventListener('click', e => {
    if (e.target.closest('[data-cart-open]')) { e.preventDefault(); open(); }
    if (e.target.closest('[data-cart-close]')) close();
    const o = e.target.closest('[data-offerte-knop]'); if (o) { e.preventDefault(); toOfferte(root.dataset.kleur, 0); }
  });
  addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
  addEventListener('storage', e => { if (e.key === 'cf_cart') { try { cart = JSON.parse(e.newValue || '[]'); } catch (x) {} render(); } });
  document.querySelectorAll('.cartbtn').forEach(b => b.hidden = !READY);
  /* koopknoppen tonen "Offerte aanvragen" zolang de variant-id's ontbreken */
  if (!READY) document.querySelectorAll('[data-koop-label]').forEach(b => b.textContent = 'Offerte aanvragen');
  render();

  window.CF = {COLORS, ITEMS, READY, add, open, close, checkoutUrl, eur, setKleur, toOfferte, C};
})();

/* ---------- rekenen: overal dezelfde regel als units() in build.py ---------- */
(function () {
  const C = CF.C, KWH = .041, STAFFEL = 25, MAX_M2 = 5000, MAX_RUIMTES = 999;
  const getal = v => { const n = parseFloat(String(v == null ? '' : v).replace(',', '.')); return isFinite(n) ? n : 0; };
  const units = m2 => Math.max(1, Math.ceil(m2 / 12 - .35));
  const heel = n => Math.round(n).toLocaleString('nl-NL');
  const woord = (n, een, meer) => heel(n) + ' ' + (n === 1 ? een : meer);
  const link = (ruimtes, m2, per, deel) => '/projectofferte/?ruimtes=' + ruimtes + '&m2=' + m2 + '&units=' + per + (deel ? '&deel=1' : '');
  const meet = (naam, el) => { let al; return () => { if (al) return; al = 1; try { umami.track(naam, el ? {plek: el} : undefined); } catch (e) {} }; };
  Object.assign(CF, {getal, units, heel, woord, link, meet, KWH, STAFFEL, MAX_M2, MAX_RUIMTES});

  /* korte rekenhulp: grootte en aantal ruimtes, meteen units en prijs */
  document.querySelectorAll('[data-snel]').forEach(s => {
    const m = s.querySelector('[name=m2]'), r = s.querySelector('[name=ruimtes]'), uit = s.querySelector('[data-uit]'), sub = s.querySelector('[data-sub]'), a = s.querySelector('[data-mee]');
    const tel = meet('rekenhulp-snel', s.dataset.snel);
    const reken = () => {
      const m2 = getal(m.value), n = Math.floor(getal(r.value));
      if (!(m2 > 0 && n > 0)) { uit.textContent = 'Vul je maten in'; sub.textContent = 'Dan zie je hier het aantal units en de prijs.'; a.href = '/projectofferte/'; return; }
      if (m2 > MAX_M2 || n > MAX_RUIMTES) { uit.textContent = 'We rekenen graag met je mee'; sub.textContent = 'Voor zo\'n groot project maken we de berekening samen met jou. Vraag een offerte aan of bel ons.'; a.href = '/projectofferte/'; return; }
      const per = units(m2), t = per * n;
      uit.textContent = woord(t, 'unit', 'units') + ' · €' + heel(t * C.PRICE_EX);
      sub.textContent = (n > 1 ? per + ' per ruimte. ' : '') + 'Prijs excl. btw en verzendkosten.' + (t >= STAFFEL ? ' Vanaf 25 units krijg je in de offerte een staffelprijs.' : '');
      a.href = link(n, m2, per);
    };
    s.addEventListener('input', () => { tel(); reken(); });
    s.querySelector('form').addEventListener('submit', e => { e.preventDefault(); location.href = a.href; });
    reken();
  });
})();
