#!/usr/bin/env python3
"""Bouwt de statische Ceilingflow-site. Productcijfers komen uit data/feiten.json, tools/claims.py keurt de uitvoer."""
import json, pathlib, hashlib, math, re, sys
from datetime import date

ROOT = pathlib.Path(__file__).parent
F = json.loads((ROOT / 'data' / 'feiten.json').read_text())
URL = 'https://ceilingflow.nl'
PHONE = '+31 6 34 33 38 09'
MAIL = 'nick@gnc-systems.com'
FORM = 'https://formulier.1v1battles.com/sn/ceilingflow'  # eigen ontvanger, ook zonder JavaScript; shop.js valt bij een storing terug op FormSubmit
BOL = 'https://www.bol.com/nl/nl/p/pegasus-depot-ceilingflow-plafondventilator-595-x-595-mm-voor-systeemplafonds-plug-and-play-met-afstandsbediening-wit/9300000401948628/'
INDEXNOW_KEY = '80b241ecbc03c31a2ef300d09e441a73'
LASTMOD = ROOT / '.lastmod.json'  # pad -> hash + datum; lastmod verspringt alleen als een pagina echt verandert (Jekyll serveert dotfiles niet)
BEDRIJF = {"naam": "G&C Systems B.V.", "straat": "Kazemat 7", "postcode": "3905 NR", "plaats": "Veenendaal", "kvk": "09175519", "btw": "NL818579821B01"}
BEDRIJF_REGEL = f'Ceilingflow is een merk van G&amp;C Systems B.V., {BEDRIJF["straat"]}, {BEDRIJF["postcode"]} {BEDRIJF["plaats"]}, KvK {BEDRIJF["kvk"]}, btw {BEDRIJF["btw"]}'
ORG = {"@type": "Organization", "@id": "https://ceilingflow.nl/#org", "name": "Ceilingflow", "legalName": BEDRIJF["naam"], "url": "https://ceilingflow.nl/", "logo": "https://ceilingflow.nl/img/logo.png",
       "email": MAIL, "telephone": "+31634333809", "vatID": BEDRIJF["btw"],
       "identifier": {"@type": "PropertyValue", "propertyID": "KvK", "value": BEDRIJF["kvk"]},
       "address": {"@type": "PostalAddress", "streetAddress": BEDRIJF["straat"], "postalCode": BEDRIJF["postcode"], "addressLocality": BEDRIJF["plaats"], "addressCountry": "NL"},
       "sameAs": ["https://www.linkedin.com/company/ceilingflow/"],
       "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "telephone": "+31634333809", "email": MAIL, "availableLanguage": "nl"}}
WEBSITE = {"@type": "WebSite", "@id": "https://ceilingflow.nl/#website", "name": "Ceilingflow", "url": "https://ceilingflow.nl/", "inLanguage": "nl", "publisher": {"@id": "https://ceilingflow.nl/#org"}}
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600;700&display=swap" rel="stylesheet">'
ICON = '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 64 64%22%3E%3Crect width=%2264%22 height=%2264%22 rx=%2214%22 fill=%22%230d0f10%22/%3E%3Ccircle cx=%2232%22 cy=%2232%22 r=%2218%22 fill=%22none%22 stroke=%22%23ff5a1f%22 stroke-width=%225%22/%3E%3Ccircle cx=%2232%22 cy=%2232%22 r=%225%22 fill=%22%23eef0ee%22/%3E%3C/svg%3E">'
LOGO = '<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="1.5" y="1.5" width="29" height="29" rx="7" fill="none" stroke="currentColor" stroke-width="2.4"/><circle cx="16" cy="16" r="8.5" fill="none" stroke="#ff5a1f" stroke-width="2.6"/><circle cx="16" cy="16" r="2.6" fill="currentColor"/></svg>'

# ---------- rekenen ----------
def rond(x):
    return math.floor(x + .5)


def units(m2):
    """Fabrikantadvies: 1 unit per 12 m² bij een plafond van 2,5 tot 2,8 m. Geeft (hele ruimte, deel van de ruimte)."""
    naar = lambda m: max(1, math.ceil(m / F['m2_per_unit'] - .35))  # een kleine overschrijding mag, daarboven één unit erbij (zelfde regel in shop.js)
    return naar(m2), naar(m2 * .5)


def eur(n, dec=2):
    s = f'{n:,.{dec}f}'
    return '€' + s.replace(',', 'X').replace('.', ',').replace('X', '.')


KWH_HOOG = F['vermogen_hoog_w'] * 8 / 1000   # 0,33 kWh per werkdag van 8 uur
KWH_LAAG = F['vermogen_laag_w'] * 8 / 1000   # 0,22 kWh
CENT_HOOG = rond(KWH_HOOG * F['stroomprijs_ex'] * 100)  # 9
CENT_LAAG = rond(KWH_LAAG * F['stroomprijs_ex'] * 100)  # 6
assert (CENT_HOOG, CENT_LAAG) == (9, 6)
assert [units(m) for m in (12, 17, 20, 30, 50, 70, 120)] == [(1, 1), (2, 1), (2, 1), (3, 1), (4, 2), (6, 3), (10, 5)]
STROOM_BRON = f'Gerekend met €0,269 per kWh excl. btw: het gemiddelde voor zakelijk verbruik van 20 tot 500 MWh per jaar in de eerste helft van 2026 volgens <a href="{F["stroomprijs_bron"]}" target="_blank" rel="noopener">CBS StatLine</a>.'
VERZEND = 'Verzending kost per bestelling, ongeacht het aantal: Nederland €9,50, België €18,50. Voor levering in een ander land neem je eerst contact met ons op.'

# ---------- veelgestelde vragen ----------
VRAAG = {
    'past': ("Past Ceilingflow in ieder systeemplafond?", "Ceilingflow is gemaakt voor het 60×60 cm systeemplafond, de gangbare maat in kantoren, scholen en zorg. Hij neemt de plaats in van één plafondplaat. De unit is 166 mm hoog en weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is. Heb je een andere rastermaat of een vast plafond, vraag dan eerst advies."),
    'lamp': ("Is Ceilingflow een lamp of verlichtingsarmatuur?", "Nee. Ceilingflow is een ventilator voor het 60×60 systeemplafond die de lucht in de ruimte laat bewegen. Er zit geen lamp in. Je plaatst hem naast je bestaande verlichting."),
    'aantal': ("Hoeveel units heb ik nodig per ruimte?", "De fabrikant adviseert 1 unit per 12 m² bij een plafondhoogte van 2,5 tot 2,8 meter. Een ruimte van 50 m² komt zo op 4 units. Wil je alleen luchtbeweging boven een deel van de ruimte, bijvoorbeeld boven de werkplekken, dan zijn 2 units een goed begin. Stuur je maten mee, dan rekenen wij het aantal per ruimte uit in de offerte."),
    'temperatuur': ("Wordt de ruimte kouder van Ceilingflow?", "Nee, de luchttemperatuur blijft gelijk. De GGD legt uit dat luchtbeweging helpt om zweet te laten verdampen en dat voelt op warme dagen verkoelend aan. Moet de temperatuur zelf omlaag, dan heb je airco nodig. Ceilingflow heeft geen buitenunit, geen leidingen en geen luchtkanaal nodig."),
    'factuur': ("Kan ik een zakelijke factuur ontvangen?", "Ja. Je ontvangt bij elke bestelling een btw-factuur. Wil je vooraf een offerte op naam van je organisatie, gebruik dan het offerteformulier."),
    'verzending': ("Hoe werkt de verzending?", "De prijs is €299 excl. btw (€361,79 incl. btw) per unit, exclusief verzendkosten. " + VERZEND + " Na je bestelling mailen we je de leverdatum. Wil je die vooraf weten, bel dan +31 6 34 33 38 09."),
    'montage': ("Is het plaatsen moeilijk?", "Nee. Zet eerst de groep van dat stopcontact uit en werk vanaf een stevige trap. Dan haal je één plafondplaat weg, leg je Ceilingflow in het 60×60 rooster en steek je de stekker in het stopcontact. Reken op ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit. Zit dat er nog niet, laat het dan eerst aanleggen door een elektricien. De unit weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is."),
    'staffel': ("Is er een speciale prijs voor meerdere units?", "Ja. Vanaf 25 units rekenen we in de offerte met een staffelprijs. Bij kleinere aantallen betaal je €299 excl. btw per unit en één keer verzendkosten, ook als je er tien tegelijk bestelt."),
    'offerte': ("Hoe vraag ik een offerte aan?", "Vul het offerteformulier in met het aantal ruimtes, de grootte in m² en je contactgegevens. Je krijgt binnen één werkdag een offerte met het aantal units per ruimte en de totaalprijs."),
    'geluid': ("Hoeveel geluid maakt Ceilingflow?", "Reken op ongeveer 40 dB(A) op de laagste stand, 48 dB(A) op de middelste en 50 dB(A) op de hoogste stand. Dat mat een onafhankelijk testlab op 1 meter afstand. De fabrikant geeft zelf 35 dB(A) laag en 47 dB(A) hoog op, zonder meetafstand. De laagste stand past bij lessen en overleg, de hoogste gebruik je op warme middagen. Is stilte in jouw ruimte belangrijk, probeer dan eerst één unit uit."),
    'stroom': ("Wat kost Ceilingflow aan stroom?", "Op de laagste stand gebruikt hij 27 W, op de hoogste 41 W. Een werkdag van 8 uur op de hoogste stand is 0,33 kWh. Bij een zakelijk tarief van €0,269 per kWh excl. btw (CBS, eerste helft van 2026) is dat ongeveer 9 cent per dag. Hij werkt op een gewoon stopcontact van 220 tot 230 V."),
    'winter': ("Heb je in de winter ook iets aan Ceilingflow?", "Ja, op de laagste stand. Warme lucht stijgt op. Ceilingflow mengt de warme lucht onder het plafond met de rest van de ruimte. Meer uitleg staat op ceilingflow.nl/winter/."),
    'onderhoud': ("Heeft Ceilingflow veel onderhoud nodig?", "Nee. Maak het rooster en de luchtinlaat een paar keer per jaar stofvrij en haal daarvoor eerst de stroom eraf. De motor heeft kogellagers en is volgens de fabrikant goed voor 20.000 draaiuren of meer. Bij 8 uur per dag en 200 dagen per jaar is dat ruim 12 jaar."),
    'vast': ("Kan Ceilingflow ook op een vast plafond?", "Ja, met een opbouwframe. Dat is er in wit (24-0013) en zwart (24-0113). Vraag het frame aan via het offerteformulier, dan zetten we het samen met de unit in de offerte."),
    'naastled': ("Kan Ceilingflow naast een LED-paneel hangen?", "Ja. Ceilingflow en LED-panelen van 60×60 passen in hetzelfde plafondrooster. Je vervangt een gewone plafondplaat door Ceilingflow en de verlichting blijft zoals hij is."),
    'zonderlamp': ("Is Ceilingflow een plafondventilator zonder lamp?", "Ja. Er zit geen lamp en geen lichtpunt in. De unit neemt de plaats in van één plaat in een 60×60 systeemplafond, naast de verlichting die er al hangt."),
    'retour': ("Kan ik mijn bestelling terugsturen?", "Bestel je als particulier, dan mag je de koop binnen 14 dagen na ontvangst zonder opgave van reden herroepen. Laat het ons weten via nick@gnc-systems.com of +31 6 34 33 38 09, dan regelen we de retour. Bestel je zakelijk, neem dan contact op, dan kijken we samen naar je situatie."),
    'metlamp': ("Verkopen jullie ook plafondventilatoren met lamp?", "Nee. Wij verkopen Ceilingflow voor het 60×60 systeemplafond en luchtreinigers. Voor een plafondventilator met lamp in de woonkamer of slaapkamer kun je beter bij een verlichtingswinkel terecht."),
}
HOME_FAQ = [VRAAG[k] for k in ('past', 'aantal', 'geluid', 'temperatuur', 'montage', 'stroom', 'winter', 'staffel', 'offerte', 'factuur', 'verzending', 'retour', 'lamp', 'onderhoud')]
PDP_FAQ = [VRAAG[k] for k in ('past', 'aantal', 'geluid', 'stroom', 'montage', 'vast', 'temperatuur', 'winter', 'onderhoud', 'verzending', 'retour', 'naastled', 'zonderlamp', 'metlamp')]

SPECS = [("Rooster", "Vervangt één plaat van 60×60 cm"), ("Hoogte van de unit", "166 mm"), ("Gewicht", "5,5 kg"),
         ("Luchtverplaatsing", "130 m³ per minuut op de hoogste stand"), ("Vermogen", "27 W laagste stand, 41 W hoogste stand"),
         ("Rendement", "3,16 m³ per minuut per watt"),
         ("Geluid, gemeten op 1 m", "Ongeveer 40 dB(A) laagste, 48 middelste, 50 dB(A) hoogste stand"), ("Geluid, opgave fabrikant", "35 dB(A) laagste, 47 dB(A) hoogste stand, zonder meetafstand"), ("Standen", "3 snelheden en een ronddraaiende luchtstroom"),
         ("Bediening", "Afstandsbediening inbegrepen, ook te bedienen op de unit"), ("Spanning", "220 tot 230 V, kabel met stekker"),
         ("Motor", "Kogellagers, 20.000 draaiuren of meer"), ("Schoep", "16 inch, achter een rooster"), ("Kast", "ABS, wit of zwart"),
         ("Montagehoogte", "Hoger dan 2,3 m boven de vloer"), ("Aantal per ruimte", "1 unit per 12 m² bij een plafond van 2,5 tot 2,8 m"),
         ("Omgeving", "Droge binnenruimtes"), ("Vast plafond", "Met opbouwframe: wit 24-0013, zwart 24-0113"),
         ("Artikelnummer", "24-0009 (wit), 24-0008 (zwart)")]


def specs_html():
    vast = lambda t: re.sub(r'(\d) (mm|kg|W|V|m³|m²|m|dB|cm|inch|unit)\b', lambda m: m.group(1) + '\u00a0' + m.group(2), t)
    return '<dl class="specs">' + ''.join(f'<dt>{a}</dt><dd>{vast(b)}</dd>' for a, b in SPECS) + '</dl><p class="noot">Luchtverplaatsing, rendement, draaiuren en het aantal per ruimte zijn opgaven van de fabrikant. Het geluid op 1 meter is gemeten door een onafhankelijk testlab.</p>'


def productinfo_206():
    """Tabel volgens Verordening (EU) 206/2012. Verschijnt pas als alle acht waarden in data/feiten.json staan."""
    v = F['verordening_206_2012']
    if any(x in (None, '') for x in v.values()):
        return ''
    n = lambda x: str(x).replace('.', ',')
    rijen = [("Maximaal ventilatordebiet (F)", n(v['max_luchtstroom_m3_min']) + ' m³/min'), ("Opgenomen vermogen (P)", n(v['vermogen_w']) + ' W'),
             ("Bedrijfswaarde (SV)", n(v['bedrijfswaarde_m3_min_w']) + ' (m³/min)/W'), ("Stand-byverbruik (P<sub>SB</sub>)", n(v['standby_w']) + ' W'),
             ("Geluidsvermogensniveau (L<sub>WA</sub>)", n(v['geluidsvermogen_lwa_db']) + ' dB(A)'), ("Maximale luchtsnelheid (c)", n(v['max_luchtsnelheid_m_s']) + ' m/s'),
             ("Meetnorm bedrijfswaarde", v['meetnorm']), ("Contact voor meer informatie", v['contact'].replace('&', '&amp;'))]
    return '<details><summary>Productinformatie volgens Verordening (EU) 206/2012</summary><div class="a"><dl class="specs">' + ''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in rijen) + '</dl></div></details>'


def versie(naam):
    return hashlib.sha1((ROOT / 'assets' / naam).read_bytes()).hexdigest()[:8]


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def faq_ld(items):
    return ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]})


def crumb_ld(name, path):
    return ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": URL + "/"}, {"@type": "ListItem", "position": 2, "name": name, "item": URL + path}]})


