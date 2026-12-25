"""Pagina's in andere talen en de dealerpagina's. De teksten staan per taal in intl_en.py, intl_fr.py en intl_nl.py.
Geen prijzen en geen bestelknop: een dealer bepaalt zijn eigen prijs. build.py roept paginas() aan."""
import html, json, re

# welke pagina hoort bij welke, per taal: bron voor hreflang en de taalkeuze
ROUTES = {
    'home': {'nl': '/', 'en': '/en/', 'fr': '/fr/', 'de': '/de/'},
    'schools': {'nl': '/scholen/', 'en': '/en/schools/', 'fr': '/fr/ecoles-creches/', 'de': '/de/schulen/'},
    'calc': {'nl': '/rekenhulp/', 'en': '/en/calculator/', 'fr': '/fr/calculateur/', 'de': '/de/rechner/'},
    'spec': {'nl': '/installateur/', 'en': '/en/specification/', 'fr': '/fr/cctp/', 'de': '/de/ausschreibungstext/'},
    'dealers': {'nl': '/dealers/', 'en': '/en/dealers/', 'fr': '/fr/distributeurs/', 'de': '/de/haendler/'},
    'quote': {'nl': '/projectofferte/', 'en': '/en/quote/', 'fr': '/fr/devis/', 'de': '/de/anfrage/'},
    'privacy': {'nl': '/privacy/', 'en': '/en/privacy/', 'fr': '/fr/confidentialite/', 'de': '/de/datenschutz/'},
    'thanks': {'nl': '/bedankt/', 'en': '/en/thank-you/', 'fr': '/fr/merci/', 'de': '/de/danke/'},
}
LIVE = ['nl', 'en', 'fr']
NAAM = {'nl': 'Nederlands', 'en': 'English', 'fr': 'Français', 'de': 'Deutsch'}
LOCALE = {'nl': 'nl_NL', 'en': 'en_GB', 'fr': 'fr_FR', 'de': 'de_DE'}
FILES = {'nl': {'blad': 'ceilingflow-productblad.pdf', 'tekst': 'ceilingflow-bestektekst'},
         'en': {'blad': 'ceilingflow-data-sheet-en.pdf', 'tekst': 'ceilingflow-specification-en'},
         'fr': {'blad': 'ceilingflow-fiche-technique-fr.pdf', 'tekst': 'ceilingflow-cctp-fr'},
         'de': {'blad': 'ceilingflow-datenblatt-de.pdf', 'tekst': 'ceilingflow-ausschreibungstext-de'}}
# waarde in het formulier is Nederlands, zodat de aanvraag voor ons leesbaar blijft
LANDEN = {
    'Nederland': ('Nederland', 'Netherlands', 'Pays-Bas', 'Niederlande'), 'België': ('België', 'Belgium', 'Belgique', 'Belgien'), 'Luxemburg': ('Luxemburg', 'Luxembourg', 'Luxembourg', 'Luxemburg'),
    'Frankrijk': ('Frankrijk', 'France', 'France', 'Frankreich'), 'Duitsland': ('Duitsland', 'Germany', 'Allemagne', 'Deutschland'), 'Oostenrijk': ('Oostenrijk', 'Austria', 'Autriche', 'Österreich'),
    'Zwitserland': ('Zwitserland', 'Switzerland', 'Suisse', 'Schweiz'), 'Verenigd Koninkrijk': ('Verenigd Koninkrijk', 'United Kingdom', 'Royaume-Uni', 'Vereinigtes Königreich'), 'Ierland': ('Ierland', 'Ireland', 'Irlande', 'Irland'),
    'Spanje': ('Spanje', 'Spain', 'Espagne', 'Spanien'), 'Portugal': ('Portugal', 'Portugal', 'Portugal', 'Portugal'), 'Italië': ('Italië', 'Italy', 'Italie', 'Italien'), 'Malta': ('Malta', 'Malta', 'Malte', 'Malta'),
    'Denemarken': ('Denemarken', 'Denmark', 'Danemark', 'Dänemark'), 'Zweden': ('Zweden', 'Sweden', 'Suède', 'Schweden'), 'Noorwegen': ('Noorwegen', 'Norway', 'Norvège', 'Norwegen'), 'Finland': ('Finland', 'Finland', 'Finlande', 'Finnland'),
    'Estland': ('Estland', 'Estonia', 'Estonie', 'Estland'), 'Letland': ('Letland', 'Latvia', 'Lettonie', 'Lettland'), 'Litouwen': ('Litouwen', 'Lithuania', 'Lituanie', 'Litauen'),
    'Polen': ('Polen', 'Poland', 'Pologne', 'Polen'), 'Tsjechië': ('Tsjechië', 'Czechia', 'Tchéquie', 'Tschechien'), 'Slowakije': ('Slowakije', 'Slovakia', 'Slovaquie', 'Slowakei'), 'Hongarije': ('Hongarije', 'Hungary', 'Hongrie', 'Ungarn'),
    'Slovenië': ('Slovenië', 'Slovenia', 'Slovénie', 'Slowenien'), 'Kroatië': ('Kroatië', 'Croatia', 'Croatie', 'Kroatien'), 'Roemenië': ('Roemenië', 'Romania', 'Roumanie', 'Rumänien'), 'Bulgarije': ('Bulgarije', 'Bulgaria', 'Bulgarie', 'Bulgarien'),
    'Griekenland': ('Griekenland', 'Greece', 'Grèce', 'Griechenland'), 'Cyprus': ('Cyprus', 'Cyprus', 'Chypre', 'Zypern'),
}
TAAL_NR = {'nl': 0, 'en': 1, 'fr': 2, 'de': 3}
BEDRIJFSSOORT = ('Groothandel', 'Webwinkel', 'Installateur', 'Plafondbedrijf', 'Leverancier scholen en kinderopvang', 'Anders')
AANTALLEN = ('1 tot 24', '25 tot 99', '100 of meer')
LOCATIES = ('School', 'Kinderopvang', 'Zorginstelling', 'Kantoor of praktijk', 'Winkel of showroom', 'Anders')
KLEUREN = ('Wit', 'Zwart', 'Beide')