def head(title, desc, path, extra=''):
    return f'''<!doctype html>
<html lang="nl" data-kleur="wit">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{URL}{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Ceilingflow">
<meta property="og:locale" content="nl_NL">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{URL}{path}">
<meta property="og:image" content="{URL}/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#eef0ee">
{ICON}
{FONTS}
<link rel="stylesheet" href="/assets/site.css?v={versie('site.css')}">
<script>document.documentElement.classList.add('js');try{{var k=new URLSearchParams(location.search).get('kleur')||localStorage.getItem('cf_kleur');if(k==='zwart'||k==='wit')document.documentElement.dataset.kleur=k}}catch(e){{}}</script>
<script defer src="https://stats.1v1battles.com/nv.js" data-website-id="1ebd27a4-63bb-4b8e-ae21-0f3f4cb14564"></script>
{extra}
</head>
<body>
'''


# Eén lijst voor het menu op mobiel en desktop: (tekst, adres, ook in de balk op desktop)
MENU = [("Ventilator", "/ventilator/", True), ("Scholen", "/scholen/", True), ("Kinderopvang", "/kinderopvang/", True), ("Kantoor en praktijk", "/kantoor/", True),
        ("In de winter", "/winter/", False), ("Luchtreinigers", "/luchtreiniger/", True), ("Veelgestelde vragen", "/#faq", False), ("Offerte aanvragen", "/contact/#offerte", False), ("Contact", "/contact/", True)]


def nav(pad='/'):
    cur = lambda u: ' aria-current="page"' if u == pad else ''
    balk = ''.join(f'<a href="{u}"{cur(u)}>{t}</a>' for t, u, d in MENU if d)
    lijst = ''.join(f'<li><a href="{u}"{cur(u)}>{t}</a></li>' for t, u, d in MENU)
    return f'''<div class="topbar">€299 excl. btw · staffel vanaf 25 units</div>
<nav class="main" aria-label="Hoofdmenu"><div class="wrap">
  <a class="logo" href="/" aria-label="Ceilingflow home">{LOGO}<span>Ceiling<i>flow</i></span></a>
  <div class="navl">{balk}</div>
  <div class="navr">
    <a class="btn acc" href="/ventilator/">Bestel</a>
    <button class="cartbtn" type="button" data-cart-open aria-label="Winkelmandje" hidden><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M5 8h14l-1.2 11.2a2 2 0 0 1-2 1.8H8.2a2 2 0 0 1-2-1.8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/></svg><span class="cc" data-cart-count></span></button>
    <button class="menubtn" type="button" id="menuBtn" aria-label="Menu" aria-expanded="false" aria-controls="menu"><i></i><i></i><i></i></button>
  </div>
</div>
<div class="menu" id="menu" hidden><div class="wrap"><ul>{lijst}</ul><p><a href="tel:+31634333809">Bel {PHONE}</a></p></div></div></nav>
'''


def kleur_toggle():
    return '<div class="kleur" role="group" aria-label="Kies kleur"><button type="button" data-set-kleur="wit" aria-pressed="true"><i style="background:#f4f4f2"></i>Wit</button><button type="button" data-set-kleur="zwart" aria-pressed="false"><i style="background:#151617"></i>Zwart</button></div>'


LOCATIES = ("School", "Kinderopvang", "Zorginstelling", "Kantoor of praktijk", "Winkel of showroom", "Installateur of plafondbedrijf", "Anders")


def offerte(title='Meerdere ruimtes uitrusten?', locatie='', pad='/', product='Plafondventilator'):
    lr = product == 'Luchtreiniger'
    prod = ''.join(f'<option{" selected" if x == product else ""}>{x}</option>' for x in ('Plafondventilator', 'Luchtreiniger', 'Allebei'))
    perk = '<b>Passende maat per ruimte</b><span>Groot voor 42 tot 74 m², Klein voor 8 tot 15 m²</span>' if lr else '<b>Aantal per ruimte uitgerekend</b><span>Volgens het fabrikantadvies van 1 unit per 12 m²</span>'
    staffel = '<b>Alles in één offerte</b><span>Luchtreinigers en plafondventilatoren samen</span>' if lr else '<b>Staffelprijs vanaf 25 units</b><span>Meteen verwerkt in je offerte</span>'
    opt = ('' if locatie else '<option value="">Maak een keuze</option>') + ''.join(f'<option{" selected" if l == locatie else ""}>{l}</option>' for l in LOCATIES)
    return f'''<section class="b2b" id="offerte"><div class="wrap">
  <div class="rv">
    <span class="eyebrow" style="color:inherit;opacity:.7">Zakelijke offerte</span>
    <h2 class="h2" style="margin:22px 0 24px">{title}</h2>
    <p class="lead">Vertel hoeveel ruimtes je wilt uitrusten en hoe groot ze zijn. Je krijgt een offerte met het aantal units per ruimte en de totaalprijs.</p>
    <div class="perks">
      <div><i></i><p>{perk}</p></div>
      <div><i></i><p>{staffel}</p></div>
      <div><i></i><p><b>Antwoord binnen 1 werkdag</b><span>Met een btw-factuur op naam van je organisatie</span></p></div>
    </div>
  </div>
  <form class="form rv d2" data-offerte action="{FORM}" method="POST">
    <input type="hidden" name="formulier" value="Offerte via ceilingflow.nl{pad}">
    <input type="hidden" name="_subject" value="Offerteaanvraag Ceilingflow">
    <input type="hidden" name="_next" value="{URL}/bedankt/">
    <input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div class="two"><label>Naam<input name="naam" required autocomplete="name"></label><label>Organisatie<input name="organisatie" autocomplete="organization"></label></div>
    <div class="two"><label>E-mail<input type="email" name="email" required autocomplete="email"></label><label>Telefoon<input type="tel" name="telefoon" autocomplete="tel"></label></div>
    <div class="two"><label>Product<select name="product">{prod}</select></label><label>Type locatie<select name="locatie">{opt}</select></label></div>
    <div class="two"><label>Aantal ruimtes<input type="number" name="ruimtes" min="1" max="999" inputmode="numeric" placeholder="bijv. 6"></label><label>Grootte per ruimte in m²<input type="number" name="m2_per_ruimte" min="1" max="5000" step="any" inputmode="decimal" placeholder="bijv. 50"></label></div>
    <p class="advies" data-advies hidden role="status"></p>
    <div class="two"><label>Aantal units<input type="number" name="aantal" min="1" inputmode="numeric" placeholder="of laat ons rekenen"></label><label data-kleurveld{" hidden" if lr else ""}>Kleur ventilator<select name="kleur"{" disabled" if lr else ""}><option>Wit</option><option>Zwart</option><option>Beide</option></select></label></div>
    <label>Bericht<textarea name="bericht" placeholder="Plaats, plafondhoogte, gewenste leverdatum"></textarea></label>
    <button class="btn" type="submit">Offerte aanvragen</button>
    <p class="fout" data-fout hidden role="alert"></p>
    <p class="hint">Liever bellen? <a href="tel:+31634333809">{PHONE}</a> · <a href="mailto:{MAIL}">{MAIL}</a><br>We gebruiken je gegevens alleen voor deze aanvraag. <a href="/privacy/">Privacyverklaring</a></p>
  </form>
</div></section>
'''


def faq_block(items):
    q = ''.join(f'<details class="rv"><summary>{a}</summary><div class="a"><p>{b}</p></div></details>' for a, b in items)
    return f'''<section id="faq" style="padding:clamp(80px,12vw,150px) 0"><div class="wrap" style="display:grid;gap:40px">
  <div class="rv"><span class="eyebrow">FAQ</span><h2 class="h2" style="margin-top:20px">Veelgestelde<br>vragen</h2></div>
  <div>{q}</div>
</div></section>
'''


def footer():
    return f'''<footer><div class="wrap">
  <div><a class="logo" href="/" style="color:var(--ink)">{LOGO}<span>Ceiling<i>flow</i></span></a><p style="margin-top:14px;max-width:26em">Plafondventilator voor 60×60 systeemplafonds. Voor kantoren, scholen, kinderopvang en zorginstellingen.</p></div>
  <div><h4>Product</h4><ul><li><a href="/ventilator/">Ceilingflow plafondventilator 60×60</a></li><li><a href="/ventilator/#specs">Specificaties</a></li><li><a href="/#installatie">Plaatsen in drie stappen</a></li><li><a href="/winter/">Plafondventilator in de winter</a></li><li><a href="/luchtreiniger/">Luchtreiniger H13 HEPA</a></li></ul></div>
  <div><h4>Voor wie</h4><ul><li><a href="/scholen/">Scholen</a></li><li><a href="/kinderopvang/">Kinderopvang</a></li><li><a href="/kantoor/">Kantoren en praktijken</a></li><li><a href="/contact/#offerte">Offerte voor meerdere ruimtes</a></li></ul></div>
  <div><h4>Contact</h4><ul><li><a href="/contact/">Contact</a></li><li><a href="mailto:{MAIL}">{MAIL}</a></li><li><a href="tel:+31634333809">{PHONE}</a></li><li><a href="/privacy/">Privacyverklaring</a></li></ul></div>
  <div class="big" aria-hidden="true">Ceilingflow</div>
  <p style="grid-column:1/-1;font-size:13px">{BEDRIJF_REGEL}<br>© 2026 Ceilingflow</p>
</div></footer>
<div class="toast" id="toast" role="status"></div>
<script src="/assets/shop.js?v={versie('shop.js')}"></script>
'''


PRODUCT_TEKST = "Plafondventilator die één plaat van een 60x60 systeemplafond vervangt en de lucht in de ruimte laat bewegen. 130 m³ per minuut op de hoogste stand, 5,5 kg, 27 tot 41 W. Geluid op 1 meter: ongeveer 40 dB(A) op de laagste en 50 dB(A) op de hoogste stand. Drie standen, ronddraaiende luchtstroom, afstandsbediening inbegrepen. Verkrijgbaar in wit en zwart."


def product_ld():
    eig = [("Rooster", "60x60 cm"), ("Luchtverplaatsing hoogste stand", "130 m³ per minuut"), ("Geluid laagste stand, op 1 meter", "ongeveer 40 dB(A)"), ("Geluid hoogste stand, op 1 meter", "ongeveer 50 dB(A)"),
           ("Vermogen", "27 tot 41 W"), ("Spanning", "220 tot 230 V"), ("Aantal per ruimte", "1 unit per 12 m²"), ("Montagehoogte", "hoger dan 2,3 m boven de vloer")]
    zend = [{"@type": "OfferShippingDetails", "shippingRate": {"@type": "MonetaryAmount", "value": f'{v:.2f}', "currency": "EUR"}, "shippingDestination": {"@type": "DefinedRegion", "addressCountry": cc}} for cc, v in F['verzending'].items()]
    return ld({
        "@context": "https://schema.org", "@type": "ProductGroup", "@id": f"{URL}/ventilator/#product", "name": F['naam'], "url": f"{URL}/ventilator/", "description": PRODUCT_TEKST,
        "brand": {"@type": "Brand", "name": "Ceilingflow"}, "productGroupID": "ceilingflow-60x60", "variesBy": ["https://schema.org/color"],
        "hasVariant": [{"@type": "Product", "sku": F['artikel'][c], "name": f"{F['naam']} {c.lower()}", "description": PRODUCT_TEKST, "color": c, "material": "ABS",
                        "image": [f"{URL}/img/{c.lower()}.webp", f"{URL}/img/{c.lower()}-hoek.webp"], "brand": {"@type": "Brand", "name": "Ceilingflow"},
                        "weight": {"@type": "QuantitativeValue", "value": F['gewicht_kg'], "unitCode": "KGM"}, "height": {"@type": "QuantitativeValue", "value": F['hoogte_mm'], "unitCode": "MMT"},
                        "additionalProperty": [{"@type": "PropertyValue", "name": a, "value": b} for a, b in eig],
                        "offers": {"@type": "Offer", "url": f"{URL}/ventilator/?kleur={c.lower()}", "priceCurrency": "EUR", "price": f"{F['prijs_inc']:.2f}",
                                   "priceSpecification": [{"@type": "UnitPriceSpecification", "price": f"{F['prijs_inc']:.2f}", "priceCurrency": "EUR", "valueAddedTaxIncluded": True},
                                                          {"@type": "UnitPriceSpecification", "price": f"{F['prijs_ex']:.2f}", "priceCurrency": "EUR", "valueAddedTaxIncluded": False}],
                                   "availability": "https://schema.org/PreOrder", "itemCondition": "https://schema.org/NewCondition", "seller": {"@type": "Organization", "name": "Ceilingflow"}, "shippingDetails": zend}}
                       for c in ("Wit", "Zwart")]})


def bol(plek, stijl='margin-top:10px;font-size:.9rem;opacity:.85', klas=''):
    return f'<p{klas} style="{stijl}">Liever via bol.com bestellen? Ceilingflow wit staat ook in onze eigen bol-winkel. <a href="{BOL}" target="_blank" rel="noopener" data-umami-event="bol-alternatief-klik" data-umami-event-plek="{plek}" style="text-decoration:underline">Bekijk op bol.com</a></p>'


def prijstabel(aantallen=(1, 2, 4, 10)):
    rows = ''.join(f'<tr><td>{n} {"unit" if n == 1 else "units"}</td><td>{eur(F["prijs_ex"] * n, 0)}</td><td>{eur(F["prijs_inc"] * n)}</td></tr>' for n in aantallen)
    return f'<table class="rv d1"><thead><tr><th>Aantal</th><th>Excl. btw</th><th>Incl. btw</th></tr></thead><tbody>{rows}</tbody></table>'


def hoeveel(kop, tekst, maten, uitleg):
    """Blok 'Hoeveel units per ruimte?' met het fabrikantadvies en de prijs erbij."""
    rows = ''
    for m, naam in maten:
        heel, deel = units(m)
        rows += f'<tr><td><b>{m} m²</b>{f"<span>{naam}</span>" if naam else ""}</td><td>{heel}</td><td>{deel}</td><td>{eur(F["prijs_ex"] * heel, 0)}</td></tr>'
    return f'''<section class="sec2" id="hoeveel" style="padding-top:0"><div class="wrap">
  <span class="eyebrow rv">Hoeveel units per ruimte?</span>
  <h2 class="h2 rv d1" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">{kop}</h2>
  <p class="lead rv d2" style="margin-top:20px;max-width:44em">{tekst}</p>
  <div class="hv rv"><table><thead><tr><th>Ruimte</th><th>Hele ruimte</th><th>Deel van de ruimte</th><th>Hele ruimte, excl. btw</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="soft rv" style="margin-top:18px;max-width:52em">Afgerond op hele units. Twijfel je, kies dan één unit meer. {uitleg}</p>
</div></section>
'''