b = None  # de module build, gezet door paginas()


def route(pad):
    return next((k for k, r in ROUTES.items() if any(r[t] == pad for t in LIVE)), None)


def hreflang(pad):
    k = route(pad)
    if k in (None, 'thanks'):
        return ''
    r = ROUTES[k]
    return '\n'.join(f'<link rel="alternate" hreflang="{t}" href="https://ceilingflow.nl{r[t]}">' for t in LIVE) + f'\n<link rel="alternate" hreflang="x-default" href="https://ceilingflow.nl{r["en"]}">'


def taalkeuze(pad, taal):
    """NL, EN, FR: naar dezelfde pagina in die taal en anders naar de beginpagina."""
    k = route(pad) or 'home'
    k = 'home' if k == 'thanks' else k
    los = ''.join(f'<a href="{ROUTES[k][t]}" hreflang="{t}" lang="{t}" title="{NAAM[t]}"{" aria-current=" + chr(34) + "true" + chr(34) if t == taal else ""}>{t.upper()}</a>' for t in LIVE)
    return f'<span class="talen" role="group" aria-label="{dict(nl="Taal", en="Language", fr="Langue", de="Sprache")[taal]}">{los}</span>'


def net(x, taal):
    """Vaste spaties tussen getal en eenheid; in het Frans ook voor dubbele leestekens."""
    if isinstance(x, str):
        x = re.sub(r'(?<=\d) (?=(?:mm|cm|kg|kWh|W|V|dB\(A\)|m³|m²|m|Hz|°C)(?![\w³²]))', '\u00a0', x)
        x = re.sub(r'\b(\d+) x (\d)', '\\1\u00a0x\u00a0\\2', x)
        if taal == 'fr':
            x = re.sub(r' (?=[?!:;»])|(?<=\d) (?=\d{3}\b)', '\u00a0', x).replace('« ', '«\u00a0').replace("'", '’')
        return x
    if isinstance(x, dict):
        return {k: net(v, taal) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(net(v, taal) for v in x)
    return x


def kaal(t):
    return re.sub(r'<[^>]+>', '', t)


# ---------- kop, menu en voet ----------
def kopblok(T, sleutel, extra='', faq=None, noindex=False):
    pad, taal = ROUTES[sleutel][T['taal']], T['taal']
    titel, oms = T['meta'][sleutel]
    ld = ''
    if faq:
        ld += b.ld({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": taal, "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if sleutel not in ('home', 'thanks'):
        ld += b.ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": T['home'], "item": b.URL + ROUTES['home'][taal]}, {"@type": "ListItem", "position": 2, "name": T['kruimel'][sleutel], "item": b.URL + pad}]})
    if sleutel == 'home':
        ld += b.ld({"@context": "https://schema.org", "@graph": [b.ORG, {**b.WEBSITE, "@id": b.URL + pad + '#website', "url": b.URL + pad, "inLanguage": taal}]})
    return b.head(titel, oms, pad, ('<meta name="robots" content="noindex">' if noindex else '') + (b.INDEX_CSS if sleutel == 'home' else '') + b.SCHOOL_CSS + b.ZAK_LINK() + (b.PROSE_CSS if sleutel in ('privacy', 'thanks') else '') + extra + ld, taal)


def url(T, sleutel):
    return ROUTES[sleutel][T['taal']]


def vul(T, t):
    """{home}, {schools}, {blad} en zo verder in teksten worden adressen."""
    for k in ROUTES:
        t = t.replace('{' + k + '}', url(T, k))
    return t.replace('{blad}', '/downloads/' + FILES[T['taal']]['blad']).replace('{mail}', b.MAIL).replace('{tel}', b.PHONE)


def nav(T, sleutel):
    if T['taal'] == 'nl':
        return b.nav(url(T, sleutel))
    pad = url(T, sleutel)
    cur = lambda k: ' aria-current="page"' if k == sleutel else ''
    balk = ''.join(f'<a href="{url(T, k)}"{cur(k)}>{t}</a>' for k, t in T['menu'] if k != 'quote')
    lijst = ''.join(f'<li><a href="{url(T, k)}"{cur(k)}>{t}</a></li>' for k, t in [('home', T['home'])] + T['menu'])
    return f'''<div class="topbar"><span>{T['topbalk']}</span>{taalkeuze(pad, T['taal'])}</div>
<nav class="main" aria-label="{T['menuwoord']}"><div class="wrap">
  <a class="logo" href="{url(T, 'home')}" aria-label="Ceilingflow {T['home'].lower()}">{b.LOGO}<span>Ceiling<i>flow</i></span></a>
  <div class="navl">{balk}</div>
  <div class="navr">
    <a class="btn acc" href="{url(T, 'quote')}">{T['navknop']}</a>
    <button class="menubtn" type="button" id="menuBtn" aria-label="{T['js']['menu']}" aria-expanded="false" aria-controls="menu"><i></i><i></i><i></i></button>
  </div>
</div>
<div class="menu" id="menu" hidden><div class="wrap">{taalkeuze(pad, T['taal'])}<ul>{lijst}</ul><p><a href="tel:+31634333809">{T['bel']} {b.PHONE}</a></p></div></div></nav>
'''


def footer(T):
    if T['taal'] == 'nl':
        return b.footer()
    v, blad = T['voet'], f'<li><a href="/downloads/{FILES[T["taal"]]["blad"]}" data-umami-event="productblad-download" data-umami-event-plek="voettekst-{T["taal"]}">{T["bladnaam"]}</a></li>'
    li = lambda ks: ''.join(f'<li><a href="{url(T, k)}">{t}</a></li>' for k, t in ks)
    bd = b.BEDRIJF
    return f'''<footer><div class="wrap">
  <div><a class="logo" href="{url(T, 'home')}" style="color:var(--ink)">{b.LOGO}<span>Ceiling<i>flow</i></span></a><p style="margin-top:14px;max-width:26em">{v['tekst']}</p></div>
  <div><h4>{v['product']}</h4><ul>{li(v['productlinks'])}{blad}</ul></div>
  <div><h4>{v['voor']}</h4><ul>{li(v['voorlinks'])}</ul></div>
  <div><h4>{v['zakelijk']}</h4><ul>{li(v['zakelijklinks'])}</ul></div>
  <div><h4>{'Kontakt' if T['taal'] == 'de' else 'Contact'}</h4><ul><li><a href="mailto:{b.MAIL}">{b.MAIL}</a></li><li><a href="tel:+31634333809">{b.PHONE}</a></li><li><a href="{url(T, 'privacy')}">{T['kruimel']['privacy']}</a></li></ul></div>
  <div class="big" aria-hidden="true">Ceilingflow</div>
  <p style="grid-column:1/-1;font-size:13px">{v['bedrijf'].format(naam='G&amp;C Systems B.V.', adres=f"{bd['straat']}, {bd['postcode']} {bd['plaats']}", kvk='KvK ' + bd['kvk'], btw=bd['btw'])}<br>© 2026 Ceilingflow</p>
</div></footer>
'''


def slot(T):
    """JSON met teksten voor form.js en het script zelf."""
    js = {'taal': T['taal'], 'offerteUrl': url(T, 'quote'), 'calcUrl': b.URL + url(T, 'calc'), **T['js']}
    return f'<script type="application/json" id="tekst">{json.dumps(js, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>\n<script src="/assets/form.js?v={b.versie("form.js")}"></script>\n</body>\n</html>\n'


# ---------- bouwstenen ----------
def kop(T, sleutel, onder=''):
    k = T[sleutel]['kop']
    kn = ''.join(f'<a class="btn {"acc" if i == 0 else "ghost"}" href="{vul(T, u)}">{t}</a>' for i, (t, u) in enumerate(k.get('knoppen', ())))
    return f'''<section class="sh"><div class="wrap">
  <div class="crumb"><a href="{url(T, 'home')}">{T['home']}</a> / {T['kruimel'][sleutel]}</div>
  <h1 class="h2 kleinkop" style="margin:0 0 18px">{k['h1']}</h1>
  <p class="lead">{vul(T, k['lead'])}</p>
  {f'<div class="row">{kn}</div>' if kn else ''}
  {onder}
</div></section>
'''


def sectie(kopje, inhoud, lead='', id_=''):
    i = f' id="{id_}"' if id_ else ''
    return f'<section class="sec2" style="padding-top:0;scroll-margin-top:70px"{i}><div class="wrap">\n  <h2 class="h2 rv mk">{kopje}</h2>\n  {f"<p class={chr(34)}lead rv{chr(34)} style={chr(34)}margin-top:18px{chr(34)}>{lead}</p>" if lead else ""}\n  {inhoud}\n</div></section>\n'


def eerlijk(T):
    e = T['eerlijk']
    return f'<section class="sec2" style="padding-top:0"><div class="wrap eerlijk rv"><div><h2 class="h2 mk">{e["kop"]}</h2></div><div>{"".join(f"<p>{x}</p>" for x in e["p"])}</div></div></section>\n'


def tekst(T, blok):
    return b.tekstblok(blok['kop'], [(a, vul(T, c)) for a, c in blok['delen']])


def faq(T, sleutel):
    q = ''.join(f'<details class="rv"><summary>{x}</summary><div class="a"><p>{vul(T, y)}</p></div></details>' for x, y in T[sleutel]['faq'])
    return f'<section id="faq" style="padding:clamp(70px,9vw,120px) 0"><div class="wrap" style="display:grid;gap:34px"><h2 class="h2 mk">{T["faqkop"]}</h2><div>{q}</div></div></section>\n'


def faq_items(T, sleutel):
    return [(x, kaal(vul(T, y))) for x, y in T[sleutel]['faq']]


def tabel(T, maten=(20, 30, 50, 70, 100)):
    t = T['tabel']
    rij = ''.join(f'<tr><td><b>{m} m²</b></td><td>{b.units(m)[0]}</td><td>{b.units(m)[1]}</td></tr>' for m in maten)
    return f'<div class="hv rv"><table><thead><tr>{"".join(f"<th>{x}</th>" for x in t["kop"])}</tr></thead><tbody>{rij}</tbody></table></div><p class="soft rv" style="margin-top:18px;max-width:52em">{t["noot"]}</p>'


def kort(T, m2=50, rooms=1):
    k, j = T['kort'], T['js']; per = b.units(m2)[0]; n = per * rooms
    return f'''<div class="snel rv" data-kort>
    <form class="snel-in" action="{url(T, 'quote')}" method="get"><label>{k['m2']}<input type="number" name="m2" value="{m2}" min="1" max="5000" step="any" inputmode="decimal"></label><label>{k['rooms']}<input type="number" name="rooms" value="{rooms}" min="1" max="999" inputmode="numeric"></label></form>
    <div class="snel-uit" aria-live="polite"><b data-uit>{n} {j['unit'][1]}</b><span data-sub>{j['perRuimteSub'].replace('{n}', str(per)) if rooms > 1 else j['adviesSub']}</span></div>
    <div class="snel-act"><a class="btn acc" data-mee href="{url(T, 'quote')}?rooms={rooms}&amp;m2={m2}&amp;units={per}">{k['knop']}</a><a href="{url(T, 'calc')}">{k['link']}</a></div>
  </div>'''


def stappen(items):
    return '<div class="st vier">' + ''.join(f'<div class="rv d{i}"><b>{i + 1}</b><p>{a}</p><span>{c}</span></div>' for i, (a, c) in enumerate(items)) + '</div>'


def video():
    return '<div class="vid rv"><video controls playsinline preload="none" poster="/img/installatie-poster.webp"><source src="/img/installatie.mp4" type="video/mp4"></video></div>'


def dl(paren):
    return '<dl class="specs">' + ''.join(f'<dt>{a}</dt><dd>{c}</dd>' for a, c in paren) + '</dl>'


def downloads(T, kaarten):
    f = FILES[T['taal']]
    adres = {'blad': (f['blad'], '', 'productblad-download'), 'docx': (f['tekst'] + '.docx', ' download', 'bestek-download'), 'txt': (f['tekst'] + '.txt', ' download', 'bestek-download')}
    return '<div class="dl">' + ''.join(f'<a href="/downloads/{adres[k][0]}"{adres[k][1]} data-umami-event="{adres[k][2]}" data-umami-event-plek="{T["taal"]}"><b>{a}</b><span>{c}</span></a>' for k, a, c in kaarten) + '</div>'


def afsluiter(T):
    e = T['eind']
    return f'''<section class="end" style="padding-top:0"><div class="wrap"><h2 class="h2">{e['kop']}</h2><p class="lead" style="margin:0 auto 30px">{e['p']}</p>
  <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn acc" href="{url(T, 'quote')}">{e['knop1']}</a><a class="btn ghost" href="{url(T, 'dealers')}">{e['knop2']}</a></div></div></section>
'''


def opties(waarden, labels):
    return ''.join(f'<option value="{w}">{l}</option>' for w, l in zip(waarden, labels))


def landen(T, zonder=(), anders=''):
    i = TAAL_NR[T['taal']]
    eerst = [x for x in T['landen_eerst'] if x not in zonder]
    plat = lambda x: LANDEN[x][i].translate(str.maketrans('ÉÖ', 'EO'))
    rest = sorted((x for x in LANDEN if x not in eerst and x not in zonder), key=plat)
    o = lambda xs: ''.join(f'<option value="{x}">{LANDEN[x][i]}</option>' for x in xs)
    return f'<option value="">{T["f"]["kies"]}</option>{o(eerst)}{o(rest)}' + (f'<option value="Ander land">{anders}</option>' if anders else '')


def landnoot(land, t):
    """Regel onder de landkeuze, alleen zichtbaar als dat land gekozen is (form.js)."""
    return f'<p class="advies" data-landnoot="{land}" hidden role="status">{t}</p>'


def formvoet(T, knop):
    f = T['f']
    return f'''<button class="btn acc" type="submit">{knop}</button>
      <p class="fout" data-fout hidden role="alert"></p>
      <p class="hint">{f['bellen']} <a href="tel:+31634333809">{b.PHONE}</a> · <a style="white-space:nowrap" href="mailto:{b.MAIL}">{b.MAIL}</a><br>{f['privacy']} <a href="{url(T, 'privacy')}">{T['kruimel']['privacy']}</a></p>'''


def verborgen(T, soort):
    return f'''<input type="hidden" name="formulier" value="{soort} via ceilingflow.nl{url(T, 'dealers' if soort == 'Dealeraanvraag' else 'quote')}">
    <input type="hidden" name="_subject" value="{soort} Ceilingflow">
    <input type="hidden" name="_next" value="{b.URL}{url(T, 'thanks')}">
    <input type="hidden" name="taal" value="{T['taal']}">
    <input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">'''


# ---------- pagina's ----------
def dealers(T):
    d, f, i = T['dealers'], T['f'], T['taal']
    snel = ''.join(f'<a href="#{a}"><i>{n + 1}</i><b>{t}</b><span>{s}</span></a>' for n, (a, t, s) in enumerate(d['snel']))
    form = f'''<form class="form" data-form="dealer" action="{b.FORM}" method="POST">
    {verborgen(T, 'Dealeraanvraag')}
    <div class="two"><label>{f['bedrijf']}<input name="organisatie" required autocomplete="organization"></label><label>{f['land']}<select name="land" required>{landen(T)}</select></label></div>
    {landnoot('Duitsland', f['duitsland'])}{landnoot('Frankrijk', f['frankrijkdealer'])}
    <div class="two"><label>{f['soort']}<select name="soort_bedrijf" required><option value="">{f['kies']}</option>{opties(BEDRIJFSSOORT, f['soorten'])}</select></label><label>{f['aantal']}<select name="verwacht_aantal"><option value="">{f['kies']}</option>{opties(AANTALLEN, f['aantallen'])}</select></label></div>
    <div class="two"><label>{f['naam']}<input name="naam" required autocomplete="name"></label><label>{f['email']}<input type="email" name="email" required autocomplete="email"></label></div>
    <div class="two"><label>{f['tel']}<input type="tel" name="telefoon" autocomplete="tel"></label><label>{f['site']}<input type="text" name="website" inputmode="url" autocomplete="url"></label></div>
    <label>{f['bericht']}<textarea name="bericht" placeholder="{f['dealerhint']}"></textarea></label>
    {formvoet(T, d['knop'])}
  </form>'''
    return kopblok(T, 'dealers', faq=faq_items(T, 'dealers')) + nav(T, 'dealers') + '<main>\n' + kop(T, 'dealers', f'<nav class="vierkort" aria-label="{d["snelnaam"]}">{snel}</nav>') + f'''
<section class="sec2" id="{d['snel'][0][0]}" style="scroll-margin-top:0"><div class="wrap kost" style="align-items:start">
  <div><h2 class="h2 mk">{d['wat']['kop']}</h2>{"".join(f"<p class={chr(34)}{'lead' if n == 0 else 'soft'}{chr(34)} style={chr(34)}margin-top:18px{chr(34)}>{x}</p>" for n, x in enumerate(d['wat']['p']))}
    <img src="/img/school-2.webp" width="1400" height="929" alt="{d['wat']['alt']}" loading="lazy" style="border-radius:28px;margin-top:26px;width:100%;height:auto"></div>
  <div><img src="/img/wit-hoek.webp" alt="{d['wat']['alt2']}" loading="lazy" style="border-radius:28px;background:#fff;width:100%;aspect-ratio:16/8.4;object-fit:cover;margin-bottom:14px">{dl(d['wat']['feiten'])}<p class="noot">{d['wat']['noot']}</p></div>
</div></section>
''' + sectie(d['wie']['kop'], f'<div class="vg">{b.kaarten(d["wie"]["kaarten"])}</div><p class="soft rv" style="margin-top:22px;max-width:56em">{d["wie"]["noot"]}</p>', d['wie']['lead'], d['snel'][1][0]) + sectie(
        d['krijg']['kop'], f'<div class="krijg">{"".join(f"<div class={chr(34)}rv{chr(34)}><h3>{a}</h3><p>{c}</p></div>" for a, c in d["krijg"]["lijst"])}</div><h3 class="rv" style="font-size:24px;letter-spacing:-.03em;margin-top:44px">{d["krijg"]["dlkop"]}</h3>' + downloads(T, d['krijg']['downloads']), d['krijg']['lead'], d['snel'][2][0]) + sectie(
        d['hoe']['kop'], stappen(d['hoe']['stappen']), d['hoe']['lead'], d['snel'][3][0]) + f'''
<section class="b2b" id="{d['formid']}"><div class="wrap">
  <div><h2 class="h2 mk">{d['formkop']}</h2><p class="lead" style="margin-top:20px">{d['formlead']}</p><div class="perks">{"".join(f"<div><i></i><p><b>{a}</b><span>{c}</span></p></div>" for a, c in d['perks'])}</div></div>
  {form}
</div></section>
''' + faq(T, 'dealers') + '</main>\n' + footer(T) + slot(T)


def home(T):
    h = T['homep']; k = h['kop']
    chips = ''.join(f'<div><b>{a}</b><span>{c}</span></div>' for a, c in h['chips'])
    apps = ''.join(f'<article class="rv"><a href="{vul(T, u)}"><img src="/img/{i}.webp" alt="{alt}" loading="lazy"><div class="t"><h3>{t}</h3><p>{p}</p></div></a></article>' for i, t, p, u, alt in h['apps'])
    kleur = f'<div class="kleur" role="group" aria-label="{h["kleur"][0]}"><button type="button" data-set-kleur="wit" aria-pressed="true"><i style="background:#f4f4f2"></i>{h["kleur"][1]}</button><button type="button" data-set-kleur="zwart" aria-pressed="false"><i style="background:#151617"></i>{h["kleur"][2]}</button></div>'
    return kopblok(T, 'home', faq=faq_items(T, 'homep')) + nav(T, 'home') + f'''
<main>
<section class="hero"><div class="wrap">
  <div class="kop"><span class="eyebrow">{k['boven']}</span><h1>{k['h1']}</h1></div>
  <div class="stage" id="stage"><div class="grid"></div><div class="swap"><img class="w" src="/img/wit.webp" alt="{k['altw']}" fetchpriority="high"><img class="z" src="/img/zwart.webp" alt="{k['altz']}"></div><div class="chips">{chips}</div></div>
  <div class="uitleg"><p class="lead">{k['lead']}</p>
    <div class="row"><a class="btn acc" href="{url(T, 'quote')}">{k['knop1']}</a><a class="btn ghost" href="{url(T, 'calc')}">{k['knop2']}</a>{kleur}</div>
    <p style="margin-top:18px;font-size:.98rem">{vul(T, k['dealer'])}</p></div>
</div></section>

<section class="sec2"><div class="wrap kost" style="align-items:start">
  <div><h2 class="h2 mk rv">{h['wel']['kop']}</h2></div>
  <div class="tekstkolom rv">{"".join(f"<p>{x}</p>" for x in h['wel']['p'])}</div>
</div></section>
''' + eerlijk(T) + sectie(h['waar'], f'<div class="apps" style="padding-top:36px">{apps}</div>') + sectie(h['aantal']['kop'], kort(T) + tabel(T), h['aantal']['lead']) + sectie(
        h['plaatsen']['kop'], video() + stappen(h['plaatsen']['stappen']) + f'<p class="soft rv" style="margin-top:22px;max-width:56em">{h["plaatsen"]["noot"]}</p>') + f'''
<section class="sec2" style="padding-top:0"><div class="wrap kost" style="align-items:start">
  <div><h2 class="h2 mk">{h['spec']['kop']}</h2><p class="lead" style="margin-top:18px">{h['spec']['lead']}</p><div class="row" style="display:flex;flex-wrap:wrap;gap:12px;margin-top:26px"><a class="btn acc" href="{url(T, 'spec')}">{h['spec']['knop']}</a><a class="btn ghost" href="/downloads/{FILES[T['taal']]['blad']}" data-umami-event="productblad-download" data-umami-event-plek="home-{T['taal']}">{T['bladnaam']}</a></div></div>
  <div>{dl(T['specs'])}<p class="noot">{T['specnoot']}</p></div>
</div></section>
<section class="b2b"><div class="wrap"><div><h2 class="h2 mk">{h['dealer']['kop']}</h2><p class="lead" style="margin:20px 0 28px">{h['dealer']['p']}</p><a class="btn" href="{url(T, 'dealers')}">{h['dealer']['knop']}</a></div><div class="perks" style="margin-top:0">{"".join(f"<div><i></i><p><b>{a}</b><span>{c}</span></p></div>" for a, c in h['dealer']['perks'])}</div></div></section>
''' + faq(T, 'homep') + afsluiter(T) + '</main>\n' + footer(T) + slot(T)


def schools(T):
    s = T['schools']
    return kopblok(T, 'schools', faq=faq_items(T, 'schools')) + nav(T, 'schools') + '<main>\n' + kop(T, 'schools', f'<img class="hero-img" src="/img/school.webp" width="1400" height="933" alt="{s["alt"]}" fetchpriority="high">') + f'''
<section class="sec2"><div class="wrap"><h2 class="h2 mk rv">{s['voordeel']['kop']}</h2><div class="vg">{b.kaarten(s['voordeel']['kaarten'])}</div></div></section>
''' + sectie(s['aantal']['kop'], kort(T, 50, 4) + tabel(T, (20, 30, 50, 70)), s['aantal']['lead']) + f'''
<section class="sec2" style="padding-top:0"><div class="wrap kost" style="align-items:start"><div><h2 class="h2 mk rv">{s['advies']['kop']}</h2></div><div class="tekstkolom rv">{"".join(f"<p>{x}</p>" for x in s['advies']['p'])}</div></div></section>
''' + tekst(T, s['geluid']) + eerlijk(T) + sectie(s['stappen']['kop'], stappen(s['stappen']['lijst'])) + faq(T, 'schools') + afsluiter(T) + '</main>\n' + footer(T) + slot(T)


def calc(T):
    c = T['calc']; f = c['f']; v = lambda n: T['js'][n]
    r2 = lambda naam, a, z: f'<fieldset class="kiesblok"><div class="kies" role="group" aria-label="{f[naam + "vraag"]}"><label><input type="radio" name="{naam}" value="{a}" checked>{f[naam + a]}</label><label><input type="radio" name="{naam}" value="{z}">{f[naam + z]}</label></div></fieldset>'
    inv = lambda n, w, mn, mx, x='step="any" inputmode="decimal"': f'<label>{f[n]}<input type="number" name="{n}" value="{w}" min="{mn}" max="{mx}" {x}></label>'
    geheel = 'inputmode="numeric"'
    form = f'''<div class="rk" id="calc">
    <form class="rk-in" action="{url(T, 'quote')}" method="get">
      {r2('size', 'lb', 'm2')}
      <div class="rk-2" data-lb>{inv('length', '8', 1, 100)}{inv('width', '6.25', 1, 100)}</div>
      <label data-m2 hidden>{f['m2']}<input type="number" name="m2" value="50" min="1" max="5000" step="any" inputmode="decimal"></label>
      <div class="rk-2">{inv('height', '2.7', 1.5, 12)}{inv('rooms', '1', 1, 999, geheel)}</div>
      {r2('zone', 'all', 'part')}
      <div class="rk-2">{inv('hours', '8', 1, 24)}{inv('days', '60', 1, 366, geheel)}</div>
      <p class="soft">{f['noot']}</p>
    </form>
    <div class="rk-uit" aria-live="polite">
      <p class="let" data-niet hidden></p>
      <div data-kan style="display:grid;gap:18px">
        <div class="rk-groot"><div><b data-units>4</b><span data-unitswoord>{v('unit')[1]}</span></div><div><b data-kwh>{79} kWh</b><span data-kwhuitleg>{v('kwh').replace('{uren}', '8').replace('{dagen}', '60')}</span></div></div>
        <p data-uitleg>{v('uitleg').replace('{m2}', '50')}</p>
        <p class="let" data-let hidden></p>
        <div class="rk-act"><a class="btn acc" data-mee href="{url(T, 'quote')}?rooms=1&amp;m2=50&amp;units=4">{c['knop']}</a><button class="btn ghost" type="button" data-deel data-url="{b.URL}{url(T, 'calc')}">{c['deel']}</button></div>
        <div class="plan" data-plan hidden><div data-tek></div><small data-schaal></small></div>
      </div>
    </div>
  </div>'''
    assert b.rond(4 * b.F['vermogen_hoog_w'] / 1000 * 8 * 60) == 79
    return kopblok(T, 'calc', faq=faq_items(T, 'calc')) + nav(T, 'calc') + '<main>\n' + kop(T, 'calc', form) + f'<section class="sec2"><div class="wrap"><h2 class="h2 mk rv">{c["tabel"]["kop"]}</h2><p class="lead rv" style="margin-top:18px">{c["tabel"]["lead"]}</p>{tabel(T, (12, 20, 30, 40, 50, 60, 70, 100, 120))}</div></section>\n' + tekst(T, c['meten']) + faq(T, 'calc') + afsluiter(T) + '</main>\n' + footer(T) + slot(T)


def spectekst(T):
    s = T['spectekst']
    return (s['kop'] + '\n\n' + '\n'.join(f'{a}{T["dubbel"]}{c}' for a, c in s['regels']) + '\n').replace('\u00a0', ' ')


def spec(T):
    s, t = T['spec'], T['spectekst']
    return kopblok(T, 'spec', faq=faq_items(T, 'spec')) + nav(T, 'spec') + '<main>\n' + kop(T, 'spec') + f'''
<section class="sec2" style="padding-top:clamp(50px,6vw,80px)"><div class="wrap kost" style="align-items:start">
  <div><h2 class="h2 mk">{s['maten']['kop']}</h2><p class="lead" style="margin-top:18px">{s['maten']['p']}</p><img src="/img/wit-hoek.webp" alt="{s['maten']['alt']}" loading="lazy" style="border-radius:28px;margin-top:26px;background:#fff;width:100%;aspect-ratio:16/9;object-fit:cover"></div>
  <div>{dl(T['specs'])}<p class="noot">{T['specnoot']}</p></div>
</div></section>
<section class="sec2" id="text" style="padding-top:0;scroll-margin-top:80px"><div class="wrap">
  <h2 class="h2 mk">{s['tekst']['kop']}</h2><p class="lead" style="margin-top:18px">{s['tekst']['p']}</p>
  <div class="bestek"><h3>{t['kop']}</h3><dl>{''.join(f"<dt>{a}</dt><dd>{c}</dd>" for a, c in t['regels'])}</dl></div>
  <textarea id="kopieTekst" hidden aria-hidden="true">{spectekst(T)}</textarea>
  <div class="bk-act"><button class="btn acc" type="button" id="kopieKnop" data-umami-event="bestek-kopie" data-umami-event-plek="{T['taal']}">{s['kopie']}</button><a class="btn ghost" href="{url(T, 'quote')}">{s['offerte']}</a></div>
  {downloads(T, s['downloads'])}
</div></section>
''' + tekst(T, s['plaatsen']) + faq(T, 'spec') + afsluiter(T) + '</main>\n' + footer(T) + slot(T)


def quote(T):
    q, f = T['quote'], T['f']

    def rij(i=None):
        nm = lambda k: f' name="locatie{i}_{k}"' if i else ''
        r = q['rij']
        return f'''<fieldset class="pr-rij pr-5"><div class="pr-kop"><span><b data-nr style="color:var(--ink)">{T['js']['locatie'][0]} {i or 1}</b> · <span data-som>{T['js']['geenMaten']}</span></span><button type="button" data-weg{'' if i and i > 1 else ' hidden'}>{r['weg']}</button></div>
        <label class="breed">{r['naam']}<input type="text" data-v="name"{nm('naam')} maxlength="40" placeholder="{r['naamhint']}"></label>
        <label class="breed">{r['plaats']}<input type="text" data-v="city"{nm('plaats')} maxlength="40" placeholder="{r['plaatshint']}"></label>
        <label>{r['ruimtes']}<input type="number" data-v="rooms"{nm('ruimtes')} min="1" max="999" inputmode="numeric" placeholder="6"></label>
        <label>{r['m2']}<input type="number" data-v="m2"{nm('m2')} min="1" max="5000" step="any" inputmode="decimal" placeholder="50"></label>
        <label class="breed">{r['units']}<input type="number" data-v="units"{nm('units')} min="1" max="999" inputmode="numeric" placeholder="4"></label></fieldset>'''
    form = f'''<form class="pr" id="project" data-form="offerte" action="{b.FORM}" method="POST">
    {verborgen(T, 'Projectofferte')}
    <input type="hidden" name="regels" value="">
    <p class="soft" data-over hidden>{q['over']}</p>
    <div class="pr-lijst" data-lijst>{rij(1)}</div>
    <template>{rij()}</template>
    <p style="display:flex;flex-wrap:wrap;gap:12px;align-items:center"><button class="btn ghost" type="button" data-bij>{q['bij']}</button><span class="soft" data-vol hidden>{q['vol']} <a href="mailto:{b.MAIL}">{b.MAIL}</a></span><span class="soft">{q['invul']}</span></p>
    <div class="pr-tot" aria-live="polite" style="align-items:center"><div><b data-units>0</b><span data-unitswoord>{T['js']['unit'][1]}</span></div><p style="grid-column:auto/span 2">{q['totaal']}</p></div>
    <div class="pr-form"><h2>{q['wie']}</h2><div class="form" style="margin-top:18px">
      <div class="two"><label>{f['naam']}<input name="naam" required autocomplete="name"></label><label>{f['organisatie']}<input name="organisatie" autocomplete="organization"></label></div>
      <div class="two"><label>{f['email']}<input type="email" name="email" required autocomplete="email"></label><label>{f['tel']}<input type="tel" name="telefoon" autocomplete="tel"></label></div>
      <div class="two"><label>{f['projectland']}<select name="land" required>{landen(T, () if 'de' in LIVE else ('Duitsland',), f['anderland'])}</select></label><label>{f['locatie']}<select name="locatie"><option value="">{f['kies']}</option>{opties(LOCATIES, f['locaties'])}</select></label></div>
      {landnoot('Frankrijk', f['frankrijk'])}
      <label>{f['kleur']}<select name="kleur">{opties(KLEUREN, f['kleuren'])}</select></label>
      <label>{f['bericht']}<textarea name="bericht" placeholder="{f['offertehint']}"></textarea></label>
      {formvoet(T, q['knop'])}
    </div></div>
  </form>'''
    return kopblok(T, 'quote', faq=faq_items(T, 'quote')) + nav(T, 'quote') + '<main>\n' + kop(T, 'quote', form) + '<div style="height:clamp(70px,9vw,120px)"></div>' + tekst(T, q['daarna']) + faq(T, 'quote') + '</main>\n' + footer(T) + slot(T)


def privacy(T):
    p = T['privacy']
    return kopblok(T, 'privacy') + nav(T, 'privacy') + f'<main class="wrap"><div class="prose"><h1 class="h2">{p["h1"]}</h1><p class="lead">{p["lead"]}</p>{vul(T, p["html"])}</div></main>\n' + footer(T) + slot(T)


def thanks(T):
    p = T['thanks']
    return kopblok(T, 'thanks', noindex=True) + nav(T, 'thanks') + f'''<main class="wrap" style="padding:clamp(80px,12vw,150px) 0;min-height:60vh"><h1 class="h2" style="margin-bottom:24px">{p['h1']}</h1><p class="lead">{p['p']}</p><p style="margin-top:18px;color:var(--soft);max-width:44em">{vul(T, p['extra'])}</p>
<div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:30px"><a class="btn acc" href="/downloads/{FILES[T['taal']]['blad']}">{T['bladnaam']}</a><a class="btn ghost" href="{url(T, 'home')}">{p['terug']}</a></div></main>
''' + footer(T) + slot(T)


def feiten_kloppen(T):
    """De cijfers in de specificaties moeten gelijk zijn aan data/feiten.json."""
    F, blob = b.F, kaal(json.dumps([T['specs'], T['spectekst']['regels']], ensure_ascii=False)).replace('\\u00a0', ' ').replace('\u00a0', ' ')
    if blob.count('60 Hz') < 4:  # luchtverplaatsing en vermogen, in de specificaties en in de tekst
        raise SystemExit(f"intl {T['taal']}: vermeld 60 Hz bij luchtverplaatsing en vermogen")
    n = lambda x: str(x) if T['taal'] == 'en' else str(x).replace('.', ',')
    g = F['geluid_gemeten_1m_db']
    for w in [str(F['hoogte_mm']), n(F['gewicht_kg']), f"{F['vermogen_laag_w']} W", f"{F['vermogen_hoog_w']} W", str(F['lucht_m3_min']), str(F['m2_per_unit']) + ' m²', '60 Hz', F['artikel']['Wit'], F['artikel']['Zwart'], F['opbouwframe']['Wit'], F['opbouwframe']['Zwart'],
              str(b.rond(g['laag'])), str(b.rond(g['midden'])), f"{b.rond(g['hoog'])} dB(A)", n(F['montagehoogte_m']), n(F['plafond_van_m']), n(F['plafond_tot_m'])]:
        if w not in blob:
            raise SystemExit(f"intl {T['taal']}: waarde {w} uit data/feiten.json ontbreekt in de specificaties")


def teksten_ruw():
    import importlib
    return {t: importlib.import_module('intl_' + t).T for t in LIVE}


def paginas(build):
    """Alle pagina's voor de talen in LIVE. Geeft (gewone pagina's, bedanktpagina's zonder sitemap)."""
    global b
    b = build
    alle = teksten_ruw()
    uit, stil = {}, {}
    for t in LIVE:
        T = net(alle[t], t)
        if t == 'nl':
            uit[url(T, 'dealers')] = dealers(T)
            continue
        feiten_kloppen(T)
        for k, fn in (('home', home), ('schools', schools), ('calc', calc), ('spec', spec), ('dealers', dealers), ('quote', quote), ('privacy', privacy)):
            uit[url(T, k)] = fn(T)
        stil[url(T, 'thanks')] = thanks(T)
    return uit, stil


def teksten(build):
    """Genormaliseerde teksten per taal, voor tools/downloads.py."""
    global b
    b = build
    return {t: net(x, t) for t, x in teksten_ruw().items()}