INDEX_CSS = '''<style>
.hero{padding:clamp(22px,4.5vw,64px) 0 0;overflow:hidden}
.hero .wrap{display:grid;gap:22px}
.hero h1{font-size:clamp(44px,6.7vw,112px);margin:16px 0 0;text-wrap:balance}
.hero .row{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-top:24px}
.prijsregel{margin-top:18px;color:var(--soft);font-size:15px}.prijsregel b{font-size:26px;letter-spacing:-.04em;color:var(--ink);margin-right:2px}
@media(min-width:1000px){.hero .wrap{grid-template-columns:1.08fr 1fr;grid-template-areas:"kop stage" "uitleg stage";column-gap:clamp(40px,5vw,80px);grid-template-rows:auto 1fr}.hero .kop{grid-area:kop;align-self:end}.hero .stage{grid-area:stage}.hero .uitleg{grid-area:uitleg}}
.stage{position:relative;aspect-ratio:1/1.04;border-radius:clamp(26px,4vw,48px);overflow:hidden;background:radial-gradient(120% 90% at 50% 0%,color-mix(in srgb,var(--ink) 7%,var(--bg)),var(--bg2));transition:background .9s}
html .stage{background:#fff}.stage .grid{--line:rgba(13,15,16,.1)}
.stage{aspect-ratio:auto;padding-bottom:12px;align-self:start}
.stage .grid{position:absolute;inset:0;background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:calc(100%/6) calc(100%/4);opacity:.7}
@media(max-width:700px){.stage .grid{background-size:calc(100%/3) calc(100%/5)}}
.stage .swap{position:absolute;left:50%;top:50%;width:min(84%,560px);aspect-ratio:1;translate:-50% -61%;transform:perspective(1200px) rotateX(calc(var(--p,0)*28deg)) scale(calc(1 + var(--p,0)*.18));transition:transform .1s linear}
.stage .swap{position:relative;left:0;top:0;translate:none;width:100%;aspect-ratio:1/.76}.stage .swap img{border-radius:0;box-shadow:none}
.stage .swap img{width:100%;height:100%;object-fit:cover;border-radius:22px;box-shadow:0 50px 80px -30px rgba(0,0,0,.45),0 0 0 1px var(--line)}
html .stage .swap img{mix-blend-mode:multiply;box-shadow:none}
.chips{position:absolute;left:14px;right:14px;bottom:14px;display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
.chips{position:relative;left:0;right:0;bottom:0;margin:0 12px}
.chips div{padding:12px 14px;border-radius:18px;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(12px);box-shadow:inset 0 0 0 1px var(--line)}
.chips b{display:block;font-size:clamp(18px,2vw,26px);letter-spacing:-.03em}
.chips span{font-size:12px;color:var(--soft)}
.marq{overflow:hidden;border-block:1px solid var(--line);padding:22px 0;margin-top:clamp(60px,8vw,110px)}
.marq div{display:flex;gap:48px;width:max-content;animation:mq 38s linear infinite;font-size:clamp(28px,4vw,56px);font-weight:600;letter-spacing:-.04em;white-space:nowrap}
.marq span::after{content:"·";margin-left:48px;color:var(--acc)}
@keyframes mq{to{transform:translateX(-50%)}}
.sec{padding:clamp(90px,13vw,170px) 0}
.probs{display:grid;gap:12px;margin-top:50px}
@media(min-width:700px){.probs{grid-template-columns:1fr 1fr}}
@media(min-width:1100px){.probs{grid-template-columns:repeat(3,1fr)}}
.probs article{padding:28px;border-radius:var(--r);background:var(--card);box-shadow:inset 0 0 0 1px var(--line)}
.probs .n{font-size:13px;color:var(--acc);font-weight:700;letter-spacing:.1em}
.probs h3{font-size:26px;margin:14px 0 10px;letter-spacing:-.03em;line-height:1.05}
.probs p{color:var(--soft);font-size:15px}
.probs a{text-decoration:underline;text-underline-offset:3px}
.sol{display:grid;gap:50px}
@media(min-width:1000px){.sol{grid-template-columns:1.1fr 1fr;align-items:center;gap:80px}}
.sol ul{list-style:none;margin-top:30px;display:grid;gap:2px}
.sol li{display:flex;gap:14px;padding:16px 0;border-bottom:1px solid var(--line);font-size:17px}
.sol li::before{content:"";flex:0 0 10px;height:10px;margin-top:8px;border-radius:50%;background:var(--acc)}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.stats div{padding:28px 22px;border-radius:var(--r);background:var(--inv);color:var(--invink);transition:background-color .9s,color .9s}
.stats b{display:block;font-size:clamp(34px,4.4vw,60px);letter-spacing:-.05em;line-height:1}
.stats span{display:block;margin-top:10px;font-size:14px;opacity:.7}
.stats .noot{grid-column:1/-1}
.vid{margin-top:50px;border-radius:clamp(24px,4vw,44px);overflow:hidden;background:#000}
.vid video{width:100%;aspect-ratio:16/9;object-fit:cover}
.steps{display:grid;gap:12px;margin-top:16px}
@media(min-width:800px){.steps{grid-template-columns:repeat(3,1fr)}}
.steps div{padding:24px;border-radius:22px;box-shadow:inset 0 0 0 1px var(--line)}
.steps b{font-size:46px;letter-spacing:-.05em;color:var(--acc);line-height:1}
.steps p{margin-top:8px;font-weight:600;font-size:18px}
.apps{scroll-padding-left:16px;display:flex;gap:14px;overflow-x:auto;scroll-snap-type:x mandatory;padding:50px 16px 10px;margin:0 -16px;scrollbar-width:none}
.apps::-webkit-scrollbar{display:none}
.apps article{flex:0 0 min(84%,440px);scroll-snap-align:start;border-radius:var(--r);overflow:hidden;background:var(--card);box-shadow:inset 0 0 0 1px var(--line)}
.apps img{width:100%;aspect-ratio:4/3.4;object-fit:cover}
.apps article>a{display:block;height:100%}
.apps .t{padding:22px 24px 26px}
.apps h3{font-size:28px;letter-spacing:-.03em}
.apps p{color:var(--soft);font-size:15px;margin-top:8px}
.apps .tags{display:flex;gap:6px;margin-top:14px;flex-wrap:wrap}
.apps .tags span{font-size:12px;padding:6px 12px;border-radius:999px;box-shadow:inset 0 0 0 1px var(--line)}
.buy{display:grid;gap:40px;padding:clamp(28px,5vw,64px);border-radius:clamp(28px,4vw,52px);background:var(--card);box-shadow:inset 0 0 0 1px var(--line)}
@media(min-width:1000px){.buy{grid-template-columns:1fr 1fr;align-items:center}}
.buy .swap{aspect-ratio:1}
.buy .swap img{width:100%;height:100%;object-fit:cover;border-radius:26px}
html[data-kleur=wit] .buy .swap img{mix-blend-mode:multiply}
.pr{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:26px 0 6px}
.pr b{font-size:clamp(56px,7vw,96px);letter-spacing:-.06em;line-height:1}
.pr span{color:var(--soft);font-size:15px}
.ship{font-size:14px;color:var(--soft);margin:10px 0 26px}
.end{text-align:center;padding:clamp(90px,13vw,170px) 0}
.end .h2{max-width:12em;margin:20px auto 26px}
.mbar{position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:80;display:flex;align-items:center;gap:12px;padding:10px 10px 10px 18px;border-radius:999px;background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);box-shadow:inset 0 0 0 1px var(--line),0 20px 50px -20px rgba(0,0,0,.4);transform:translateY(140%);transition:transform .7s var(--ease),background-color .9s}
.mbar.show{transform:none}
html.bij-offerte .mbar{transform:translateY(140%)}
.mbar .t{flex:1;min-width:0;font-size:13px;line-height:1.25}
.mbar .t b{display:block;font-size:15px}
.mbar .btn{padding:14px 20px}
@media(min-width:1000px){.mbar{left:50%;right:auto;width:560px;translate:-50% 0}}
</style>'''


def index():
    probs = [("Warme lokalen", f'Als het binnen warmer wordt dan 25 °C, adviseert het <a href="{F["rivm"]}" target="_blank" rel="noopener">RIVM</a> scholen en kinderopvang om een ventilator te gebruiken.'),
             ("Stilstaande lucht", "In een vol kantoor of lokaal blijft de lucht hangen. Dan voelt het op een warme middag al snel benauwd."),
             ("Warmte onder het plafond", "In het stookseizoen stijgt warme lucht op. Boven is het warm, bij de bureaus en tafels merk je er minder van."),
             ("Losse ventilatoren", "Een tafel- of staande ventilator blaast één kant op, laat papieren waaien en moet elk jaar weer uit de kast."),
             ("Ruimte op de vloer", "Een staande ventilator neemt loopruimte in en staat precies waar kinderen, klanten of collega's langs moeten."),
             ("Snoeren door de ruimte", "Een snoer over de vloer is een struikelblok. In een school of opvang wil je dat niet.")]
    probs_html = ''.join(f'<article class="rv d{i % 3}"><div class="n">0{i + 1}</div><h3>{a}</h3><p>{b}</p></article>' for i, (a, b) in enumerate(probs))
    apps = [("school", "Scholen", "Luchtbeweging in het lokaal, niets op de vloer. De leerkracht kiest de stand met de afstandsbediening.", ["Klaslokalen", "Teamkamers"], "/scholen/", "Ceilingflow in het systeemplafond van een kleuterlokaal"),
            ("kinderopvang", "Kinderopvang", "Luchtbeweging vanaf het plafond, buiten bereik van kinderen. Geen snoer en geen ventilator in de speelhoek.", ["Groepsruimtes", "Peuteropvang"], "/kinderopvang/", "Ceilingflow in het systeemplafond van een groepsruimte in de kinderopvang"),
            ("kantoor", "Kantoren", "Geen tafelventilatoren meer op de bureaus. Eén unit per 12 m² en de vloer blijft vrij.", ["Werkkamers", "Vergaderruimtes"], "/kantoor/", "Ceilingflow in het systeemplafond van een werkkamer"),
            ("wit-hoek", "Zorg en praktijken", "Voor wachtkamers, huiskamers en teamkamers met een systeemplafond. Plaatsen kan zonder verbouwing.", ["Offerte aanvragen"], "#offerte", "Ceilingflow wit, schuin van onderen"),
            ("showroom", "Showrooms en winkels", "In zwart valt hij weg in een donker plafond, in wit past hij bij de gewone plafondplaten.", ["Showrooms", "Winkels"], "/ventilator/?kleur=zwart", "Ceilingflow zwart in het donkere systeemplafond van een showroom")]
    zorg = ' data-locatie="Zorginstelling"'  # kiest het type locatie vast in het formulier
    apps_html = ''.join(f'<article class="rv"><a href="{u}"{zorg if u == "#offerte" else ""} data-umami-event="home-toepassing" data-umami-event-plek="{t}"><img src="/img/{i}.webp" alt="{alt}" loading="lazy"><div class="t"><h3>{t}</h3><p>{p}</p><div class="tags">{"".join(f"<span>{x}</span>" for x in tg)}</div></div></a></article>' for i, t, p, tg, u, alt in apps)
    sectors = ''.join(f'<span>{s}</span>' for s in ["Scholen", "Kinderopvang", "Zorg", "Kantoren", "Vergaderruimtes", "Praktijken", "Showrooms"] * 2)
    extra = INDEX_CSS + product_ld() + faq_ld(HOME_FAQ) + ld({"@context": "https://schema.org", "@graph": [ORG, WEBSITE]})
    h = head('Plafondventilator voor 60x60 systeemplafond · Ceilingflow', 'Plafondventilator die één plaat van je 60x60 systeemplafond vervangt. 130 m³ lucht per minuut, 27 tot 41 W, wit of zwart, €299 excl. btw.', '/', extra)
    body = nav('/') + f'''
<main>
<section class="hero"><div class="wrap">
  <div class="kop">
    <span class="eyebrow rv">Plafondventilator voor 60×60 systeemplafonds</span>
    <h1 class="rv d1">De ventilator die in je <em>plafond</em> past.</h1>
  </div>
  <div class="stage rv" id="stage">
    <div class="grid"></div>
    <div class="swap"><img class="w" src="/img/wit.webp" alt="Ceilingflow plafondventilator in wit, van onderen gezien" fetchpriority="high"><img class="z" src="/img/zwart.webp" alt="Ceilingflow plafondventilator in zwart met afstandsbediening"></div>
    <div class="chips"><div><b>60×60</b><span>vervangt één plafondplaat</span></div><div><b>130 m³</b><span>lucht per minuut, hoogste stand</span></div><div><b>{CENT_HOOG} cent</b><span>stroom per werkdag, hoogste stand</span></div><div><b>5,5 kg</b><span>gewicht per unit</span></div></div>
  </div>
  <div class="uitleg">
    <p class="lead rv d2">Plafondplaat eruit, Ceilingflow erin, stekker in het stopcontact. Zo komt de luchtstroom vanaf het plafond, zonder losse ventilatoren en zonder snoeren op de vloer.</p>
    <p class="prijsregel rv d2"><b>€299</b> excl. btw per unit · €361,79 incl. btw · afstandsbediening inbegrepen</p>
    <div class="row rv d3"><a class="btn acc" href="/ventilator/">Bekijk en bestel</a><a class="btn ghost" href="#offerte">Offerte voor meerdere ruimtes</a>{kleur_toggle()}</div>
    <p class="rv d3" style="margin-top:14px;font-size:.95rem"><a href="/scholen/#per-lokaal" data-umami-event="home-naar-scholen" style="text-decoration:underline">Scholen: aantal en prijs</a> · <a href="/kinderopvang/#per-groep" data-umami-event="home-naar-kdv" style="text-decoration:underline">Kinderopvang: aantal en prijs</a> · <a href="/kantoor/#per-ruimte" data-umami-event="home-naar-kantoor" style="text-decoration:underline">Kantoren: aantal en prijs</a></p>
  </div>
</div>
<div class="marq" aria-hidden="true"><div>{sectors}</div></div>
</section>

<section class="sec" id="probleem"><div class="wrap">
  <span class="eyebrow rv">Herkenbaar?</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Warme ruimtes die<br>iedereen <em>kent</em>.</h2>
  <div class="probs">{probs_html}</div>
</div></section>

<section class="sec" id="oplossing" style="padding-top:0"><div class="wrap sol">
  <div>
    <span class="eyebrow rv">De oplossing</span>
    <h2 class="h2 rv d1" style="margin-top:20px">Een ventilator die<br><em>erbij hoort</em>.</h2>
    <p class="lead rv d2" style="margin-top:24px">Ceilingflow neemt de plaats in van één plafondplaat. De rand ligt in het rooster, de schoepen draaien achter een beschermrooster en de vloer blijft vrij.</p>
    <ul>
      <li class="rv">Geen buitenunit, geen leidingen en geen luchtkanaal nodig</li>
      <li class="rv">Ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit</li>
      <li class="rv">Drie standen en een ronddraaiende luchtstroom, met afstandsbediening</li>
      <li class="rv">Rustig op de laagste stand, 130 m³ lucht per minuut op de hoogste</li>
      <li class="rv">Het hele jaar bruikbaar: op warme dagen een luchtstroom die verkoelend aanvoelt, in het stookseizoen meng je de warme lucht onder het plafond met de rest van de ruimte</li>
    </ul>
  </div>
  <div class="stats">
    <div class="rv"><b>{CENT_HOOG} cent</b><span>stroom per werkdag van 8 uur op de hoogste stand</span></div>
    <div class="rv d1"><b>20.000</b><span>draaiuren of meer volgens de fabrikant</span></div>
    <div class="rv d2"><b>12 m²</b><span>per unit is het fabrikantadvies</span></div>
    <div class="rv d3"><b>5,5 kg</b><span>gewicht van één unit</span></div>
    <p class="noot rv">{STROOM_BRON}</p>
  </div>
</div></section>

<section class="sec" id="installatie" style="padding-top:0"><div class="wrap">
  <span class="eyebrow rv">Plaatsen</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Drie stappen<br>en hij <em>draait</em>.</h2>
  <div class="vid rv"><video controls playsinline preload="none" poster="/img/installatie-poster.webp"><source src="/img/installatie.mp4" type="video/mp4"></video></div>
  <div class="steps"><div class="rv"><b>01</b><p>Plafondplaat eruit</p></div><div class="rv d1"><b>02</b><p>Ceilingflow in het rooster</p></div><div class="rv d2"><b>03</b><p>Stekker in het stopcontact</p></div></div>
  <p class="noot rv">Zet eerst de groep van het stopcontact uit en werk vanaf een stevige trap. De unit weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is. Zit er nog geen stopcontact boven het plafond, laat dat dan eerst aanleggen door een elektricien.</p>
</div></section>

<section class="sec" id="toepassingen" style="padding-top:0"><div class="wrap">
  <span class="eyebrow rv">Toepassingen</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Voor ruimtes met<br>een <em>systeemplafond</em>.</h2>
  <div class="apps">{apps_html}</div>
  <p class="rv" style="margin-top:28px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn ghost" href="/scholen/">Ceilingflow voor scholen</a><a class="btn ghost" href="/kinderopvang/">Ceilingflow voor kinderopvang</a><a class="btn ghost" href="/kantoor/">Ceilingflow voor kantoren</a><a class="btn ghost" href="/winter/">Plafondventilator in de winter</a></p>
</div></section>

<section class="sec" id="product" style="padding-top:0"><div class="wrap">
  <div class="buy">
    <div class="swap rv"><img class="w" src="/img/wit-hoek.webp" alt="Ceilingflow wit schuin van onderen" loading="lazy"><img class="z" src="/img/zwart-hoek.webp" alt="Ceilingflow zwart schuin van onderen" loading="lazy"></div>
    <div>
      <span class="eyebrow rv">Ceilingflow plafondventilator 60×60</span>
      <h2 class="h2 rv d1" style="margin-top:20px;font-size:clamp(40px,5.6vw,80px)">Kies je kleur.<br>De site kleurt <em>mee</em>.</h2>
      <div class="pr rv d2"><b>€299</b><span>excl. btw · €361,79 incl. btw</span></div>
      <p class="ship rv d2">Verzending per bestelling: Nederland €9,50, België €18,50. Leverdatum vooraf weten? Bel <a href="tel:+31634333809" style="white-space:nowrap;text-decoration:underline">{PHONE}</a>.</p>
      <div class="rv d3" style="display:flex;flex-wrap:wrap;gap:12px">{kleur_toggle()}<a class="btn acc" href="/ventilator/" id="buyLink">Bestel <span data-kleur-naam>Wit</span></a></div>
    </div>
  </div>
</div></section>

{offerte(pad='/')}
{faq_block(HOME_FAQ)}

<section class="end"><div class="wrap">
  <span class="eyebrow rv">Ceilingflow</span>
  <h2 class="h2 rv d1">Klaar voor de eerste <em>warme dag</em>.</h2>
  <p class="lead rv d2" style="margin:0 auto 30px">Plaats hem nu en gebruik hem de rest van het stookseizoen op de laagste stand. Na je bestelling mailen we je de leverdatum.</p>
  <div class="rv d3" style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn acc" href="/ventilator/">Bestel Ceilingflow · €299 excl. btw</a><a class="btn ghost" href="#offerte">Zakelijke offerte</a></div>
</div></section>
</main>
<div class="mbar" id="mbar"><div class="t"><b>Ceilingflow · <span data-kleur-naam>Wit</span></b>€299 excl. btw · €361,79 incl.</div><a class="btn acc" href="/ventilator/">Bestel</a></div>
''' + footer() + '''<script>
const stage = document.getElementById('stage');
function sp(){ const r = stage.getBoundingClientRect(), h = innerHeight; const p = Math.min(1, Math.max(0, (h * .12 - r.top) / (r.height + h * .2))); stage.style.setProperty('--p', p.toFixed(3)); }
addEventListener('scroll', sp, {passive:true}); sp();
const mbar = document.getElementById('mbar');
new IntersectionObserver(([e]) => mbar.classList.toggle('show', !e.isIntersecting && e.boundingClientRect.top < 0)).observe(document.querySelector('.hero .row'));
document.addEventListener('cf:kleur', e => { const b = document.getElementById('buyLink'); if (b) b.href = '/ventilator/?kleur=' + e.detail; });
document.getElementById('buyLink').href = '/ventilator/?kleur=' + document.documentElement.dataset.kleur;
</script>
</body>
</html>
'''
    return h + body


PDP_CSS = '''<style>
.pdp{display:grid;gap:34px;padding:24px 0 90px}
@media(min-width:1000px){.pdp{grid-template-columns:1.15fr 1fr;gap:64px;padding:40px 0 120px;align-items:start}}
.gal{position:relative;min-width:0}
@media(min-width:1000px){.gal{position:sticky;top:96px}}
.slides{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;border-radius:32px;scrollbar-width:none}
.slides::-webkit-scrollbar{display:none}
.slide{flex:0 0 100%;aspect-ratio:1;scroll-snap-align:center;overflow:hidden;background:radial-gradient(120% 90% at 50% 0%,color-mix(in srgb,var(--ink) 7%,var(--bg)),var(--bg2));transition:background .9s}
.slide img{width:100%;height:100%}
.slide img.cut{object-fit:cover;background:#fff}
.slide img.cover{object-fit:cover}
.gnav{display:flex;gap:10px;margin-top:12px;overflow-x:auto;scrollbar-width:none;padding-bottom:4px}
.gnav::-webkit-scrollbar{display:none}
.gnav button{flex:0 0 70px;height:70px;border-radius:16px;border:0;padding:0;overflow:hidden;cursor:pointer;background:var(--bg2);box-shadow:inset 0 0 0 1px var(--line);opacity:.55;transition:opacity .3s,box-shadow .3s}
.gnav button[aria-current=true]{opacity:1;box-shadow:inset 0 0 0 2px var(--ink)}
.gnav img{width:100%;height:100%;object-fit:cover}
.gnav img.c{object-fit:cover}
.info h1{font-size:clamp(46px,5.6vw,84px);margin:14px 0 12px}
.info h1 em{font-style:normal;color:var(--acc)}
@media(max-width:600px){.info h1{font-size:min(46px,11.4vw)}}
.crumb{font-size:13px;color:var(--soft)}
.crumb a{text-decoration:underline;text-underline-offset:3px}
.price{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:24px 0 6px}
.price b{font-size:58px;letter-spacing:-.06em;line-height:1}
.price span{font-size:14px;color:var(--soft)}
.lbl{display:flex;justify-content:space-between;font-size:13px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;margin:28px 0 12px}
.lbl em{font-style:normal;font-weight:500;text-transform:none;letter-spacing:0;color:var(--soft)}
.info .kleur{display:flex}
.info .kleur button{flex:1;justify-content:center;padding:14px}
.qrow{display:flex;gap:12px;margin-top:26px;flex-wrap:wrap}
.qty{display:inline-flex;align-items:center;border-radius:999px;box-shadow:inset 0 0 0 1px var(--line);background:var(--card)}
.qty button{width:50px;height:58px;border:0;background:none;cursor:pointer;font-size:20px}
.qty input{width:44px;border:0;background:none;text-align:center;font-weight:600;font-size:17px;-moz-appearance:textfield}
.qty input::-webkit-outer-spin-button,.qty input::-webkit-inner-spin-button{-webkit-appearance:none;margin:0}
.qrow .btn{flex:1 1 200px}
.tot{font-size:14px;color:var(--soft);margin-top:14px}
.tot b{color:var(--ink)}
.alt{display:block;text-align:center;margin-top:14px;font-size:14px;font-weight:600;text-decoration:underline;text-underline-offset:4px;cursor:pointer;background:none;border:0;width:100%}
.eta{display:flex;gap:12px;align-items:center;margin-top:22px;padding:16px 18px;border-radius:18px;background:var(--card);box-shadow:inset 0 0 0 1px var(--line);font-size:14px}
.eta .dot{width:9px;height:9px;border-radius:50%;background:var(--acc);box-shadow:0 0 0 5px color-mix(in srgb,var(--acc) 22%,transparent);flex:0 0 auto}
.usps{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}
.usps div{padding:14px 16px;border-radius:16px;background:var(--card);box-shadow:inset 0 0 0 1px var(--line);font-size:13px;line-height:1.35;color:var(--soft)}
.usps b{display:block;font-size:14px;color:var(--ink)}
.info>.acc{margin-top:30px;border-top:1px solid var(--line)}
.why{padding:clamp(80px,12vw,150px) 0}
.feat{display:grid;gap:12px;margin-top:46px}
@media(min-width:700px){.feat{grid-template-columns:1fr 1fr}}
@media(min-width:1100px){.feat{grid-template-columns:repeat(3,1fr)}}
.feat article{padding:28px;border-radius:var(--r);background:var(--card);box-shadow:inset 0 0 0 1px var(--line)}
.feat h3{font-size:26px;letter-spacing:-.03em;margin-bottom:10px;line-height:1.05}
.feat p{color:var(--soft);font-size:15px}
.feat a{text-decoration:underline;text-underline-offset:3px}
.about{display:grid;gap:30px;padding-bottom:clamp(80px,12vw,150px)}
@media(min-width:1000px){.about{grid-template-columns:1fr 1fr;gap:70px;align-items:center}}
.about img{border-radius:var(--r);width:100%;aspect-ratio:4/3;object-fit:cover}
.about p{color:var(--soft);margin-top:16px;font-size:17px}
.mbar{position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:80;display:flex;align-items:center;gap:12px;padding:10px 10px 10px 18px;border-radius:999px;background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);box-shadow:inset 0 0 0 1px var(--line),0 20px 50px -20px rgba(0,0,0,.4);transform:translateY(140%);transition:transform .7s var(--ease),background-color .9s}
.mbar.show{transform:none}
html.bij-offerte .mbar{transform:translateY(140%)}
.mbar .t{flex:1;min-width:0;font-size:13px;line-height:1.25}
.mbar .t b{display:block;font-size:15px}
.mbar .btn{padding:14px 20px}
@media(min-width:1000px){.mbar{left:50%;right:auto;width:580px;translate:-50% 0}}
</style>'''


LAMP_ROWS = [
    ("Verlichting", "Geen lamp. Je bestaande LED-panelen of armaturen blijven in het plafond zitten.", "Een lamp of LED-module zit in de ventilator zelf."),
    ("Plafond", "60×60 systeemplafond: de unit vervangt één plafondplaat. Vast plafond met opbouwframe.", "Een gewoon plafond met een lichtpunt of plafondhaak."),
    ("Aansluiting", "Stekker in een stopcontact boven het plafond.", "Aangesloten op het lichtpunt in het plafond."),
    ("Bediening", "Afstandsbediening voor drie standen en ronddraaiende luchtstroom.", "Wandschakelaar, trekkoord of afstandsbediening, verschilt per model."),
    ("Bedoeld voor", "Klaslokalen, kinderopvang, kantoren en praktijkruimtes.", "Woonkamer, slaapkamer en andere ruimtes thuis."),
]
LAMP_CSS = """<style>
.lamp{padding:0 0 clamp(80px,12vw,150px)}
.lamp .lead{margin-top:22px;max-width:44em}
.lamp-t{margin-top:40px;border-radius:var(--r);background:var(--card);box-shadow:inset 0 0 0 1px var(--line);overflow-x:auto}
.lamp-t table{width:100%;border-collapse:collapse;min-width:620px;font-size:15px}
.lamp-t th,.lamp-t td{padding:16px 20px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
.lamp-t tr:last-child td{border-bottom:0}
.lamp-t th{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--soft);font-weight:600}
.lamp-t td:first-child{font-weight:600;white-space:nowrap}
.lamp-t td{color:var(--soft)}
.lamp-t td:nth-child(2){color:var(--ink)}
@media(max-width:700px){.lamp-t table{min-width:0}.lamp-t thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.lamp-t tr{display:block;padding:16px 18px;border-bottom:1px solid var(--line)}.lamp-t tr:last-child{border-bottom:0}.lamp-t td{display:block;padding:0;border:0}.lamp-t td+td{margin-top:10px}.lamp-t td[data-k]::before{content:attr(data-k);display:block;font-size:12px;color:var(--soft)}}
</style>"""


def lamp_html():
    """Zoekgat 'plafondventilator met lamp' (seo-gap 24 nov 2026): eerlijk antwoord, Ceilingflow heeft geen lamp."""
    rows = ''.join(f'<tr><td>{a}</td><td data-k="Ceilingflow">{b}</td><td data-k="Plafondventilator met lamp">{c}</td></tr>' for a, b, c in LAMP_ROWS)
    return f'''<section class="lamp" id="met-lamp"><div class="wrap">
  <span class="eyebrow rv">Met of zonder lamp</span>
  <h2 class="h2 rv d1" style="margin-top:20px;font-size:clamp(38px,5vw,72px)">Plafondventilator<br><em>met lamp?</em></h2>
  <p class="lead rv">Ceilingflow heeft geen lamp. De unit vervangt één plaat van 60×60 cm in het systeemplafond, zodat de LED-panelen of armaturen die er al hangen gewoon blijven zitten. Licht en luchtbeweging blijven zo twee aparte toestellen. Zoek je een ventilator met lamp voor thuis, dan past een klassieke plafondventilator met schoepen en verlichting beter. Die verkopen wij niet.</p>
  <div class="lamp-t rv"><table><thead><tr><th>Onderdeel</th><th>Ceilingflow</th><th>Plafondventilator met lamp</th></tr></thead><tbody>{rows}</tbody></table></div>
  <h3 class="rv" id="zonder-lamp" style="margin-top:48px;font-size:clamp(24px,2.6vw,36px);letter-spacing:-.03em;line-height:1.05">Plafondventilator zonder lamp voor het systeemplafond</h3>
  <p class="lead rv">Zoek je juist een plafondventilator zonder lamp, omdat het licht in de ruimte al geregeld is? Dan is Ceilingflow daarvoor gemaakt. De rand ligt in het rooster op de plek van één plaat, de ventilator steekt onder het plafond uit en de schoepen draaien achter een beschermrooster. Hij verplaatst 130 m³ lucht per minuut op de hoogste stand, gebruikt 27 tot 41 W en je bedient hem met de afstandsbediening. Hang hem hoger dan 2,3 meter boven de vloer.</p>
</div></section>'''


def pdp():
    feats = [("Zo geplaatst", "Plafondplaat eruit, Ceilingflow erin, stekker in het stopcontact. Ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit."),
             ("Rustig of juist krachtig", "De laagste stand voor lessen en overleg, ongeveer 40 dB(A) op 1 meter. De hoogste stand voor warme middagen, met 130 m³ lucht per minuut en ongeveer 50 dB(A)."),
             ("De vloer blijft vrij", "Geen staande ventilator om te verplaatsen, geen snoer om over te struikelen. De schoepen draaien achter een rooster."),
             ("Bediening van je plek", "De afstandsbediening zit erbij: drie standen en een ronddraaiende luchtstroom. Kwijt? Dan bedien je hem op de unit zelf."),
             (f"{CENT_HOOG} cent per werkdag", f"41 W op de hoogste stand, 27 W op de laagste. {STROOM_BRON}"),
             ("Het hele jaar nuttig", "Op warme dagen een luchtstroom die verkoelend aanvoelt. In het stookseizoen meng je de warme lucht onder het plafond met de rest van de ruimte.")]
    feats_html = ''.join(f'<article class="rv d{i % 3}"><h3>{a}</h3><p>{b}</p></article>' for i, (a, b) in enumerate(feats))
    extra = PDP_CSS + LAMP_CSS + product_ld() + faq_ld(PDP_FAQ) + crumb_ld('Ceilingflow plafondventilator 60×60', '/ventilator/')
    h = head('Ceilingflow plafondventilator 60×60 · €299 excl. btw', 'Plafondventilator voor het 60x60 systeemplafond. €299 excl. btw (€361,79 incl.), wit of zwart, 130 m³ lucht per minuut, met afstandsbediening.', '/ventilator/', extra)
    body = nav('/ventilator/') + f'''
<main class="wrap">
<div class="pdp" id="buy">
  <div class="gal">
    <div class="slides" id="slides"></div>
    <div class="gnav" id="gnav"></div>
  </div>
  <div class="info">
    <div class="crumb"><a href="/">Home</a> / Ventilator</div>
    <h1>Ceilingflow <em>plafondventilator</em> 60×60</h1>
    <p class="crumb">Vervangt één plaat in een 60×60 systeemplafond · artikelnummer <span id="artnr">24-0009</span></p>
    <div class="price"><b>€299</b><span>excl. btw · €361,79 incl. btw · excl. verzending</span></div>
    <div class="lbl">Kleur <em data-kleur-naam>Wit</em></div>
    {kleur_toggle()}
    <div class="lbl">Aantal units <em>1 unit per 12 m²</em></div>
    <div class="qrow">
      <div class="qty"><button type="button" id="qm" aria-label="Minder">−</button><input id="q" type="number" min="1" max="99" value="1" inputmode="numeric" aria-label="Aantal"><button type="button" id="qp" aria-label="Meer">+</button></div>
      <button class="btn acc" type="button" id="addBtn" data-koop-label>In winkelmandje</button>
    </div>
    <p class="tot" id="tot"></p>
    <button class="alt" type="button" data-offerte-knop>Meer dan 10 units? Vraag een offerte aan</button>
    <div class="eta"><span class="dot"></span><span>Vooraf weten wanneer we leveren? Bel <a href="tel:+31634333809" style="text-decoration:underline;white-space:nowrap">{PHONE}</a>. Na je bestelling krijg je de leverdatum ook per mail.</span></div>
    <div class="usps">
      <div><b>Nederland €9,50</b>verzending per bestelling</div>
      <div><b>België €18,50</b>verzending per bestelling</div>
      <div><b>Btw-factuur</b>bij elke bestelling</div>
      <div><b>Afstandsbediening</b>inbegrepen</div>
    </div>
    <p style="margin-top:14px;font-size:.9rem;opacity:.85">Meerdere ruimtes? <a href="/kantoor/#per-ruimte" data-umami-event="ventilator-naar-kantoor" style="text-decoration:underline">Kantoren: aantal en prijs per ruimte</a> · <a href="/scholen/#per-lokaal" data-umami-event="ventilator-naar-scholen" style="text-decoration:underline">Scholen: aantal en prijs per lokaal</a></p>
    {bol('ventilator')}
    <div class="acc">
      <details id="specs" open><summary>Specificaties</summary><div class="a">{specs_html()}</div></details>
      {productinfo_206()}
      <details><summary>Verzending en levering</summary><div class="a"><p>{VERZEND}</p><p>Bel {PHONE} als je de leverdatum vooraf wilt weten. Na je bestelling krijg je hem per mail. De verzendkosten zie je in de kassa voordat je betaalt.</p></div></details>
      <details><summary>Retour</summary><div class="a"><p>Bestel je als particulier, dan mag je de koop binnen 14 dagen na ontvangst zonder opgave van reden herroepen. Laat het ons weten via <a href="mailto:{MAIL}" style="text-decoration:underline">{MAIL}</a> of {PHONE}, dan regelen we de retour.</p><p>Bestel je zakelijk, neem dan contact op, dan kijken we samen naar je situatie.</p></div></details>
      <details><summary>Plaatsen en onderhoud</summary><div class="a"><p>Zet eerst de groep van het stopcontact boven het plafond uit en werk vanaf een stevige trap. Je legt Ceilingflow in het bestaande 60×60 plafondrooster, op de plek van één plaat. De rand ligt in het rooster, de ventilator steekt onder het plafond uit. Reken op ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit.</p><p>De unit weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is. Hang hem hoger dan 2,3 meter boven de vloer, in een droge binnenruimte.</p><p>Onderhoud: een paar keer per jaar het rooster en de luchtinlaat stofvrij maken, met de stroom eraf.</p></div></details>
    </div>
    <p style="margin-top:14px;font-size:.92rem;opacity:.85">Nu in het stookseizoen: op de laagste stand mengt hij de warme lucht onder het plafond met de rest van de ruimte. <a href="/winter/" data-umami-event="ventilator-naar-winter" style="text-decoration:underline">Zo werkt hij in de winter</a></p>
  </div>
</div>
</main>

<section class="why"><div class="wrap">
  <span class="eyebrow rv">Waarom Ceilingflow</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Luchtbeweging in de<br>ruimte, <em>niets op de vloer</em>.</h2>
  <div class="feat">{feats_html}</div>
</div></section>

{lamp_html()}

<section><div class="wrap about">
  <img class="rv" src="/img/school.webp" alt="Twee Ceilingflow units in het systeemplafond van een kleuterlokaal" loading="lazy">
  <div class="rv d1">
    <span class="eyebrow">Goed om te weten</span>
    <h2 class="h2" style="margin-top:20px;font-size:clamp(38px,5vw,72px)">Ventilator of<br><em>airco?</em></h2>
    <p>Airco verlaagt de temperatuur. Ceilingflow doet dat niet: hij laat de lucht bewegen. Luchtbeweging helpt om zweet te laten verdampen en dat voelt op warme dagen verkoelend aan, zo legt de <a href="{F['ggd']}" target="_blank" rel="noopener" style="text-decoration:underline">GGD</a> uit.</p>
    <p>Daar staat tegenover dat je geen buitenunit, leidingen of luchtkanaal nodig hebt en dat hij 41 W gebruikt op de hoogste stand. Hij voert geen buitenlucht aan en verlaagt CO2 niet, dus blijf gewoon luchten en ventileren.</p>
    <p>Geschikt voor droge binnenruimtes met een systeemplafond: kantoren, klaslokalen, groepsruimtes, wachtkamers, vergaderzalen, winkels en showrooms.</p>
  </div>
</div></section>

{offerte('Offerte voor meerdere ruimtes', pad='/ventilator/')}
{faq_block(PDP_FAQ)}

<div class="mbar" id="mbar"><div class="t"><b>Ceilingflow · <span data-kleur-naam>Wit</span></b><span id="mTot">€299 excl. btw</span></div><button class="btn acc" type="button" id="mAdd" data-koop-label>In mandje</button></div>
''' + footer() + '''<script>
const $ = s => document.querySelector(s), root = document.documentElement;
const ART = {wit: '24-0009', zwart: '24-0008'};
const G = {
  wit: [['cut','wit','Ceilingflow wit van onderen, met kabel en stekker'],['cut','wit-hoek','Ceilingflow wit schuin van onderen'],['cover','school','Twee Ceilingflow units in een kleuterlokaal'],['cover','kinderopvang','Ceilingflow in een groepsruimte van de kinderopvang'],['cover','kantoor','Ceilingflow in een werkkamer'],['cover','school-2','Ceilingflow in een lokaal met systeemplafond']],
  zwart: [['cut','zwart','Ceilingflow zwart met afstandsbediening'],['cut','zwart-hoek','Ceilingflow zwart schuin van onderen'],['cut','zwart-2','Ceilingflow zwart van opzij'],['cover','showroom','Ceilingflow zwart in een showroom']]
};
const slides = $('#slides'), gnav = $('#gnav');
function gallery(k){
  const g = G[k];
  slides.innerHTML = g.map((s, i) => `<div class="slide"><img class="${s[0]}" src="/img/${s[1]}.webp" alt="${s[2]}" ${i ? 'loading="lazy"' : 'fetchpriority="high"'}></div>`).join('');
  gnav.innerHTML = g.map((s, i) => `<button type="button" aria-label="Foto ${i + 1}" aria-current="${i === 0}"><img class="${s[0] === 'cut' ? 'c' : ''}" src="/img/${s[1]}.webp" alt="" loading="lazy"></button>`).join('');
  slides.scrollLeft = 0;
}
gnav.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; slides.scrollTo({left: [...gnav.children].indexOf(b) * slides.clientWidth, behavior: 'smooth'}); });
slides.addEventListener('scroll', () => { const i = Math.round(slides.scrollLeft / slides.clientWidth); [...gnav.children].forEach((b, j) => b.setAttribute('aria-current', j === i)); }, {passive: true});
const qi = $('#q'); let q = 1;
function upd(){ q = Math.max(1, Math.min(99, parseInt(qi.value) || 1)); qi.value = q;
  $('#tot').innerHTML = `Totaal <b>${CF.eur(299 * q)}</b> excl. btw · ${CF.eur(361.79 * q)} incl. btw${q > 1 ? ` · ${q} units` : ''}`;
  $('#mTot').textContent = `${CF.eur(299 * q)} excl. btw${q > 1 ? ` · ${q}×` : ''}`; }
$('#qm').onclick = () => { qi.value = q - 1; upd(); };
$('#qp').onclick = () => { qi.value = q + 1; upd(); };
qi.addEventListener('change', upd);
function doAdd(){ const k = root.dataset.kleur; CF.add(k, q); if (CF.READY) { const t = $('#toast'); t.textContent = `${q}× Ceilingflow ${k === 'zwart' ? 'Zwart' : 'Wit'} toegevoegd`; t.classList.add('on'); setTimeout(() => t.classList.remove('on'), 2200); } }
$('#addBtn').onclick = doAdd; $('#mAdd').onclick = doAdd;
document.addEventListener('cf:kleur', e => { gallery(e.detail); $('#artnr').textContent = ART[e.detail]; history.replaceState(null, '', '?kleur=' + e.detail); });
gallery(root.dataset.kleur); $('#artnr').textContent = ART[root.dataset.kleur]; upd();
const mbar = $('#mbar');
new IntersectionObserver(([e]) => mbar.classList.toggle('show', !e.isIntersecting && e.boundingClientRect.top < 0)).observe($('#addBtn'));
</script>
</body>
</html>
'''
    return h + body



SCHOOL_CSS = """<style>
.sh{padding:clamp(40px,6vw,80px) 0 0}
.sh .crumb{font-size:13px;color:var(--soft);margin-bottom:22px}
.sh .row{display:flex;flex-wrap:wrap;gap:12px;margin-top:30px}
.sh .hero-img{width:100%;aspect-ratio:16/8;object-fit:cover;border-radius:clamp(24px,4vw,44px);margin-top:clamp(36px,5vw,60px)}
@media(max-width:700px){.sh .hero-img{aspect-ratio:4/3.4}}
.sec2{padding:clamp(80px,11vw,140px) 0}
.vg{display:grid;gap:12px;margin-top:50px}
@media(min-width:700px){.vg{grid-template-columns:1fr 1fr}}
@media(min-width:1100px){.vg{grid-template-columns:repeat(3,1fr)}}
.vg article{padding:28px;border-radius:var(--r);background:var(--card);box-shadow:inset 0 0 0 1px var(--line)}
.vg h3{font-size:24px;letter-spacing:-.03em;margin-bottom:10px}
.vg p,.soft{color:var(--soft);font-size:15px}
.eerlijk{display:grid;gap:30px;padding:clamp(28px,5vw,60px);border-radius:clamp(28px,4vw,52px);background:var(--inv);color:var(--invink)}
.eerlijk p{font-size:17px;opacity:.85}
.eerlijk p+p{margin-top:14px}
@media(min-width:1000px){.eerlijk{grid-template-columns:1fr 1.2fr;align-items:center}}
.kost{display:grid;gap:40px}
@media(min-width:1000px){.kost{grid-template-columns:1fr 1fr;align-items:center}}
.kost .soft{margin-top:14px}
.kost table{width:100%;border-collapse:collapse;font-size:17px}
.kost th{text-align:left;font-size:13px;color:var(--soft);font-weight:500;padding:0 0 12px}
.kost td{padding:16px 0;border-top:1px solid var(--line)}
.kost td+td,.kost th+th{text-align:right}
.hv{margin-top:36px;border-radius:var(--r);background:var(--card);box-shadow:inset 0 0 0 1px var(--line);padding:6px clamp(16px,3vw,34px)}
.hv table{width:100%;border-collapse:collapse;font-size:clamp(15px,1.4vw,18px)}
.hv th{text-align:left;font-size:13px;color:var(--soft);font-weight:500;padding:16px 8px 12px 0;vertical-align:bottom;line-height:1.25}
.hv td{padding:16px 8px 16px 0;border-top:1px solid var(--line);font-variant-numeric:tabular-nums}
.hv td span{display:block;font-size:13px;color:var(--soft)}
.hv td+td,.hv th+th{text-align:right;padding-right:0;padding-left:10px}
.hv td:last-child{white-space:nowrap}
.soft a,.vg a{text-decoration:underline;text-underline-offset:3px}
.st{display:grid;gap:12px;margin-top:24px}
@media(min-width:800px){.st{grid-template-columns:repeat(3,1fr)}}
.st div{padding:24px;border-radius:22px;box-shadow:inset 0 0 0 1px var(--line)}
.st b{font-size:46px;letter-spacing:-.05em;color:var(--acc);line-height:1}
.st p{margin-top:8px;font-weight:600;font-size:18px}
.st span{display:block;margin-top:6px;color:var(--soft);font-size:15px}
</style>"""


def eerlijk(alineas, kop='Wat Ceilingflow <em>niet</em> doet.'):
    return f'''<section class="sec2" style="padding-top:0"><div class="wrap eerlijk rv">
  <div><span class="eyebrow">Eerlijk is eerlijk</span><h2 class="h2" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">{kop}</h2></div>
  <div>{"".join(f"<p>{a}</p>" for a in alineas)}</div>
</div></section>
'''


def kost(id_, kop, lead, soft, aantallen=(1, 2, 4, 10)):
    return f'''<section class="sec2" id="{id_}" style="padding-top:0"><div class="wrap kost">
  <div class="rv">
    <span class="eyebrow">Wat kost het</span>
    <h2 class="h2" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">{kop}</h2>
    <p class="lead" style="margin-top:18px">{lead}</p>
    <p class="soft">{soft}</p>
  </div>
  {prijstabel(aantallen)}
</div></section>
'''


def stappen(kop, items, na=''):
    d = ''.join(f'<div class="rv d{i}"><b>{i + 1}</b><p>{a}</p><span>{b}</span></div>' for i, (a, b) in enumerate(items))
    return f'''<section class="sec2" style="padding-top:0"><div class="wrap">
  <span class="eyebrow rv">{kop}</span>
  <div class="st">{d}</div>
  {na}
</div></section>
'''


def kaarten(items):
    return ''.join(f'<article class="rv d{i % 3}"><h3>{a}</h3><p>{b}</p></article>' for i, (a, b) in enumerate(items))


def links(*paren):
    return '<p class="rv" style="margin-top:28px;display:flex;gap:12px;flex-wrap:wrap">' + ''.join(f'<a class="btn ghost" href="{u}">{t}</a>' for t, u in paren) + '</p>'


SCHOOL_FAQ = [
    ("Stoort Ceilingflow tijdens de les?", "Tijdens uitleg en toetsen kies je de laagste stand. Die is in een testlab gemeten op ongeveer 40 dB(A) op 1 meter afstand. De hoogste stand maakt ongeveer 50 dB(A). Die hoor je, dus gebruik hem in de pauze of op een echt warme middag. De leerkracht kiest de stand met de afstandsbediening. Wil je het zeker weten, plaats dan eerst één unit en luister zelf."),
    ("Is een plafondventilator veilig in een klaslokaal?", "Ceilingflow hangt in het systeemplafond, hoger dan 2,3 meter boven de vloer. De schoepen draaien achter een rooster. Er staat niets op de vloer en er loopt geen snoer door het lokaal."),
    ("Hoeveel units heeft een klaslokaal nodig?", "Voor een lokaal van 50 m² kom je met het fabrikantadvies van 1 unit per 12 m² op 4 units. Begin je liever kleiner, dan geven 2 units luchtbeweging boven een deel van de klas. Stuur je de maten van je lokalen mee, dan rekenen wij het per lokaal uit."),
    ("Ververst Ceilingflow de lucht of verlaagt hij CO2?", "Nee. Ceilingflow brengt de lucht in het lokaal in beweging. Hij voert geen buitenlucht aan en verlaagt CO2 niet. Hij vervangt dus geen mechanische ventilatie en ook niet het luchten via ramen."),
    ("Kan de conciërge hem plaatsen?", "Ja, als er een stopcontact boven het plafond zit. Zet eerst de groep van dat stopcontact uit en werk vanaf een stevige trap. Plafondplaat eruit, Ceilingflow in het 60×60 rooster, stekker erin: ongeveer 5 minuten per unit. De unit weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is. Ontbreekt het stopcontact, dan is dat werk voor de elektricien."),
    ("Heeft Ceilingflow in de winter zin?", "Ja. Warme lucht van de verwarming stijgt naar het plafond. Op de laagste stand mengt Ceilingflow die lucht met de rest van het lokaal."),
    ("Kunnen we op factuur bestellen voor meerdere lokalen?", "Ja. Je ontvangt altijd een btw-factuur. Voor meerdere lokalen of locaties vraag je een offerte aan, je krijgt binnen één werkdag antwoord. Vanaf 25 units rekenen we met een staffelprijs."),
]


def scholen():
    voordelen = [("Niets op de vloer", "Geen staande ventilator tussen de tafels, geen snoer over de grond en niets om na de zomer op te ruimen."),
                 ("Buiten bereik", "De unit hangt in het plafond, hoger dan 2,3 meter, met de schoepen achter een rooster."),
                 ("Een stand voor elk moment", "De laagste stand tijdens uitleg en stilwerken, de hoogste als de klas buiten speelt of de middag echt warm is."),
                 ("Bediening vanaf het bureau", "Afstandsbediening inbegrepen, met drie standen en een ronddraaiende luchtstroom."),
                 ("Plaatsen in een studiedag", "Plafondplaat eruit, unit erin, stekker erin. Ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit."),
                 (f"{rond(KWH_HOOG * 4 * F['stroomprijs_ex'] * 100)} cent per lokaal per dag", f"Zoveel stroom gebruiken 4 units die 8 uur op de hoogste stand draaien. {STROOM_BRON}")]
    extra = SCHOOL_CSS + faq_ld(SCHOOL_FAQ) + crumb_ld('Scholen', '/scholen/')
    h = head('Plafondventilator voor klaslokalen en scholen · Ceilingflow', 'Plafondventilator voor het 60x60 systeemplafond in klaslokalen. Niets op de vloer, drie standen, €299 excl. btw per unit. Met aantal en prijs per lokaal.', '/scholen/', extra)
    body = nav('/scholen/') + f'''
<main>
<section class="sh"><div class="wrap">
  <div class="crumb rv"><a href="/">Home</a> / Scholen</div>
  <span class="eyebrow rv">Voor basisscholen en voortgezet onderwijs</span>
  <h1 class="h2 rv d1" style="margin:20px 0 24px">Warm lokaal?<br>Lucht in beweging vanaf het <em>plafond</em>.</h1>
  <p class="lead rv d2">Ceilingflow is een plafondventilator die de plaats inneemt van één plaat in het 60×60 systeemplafond. De vloer blijft vrij, de leerkracht kiest de stand en de conciërge plaatst hem zonder verbouwing.</p>
  <div class="row rv d3"><a class="btn acc" href="#offerte">Offerte voor meerdere lokalen</a><a class="btn ghost" href="/ventilator/" data-umami-event="scholen-direct-bestellen">Direct bestellen · €361,79 incl. btw</a></div>
  <p class="rv d3" style="margin-top:14px;font-size:.92rem;opacity:.8">€299 excl. btw per unit · verzending €9,50 per bestelling · btw-factuur op naam van de school</p>
  {bol('scholen', klas=' class="rv d3"')}
  <img class="hero-img rv" src="/img/school.webp" alt="Twee Ceilingflow plafondventilatoren in het systeemplafond van een kleuterlokaal" fetchpriority="high">
</div></section>

<section class="sec2"><div class="wrap">
  <span class="eyebrow rv">Waarom in de klas</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Gemaakt voor<br>een <em>vol lokaal</em>.</h2>
  <div class="vg">{kaarten(voordelen)}</div>
</div></section>

{hoeveel('Een lokaal van 50 m²: 4 units.', 'De fabrikant adviseert 1 unit per 12 m² bij een plafondhoogte van 2,5 tot 2,8 meter. Wil je eerst alleen luchtbeweging boven een deel van de klas, dan kun je met minder beginnen.',
         [(20, 'teamkamer of ib-ruimte'), (30, 'kleine groep'), (50, 'klaslokaal'), (70, 'groot lokaal')],
         'Deel van de ruimte is gerekend als de helft van de vloer. Is het plafond lager dan 2,5 of hoger dan 2,8 meter, stuur dan de maten mee, dan kijken we met je mee.')}
{kost('per-lokaal', 'Vaste prijs per unit.', '€299 excl. btw per unit, afstandsbediening inbegrepen. Je betaalt één keer verzendkosten per bestelling, ook bij meerdere lokalen: Nederland €9,50, België €18,50.', 'Verkrijgbaar in wit en zwart. Wil je vooraf weten wanneer we leveren, bel dan +31 6 34 33 38 09. Meerdere schoollocaties of plaatsen in een vakantie? Zet het in je aanvraag, dan nemen we het mee in de offerte.')}
<section class="sec2" style="padding-top:0"><div class="wrap kost">
  <div class="rv"><span class="eyebrow">Hitteplan</span><h2 class="h2" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">Boven de 25 °C: ventilator <em>aan</em>.</h2></div>
  <div class="rv d1"><p class="lead">Het RIVM adviseert basisscholen en kinderopvang om een ventilator te gebruiken in ruimtes die warmer worden dan 25 °C. Met een unit in het plafond staat die ventilator er al als de eerste warme week begint.</p><p class="soft">Bron: <a href="{F['rivm']}" target="_blank" rel="noopener" style="text-decoration:underline">RIVM, Binnen- en buitenmilieu voor basisscholen en kinderopvang</a>. Op dezelfde pagina staan ook de andere maatregelen, zoals zonwering op tijd omlaag en 's nachts ventileren.</p></div>
</div></section>
{eerlijk(['Ceilingflow laat de lucht in het lokaal circuleren. Hij voert geen buitenlucht aan, verlaagt CO2 niet en maakt de lucht ook niet kouder. Blijf dus ventileren en luchten.', 'Wat hij wel doet: op warme dagen een luchtstroom geven die verkoelend aanvoelt. En in het stookseizoen op de laagste stand de warme lucht onder het plafond mengen met de rest van het lokaal.'])}
{stappen('Zo gaat het', [('Offerte aanvragen', 'Aantal lokalen en grootte in m². Antwoord binnen 1 werkdag.'), ('Levering', 'Wit of zwart, met btw-factuur voor de administratie.'), ('Plaatsen', 'Plaat eruit, unit erin, stekker erin. Ongeveer 5 minuten per unit met een stopcontact boven het plafond.')], links(('Ceilingflow voor kinderopvang', '/kinderopvang/'), ('Plafondventilator in de winter', '/winter/')))}
{offerte('Offerte voor je school', 'School', '/scholen/')}
{faq_block(SCHOOL_FAQ)}
</main>
''' + footer() + '</body>\n</html>\n'
    return h + body


KDV_FAQ = [
    ("Kan Ceilingflow in een slaapruimte hangen?", "Dat kan als de ruimte een 60×60 systeemplafond heeft. Zet hem op de laagste stand en probeer het eerst met één unit uit. In een testlab is die stand gemeten op ongeveer 40 dB(A) op 1 meter afstand, dus je hoort hem in een stille kamer. Stoort het de kinderen, zet hem dan aan voor het slapengaan en daarna uit."),
    ("Kunnen kinderen bij de ventilator komen?", "Nee, hij hangt in het systeemplafond, hoger dan 2,3 meter boven de vloer. De schoepen draaien achter een rooster. Er staat niets op de vloer en er loopt geen snoer door de groepsruimte."),
    ("Hoeveel units heeft een groepsruimte nodig?", "Reken met 1 unit per 12 m², dat is het advies van de fabrikant bij een plafond van 2,5 tot 2,8 meter hoog. Een groepsruimte van 50 m² komt uit op 4 units. Wil je alleen luchtbeweging boven de speelhoek of de tafels, dan zijn 2 units genoeg om mee te beginnen."),
    ("Ververst Ceilingflow de lucht in de groepsruimte?", "Nee. Hij brengt de lucht in beweging, maar voert geen buitenlucht aan en verlaagt CO2 niet. Ventileren en luchten blijven nodig."),
    ("Wat kost het per groepsruimte?", "Een unit kost €299 excl. btw (€361,79 incl. btw), afstandsbediening inbegrepen. Voor 2 units is dat €598 en voor 4 units €1.196 excl. btw. Verzending is per bestelling: Nederland €9,50, België €18,50."),
    ("Wie plaatst de unit?", "De huismeester, een klusser of je installateur. Zet eerst de groep van het stopcontact uit en werk vanaf een stevige trap. Plafondplaat eruit, Ceilingflow in het 60×60 rooster, stekker in het stopcontact boven het plafond: ongeveer 5 minuten per unit. De unit weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is."),
    ("Kunnen we op factuur bestellen?", "Ja. Je ontvangt altijd een btw-factuur op naam van de opvang. Heb je meerdere locaties, vraag dan één offerte aan voor alle locaties samen. Vanaf 25 units rekenen we met een staffelprijs."),
]


def kinderopvang():
    voordelen = [("Buiten bereik", "De unit hangt in het plafond. Dreumesen en peuters kunnen er niet bij, de schoepen zitten achter een rooster."),
                 ("De speelvloer blijft vrij", "Geen ventilator op pootjes in de speelhoek en geen snoer om over te vallen."),
                 ("Drie standen", "De laagste stand tijdens voorlezen en eten, de hoogste als het echt warm is of als de groep buiten speelt."),
                 ("Bediening met je handen vol", "Afstandsbediening inbegrepen. Je zet hem aan of een standje lager zonder ladder of trapje."),
                 ("Plaatsen na sluitingstijd", "Plafondplaat eruit, unit erin, stekker erin. Ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit."),
                 ("Ook in het stookseizoen", "Op de laagste stand mengt hij de warme lucht onder het plafond met de rest van de ruimte.")]
    extra = SCHOOL_CSS + faq_ld(KDV_FAQ) + crumb_ld('Kinderopvang', '/kinderopvang/')
    h = head('Plafondventilator voor de kinderopvang · Ceilingflow', 'Plafondventilator voor groepsruimtes met een 60x60 systeemplafond. Buiten bereik van kinderen, niets op de vloer, €299 excl. btw. Met aantal en prijs per groep.', '/kinderopvang/', extra)
    body = nav('/kinderopvang/') + f'''
<main>
<section class="sh"><div class="wrap">
  <div class="crumb rv"><a href="/">Home</a> / Kinderopvang</div>
  <span class="eyebrow rv">Voor kinderopvang en peuteropvang</span>
  <h1 class="h2 rv d1" style="margin:20px 0 24px">Een prettigere groepsruimte<br>op <em>warme dagen</em>.</h1>
  <p class="lead rv d2">Ceilingflow is een plafondventilator die de plaats inneemt van één plaat in het 60×60 systeemplafond. Buiten bereik van kleine handen, zonder snoer in de speelhoek en te bedienen met een afstandsbediening.</p>
  <div class="row rv d3"><a class="btn acc" href="#offerte" data-umami-event="kdv-offerte">Offerte voor meerdere groepen</a><a class="btn ghost" href="/ventilator/" data-umami-event="kdv-direct-bestellen">Direct bestellen · €361,79 incl. btw</a></div>
  <p class="rv d3" style="margin-top:14px;font-size:.92rem;opacity:.8">€299 excl. btw per unit · verzending €9,50 per bestelling · btw-factuur op naam van de opvang</p>
  {bol('kinderopvang', klas=' class="rv d3"')}
  <img class="hero-img rv" src="/img/kinderopvang.webp" alt="Ceilingflow plafondventilator in het systeemplafond van een groepsruimte in de kinderopvang" fetchpriority="high">
</div></section>

<section class="sec2"><div class="wrap">
  <span class="eyebrow rv">Waarom in de groepsruimte</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Gemaakt voor<br>de <em>kleinsten</em>.</h2>
  <div class="vg">{kaarten(voordelen)}</div>
</div></section>

<section class="sec2" style="padding-top:0"><div class="wrap kost">
  <div class="rv"><span class="eyebrow">Hitteprotocol</span><h2 class="h2" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">Een regel minder om te <em>regelen</em>.</h2></div>
  <div class="rv d1"><p class="lead">Wordt het binnen warmer dan 25 °C, gebruik dan een ventilator in de ruimte. Dat staat in het advies van het RIVM voor basisscholen en kinderopvang. Jonge kinderen kunnen minder goed aangeven dat ze het te warm hebben, dus is het fijn als die ventilator er al hangt.</p><p class="soft">Bronnen: <a href="{F['rivm']}" target="_blank" rel="noopener" style="text-decoration:underline">RIVM</a> en <a href="{F['ggd']}" target="_blank" rel="noopener" style="text-decoration:underline">GGD Gelderland-Zuid</a>, die uitlegt dat luchtbeweging helpt om zweet te laten verdampen. Drinken, schaduw en zonwering horen er ook bij.</p></div>
</div></section>
{hoeveel('Reken per groep met 1 unit per 12 m².', 'Zo adviseert de fabrikant het bij een plafondhoogte van 2,5 tot 2,8 meter. In deze tabel zie je direct wat dat per groepsruimte kost.',
         [(12, ''), (30, ''), (50, ''), (70, '')],
         'Deel van de ruimte betekent: luchtbeweging boven ongeveer de helft van de vloer, bijvoorbeeld de tafels of de speelhoek. Eén unit in een grote groepsruimte voel je vooral in de buurt van de unit zelf.')}
{kost('per-groep', 'Eén prijs, voor elke groep.', '€299 excl. btw per unit, afstandsbediening inbegrepen. Bestel je voor meerdere groepen tegelijk, dan betaal je maar één keer verzendkosten: Nederland €9,50, België €18,50.', 'Verkrijgbaar in wit en zwart. Wil je vooraf weten wanneer we leveren, bel dan +31 6 34 33 38 09. Meerdere locaties of plaatsen in een sluitingsweek? Zet het in je aanvraag.')}
{eerlijk(['Ceilingflow ververst de lucht niet. Hij voert geen buitenlucht aan, verlaagt CO2 niet en maakt de lucht in de groepsruimte niet kouder. Ventileren en luchten blijven dus nodig.', 'Wat je wel merkt: luchtbeweging in een warme groepsruimte, zonder losse ventilator tussen de kinderen en zonder verbouwing.'])}
{stappen('Zo gaat het', [('Offerte aanvragen', 'Aantal groepen, grootte in m² en locaties. Antwoord binnen 1 werkdag.'), ('Levering', 'Wit of zwart, met btw-factuur voor de administratie.'), ('Plaatsen', 'Na sluitingstijd. Ongeveer 5 minuten per unit met een stopcontact boven het plafond.')], links(('Ceilingflow voor scholen', '/scholen/'), ('Plafondventilator in de winter', '/winter/')))}
{offerte('Offerte voor je kinderopvang', 'Kinderopvang', '/kinderopvang/')}
{faq_block(KDV_FAQ)}
</main>
''' + footer() + '</body>\n</html>\n'
    return h + body


KANTOOR_FAQ = [
    ("Kan Ceilingflow aan blijven tijdens een vergadering of belafspraak?", "Ja, kies dan de laagste stand. Die is in een testlab gemeten op ongeveer 40 dB(A) op 1 meter afstand. De hoogste stand maakt ongeveer 50 dB(A). Die hoor je tijdens een gesprek, dus gebruik hem als de ruimte even leeg is of als het echt warm wordt. Vergader je veel online, probeer het dan eerst met één unit uit."),
    ("Wat kost Ceilingflow per werkdag aan stroom?", "Op de hoogste stand gebruikt hij 41 W, op de laagste 27 W. Een werkdag van 8 uur op de hoogste stand is 0,33 kWh. Bij €0,269 per kWh excl. btw (CBS, zakelijk verbruik, eerste helft van 2026) is dat ongeveer 9 cent per unit per dag."),
    ("Hoeveel units heb ik nodig voor een open kantoor?", "Reken met 1 unit per 12 m², het fabrikantadvies bij een plafond van 2,5 tot 2,8 meter. Een spreekkamer van 12 m² heeft er 1, een kantoor van 50 m² heeft er 4. Je kunt ook alleen de zone met werkplekken uitrusten, dan heb je er ongeveer de helft van nodig."),
    ("Ververst Ceilingflow de lucht in het kantoor?", "Nee. Hij brengt de lucht in beweging, maar voert geen buitenlucht aan en verlaagt CO2 niet. De mechanische ventilatie laat je dus gewoon aan. Wil je deeltjes uit de lucht filteren, dan past de luchtreiniger met H13 HEPA-filter ernaast."),
    ("Heeft Ceilingflow ook zin in de winter?", "Ja. Op de laagste stand mengt hij de warme lucht onder het plafond met de rest van de ruimte. Je gebruikt dus dezelfde unit in de zomer en in het stookseizoen."),
    ("Moet het kantoor dicht voor de montage?", "Nee. Zet eerst de groep van het stopcontact uit en werk vanaf een stevige trap. Plafondplaat eruit, Ceilingflow in het 60×60 rooster, stekker in het stopcontact boven het plafond: ongeveer 5 minuten per unit. Dat kan voor of na werktijd. De unit weegt 5,5 kg. Vraag de plafondleverancier of extra ophanging nodig is."),
    ("Kunnen we op naam van het bedrijf bestellen?", "Ja. Je ontvangt altijd een btw-factuur op naam van je bedrijf of praktijk. Voor meerdere verdiepingen of vestigingen vraag je één offerte aan. Vanaf 25 units rekenen we met een staffelprijs."),
]


def kantoor():
    voordelen = [("Geen ventilator op het bureau", "Geen tafelventilator die papieren wegblaast en waar één collega van geniet en de rest last van heeft."),
                 ("Kabels boven het plafond", "Geen snoer naar een staande ventilator tussen de werkplekken. De stekker zit uit het zicht."),
                 ("Laag tijdens overleg, hoog in de pauze", "Je kiest per moment een van de drie standen, gewoon vanaf je stoel met de afstandsbediening."),
                 (f"{CENT_HOOG} cent per unit per werkdag", f"41 W op de hoogste stand, 8 uur lang. {STROOM_BRON}"),
                 ("Geen buitenunit", "Geen leidingen door de gevel en geen luchtkanaal. Alleen een stopcontact boven het plafond."),
                 ("Zomer en winter", "Op warme dagen een luchtstroom die verkoelend aanvoelt. In het stookseizoen meng je op de laagste stand de warme lucht onder het plafond met de rest van de ruimte.")]
    extra = SCHOOL_CSS + faq_ld(KANTOOR_FAQ) + crumb_ld('Kantoren en praktijkruimtes', '/kantoor/')
    h = head('Plafondventilator voor kantoor en spreekkamer · Ceilingflow', 'Plafondventilator voor 60x60 systeemplafonds in kantoren en praktijken. Geen ventilator op het bureau, 9 cent stroom per werkdag, €299 excl. btw per unit.', '/kantoor/', extra)
    body = nav('/kantoor/') + f'''
<main>
<section class="sh"><div class="wrap">
  <div class="crumb rv"><a href="/">Home</a> / Kantoren en praktijkruimtes</div>
  <span class="eyebrow rv">Voor kantoren, vergaderruimtes en praktijken</span>
  <h1 class="h2 rv d1" style="margin:20px 0 24px">Prettiger werken op warme dagen.<br>Zonder ventilator op het <em>bureau</em>.</h1>
  <p class="lead rv d2">Ceilingflow is een plafondventilator die de plaats inneemt van één plaat in het 60×60 systeemplafond. Geen snoeren tussen de werkplekken, geen buitenunit aan de gevel en één afstandsbediening per unit.</p>
  <div class="row rv d3"><a class="btn acc" href="#offerte" data-umami-event="kantoor-offerte">Offerte voor meerdere ruimtes</a><a class="btn ghost" href="/ventilator/" data-umami-event="kantoor-direct-bestellen">Direct bestellen · €361,79 incl. btw</a></div>
  <p class="rv d3" style="margin-top:14px;font-size:.92rem;opacity:.8">€299 excl. btw per unit · verzending €9,50 per bestelling · btw-factuur op naam van je bedrijf</p>
  {bol('kantoor', klas=' class="rv d3"')}
  <img class="hero-img rv" src="/img/kantoor.webp" alt="Ceilingflow plafondventilator in het systeemplafond van een werkkamer" style="object-position:50% 12%" fetchpriority="high">
</div></section>

<section class="sec2"><div class="wrap">
  <span class="eyebrow rv">Waarom in het plafond</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Gemaakt voor<br>de <em>werkvloer</em>.</h2>
  <div class="vg">{kaarten(voordelen)}</div>
</div></section>

{hoeveel('Spreekkamer: 1 unit. Kantoor van 50 m²: 4 units.', 'Het advies van de fabrikant is 1 unit per 12 m² bij een plafondhoogte van 2,5 tot 2,8 meter. Zitten alle werkplekken aan één kant, dan kun je ook alleen die zone uitrusten.',
         [(12, 'spreekkamer'), (20, 'vergaderruimte'), (50, 'kantoor met werkplekken'), (120, 'open kantoor')],
         'Bij deel van de ruimte rekenen we met de helft van het vloeroppervlak. Hangen er veel armaturen, roosters of sprinklers in het plafond, stuur dan een foto of plattegrond mee als antwoord op onze mail.')}
{kost('per-ruimte', 'Vaste prijs per unit.', '€299 excl. btw per unit, afstandsbediening inbegrepen. De verzendkosten zijn per bestelling, dus tien units kosten evenveel verzending als één: Nederland €9,50, België €18,50.', 'Verkrijgbaar in wit en zwart. Wil je vooraf weten wanneer we leveren, bel dan +31 6 34 33 38 09. Voor een hele verdieping of meerdere vestigingen maken we een offerte met het aantal per ruimte.')}
{eerlijk(['Ceilingflow is geen airco en geen ventilatiesysteem. Hij verlaagt de temperatuur niet, voert geen buitenlucht aan en verlaagt CO2 niet.', 'Wat hij wel doet: de lucht in een warme werkruimte in beweging brengen, zonder losse ventilator op het bureau en zonder verbouwing. Voor een spreekkamer of werkkamer tot 15 m² past de <a href="/luchtreiniger/#lr125" data-umami-event="kantoor-naar-luchtreiniger" style="text-decoration:underline">Luchtreiniger Klein</a> (€109,09 excl. btw) ernaast, die filtert de lucht met H13 HEPA.'])}
{stappen('Zo gaat het', [('Offerte aanvragen', 'Aantal ruimtes, grootte in m² en vestigingen. Antwoord binnen 1 werkdag.'), ('Levering', 'Wit of zwart, met btw-factuur op naam van je bedrijf.'), ('Plaatsen', 'Voor of na werktijd. Ongeveer 5 minuten per unit met een stopcontact boven het plafond.')], links(('Plafondventilator in de winter', '/winter/'), ('Luchtreiniger H13 HEPA', '/luchtreiniger/'), ('Ceilingflow voor scholen', '/scholen/')))}
{offerte('Offerte voor je kantoor of praktijk', 'Kantoor of praktijk', '/kantoor/')}
{faq_block(KANTOOR_FAQ)}
</main>
''' + footer() + '</body>\n</html>\n'
    return h + body


WINTER_FAQ = [
    ("Heeft een plafondventilator zin in de winter?", "Ja. Warme lucht stijgt op en blijft onder het plafond hangen, terwijl het bij de vloer en de bureaus kouder aanvoelt. Ceilingflow zet die lucht in beweging, zodat hij mengt met de rest van de ruimte."),
    ("Welke stand gebruik je in de winter?", "De laagste stand. Dan mengt de lucht rustig en voel je het minst van de luchtstroom. Je kiest de stand met de meegeleverde afstandsbediening."),
    ("Bespaar ik hiermee op de stookkosten?", "Dat hangt af van je ruimte, plafondhoogte en verwarming, dus we noemen geen percentage. Wat Ceilingflow wel doet: de warmte die al in de ruimte is mengen met de lucht waar mensen zitten."),
    ("Wat kost het om hem de hele winter aan te laten?", "Op de laagste stand gebruikt hij 27 W. Een werkdag van 8 uur is 0,22 kWh, ongeveer 6 cent bij €0,269 per kWh excl. btw (CBS, zakelijk verbruik, eerste helft van 2026)."),
    ("Ververst Ceilingflow ook de lucht?", "Nee. Ceilingflow laat de lucht in de ruimte circuleren. Hij voert geen buitenlucht aan en verlaagt CO2 niet, dus hij vervangt geen mechanische ventilatie of luchten."),
    ("Kan ik hem nu bestellen en in de zomer gebruiken?", "Ja. Het is dezelfde unit voor zomer en winter. In de winter gebruik je de laagste stand om de warme lucht te mengen, op warme dagen kies je een hogere stand voor een luchtstroom die verkoelend aanvoelt."),
]


def winter():
    punten = [("Warme lucht mengen", "Warme lucht van de verwarming blijft onder het plafond hangen. Ceilingflow mengt die met de rest van de ruimte, waar de bureaus en tafels staan."),
              ("Laagste stand", "De rustigste luchtstroom en het minste geluid van de drie standen. Zo merk je hem het minst tijdens het werk of de les."),
              (f"{CENT_LAAG} cent per werkdag", f"27 W op de laagste stand, 8 uur lang. {STROOM_BRON}"),
              ("Bediening van je plek", "Je kiest de stand met de afstandsbediening. Die zit bij elke unit."),
              ("Snel geplaatst", "Plafondplaat eruit, unit erin, stekker erin. Ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit."),
              ("Klaar voor de zomer", "Dezelfde unit geeft op warme dagen een luchtstroom die verkoelend aanvoelt. Hij hangt er dan al.")]
    extra = SCHOOL_CSS + faq_ld(WINTER_FAQ) + crumb_ld('Plafondventilator in de winter', '/winter/')
    h = head('Plafondventilator in de winter · warmte omlaag · Ceilingflow', 'Warme lucht blijft onder het plafond hangen. Een plafondventilator op de laagste stand mengt die met de rest van de ruimte. Voor 60x60 plafonds, €299 excl. btw.', '/winter/', extra)
    body = nav('/winter/') + f'''
<main>
<section class="sh"><div class="wrap">
  <div class="crumb rv"><a href="/">Home</a> / Plafondventilator in de winter</div>
  <span class="eyebrow rv">Stookseizoen</span>
  <h1 class="h2 rv d1" style="margin:20px 0 24px">Warm aan het plafond.<br>Koud aan je <em>bureau</em>?</h1>
  <p class="lead rv d2">Warme lucht stijgt op. In kantoren, klaslokalen en praktijkruimtes met een systeemplafond blijft de warmte van de verwarming daardoor boven hangen. Ceilingflow brengt die lucht in beweging en mengt hem met de lucht waar mensen zitten.</p>
  <div class="row rv d3"><a class="btn acc" href="/ventilator/" data-umami-event="winter-bestellen">Bestellen · €361,79 incl. btw</a><a class="btn ghost" href="#offerte">Offerte voor meerdere ruimtes</a></div>
  <p class="rv d3" style="margin-top:14px;font-size:.92rem;opacity:.8">€299 excl. btw per unit · verzending €9,50 per bestelling · afstandsbediening inbegrepen</p>
  <img class="hero-img rv" src="/img/kantoor.webp" alt="Ceilingflow plafondventilator in het systeemplafond van een werkkamer" style="object-position:50% 12%" fetchpriority="high">
</div></section>

<section class="sec2"><div class="wrap">
  <span class="eyebrow rv">Zo werkt het in de winter</span>
  <h2 class="h2 rv d1" style="margin-top:20px">De warmte is er al.<br>Hij zit alleen <em>boven</em>.</h2>
  <div class="vg">{kaarten(punten)}</div>
</div></section>

{eerlijk(['Ceilingflow verwarmt niet zelf en we beloven geen vast besparingspercentage: dat hangt af van je ruimte, plafondhoogte en verwarming. Hij voert ook geen buitenlucht aan en verlaagt CO2 niet.', 'Wat hij wel doet: de warmte die je al betaalt mengen met de rest van de ruimte, zonder losse ventilator op de vloer en zonder verbouwing.'])}
{stappen('In 3 stappen', [('Plafondplaat eruit', 'Zet eerst de groep van het stopcontact uit en werk vanaf een stevige trap.'), ('Ceilingflow erin', 'Stekker in een stopcontact boven het plafond.'), ('Laagste stand aan', 'Met de afstandsbediening die erbij zit.')], links(('Ceilingflow voor kantoren', '/kantoor/'), ('Ceilingflow voor scholen', '/scholen/'), ('Ceilingflow voor kinderopvang', '/kinderopvang/')))}
{offerte('Meerdere ruimtes voor deze winter?', '', '/winter/')}
{faq_block(WINTER_FAQ)}
</main>
''' + footer() + '</body>\n</html>\n'
    return h + body


LR = [
    {"k": "lr600", "naam": "Luchtreiniger Groot", "ruimte": "42 tot 74 m²", "inc": 359, "ex": "296,69", "inc_s": "359,00", "sku": "24-0600",
     "voor": "Klaslokalen, vergaderruimtes, groepsruimtes en open kantoren",
     "specs": [("Ruimte", "42 tot 74 m²"), ("Filter", "H13 HEPA + actieve kool + anionen"), ("CADR fijnstof", "600 m³/u"), ("CADR geurstoffen (TVOC)", "200 tot 390 m³/u"), ("Geluid", "32,9 dB (slaapstand) tot 69,5 dB"), ("Standen", "6, met afstandsbediening"), ("Vermogen", "60 W, 220-240 V"), ("Afmetingen", "479 × 269 × 710 mm, 10,5 kg, op wieltjes"), ("Extra", "kinderslot, filtermelding")]},
    {"k": "lr125", "naam": "Luchtreiniger Klein", "ruimte": "8 tot 15 m²", "inc": 132, "ex": "109,09", "inc_s": "132,00", "sku": "24-0125",
     "voor": "Werkplekken, spreekkamers, slaapkamers en kleine kantoren",
     "specs": [("Ruimte", "8 tot 15 m²"), ("Filter", "H13 HEPA + actieve kool"), ("CADR fijnstof", "125 m³/u"), ("CADR geurstoffen (TVOC)", "40 tot 60 m³/u"), ("Geluid", "27 / 35 / 42 dB"), ("Standen", "3"), ("Vermogen", "25 W, met adapter"), ("Afmetingen", "190 × 200 × 313 mm, 1,8 kg"), ("Extra", "kinderslot, 360° luchtinlaat")]},
]
LR_FAQ = [
    ("Wat is het verschil met de Ceilingflow?", "De Ceilingflow laat de lucht bewegen: op warme dagen voelt dat verkoelend aan en in de winter mengt hij de warme lucht onder het plafond met de rest van de ruimte. Een luchtreiniger filtert de lucht: fijnstof, pollen, huisstof, schimmelsporen en geuren blijven achter in het filter. Ze vullen elkaar aan en je rekent ze samen af."),
    ("Welke maat heb ik nodig?", "De Groot is voor ruimtes van 42 tot 74 m², zoals een klaslokaal of groepsruimte. De Klein is voor 8 tot 15 m², zoals een spreekkamer, werkplek of slaapkamer. Twijfel je? Vraag een offerte aan en we rekenen het per ruimte voor je uit."),
    ("Haalt een luchtreiniger CO2 weg?", "Nee. Een luchtreiniger filtert deeltjes en geurstoffen, maar voert geen buitenlucht aan. Voor CO2 blijft ventileren met buitenlucht nodig."),
    ("Wat kost verzending?", VERZEND + " Luchtreinigers en Ceilingflow kun je samen in één bestelling afrekenen."),
    VRAAG['retour'],
    ("Krijg ik een btw-factuur?", "Ja. Bij elke bestelling krijg je een factuur met btw. Voor meerdere stuks of locaties maken we graag een offerte op maat."),
]
LR_CSS = """<style>
.lrg{display:grid;gap:28px;margin-top:40px}
@media(max-width:899px){.lrg{margin-bottom:40px}}
@media(min-width:900px){.lrg{grid-template-columns:1fr 1fr}}
.lrc{background:var(--card,#fff);border-radius:28px;overflow:hidden;box-shadow:0 1px 0 rgba(0,0,0,.06),0 30px 60px -40px rgba(0,0,0,.35);display:flex;flex-direction:column}
.lrc img{width:100%;aspect-ratio:4/3;object-fit:cover;background:#f1f1f0}
.lrc .in{padding:26px 26px 30px;display:flex;flex-direction:column;gap:14px;flex:1}
.lrc h2{font-size:clamp(28px,3vw,38px);letter-spacing:-.04em;margin:0}
.lrc .vr{opacity:.7;margin:0}
.lrc .pr b{font-size:34px;letter-spacing:-.04em}
.lrc .pr span{display:block;font-size:.92rem;opacity:.7}
.lrc table{width:100%;border-collapse:collapse;font-size:.93rem}
.lrc td{padding:8px 0;border-bottom:1px solid rgba(0,0,0,.08);vertical-align:top}
.lrc td:first-child{opacity:.65;padding-right:14px;white-space:nowrap}
.lrc .act{display:flex;gap:10px;flex-wrap:wrap;margin-top:auto;padding-top:8px}
.lrq{display:inline-flex;align-items:center;border-radius:999px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.18)}
.lrq button{width:42px;height:46px;border:0;background:none;font-size:18px;cursor:pointer;color:inherit}
.lrq span{min-width:26px;text-align:center;font-weight:600}
</style>"""


def luchtreiniger():
    kaarten = ''
    for i, p in enumerate(LR):
        rows = ''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in p["specs"])
        kaarten += f'''<article class="lrc rv d{i}" id="{p["k"]}">
  <img src="/img/{p["k"]}.webp" alt="{p["naam"]} met H13 HEPA-filter voor {p["ruimte"]}" loading="{"eager" if i == 0 else "lazy"}">
  <div class="in">
    <h2>{p["naam"]}</h2>
    <p class="vr">{p["voor"]} · {p["ruimte"]}</p>
    <div class="pr"><b>€{p["ex"]}</b><span>excl. btw · €{p["inc_s"]} incl. btw · excl. verzending</span></div>
    <table>{rows}</table>
    <div class="act"><div class="lrq" data-lrq="{p["k"]}"><button type="button" data-d="-1" aria-label="Minder">−</button><span>1</span><button type="button" data-d="1" aria-label="Meer">+</button></div><button class="btn acc" type="button" data-lr-add="{p["k"]}" data-umami-event="luchtreiniger-in-mandje-{p["k"]}">In mandje</button></div>
  </div>
</article>'''
    producten = [{"@context": "https://schema.org", "@type": "Product", "name": f'{p["naam"]} H13 HEPA', "sku": p["sku"], "image": f'{URL}/img/{p["k"]}.webp',
           "description": f'Luchtreiniger met H13 HEPA-filter en actieve kool voor {p["ruimte"]}.', "brand": {"@type": "Brand", "name": "Ceilingflow"},
           "offers": {"@type": "Offer", "price": f'{p["inc"]:.2f}', "priceCurrency": "EUR", "availability": "https://schema.org/InStock", "url": f'{URL}/luchtreiniger/#{p["k"]}'}} for p in LR]
    extra = SCHOOL_CSS + LR_CSS + ld(producten) + faq_ld(LR_FAQ) + crumb_ld('Luchtreinigers', '/luchtreiniger/')
    h = head('Luchtreiniger H13 HEPA voor klas en kantoor · Ceilingflow', 'Luchtreinigers met H13 HEPA en actieve kool. Groot voor 42 tot 74 m² (CADR 600 m³/u, €296,69 excl. btw), Klein voor 8 tot 15 m² (€109,09 excl. btw).', '/luchtreiniger/', extra)
    body = nav('/luchtreiniger/') + f'''
<main>
<section class="sh"><div class="wrap">
  <div class="crumb rv"><a href="/">Home</a> / Luchtreiniger</div>
  <span class="eyebrow rv">Schone lucht</span>
  <h1 class="h2 rv d1" style="margin:20px 0 24px">Ceilingflow verplaatst de lucht.<br>Deze luchtreinigers <em>filteren</em> hem.</h1>
  <p class="lead rv d2">H13 HEPA met actieve kool vangt fijnstof, pollen, huisstof, schimmelsporen en geuren. Voor klaslokalen, groepsruimtes, spreekkamers en kantoren. Uit Nederlandse voorraad, samen met je Ceilingflow af te rekenen.</p>
  <div class="lrg">{kaarten}</div>
</div></section>

<section class="sec2" style="padding-top:0"><div class="wrap eerlijk rv">
  <div><span class="eyebrow">Eerlijk is eerlijk</span><h2 class="h2" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">Wat een luchtreiniger <em>niet</em> doet.</h2></div>
  <div><p>Een luchtreiniger voert geen buitenlucht aan en verlaagt CO2 niet. Ventileren blijft dus nodig. Wat hij wel doet: deeltjes en geurstoffen uit de lucht in de ruimte filteren, ook als de ramen dicht moeten blijven.</p><p>Het filter vervang je als de filtermelding (Groot) aangeeft dat het vol is.</p></div>
</div></section>

{offerte('Meerdere ruimtes uitrusten?', '', '/luchtreiniger/', 'Luchtreiniger')}
{faq_block(LR_FAQ)}
</main>
''' + footer() + '''<script>
document.querySelectorAll('[data-lrq]').forEach(q => q.addEventListener('click', e => {{ const b = e.target.closest('[data-d]'); if (!b) return; const s = q.querySelector('span'); s.textContent = Math.max(1, Math.min(99, +s.textContent + +b.dataset.d)); }}));
document.querySelectorAll('[data-lr-add]').forEach(b => b.addEventListener('click', () => {{ const k = b.dataset.lrAdd; const q = +document.querySelector('[data-lrq="' + k + '"] span').textContent || 1; window.CF && CF.add(k, q); }}));
</script>
</body>
</html>
'''
    return h + body


PROSE_CSS = """<style>
.prose{max-width:46em;padding:clamp(60px,10vw,120px) 0}
.prose h1{margin:20px 0 24px}
.prose h2{font-size:clamp(22px,2.4vw,30px);letter-spacing:-.03em;margin:44px 0 12px}
.prose p,.prose li{color:var(--soft);font-size:17px;line-height:1.55;margin-top:12px}
.prose ul{padding-left:1.2em}
.prose a{text-decoration:underline;text-underline-offset:3px}
.prose .cards{display:grid;gap:12px;margin-top:30px}
@media(min-width:700px){.prose .cards{grid-template-columns:1fr 1fr}}
.prose .cards div{padding:22px;border-radius:var(--r);background:var(--card);box-shadow:inset 0 0 0 1px var(--line)}
.prose .cards b{display:block;font-size:18px;color:var(--ink);margin-bottom:6px}
</style>"""


def contact():
    h = head('Contact en offerte · Ceilingflow', 'Contact met Ceilingflow: bel +31 6 34 33 38 09, mail nick@gnc-systems.com of vraag een offerte aan voor meerdere ruimtes. Antwoord binnen 1 werkdag.', '/contact/', PROSE_CSS + crumb_ld('Contact', '/contact/') + ld({"@context": "https://schema.org", **ORG}))
    return h + nav('/contact/') + f'''
<main class="wrap"><div class="prose">
  <span class="eyebrow">Contact</span>
  <h1 class="h2">Vragen of een <em>offerte?</em></h1>
  <p class="lead">Bel, mail of vul het offerteformulier in. Je krijgt binnen 1 werkdag persoonlijk antwoord.</p>
  <div class="cards">
    <div><b>Bellen</b><a href="tel:+31634333809">{PHONE}</a></div>
    <div><b>Mailen</b><a href="mailto:{MAIL}">{MAIL}</a></div>
    <div><b>Direct bestellen</b><a href="/ventilator/">Ceilingflow wit of zwart</a> of een <a href="/luchtreiniger/">luchtreiniger</a></div>
    <div><b>Bestelling of retour</b>Bel of mail ons. Particulieren mogen de koop binnen 14 dagen na ontvangst zonder opgave van reden herroepen. Voor een zakelijke bestelling kijken we samen naar je situatie.</div>
    <div><b>Bedrijfsgegevens</b>Ceilingflow is een merk van G&amp;C Systems B.V.<br>Kazemat 7, 3905 NR Veenendaal<br>KvK 09175519 · btw NL818579821B01</div>
    <div><b>Verzending</b>Nederland €9,50 en België €18,50 per bestelling. Voor een ander land neem je eerst contact op.</div>
  </div>
</div></main>
{offerte('Offerte voor meerdere ruimtes', '', '/contact/')}
''' + footer() + '</body>\n</html>\n'


def privacy():
    h = head('Privacyverklaring · Ceilingflow', 'Welke gegevens Ceilingflow.nl verwerkt bij het offerteformulier en bij bestellen, welke diensten we gebruiken en welke rechten je hebt. Geen trackingcookies.', '/privacy/', PROSE_CSS + crumb_ld('Privacyverklaring', '/privacy/'))
    return h + nav('/privacy/') + f'''
<main class="wrap"><div class="prose">
  <span class="eyebrow">Privacy</span>
  <h1 class="h2">Privacy<em>verklaring</em></h1>
  <p class="lead">Ceilingflow.nl verkoopt de Ceilingflow plafondventilator en luchtreinigers aan scholen, kinderopvang, zorg en bedrijven. Hier lees je welke gegevens we daarbij verwerken en waarom.</p>
  <h2>Wie is verantwoordelijk</h2>
  <p>Ceilingflow is een merk van G&amp;C Systems B.V., Kazemat 7, 3905 NR Veenendaal, KvK 09175519, btw NL818579821B01. G&amp;C Systems B.V. is verantwoordelijk voor de verwerking van je gegevens. Vragen stel je via <a href="mailto:{MAIL}">{MAIL}</a> of {PHONE}.</p>
  <h2>Offerteformulier</h2>
  <p>Vraag je een offerte aan, dan ontvangen we je naam, organisatie, e-mailadres, telefoonnummer, het aantal ruimtes en de grootte daarvan, het product, het aantal units, de kleur, het type locatie en je bericht. We gebruiken die gegevens alleen om je een offerte te sturen en contact met je op te nemen. Je aanvraag bereikt ons als e-mail, via onze eigen server bij Hetzner in de Europese Unie of via FormSubmit (formsubmit.co). FormSubmit is een externe dienst die ingevulde formulieren als e-mail doorstuurt en je een bevestiging kan mailen. Loopt je aanvraag via onze eigen server, dan bewaren we hem daar ook.</p>
  <h2>Bestellen en betalen</h2>
  <p>Je winkelmandje staat alleen in je eigen browser tot je gaat afrekenen. Afrekenen gebeurt in de beveiligde Shopify-kassa van onze eigen webwinkel. Daar staat een andere winkelnaam dan Ceilingflow. In de kassa vul je je naam, adres, e-mailadres en betaalgegevens in. Shopify en de betaaldienst die je kiest verwerken die gegevens om je bestelling en betaling af te handelen. Wij gebruiken je gegevens om de bestelling te leveren, de factuur te maken en je de leverdatum te mailen.</p>
  <h2>Bezoekersstatistieken en cookies</h2>
  <p>We tellen bezoeken met Umami op dezelfde eigen server. Dat gebeurt zonder cookies en zonder dat we zien wie je bent: we zien alleen hoeveel bezoekers welke pagina bekijken. Ceilingflow.nl plaatst geen tracking- of advertentiecookies. In je browser bewaren we alleen je kleurkeuze en je winkelmandje (localStorage). Die gegevens gaan pas naar de checkout als je afrekent.</p>
  <h2>Andere diensten</h2>
  <ul>
    <li>De lettertypen komen van Google Fonts. Je browser haalt ze op bij Google, dat daarbij je IP-adres ziet.</li>
    <li>De website staat op GitHub Pages. GitHub verwerkt technische gegevens zoals je IP-adres om de site veilig te leveren.</li>
    <li>Links naar bol.com en LinkedIn brengen je naar die websites. Daar geldt hun eigen privacybeleid.</li>
  </ul>
  <h2>Bewaren</h2>
  <p>Offerteaanvragen bewaren we zolang dat nodig is voor de offerte en de opvolging daarvan. Bestel- en factuurgegevens bewaren we zeven jaar, omdat de wet dat voorschrijft. We verkopen je gegevens niet en delen ze alleen met de diensten hierboven.</p>
  <h2>Jouw rechten</h2>
  <p>Je mag je gegevens inzien, laten verbeteren of laten verwijderen. Ook kun je bezwaar maken tegen het gebruik ervan. Mail daarvoor naar <a href="mailto:{MAIL}">{MAIL}</a> of bel {PHONE}. Ben je het niet eens met hoe we met je gegevens omgaan, dan kun je een klacht indienen bij de Autoriteit Persoonsgegevens.</p>
  <p style="margin-top:30px;font-size:14px">Laatst bijgewerkt: 25 december 2026.</p>
</div></main>
''' + footer() + '</body>\n</html>\n'


def simple(title, path, h1, text, extra=''):
    return head(title, text, path, '<meta name="robots" content="noindex">') + nav('') + f'''
<main class="wrap" style="padding:clamp(90px,14vw,180px) 0;min-height:60vh">
  <span class="eyebrow">Ceilingflow</span>
  <h1 class="h2" style="margin:20px 0 24px">{h1}</h1>
  <p class="lead">{text}</p>{extra}
  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:30px"><a class="btn acc" href="/ventilator/">Bekijk de ventilator</a><a class="btn ghost" href="/">Naar home</a></div>
</main>
''' + footer() + '</body>\n</html>\n'


BEDANKT = f'<p style="margin-top:18px;color:var(--soft);max-width:44em">Heb je een plattegrond of foto van het plafond? Mail die alvast naar <a href="mailto:{MAIL}" style="text-decoration:underline">{MAIL}</a>, dan klopt de offerte in één keer. Haast? Bel <a href="tel:+31634333809" style="text-decoration:underline">{PHONE}</a>.</p>'


def llms(pages):
    regel = []
    for p, h in pages.items():
        t = re.search(r'<title>(.*?)</title>', h).group(1); d = re.search(r'name="description" content="(.*?)"', h).group(1)
        regel.append(f'- [{t}]({URL}{p}): {d}')
    specs = '\n'.join(f'- {a}: {b}' for a, b in SPECS)
    return f'''# Ceilingflow

> Plafondventilator voor 60x60 systeemplafonds in scholen, kinderopvang, zorg en kantoren. Vervangt één plafondplaat en laat de lucht in de ruimte bewegen. Wit of zwart, €299 excl. btw.

## Kerngegevens

- Prijs €299 excl. btw (€361,79 incl. btw) per unit, exclusief verzendkosten. Afstandsbediening inbegrepen.
- {VERZEND}
- Na de bestelling volgt de leverdatum per mail. Bij elke bestelling een btw-factuur.
- Vanaf 25 units een staffelprijs in de offerte.
- Fabrikantadvies: 1 unit per 12 m² bij een plafondhoogte van 2,5 tot 2,8 meter. Een ruimte van 50 m² komt op 4 units.
- Stroom: ongeveer {CENT_HOOG} cent per werkdag van 8 uur op de hoogste stand (0,33 kWh bij €0,269 per kWh excl. btw, CBS, zakelijk verbruik van 20 tot 500 MWh, eerste helft van 2026).

## Specificaties van de plafondventilator

{specs}

Luchtverplaatsing, rendement, draaiuren en het aantal per ruimte zijn opgaven van de fabrikant. Het geluid op 1 meter is gemeten door een onafhankelijk testlab.

## Wat hij wel en niet doet

- Wel: de lucht in de ruimte laten bewegen. Dat voelt op warme dagen verkoelend aan. In het stookseizoen mengt hij op de laagste stand de warme lucht onder het plafond met de rest van de ruimte.
- Niet: buitenlucht aanvoeren, CO2 verlagen, filteren of de luchttemperatuur verlagen. Hij vervangt dus geen ventilatiesysteem en geen airco.
- Geen lamp: bestaande LED-panelen blijven zitten. Uitleg: {URL}/ventilator/#met-lamp

## Luchtreinigers

- H13 HEPA en actieve kool: Groot (42 tot 74 m², €359 incl. btw) en Klein (8 tot 15 m², €132 incl. btw), {URL}/luchtreiniger/

## Bestellen en contact

- Direct bestellen (wit of zwart): {URL}/ventilator/
- Offerte voor meerdere ruimtes: {URL}/contact/#offerte
- {MAIL} · {PHONE}
- {BEDRIJF_REGEL.replace('&amp;', '&')}

## Pagina's

''' + '\n'.join(regel) + f'''

Sitemap: {URL}/sitemap.xml
'''


def main():
    pages = {'/': index(), '/ventilator/': pdp(), '/scholen/': scholen(), '/kinderopvang/': kinderopvang(), '/kantoor/': kantoor(),
             '/winter/': winter(), '/luchtreiniger/': luchtreiniger(), '/contact/': contact(), '/privacy/': privacy()}
    for p, html_ in pages.items():
        d = ROOT / p.strip('/') if p != '/' else ROOT
        d.mkdir(exist_ok=True)
        (d / 'index.html').write_text(html_)
    oud = json.loads(LASTMOD.read_text()) if LASTMOD.exists() else {}
    lm = {}
    for p, html_ in pages.items():
        hs = hashlib.sha1(html_.encode()).hexdigest()
        lm[p] = {'h': hs, 'd': oud[p]['d'] if p in oud and oud[p].get('h') == hs else date.today().isoformat()}
    LASTMOD.write_text(json.dumps(lm, indent=0))
    (ROOT / f'{INDEXNOW_KEY}.txt').write_text(INDEXNOW_KEY)
    logo = ROOT / 'img' / 'logo.png'
    if not logo.exists():  # beeldmerk uit het favicon als PNG voor Organization.logo
        from PIL import Image, ImageDraw
        s = 8; im = Image.new('RGBA', (64 * s, 64 * s), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
        dr.rounded_rectangle((0, 0, 64 * s - 1, 64 * s - 1), radius=14 * s, fill='#0d0f10')
        dr.ellipse(((32 - 18) * s, (32 - 18) * s, (32 + 18) * s, (32 + 18) * s), outline='#ff5a1f', width=5 * s)
        dr.ellipse(((32 - 5) * s, (32 - 5) * s, (32 + 5) * s, (32 + 5) * s), fill='#eef0ee')
        im.save(logo, 'PNG', optimize=True)
    (ROOT / 'bedankt').mkdir(exist_ok=True)
    (ROOT / 'bedankt/index.html').write_text(simple('Bedankt · Ceilingflow', '/bedankt/', 'Bedankt voor je <em>aanvraag</em>.', 'Je aanvraag is binnen. Je krijgt binnen één werkdag antwoord met het aantal units per ruimte en de prijs.', BEDANKT))
    (ROOT / '404.html').write_text(simple('Pagina niet gevonden · Ceilingflow', '/404.html', 'Deze pagina <em>bestaat niet</em>.', 'De pagina die je zoekt is verplaatst of bestaat niet meer.'))
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + ''.join(f'  <url><loc>{URL}{p}</loc><lastmod>{lm[p]["d"]}</lastmod></url>\n' for p in pages) + '</urlset>\n')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nDisallow: /bedankt/\n\nSitemap: {URL}/sitemap.xml\n')
    (ROOT / 'CNAME').write_text('ceilingflow.nl\n')
    (ROOT / 'llms.txt').write_text(llms(pages))
    sys.path.insert(0, str(ROOT / 'tools'))
    import claims
    if claims.controleer(ROOT):
        sys.exit('claims.py keurt de bouw af: niet live zetten')
    print('klaar')


if __name__ == '__main__':
    main()
