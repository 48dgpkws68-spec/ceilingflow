#!/usr/bin/env python3
"""Bouwt de statische Ceilingflow-site. Productcijfers komen uit data/feiten.json, tools/claims.py keurt de uitvoer."""
import json, pathlib, hashlib, math, re, sys
import intl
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
       "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "telephone": "+31634333809", "email": MAIL}}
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
         ("Luchtverplaatsing", "130 m³ per minuut op de hoogste stand, opgave fabrikant bij 60 Hz"), ("Vermogen", "27 W laagste stand, 41 W hoogste stand, opgave fabrikant bij 60 Hz"),
         ("Rendement", "3,16 m³ per minuut per watt, opgave fabrikant bij 60 Hz"),
         ("Geluid, gemeten op 1 m", "Ongeveer 40 dB(A) laagste, 48 middelste, 50 dB(A) hoogste stand"), ("Geluid, opgave fabrikant", "35 dB(A) laagste, 47 dB(A) hoogste stand, zonder meetafstand"), ("Standen", "3 snelheden en een ronddraaiende luchtstroom"),
         ("Bediening", "Afstandsbediening inbegrepen, ook te bedienen op de unit"), ("Spanning", "220 tot 230 V, kabel met stekker"),
         ("Motor", "Kogellagers, 20.000 draaiuren of meer"), ("Schoep", "16 inch, achter een rooster"), ("Kast", "ABS, wit of zwart"),
         ("Montagehoogte", "Hoger dan 2,3 m boven de vloer"), ("Aantal per ruimte", "1 unit per 12 m² bij een plafond van 2,5 tot 2,8 m"),
         ("Omgeving", "Droge binnenruimtes"), ("Vast plafond", "Met opbouwframe: wit 24-0013, zwart 24-0113"),
         ("Artikelnummer", "24-0009 (wit), 24-0008 (zwart)")]


def specs_html():
    vast = lambda t: re.sub(r'(\d) (mm|kg|W|V|m³|m²|m|dB|cm|inch|unit)\b', lambda m: m.group(1) + '\u00a0' + m.group(2), t)
    return '<dl class="specs">' + ''.join(f'<dt>{a}</dt><dd>{vast(b)}</dd>' for a, b in SPECS) + '</dl><p class="noot">Luchtverplaatsing, vermogen, rendement, draaiuren en het aantal per ruimte zijn opgaven van de fabrikant. Luchtverplaatsing en vermogen zijn opgegeven bij 60 Hz, op het Nederlandse net van 50 Hz kunnen ze afwijken. Het geluid op 1 meter is gemeten door een onafhankelijk testlab.</p>'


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


def head(title, desc, path, extra='', lang='nl'):
    alt = intl.hreflang(path)
    return f'''<!doctype html>
<html lang="{lang}" data-kleur="wit">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{URL}{path}">
{alt + chr(10) if alt else ""}<meta property="og:type" content="website">
<meta property="og:site_name" content="Ceilingflow">
<meta property="og:locale" content="{intl.LOCALE[lang]}">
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
MENU = [("Ventilator", "/ventilator/", True), ("Rekenhulp", "/rekenhulp/", True), ("Scholen", "/scholen/", True), ("Kinderopvang", "/kinderopvang/", True), ("Kantoor", "/kantoor/", True), ("Zorg", "/zorg/", True),
        ("Installateurs en bestek", "/installateur/", False), ("Dealer worden", "/dealers/", False), ("Projectofferte", "/projectofferte/", True), ("Luchtreinigers", "/luchtreiniger/", False), ("In de winter", "/winter/", False), ("Veelgestelde vragen", "/#faq", False), ("Contact", "/contact/", True)]


def nav(pad='/'):
    cur = lambda u: ' aria-current="page"' if u == pad else ''
    balk = ''.join(f'<a href="{u}"{cur(u)}>{t}</a>' for t, u, d in MENU if d)
    lijst = ''.join(f'<li><a href="{u}"{cur(u)}>{t}</a></li>' for t, u, d in MENU)
    return f'''<div class="topbar"><span>€299 excl. btw · staffel vanaf 25 units</span>{intl.taalkeuze(pad, "nl")}</div>
<nav class="main" aria-label="Hoofdmenu"><div class="wrap">
  <a class="logo" href="/" aria-label="Ceilingflow home">{LOGO}<span>Ceiling<i>flow</i></span></a>
  <div class="navl">{balk}</div>
  <div class="navr">
    <a class="btn acc" href="/ventilator/">Bestel</a>
    <button class="cartbtn" type="button" data-cart-open aria-label="Winkelmandje" hidden><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M5 8h14l-1.2 11.2a2 2 0 0 1-2 1.8H8.2a2 2 0 0 1-2-1.8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/></svg><span class="cc" data-cart-count></span></button>
    <button class="menubtn" type="button" id="menuBtn" aria-label="Menu" aria-expanded="false" aria-controls="menu"><i></i><i></i><i></i></button>
  </div>
</div>
<div class="menu" id="menu" hidden><div class="wrap">{intl.taalkeuze(pad, "nl")}<ul>{lijst}</ul><p><a href="tel:+31634333809">Bel {PHONE}</a></p></div></div></nav>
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
  <div><h4>Voor wie</h4><ul><li><a href="/scholen/">Scholen</a></li><li><a href="/kinderopvang/">Kinderopvang</a></li><li><a href="/kantoor/">Kantoren en praktijken</a></li><li><a href="/zorg/">Zorg</a></li></ul></div>
  <div><h4>Zakelijk</h4><ul><li><a href="/rekenhulp/">Rekenhulp: aantal en prijs</a></li><li><a href="/projectofferte/">Projectofferte</a></li><li><a href="/installateur/">Installateurs en bestektekst</a></li><li><a href="/dealers/">Dealer worden</a></li><li><a href="{PRODUCTBLAD}" data-umami-event="productblad-download" data-umami-event-plek="voettekst">Productblad (PDF)</a></li><li><a href="/vergelijken/">Plafondventilatoren vergeleken</a></li><li><a href="/airco-of-ventilator/">Airco of ventilator</a></li></ul></div>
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


def hoeveel(kop, tekst, maten, uitleg, snel=None):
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
  {snelreken(*snel) if snel else ''}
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
            ("wit-hoek", "Zorg en praktijken", "Voor wachtkamers, huiskamers en teamkamers met een systeemplafond. Plaatsen kan zonder verbouwing.", ["Wachtkamers", "Huiskamers"], "/zorg/", "Ceilingflow wit, schuin van onderen"),
            ("showroom", "Showrooms en winkels", "In zwart valt hij weg in een donker plafond, in wit past hij bij de gewone plafondplaten.", ["Showrooms", "Winkels"], "/ventilator/?kleur=zwart", "Ceilingflow zwart in het donkere systeemplafond van een showroom")]
    apps_html = ''.join(f'<article class="rv"><a href="{u}" data-umami-event="home-toepassing" data-umami-event-plek="{t}"><img src="/img/{i}.webp" alt="{alt}" loading="lazy"><div class="t"><h3>{t}</h3><p>{p}</p><div class="tags">{"".join(f"<span>{x}</span>" for x in tg)}</div></div></a></article>' for i, t, p, tg, u, alt in apps)
    sectors = ''.join(f'<span>{s}</span>' for s in ["Scholen", "Kinderopvang", "Zorg", "Kantoren", "Vergaderruimtes", "Praktijken", "Showrooms"] * 2)
    extra = INDEX_CSS + ZAK_LINK() + product_ld() + faq_ld(HOME_FAQ) + ld({"@context": "https://schema.org", "@graph": [ORG, WEBSITE]})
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

<section id="reken" style="padding:clamp(50px,7vw,90px) 0 0"><div class="wrap">
  <h2 class="h2 rv" style="font-size:clamp(34px,4.4vw,60px)">Hoeveel heb je <em>nodig?</em></h2>
  {snelreken('home', 50, 1)}
  <p class="noot rv">Gerekend met het fabrikantadvies van 1 unit per 12 m². Meerdere locaties? Gebruik de <a href="/projectofferte/" data-umami-event="naar-projectofferte" data-umami-event-plek="home-tekst">projectofferte</a>. Installateur of inkoper? Haal hier de <a href="/installateur/#bestek">bestektekst</a>.</p>
</div></section>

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
  <p class="rv" style="margin-top:28px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn ghost" href="/scholen/">Ceilingflow voor scholen</a><a class="btn ghost" href="/kinderopvang/">Ceilingflow voor kinderopvang</a><a class="btn ghost" href="/kantoor/">Ceilingflow voor kantoren</a><a class="btn ghost" href="/zorg/">Ceilingflow voor de zorg</a><a class="btn ghost" href="/winter/">Plafondventilator in de winter</a></p>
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
    <p style="margin-top:14px;font-size:.9rem;opacity:.85">Meerdere ruimtes? <a href="/kantoor/#per-ruimte" data-umami-event="ventilator-naar-kantoor" style="text-decoration:underline">Kantoren: aantal en prijs per ruimte</a> · <a href="/scholen/#per-lokaal" data-umami-event="ventilator-naar-scholen" style="text-decoration:underline">Scholen: aantal en prijs per lokaal</a> · <a href="/rekenhulp/" data-umami-event="naar-rekenhulp" data-umami-event-plek="ventilator" style="text-decoration:underline">Reken het aantal uit voor jouw ruimte</a> · <a href="/projectofferte/" data-umami-event="naar-projectofferte" data-umami-event-plek="ventilator" style="text-decoration:underline">Meerdere locaties</a></p>
    {bol('ventilator')}
    <div class="acc">
      <details id="specs" open><summary>Specificaties</summary><div class="a">{specs_html()}</div></details>
      {productinfo_206()}
      <details><summary>Productblad en bestektekst</summary><div class="a"><p><a href="{PRODUCTBLAD}" data-umami-event="productblad-download" data-umami-event-plek="ventilator" style="text-decoration:underline">Productblad (PDF, één A4)</a> met alle technische gegevens. De <a href="/installateur/#bestek" style="text-decoration:underline">bestektekst</a> voor je inkoop of installateur staat klaar om te kopiëren.</p></div></details>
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
    <p>Daar staat tegenover dat je geen buitenunit, leidingen of luchtkanaal nodig hebt en dat hij 41 W gebruikt op de hoogste stand. Hij voert geen buitenlucht aan en verlaagt CO2 niet, dus blijf gewoon luchten en ventileren. Prijzen en verschillen staan op <a href="/airco-of-ventilator/" style="text-decoration:underline">airco of ventilator</a>.</p>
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
    extra = SCHOOL_CSS + ZAK_LINK() + faq_ld(SCHOOL_FAQ) + crumb_ld('Scholen', '/scholen/')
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
         'Deel van de ruimte is gerekend als de helft van de vloer. Is het plafond lager dan 2,5 of hoger dan 2,8 meter, stuur dan de maten mee, dan kijken we met je mee.', snel=('scholen', 50, 4, 'Grootte per lokaal in m²', 'Aantal lokalen'))}
{kost('per-lokaal', 'Vaste prijs per unit.', '€299 excl. btw per unit, afstandsbediening inbegrepen. Je betaalt één keer verzendkosten per bestelling, ook bij meerdere lokalen: Nederland €9,50, België €18,50.', 'Verkrijgbaar in wit en zwart. Wil je vooraf weten wanneer we leveren, bel dan +31 6 34 33 38 09. Meerdere schoollocaties of plaatsen in een vakantie? Zet het in je aanvraag, dan nemen we het mee in de offerte.')}
<section class="sec2" style="padding-top:0"><div class="wrap kost">
  <div class="rv"><span class="eyebrow">Hitteplan</span><h2 class="h2" style="margin-top:20px;font-size:clamp(34px,4.4vw,60px)">Boven de 25 °C: ventilator <em>aan</em>.</h2></div>
  <div class="rv d1"><p class="lead">Het RIVM adviseert basisscholen en kinderopvang om een ventilator te gebruiken in ruimtes die warmer worden dan 25 °C. Met een unit in het plafond staat die ventilator er al als de eerste warme week begint.</p><p class="soft">Bron: <a href="{F['rivm']}" target="_blank" rel="noopener" style="text-decoration:underline">RIVM, Binnen- en buitenmilieu voor basisscholen en kinderopvang</a>. Op dezelfde pagina staan ook de andere maatregelen, zoals zonwering op tijd omlaag en 's nachts ventileren.</p></div>
</div></section>
{eerlijk(['Ceilingflow laat de lucht in het lokaal circuleren. Hij voert geen buitenlucht aan, verlaagt CO2 niet en maakt de lucht ook niet kouder. Blijf dus ventileren en luchten.', 'Wat hij wel doet: op warme dagen een luchtstroom geven die verkoelend aanvoelt. En in het stookseizoen op de laagste stand de warme lucht onder het plafond mengen met de rest van het lokaal.'])}
{stappen('Zo gaat het', [('Offerte aanvragen', 'Aantal lokalen en grootte in m². Antwoord binnen 1 werkdag.'), ('Levering', 'Wit of zwart, met btw-factuur voor de administratie.'), ('Plaatsen', 'Plaat eruit, unit erin, stekker erin. Ongeveer 5 minuten per unit met een stopcontact boven het plafond.')], links(('Ceilingflow voor kinderopvang', '/kinderopvang/'), ('Plafondventilator in de winter', '/winter/'), ('Luchtreiniger H13 HEPA', '/luchtreiniger/')))}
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
    extra = SCHOOL_CSS + ZAK_LINK() + faq_ld(KDV_FAQ) + crumb_ld('Kinderopvang', '/kinderopvang/')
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
         'Deel van de ruimte betekent: luchtbeweging boven ongeveer de helft van de vloer, bijvoorbeeld de tafels of de speelhoek. Eén unit in een grote groepsruimte voel je vooral in de buurt van de unit zelf.', snel=('kinderopvang', 50, 3, 'Grootte per groep in m²', 'Aantal groepen'))}
{kost('per-groep', 'Eén prijs, voor elke groep.', '€299 excl. btw per unit, afstandsbediening inbegrepen. Bestel je voor meerdere groepen tegelijk, dan betaal je maar één keer verzendkosten: Nederland €9,50, België €18,50.', 'Verkrijgbaar in wit en zwart. Wil je vooraf weten wanneer we leveren, bel dan +31 6 34 33 38 09. Meerdere locaties of plaatsen in een sluitingsweek? Zet het in je aanvraag.')}
{eerlijk(['Ceilingflow ververst de lucht niet. Hij voert geen buitenlucht aan, verlaagt CO2 niet en maakt de lucht in de groepsruimte niet kouder. Ventileren en luchten blijven dus nodig.', 'Wat je wel merkt: luchtbeweging in een warme groepsruimte, zonder losse ventilator tussen de kinderen en zonder verbouwing.'])}
{stappen('Zo gaat het', [('Offerte aanvragen', 'Aantal groepen, grootte in m² en locaties. Antwoord binnen 1 werkdag.'), ('Levering', 'Wit of zwart, met btw-factuur voor de administratie.'), ('Plaatsen', 'Na sluitingstijd. Ongeveer 5 minuten per unit met een stopcontact boven het plafond.')], links(('Ceilingflow voor scholen', '/scholen/'), ('Plafondventilator in de winter', '/winter/'), ('Luchtreiniger H13 HEPA', '/luchtreiniger/')))}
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
    extra = SCHOOL_CSS + ZAK_LINK() + faq_ld(KANTOOR_FAQ) + crumb_ld('Kantoren en praktijkruimtes', '/kantoor/')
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
         'Bij deel van de ruimte rekenen we met de helft van het vloeroppervlak. Hangen er veel armaturen, roosters of sprinklers in het plafond, stuur dan een foto of plattegrond mee als antwoord op onze mail.', snel=('kantoor', 20, 3))}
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


ZAK_LINK = lambda: f'<link rel="stylesheet" href="/assets/zakelijk.css?v={versie("zakelijk.css")}">'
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
    <div><b>Meerdere locaties</b>Vul per locatie een regel in bij de <a href="/projectofferte/">projectofferte</a> en zie direct het totaal.</div>
    <div><b>Voor inkoop en installateurs</b><a href="{PRODUCTBLAD}" data-umami-event="productblad-download" data-umami-event-plek="contact">Productblad (PDF)</a>, <a href="/installateur/">maten en bestektekst</a></div>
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
  <p>Vraag je een offerte aan, dan ontvangen we je naam, organisatie, e-mailadres, telefoonnummer, het aantal ruimtes en de grootte daarvan, het product, het aantal units, de kleur, het type locatie en je bericht. Bij de projectofferte komen daar per locatie de naam, de plaats en de gewenste maand bij. Bij een dealeraanvraag ontvangen we je bedrijf, land, soort bedrijf, verwachte aantallen, website, naam, e-mailadres, telefoonnummer en bericht. Kan een dealer in jouw land je beter helpen, dan vragen we eerst of we je gegevens mogen doorgeven. We gebruiken die gegevens alleen om je aanvraag te beantwoorden en contact met je op te nemen. Je aanvraag bereikt ons als e-mail, via onze eigen server bij Hetzner in de Europese Unie of via FormSubmit (formsubmit.co). FormSubmit is een externe dienst die ingevulde formulieren als e-mail doorstuurt en je een bevestiging kan mailen. Loopt je aanvraag via onze eigen server, dan bewaren we hem daar ook.</p>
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


# ---------- zakelijk: rekenhulp, projectofferte, zorg, installateur, vergelijken, airco ----------
BEKEKEN = '25 december 2026'
AIRCO_BRON = 'https://www.aircoprofs.nl/zakelijk/school/'  # vanafprijzen met installatie, excl. btw: wandunit 1.800, cassette 2.650, 3 tot 4 ruimtes 4.500; staan ook in assets/rekenhulp.js
MC_BRON = 'https://www.milieucentraal.nl/energie-besparen/duurzaam-verwarmen-en-koelen/airco-en-ventilatoren/'
UTRECHT = 'https://www.utrecht.nl/wonen-en-leven/bouwen-en-verbouwen/u-wilt-bouwen-of-verbouwen/warmtepomp-of-airco-plaatsen'
PANEEL_DE = ('https://asset.conrad.com/media10/add/160267/c1/-/de/001618699IN01/informacije-1618699-westinghouse-windsquare-stropni-ventilator-46-w-50-w-52-w-o-x-v-36-cm-x-21-cm-bela.pdf', 'https://www.creoven.de//deckenventilator/windsquare/a-72060')
PANEEL_ES = 'https://www.byverdleds.com/ventiladores-de-techo-sin-luz/6912-ventilador-de-techo-empotrable-60x60-sin-luz-sena-60w-8432722004721.html'
PRODUCTBLAD = '/downloads/ceilingflow-productblad.pdf'
uit = lambda u, t: f'<a href="{u}" target="_blank" rel="noopener">{t}</a>'


def zak_head(title, desc, path, kruimel, faq):
    return head(title, desc, path, SCHOOL_CSS + ZAK_LINK() + faq_ld(faq) + crumb_ld(kruimel, path))


def rekenscript():
    return f'<script src="/assets/rekenhulp.js?v={versie("rekenhulp.js")}"></script>\n'


def snelreken(plek, m2=50, ruimtes=1, label='Grootte per ruimte in m²', label2='Aantal ruimtes'):
    """Korte rekenhulp. De uitkomst staat ook zonder JavaScript goed in de HTML."""
    per = units(m2)[0]; n = per * ruimtes
    sub = (f'{per} per ruimte. ' if ruimtes > 1 else '') + 'Prijs excl. btw en verzendkosten.' + (' Vanaf 25 units krijg je in de offerte een staffelprijs.' if n >= 25 else '')
    return f'''<div class="snel rv" data-snel="{plek}">
    <form class="snel-in" action="/projectofferte/" method="get"><label>{label}<input type="number" name="m2" value="{m2}" min="1" max="5000" step="any" inputmode="decimal"></label><label>{label2}<input type="number" name="ruimtes" value="{ruimtes}" min="1" max="999" inputmode="numeric"></label></form>
    <div class="snel-uit" aria-live="polite"><b data-uit>{n} {"unit" if n == 1 else "units"} · {eur(F["prijs_ex"] * n, 0)}</b><span data-sub>{sub}</span></div>
    <div class="snel-act"><a class="btn acc" data-mee href="/projectofferte/?ruimtes={ruimtes}&amp;m2={m2}&amp;units={per}" data-umami-event="naar-projectofferte" data-umami-event-plek="{plek}">Offerte met deze aantallen</a><a href="/rekenhulp/" data-umami-event="naar-rekenhulp" data-umami-event-plek="{plek}">Rekenen met lengte, breedte en hoogte</a></div>
  </div>'''


def kop(kruimel, eyebrow, h1, lead, knoppen='', onder=''):
    return f'''<section class="sh"><div class="wrap">
  <div class="crumb"><a href="/">Home</a> / {kruimel}</div>
  {f'<span class="eyebrow">{eyebrow}</span>' if eyebrow else ''}
  <h1 class="h2 kleinkop" style="margin:{18 if eyebrow else 0}px 0 18px">{h1}</h1>
  <p class="lead">{lead}</p>
  {f'<div class="row">{knoppen}</div>' if knoppen else ''}
  {onder}
</div></section>
'''


def product_regel(plek):
    """Wat het product is, met foto: voor wie via een link in een brief of mail binnenkomt."""
    return f'<a class="prod-regel" href="/ventilator/" data-umami-event="naar-ventilator" data-umami-event-plek="{plek}"><img src="/img/wit-hoek.webp" width="96" height="72" alt="Ceilingflow plafondventilator in wit"><span><b>Ceilingflow plafondventilator 60×60</b>Vervangt één plaat in je systeemplafond en laat de lucht in de ruimte bewegen. €299 excl. btw per unit.</span></a>'


def tekstblok(kopje, blokken, id_=''):
    d = ''.join(f'<h3>{a}</h3>{b}' if a else b for a, b in blokken)
    return f'<section class="sec2" style="padding-top:0"{f" id={chr(34)}{id_}{chr(34)}" if id_ else ""}><div class="wrap tekst"><h2 class="h2">{kopje}</h2><div>{d}</div></div></section>\n'


def naast_tabel(koppen, rijen):
    th = ''.join(f'<th scope="col">{k}</th>' for k in koppen)
    body = ''.join('<tr><th scope="row">' + r[0] + '</th>' + ''.join(f'<td data-k="{re.sub("<[^>]+>", "", koppen[i + 1])}">{c}</td>' for i, c in enumerate(r[1:])) + '</tr>' for r in rijen)
    return f'<div class="vt rv"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


REKEN_FAQ = [
    ("Hoe rekent deze rekenhulp?", "Hij deelt de grootte van je ruimte door 12 m² en rondt af op hele units. Een overschrijding van ongeveer een derde unit mag, daarboven komt er een unit bij. Zo komt een ruimte van 50 m² op 4 units en een ruimte van 17 m² op 2. Kies je voor een deel van de ruimte, dan rekent hij met de helft van de vloer."),
    ("Waar komt 1 unit per 12 m² vandaan?", "Dat is het advies van de fabrikant bij een plafondhoogte van 2,5 tot 2,8 meter. Is je plafond lager of hoger, dan is de uitkomst een startpunt en kijken we graag met je mee."),
    ("Kan ik met minder units beginnen?", "Ja. Veel ruimtes hebben één plek waar iedereen zit. Kies dan voor een deel van de ruimte. Je kunt ook eerst één unit plaatsen, zelf luisteren en later de rest bestellen."),
    ("Wat komt er nog bij de prijs?", "De verzendkosten: €9,50 per bestelling in Nederland en €18,50 in België, ongeacht het aantal units. Is er geen stopcontact boven het plafond, dan legt een elektricien dat aan. Die kosten zitten niet in onze prijs."),
    ("Wordt de prijs lager bij veel ruimtes?", "Ja, vanaf 25 units rekenen we in de offerte met een staffelprijs. Tel daarvoor gerust al je locaties bij elkaar op in de projectofferte."),
    ("Kan ik de uitkomst doorsturen naar een collega?", "Ja. Onder de uitkomst staat een knop die een link naar jouw berekening kopieert. Wie de link opent, ziet dezelfde maten en hetzelfde aantal."),
]


def rekenhulp():
    rijen = ''.join(f'<tr><td><b>{m} m²</b></td><td>{units(m)[0]}</td><td>{units(m)[1]}</td><td>{eur(F["prijs_ex"] * units(m)[0], 0)}</td></tr>' for m in (12, 20, 30, 40, 50, 60, 70, 100, 120))
    n4 = 4 * F['prijs_ex'] + 9.5; kwh4 = 4 * F['vermogen_hoog_w'] / 1000 * 8 * 60
    h = zak_head('Hoeveel plafondventilatoren heb je nodig? · Ceilingflow', 'Vul de maten van je ruimte in en zie direct hoeveel plafondventilatoren je nodig hebt voor je 60x60 systeemplafond, wat dat kost en wat airco kost.', '/rekenhulp/', 'Rekenhulp', REKEN_FAQ)
    body = nav('/rekenhulp/') + '<main>\n' + kop('Rekenhulp', '', 'Hoeveel plafondventilatoren heb je <em>nodig?</em>', 'Voor een 60×60 systeemplafond. Vul je ruimte in en zie meteen het aantal en de prijs.', onder=product_regel('rekenhulp') + f'''<div class="rk" id="aantal">
    <form class="rk-in" action="/projectofferte/" method="get">
      <fieldset class="kiesblok"><div class="kies" role="group" aria-label="Hoe weet je de grootte?"><label><input type="radio" name="maat" value="lb" checked>Lengte en breedte</label><label><input type="radio" name="maat" value="m2">Aantal m²</label></div></fieldset>
      <div class="rk-2" data-lb><label>Lengte in meter<input type="number" name="lengte" value="8" min="1" max="100" step="any" inputmode="decimal"></label><label>Breedte in meter<input type="number" name="breedte" value="6.25" min="1" max="100" step="any" inputmode="decimal"></label></div>
      <label data-m2 hidden>Grootte per ruimte in m²<input type="number" name="m2" value="50" min="1" max="5000" step="any" inputmode="decimal"></label>
      <div class="rk-2"><label>Plafondhoogte in meter<input type="number" name="hoogte" value="2.7" min="1.5" max="12" step="any" inputmode="decimal"></label><label>Aantal gelijke ruimtes<input type="number" name="ruimtes" value="1" min="1" max="999" inputmode="numeric"></label></div>
      <fieldset class="kiesblok"><div class="kies" role="group" aria-label="Waar wil je luchtbeweging?"><label><input type="radio" name="zone" value="heel" checked>In de hele ruimte</label><label><input type="radio" name="zone" value="deel">In een deel ervan</label></div></fieldset>
      <p class="soft">Fabrikantadvies: 1 unit per 12 m² bij een plafond van 2,5 tot 2,8 meter. Een deel is de helft van de vloer.</p>
    </form>
    <div class="rk-uit" aria-live="polite">
      <p class="let" data-niet hidden></p>
      <div data-kan style="display:grid;gap:18px">
        <div class="rk-groot"><div><b data-units>4</b><span data-unitswoord>units</span></div><div><b data-prijs>€1.196</b><span data-incl>excl. btw · €1.447,16 incl. btw</span></div></div>
        <p data-uitleg>50 m² per ruimte. Verzending komt er één keer bij: €9,50 in Nederland, €18,50 in België.</p>
        <p class="let" data-let hidden></p>
        <div class="rk-act"><a class="btn acc" data-mee href="/projectofferte/?ruimtes=1&amp;m2=50&amp;units=4" data-umami-event="naar-projectofferte" data-umami-event-plek="rekenhulp">Neem dit mee naar de offerte</a><button class="btn ghost" type="button" data-deel data-url="{URL}/rekenhulp/">Kopieer link naar deze berekening</button></div>
        <div class="plan" data-plan hidden><div data-tek></div><small data-schaal></small></div>
      </div>
    </div>
  </div>''') + f'''
<section class="sec2"><div class="wrap">
  <h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">Aantal en prijs per <em>ruimte</em>.</h2>
  <p class="lead" style="margin-top:18px">De meest gevraagde maten op een rij, met één unit per 12 m². De prijs is €299 excl. btw per unit, afstandsbediening inbegrepen.</p>
  <div class="hv"><table><thead><tr><th>Ruimte</th><th>Hele ruimte</th><th>Deel van de ruimte</th><th>Hele ruimte, excl. btw</th></tr></thead><tbody>{rijen}</tbody></table></div>
  <p class="soft" style="margin-top:18px;max-width:52em">Twijfel je tussen twee aantallen, kies dan het hogere. Meer units op een lage stand maken vaak minder geluid dan weinig units op de hoogste stand. Eén unit is gemeten op ongeveer 40 dB(A) laag en 50 dB(A) hoog, op 1 meter afstand.</p>
</div></section>

<section class="sec2" id="airco" style="padding-top:0"><div class="wrap">
  <h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">Wat kost het naast <em>airco?</em></h2>
  <p class="lead" style="margin-top:18px">Airco verlaagt de temperatuur. Ceilingflow doet dat niet: hij laat de lucht bewegen, waardoor het prettiger aanvoelt. Deze rekenhulp zet de kosten naast elkaar, niet de werking.</p>
  <div class="rk">
    <form class="rk-in">
      <div class="rk-2"><label>Aantal ruimtes<input type="number" name="ruimtes" value="1" min="1" max="999" inputmode="numeric"></label><label>Units per ruimte<input type="number" name="units" value="4" min="1" max="99" inputmode="numeric"></label></div>
      <div class="rk-2"><label>Uren per dag aan<input type="number" name="uren" value="8" min="1" max="24" step="any" inputmode="decimal"></label><label>Warme dagen per jaar<input type="number" name="dagen" value="60" min="1" max="366" inputmode="numeric"></label></div>
      <label>Stroomprijs in euro per kWh, excl. btw<input type="number" name="tarief" value="0.27" min="0" max="2" step="any" inputmode="decimal"></label>
      <p class="soft">€0,27 is het afgeronde gemiddelde voor zakelijk verbruik van 20 tot 500 MWh per jaar in de eerste helft van 2026 (€0,269 volgens {uit(F["stroomprijs_bron"], "CBS StatLine")}). Vul gerust je eigen tarief in.</p>
    </form>
    <div class="rk-uit" aria-live="polite">
      <p class="let" data-leeg hidden>Vul alle velden in. Een dag heeft hooguit 24 uur en een jaar hooguit 366 dagen.</p>
      <div data-goed style="display:grid;gap:18px">
        <div class="naast">
          <div><h3>Ceilingflow</h3><b data-koop>{eur(n4)}</b><span data-koopuitleg>4 units en één keer verzending, excl. btw</span><b data-stroom>{eur(kwh4 * .27)}</b><span data-stroomuitleg>stroom per jaar op de hoogste stand, {f"{kwh4:.1f}".replace(".", ",")} kWh</span></div>
          <div><h3>Airco</h3><b data-wand>vanaf €1.800</b><span data-wanduitleg>één wandunit, inclusief installatie, excl. btw</span><b data-cassette>vanaf €2.650</b><span data-cassetteuitleg>met een cassette in het plafond, inclusief installatie, excl. btw</span></div>
        </div>
        <p data-conclusie>In aanschaf is Ceilingflow hier voordeliger dan de laagste vanafprijs voor airco. De ruimte wordt er alleen niet kouder van.</p>
        <p>Vanafprijzen voor scholen van {uit(AIRCO_BRON, "Aircoprofs")}, bekeken op {BEKEKEN}: wandunit €1.800, cassette €2.650, 3 tot 4 ruimtes op één buitenunit €4.500. Bij Ceilingflow is plaatsen niet meegerekend en ook niet een stopcontact boven het plafond, als dat er nog niet is.</p>
      </div>
    </div>
  </div>
  <p class="soft" style="margin-top:20px;max-width:56em">Het stroomverbruik van airco hangt sterk af van het gebouw, daarom vullen we daar geen bedrag in. Voor thuis rekent {uit(MC_BRON, "Milieu Centraal")} bij 110 uur gebruik per jaar met 80 kWh voor een vaste airco in één kamer. Vier Ceilingflow units op de hoogste stand gebruiken in die 110 uur 18 kWh. Wanneer je beter wel voor airco kiest, lees je bij <a href="/airco-of-ventilator/">airco of ventilator</a>.</p>
</div></section>
''' + tekstblok('Zo meet je<br>je ruimte <em>op</em>.', [
        ('', '<p>Je hebt een rolmaat nodig en twee minuten per ruimte. Heb je een plattegrond, dan kan het van achter je bureau.</p>'),
        ('Tel de plafondplaten', '<p>In een systeemplafond van 60×60 cm is elke plaat 0,6 meter breed. Tel de platen in de lengte en in de breedte en vermenigvuldig allebei met 0,6. Een lokaal van 13 bij 10 platen is dus 7,8 bij 6 meter, bijna 47 m². Dat zijn 4 units.</p>'),
        ('Meet de hoogte onder het plafond', '<p>Meet van de vloer tot de onderkant van de plaat. Ceilingflow moet hoger dan 2,3 meter hangen. De unit steekt een stuk onder het plafond uit, dus onder een plafond van net iets meer dan 2,3 meter vraag je ons eerst om mee te kijken.</p>'),
        ('Kijk of er stroom boven het plafond zit', '<p>Duw een plaat omhoog en kijk of er een stopcontact in de buurt zit, vaak bij de verlichting. Zit dat er, dan is plaatsen een kwestie van plaat eruit, unit erin, stekker erin. Zit het er niet, laat dan eerst een elektricien komen.</p>'),
        ('Neem gelijke ruimtes samen', '<p>Heb je acht lokalen van ongeveer dezelfde grootte, vul dan één lokaal in en zet het aantal ruimtes op acht. Verschillen de ruimtes of heb je meer adressen, gebruik dan de <a href="/projectofferte/" data-umami-event="naar-projectofferte" data-umami-event-plek="rekenhulp-tekst">projectofferte</a>. Daar vul je per locatie een regel in.</p>')]) + faq_block(REKEN_FAQ) + '</main>\n' + footer() + rekenscript() + '</body>\n</html>\n'
    return h + body


MAANDEN = ('januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december')
PROJECT_FAQ = [
    ("Vanaf hoeveel units krijg ik een staffelprijs?", "Vanaf 25 units in één aanvraag. Je mag alle locaties samentellen. De staffelprijs staat in je offerte, het bedrag op deze pagina is nog zonder."),
    ("Kunnen jullie per locatie apart leveren?", "Geef per locatie een plaats en een gewenste maand op. In de offerte lees je hoe we de levering verdelen en wat de verzending per adres kost."),
    ("Ik weet de maten nog niet. Kan ik toch een offerte vragen?", "Ja. Laat de maten open en vertel in het bericht om welke ruimtes het gaat. Een plattegrond of een foto van het plafond helpt, die stuur je als antwoord op onze mail."),
    ("We hebben meer dan twintig locaties. Hoe werkt dat?", "Vul dan alleen je contactgegevens in en mail je lijst in Excel naar nick@gnc-systems.com. We hebben per locatie de plaats, het aantal ruimtes en de grootte in m² nodig."),
    ("Welke garantie krijgen we?", "Zet in het bericht dat je de garantievoorwaarden wilt ontvangen. Je krijgt ze dan bij de offerte, dus voordat je beslist. Koop je als particulier, dan heb je daarnaast altijd je wettelijke recht op een product dat goed werkt."),
    ("Zit ik ergens aan vast als ik dit verstuur?", "Nee. Je vraagt alleen een offerte aan. Pas als je die goedkeurt, is het een bestelling."),
    ("Kunnen we eerst op één locatie proberen?", "Dat raden we aan. Rust één lokaal, groepsruimte of kantoor uit en luister en voel zelf. Een eerste unit bestel je direct op ceilingflow.nl/ventilator/ voor €299 excl. btw."),
]


def projectofferte():
    maand = '<option value="in overleg">In overleg</option><option value="zo snel mogelijk">Zo snel mogelijk</option>' + ''.join(f'<option value="{m}">{m.capitalize()}</option>' for m in MAANDEN)

    def rij(i=None):
        nm = lambda k: f' name="locatie{i}_{k}"' if i else ''
        return f'''<fieldset class="pr-rij"><div class="pr-kop"><div><b data-nr>Locatie {i or ""}</b> <span data-som></span></div><button type="button" data-weg hidden>Verwijderen</button></div>
        <label class="breed">Naam locatie<input type="text" data-v="naam"{nm("naam")} maxlength="30" placeholder="bijv. De Regenboog"></label>
        <label class="breed">Plaats<input type="text" data-v="plaats"{nm("plaats")} maxlength="30" placeholder="bijv. Utrecht"></label>
        <label>Ruimtes<input type="number" data-v="ruimtes"{nm("ruimtes")} min="1" max="999" inputmode="numeric" placeholder="6"></label>
        <label>m² per ruimte<input type="number" data-v="m2"{nm("m2")} min="1" max="5000" step="any" inputmode="decimal" placeholder="50"></label>
        <label>Units per ruimte<input type="number" data-v="units"{nm("units")} min="1" max="999" inputmode="numeric" placeholder="4"></label>
        <label>Gewenste maand<select data-v="maand"{nm("maand")}>{maand}</select></label></fieldset>'''
    opt = '<option value="">Maak een keuze</option>' + ''.join(f'<option>{l}</option>' for l in LOCATIES)
    h = zak_head('Projectofferte voor meerdere locaties · Ceilingflow', 'Offerte voor plafondventilatoren op meerdere locaties. Vul per locatie de ruimtes en m² in, zie direct het aantal units en het totaal. Staffel vanaf 25 units.', '/projectofferte/', 'Projectofferte', PROJECT_FAQ)
    body = nav('/projectofferte/') + '<main>\n' + kop('Projectofferte', '', 'Plafondventilatoren voor al je locaties in <em>één offerte</em>.', 'Vul per locatie in hoeveel ruimtes je wilt uitrusten. Je ziet direct het aantal units en het totaal. Binnen 1 werkdag krijg je een offerte op naam van je organisatie.', onder=product_regel('projectofferte') + f'''<form class="pr" id="project" data-offerte data-klaar="projectofferte-klaar" action="{FORM}" method="POST">
    <input type="hidden" name="formulier" value="Projectofferte via ceilingflow.nl">
    <input type="hidden" name="_subject" value="Projectofferte Ceilingflow">
    <input type="hidden" name="_next" value="{URL}/bedankt/">
    <input type="hidden" name="regels" value="">
    <input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
    <p class="soft" data-over hidden>We hebben de aantallen al voor je ingevuld. Kloppen ze niet, pas ze dan aan. Geef de locatie een naam en voeg eventueel meer locaties toe.</p>
    <div class="pr-lijst" data-lijst>{rij(1)}{rij(2)}</div>
    <template>{rij()}</template>
    <p style="display:flex;flex-wrap:wrap;gap:12px;align-items:center"><button class="btn ghost" type="button" data-bij>Locatie toevoegen</button><span class="soft" data-vol hidden>Meer dan 20 locaties? Mail je lijst naar <a href="mailto:{MAIL}">{MAIL}</a>.</span><span class="soft">Het aantal units per ruimte vullen we voor je in met 1 unit per 12 m². Je mag het aanpassen.</span></p>
    <div class="pr-tot" aria-live="polite"><div><b data-units>0</b><span data-unitswoord>units</span></div><div><b data-bedrag>€0</b><span>excl. btw en verzending</span></div><p data-staffel>Vul per locatie het aantal ruimtes en de grootte in. Vanaf 25 units rekenen we in de offerte met een staffelprijs.</p></div>
    <div class="pr-form"><h2>Waar sturen we de offerte heen?</h2><div class="form" style="margin-top:18px">
      <div class="two"><label>Naam<input name="naam" required autocomplete="name"></label><label>Organisatie<input name="organisatie" autocomplete="organization"></label></div>
      <div class="two"><label>E-mail<input type="email" name="email" required autocomplete="email"></label><label>Telefoon<input type="tel" name="telefoon" autocomplete="tel"></label></div>
      <div class="two"><label>Type locatie<select name="locatie">{opt}</select></label><label>Kleur<select name="kleur"><option>Wit</option><option>Zwart</option><option>Beide</option></select></label></div>
      <label>Bericht<textarea name="bericht" placeholder="Plafondhoogte, is er stroom boven het plafond, uiterste datum voor de offerte"></textarea></label>
      <button class="btn acc" type="submit">Offerte aanvragen</button>
      <p class="fout" data-fout hidden role="alert"></p>
      <p class="hint">Liever bellen? <a href="tel:+31634333809">{PHONE}</a> · <a href="mailto:{MAIL}">{MAIL}</a><br>We gebruiken je gegevens alleen voor deze aanvraag. <a href="/privacy/">Privacyverklaring</a></p>
    </div></div>
  </form>''') + tekstblok('Dit staat er in<br>je <em>offerte</em>.', [
        ('Aantallen per locatie', '<p>Per adres het aantal units per ruimte, zodat de locatieleider of conciërge weet wat waar komt. We controleren je aantallen met het advies van de fabrikant en laten het weten als er iets opvalt.</p>'),
        ('Eén prijs per unit', '<p>De prijs per unit is €299 excl. btw. Bij 25 units of meer staat de staffelprijs in de offerte. De verzendkosten staan er apart bij, net als een opbouwframe als je ruimtes met een vast plafond hebt.</p>'),
        ('Gegevens voor je administratie', '<p>De offerte en de btw-factuur komen op naam van je organisatie. Werk je met een inkoopnummer of een kostenplaats per locatie, zet dat dan in het bericht. Dan nemen we het over.</p>')]) + tekstblok('Goed om bij<br>de hand te <em>hebben</em>.', [
        ('', '<p>Met deze vijf gegevens klopt je offerte in één keer. Mist er iets, stuur hem dan toch op. We bellen of mailen je over de rest.</p><ul><li>Het aantal ruimtes per locatie en hoe groot ze ongeveer zijn. Handig: tel de plafondplaten, elke plaat is 0,6 meter.</li><li>De plafondhoogte. Het fabrikantadvies geldt voor 2,5 tot 2,8 meter. De unit moet hoger dan 2,3 meter hangen.</li><li>Of er boven het plafond een stopcontact zit. Ceilingflow heeft een kabel met stekker.</li><li>Of overal een systeemplafond van 60×60 cm hangt. Voor een vast plafond is er een opbouwframe.</li><li>Wanneer je wilt plaatsen, bijvoorbeeld in een vakantie of sluitingsweek.</li></ul>'),
        ('Intern akkoord nodig?', f'<p>Het <a href="{PRODUCTBLAD}" data-umami-event="productblad-download" data-umami-event-plek="projectofferte">productblad</a> past op één A4 en heeft de belangrijkste technische gegevens. Schrijf je een aanvraag of bestek, dan staat de tekst klaar op de pagina voor <a href="/installateur/#bestek">installateurs en inkoop</a>. Twijfelt iemand tussen dit en airco, stuur dan de pagina <a href="/airco-of-ventilator/">airco of ventilator</a> mee.</p>'),
        ('Begin klein', '<p>Wil je eerst weten hoe het klinkt en voelt? Kies één locatie en één ruimte als proef. Op 1 meter afstand is ongeveer 40 dB(A) gemeten op de laagste stand en ongeveer 50 dB(A) op de hoogste. In een lokaal met kinderen valt dat anders op dan in een stille spreekkamer, dus zelf luisteren zegt meer dan een getal.</p>')]) + faq_block(PROJECT_FAQ) + '</main>\n' + footer() + rekenscript() + '</body>\n</html>\n'
    return h + body


ZORG_FAQ = [
    ("Mag een plafondventilator in een patiëntenkamer of behandelruimte?", "Overleg dat eerst met de afdeling infectiepreventie. Een ventilator verplaatst lucht en in ruimtes met kwetsbare patiënten of open wonden gelden vaak eigen regels. Leg het ook voor wachtkamers en huiskamers voor aan wie bij jullie over infectiepreventie gaat. Kies de plek zo dat de luchtstroom niet van de ene persoon naar de andere gaat. Het <a href='https://www.rivm.nl/hygiene/ventilatie' target='_blank' rel='noopener'>RIVM</a> geeft dat advies ook voor thuis, als er gasten zijn. Volg bij een uitbraak altijd het eigen beleid."),
    ("Is hij stil genoeg voor de nacht?", "Niet voor iedereen. Op de laagste stand is ongeveer 40 dB(A) gemeten op 1 meter afstand. In een stille slaapkamer hoor je dat. We raden hem daarom vooral aan voor ruimtes die overdag worden gebruikt. Wil je hem toch in een slaapkamer, probeer dan eerst één unit."),
    ("Hoe maak je Ceilingflow schoon?", "Haal eerst de stroom eraf. De buitenkant neem je af met een droge of licht vochtige doek, zonder agressief schoonmaakmiddel. Volgens de fabrikant komt het voorpaneel los met vier schroeven op de hoeken en gaat de schoep eraf door de dop te draaien. Hij adviseert om dat elke zes maanden te doen."),
    ("Kan de zorg hem bedienen zonder afstandsbediening?", "Ja, er zit ook een bedieningspaneel op de unit zelf. Dat zit wel op plafondhoogte. In de praktijk is het handiger om de afstandsbediening op een vaste plek te hangen, bijvoorbeeld naast de deur of in het kantoor van de afdeling."),
    ("Kan hij aan een vast plafond?", "Ja, met een opbouwframe in wit of zwart. De kabel loopt dan in het zicht naar een stopcontact. Vraag het frame aan in de projectofferte, dan zetten we de prijs erbij."),
    ("Hoeveel units heeft een huiskamer nodig?", "Voor een huiskamer van 40 m² kom je op 3 units, met 1 unit per 12 m². Zitten bewoners vooral aan één kant, dan kun je met 2 units boven dat deel beginnen."),
]


def zorg():
    waar = [("Wachtkamer", "Mensen zitten er soms een half uur, ook op warme dagen. Eén of twee units boven de stoelen, buiten bereik van kinderen en zonder snoer in de looproute."),
            ("Huiskamer", "Een staande ventilator is een obstakel voor rollators en rolstoelen. In het plafond staat hij niemand in de weg."),
            ("Dagbesteding", "Bij knutselen, koken en bewegen wordt het snel warm. De begeleider zet hem per activiteit een stand hoger of lager."),
            ("Fysioruimte en oefenzaal", "Meer luchtbeweging tijdens het oefenen, zonder ventilator tussen de toestellen. Kies een plek waar geen ballen of stokken het plafond raken."),
            ("Teamkamer en kantoor", "Overdracht, pauze en administratie op een warme dag. Eén unit is genoeg voor een kamer tot ongeveer 16 m²."),
            ("Balie en apotheek", "Wie achter de balie staat, kan niet even weglopen. Kies samen een plek waar je de luchtstroom voelt en papieren blijven liggen.")]
    h = zak_head('Plafondventilator voor zorg en praktijken · Ceilingflow', 'Plafondventilator voor wachtkamers, huiskamers en dagbesteding met een 60x60 systeemplafond. Niets op de vloer, €299 excl. btw. Met aantal en prijs per ruimte.', '/zorg/', 'Zorg', ZORG_FAQ)
    body = nav('/zorg/') + '<main>\n' + kop('Zorg', 'Voor zorginstellingen en praktijken', 'Luchtbeweging in de zorg, niets in de <em>looproute</em>.', 'Ceilingflow vervangt één plaat in het 60×60 systeemplafond. Geen staande ventilator waar een rolstoel langs moet, geen snoer over de vloer en geen verbouwing.',
        '<a class="btn acc" href="/projectofferte/" data-umami-event="naar-projectofferte" data-umami-event-plek="zorg-kop">Offerte aanvragen</a><a class="btn ghost" href="#hoeveel">Aantal en prijs per ruimte</a>', '<p style="margin-top:14px;font-size:.92rem;opacity:.8">€299 excl. btw per unit · staffelprijs vanaf 25 units · btw-factuur op naam van de instelling</p>\n  <img class="hero-img" src="/img/plafond.webp" width="1220" height="400" alt="Twee Ceilingflow plafondventilatoren in een systeemplafond, gezien vanaf de vloer" style="aspect-ratio:122/40;height:auto" fetchpriority="high">') + f'''
<section class="sec2"><div class="wrap">
  <span class="eyebrow rv">Waar hij past</span>
  <h2 class="h2 rv d1" style="margin-top:20px">Zes ruimtes waar je<br>het <em>merkt</em>.</h2>
  <div class="vg">{kaarten(waar)}</div>
</div></section>

{hoeveel('Wachtkamer van 20 m²: 2 units.', 'Reken met 1 unit per 12 m² vloer. De tabel laat per ruimte het aantal en de prijs zien. Rolstoelen, bedden en tafels hoef je niet van de oppervlakte af te trekken.',
         [(12, 'spreekkamer'), (20, 'wachtkamer'), (40, 'huiskamer'), (70, 'dagbesteding of oefenzaal')],
         'Hangt er een vast plafond in plaats van een systeemplafond, dan komt er per unit een opbouwframe bij.', snel=('zorg', 20, 2))}
{eerlijk(['In patiëntenkamers en behandelruimtes eerst overleggen met infectiepreventie. Een ventilator laat de lucht in de ruimte rondgaan en dat is niet overal gewenst. Neem ook wachtkamers en huiskamers mee in dat gesprek.', 'Ceilingflow filtert niet, voert geen buitenlucht aan en verlaagt de temperatuur niet. Hij is ook geen medisch hulpmiddel. Wat bewoners en medewerkers merken is een luchtstroom, die op een warme dag verkoelend aanvoelt. Zonwering, drinken en een aangepast dagritme blijven nodig.'], 'Eerst <em>overleggen</em>, dan ophangen.')}
''' + tekstblok('Plaatsen zonder<br><em>onrust</em> op de afdeling.', [
        ('Eerst kijken, dan bestellen', '<p>Loop met de technische dienst langs de ruimtes. Til per ruimte één plaat op en noteer drie dingen: is het raster 60×60 cm, zit er een stopcontact in de buurt en hoe hoog hangt het plafond. Hoger dan 2,3 meter is nodig, 2,5 tot 2,8 meter is ideaal.</p>'),
        ('Kort werk per ruimte', '<p>Met een stopcontact boven het plafond duurt het ongeveer 5 minuten per unit: groep uit, plaat eruit, unit erin, stekker erin. Er hoeft niet geboord te worden in een systeemplafond. Boven oude plafonds kan stof liggen, dus dek meubels af en plan het op een moment dat de ruimte leeg is.</p>'),
        ('Gewicht', '<p>Een unit weegt 5,5 kg en neemt de plek in van één plafondplaat. Vraag de plafondleverancier of het raster dat draagt of dat er een extra ophangpunt nodig is. De installateur vindt alle gegevens op de pagina met <a href="/installateur/">maten en bestektekst</a>.</p>'),
        ('Afspraken voor het team', '<p>Spreek af wie de stand kiest en waar de afstandsbediening ligt. Niet iedereen houdt van luchtbeweging. Een bewoner die het snel koud heeft, zit liever niet recht onder de unit. Met de laagste stand en een andere stoel is dat meestal opgelost.</p>')]) + offerte('Offerte voor je instelling of praktijk', 'Zorginstelling', '/zorg/') + faq_block(ZORG_FAQ) + '</main>\n' + footer() + '</body>\n</html>\n'
    return h + body


# Bestektekst: één bron voor de pagina, het tekstbestand en het Word-bestand (tools/downloads.py)
BESTEK_KOP = 'Plafondventilator voor systeemplafond 600 x 600 mm'
BESTEK = [
    ("Omschrijving", "Leveren en aanbrengen van een ventilator die de plaats inneemt van één plafondplaat in een systeemplafond met rastermaat 600 x 600 mm, zonder luchtkanaal."),
    ("Functie", "De lucht in de ruimte laten circuleren. Het toestel voert geen buitenlucht toe, filtert niet en verlaagt de luchttemperatuur niet."),
    ("Luchtverplaatsing", "130 m³/min op de hoogste stand (opgave fabrikant bij 60 Hz)."),
    ("Opgenomen vermogen", "27 W op de laagste tot 41 W op de hoogste stand (opgave fabrikant bij 60 Hz)."),
    ("Voeding", "220 tot 230 V, aansluitkabel met stekker op een wandcontactdoos boven het plafond."),
    ("Geluidsdrukniveau", "Ongeveer 40 dB(A) op de laagste, 48 dB(A) op de middelste en 50 dB(A) op de hoogste stand, gemeten op 1 m afstand door een onafhankelijk testlaboratorium (ISO 7779)."),
    ("Regeling", "Drie standen en ronddraaiende luchtstroom, met infrarood afstandsbediening (bijgeleverd)."),
    ("Afmeting en gewicht", "Hoogte toestel 166 mm, gewicht 5,5 kg. De rand ligt in het rooster, het toestel steekt onder het plafond uit."),
    ("Kast", "ABS, kleur wit of zwart."),
    ("Montagehoogte", "Hoger dan 2,3 m boven de afgewerkte vloer."),
    ("Aantal", "Eén toestel per 12 m² bij een plafondhoogte van 2,5 tot 2,8 m (advies fabrikant)."),
    ("Uitvoering", "Plafondplaat verwijderen, draagkracht van het plafond controleren en zo nodig extra ophangen volgens voorschrift van de plafondleverancier, toestel plaatsen, aansluiten en testen."),
    ("Merk", "Ceilingflow of gelijkwaardig. Artikelnummer 24-0009 (wit) of 24-0008 (zwart)."),
    ("Verrekening", "Per stuk."),
]


def bestek_txt():
    return BESTEK_KOP + '\n\n' + '\n'.join(f'{a}: {b}' for a, b in BESTEK) + '\n'


INST_FAQ = [
    ("Welke stroomvoorziening is er nodig?", "Een stopcontact boven het plafond, 220 tot 230 V. De unit heeft een kabel met stekker en gebruikt volgens de fabrikant 41 W op de hoogste stand (bij 60 Hz). Vier units in één lokaal vragen samen dus 164 W."),
    ("Hoe zwaar wordt het plafond belast?", "Eén unit weegt 5,5 kg en hangt op de plek van één plaat van 0,36 m². Dat komt neer op ruim 15 kg per m² in dat ene rastervak. Of het raster dat draagt, verschilt per plafondsysteem. Vraag het na bij de leverancier en hang de unit zo nodig extra op."),
    ("Hoeveel ruimte is er boven het plafond nodig?", "De unit is in totaal 166 mm hoog en steekt voor een deel onder het plafond uit. Houd ook ruimte vrij voor de kabel en stekker en om de unit in het raster te kantelen. Stuur ons bij weinig hoogte de maat, dan kijken we mee. Plaats bij twijfel eerst één unit."),
    ("Past hij in een raster van 60×120 cm?", "Dat kan vaak. Je zaagt de plaat van 60×120 cm doormidden, de unit komt op de plek van de ene helft. Hij steunt dan aan drie kanten op het raster in plaats van vier. Laat de plafondleverancier bevestigen dat het raster dat draagt en hang de unit zo nodig extra op."),
    ("Past hij in een raster van 62,5×62,5 cm?", "Niet zonder aanpassing. Ceilingflow is gemaakt voor een raster van 60×60 cm. Heb je een andere rastermaat, overleg dan eerst met ons en stuur een foto en de maat van één plaat mee."),
    ("Mag ik het merk in een bestek noemen?", "Bij openbare inkoop hoort achter een merknaam altijd \"of gelijkwaardig\". Dat staat al in de tekst op deze pagina."),
    ("Kunnen jullie documenten leveren voor een aanbesteding?", "Schrijf in je aanvraag welke documenten de opdrachtgever vraagt en voor welke datum. Dan laten we je weten wat we kunnen aanleveren."),
    ("Leveren jullie op het adres van het project?", "Geef per locatie het adres en de gewenste maand door in de projectofferte. In de offerte staan de levering en de verzendkosten per adres."),
]


def installateur():
    dls = ''.join(f'<a href="{u}"{x} data-umami-event="{ev}" data-umami-event-plek="installateur"><b>{a}</b><span>{b}</span></a>' for u, x, ev, a, b in (
        (PRODUCTBLAD, '', 'productblad-download', 'Productblad', 'PDF van één A4: technische gegevens, aantallen en prijs.'),
        ('/downloads/ceilingflow-bestektekst.docx', ' download', 'bestek-download', 'Bestektekst in Word', 'Voor in je bestek of werkomschrijving.'),
        ('/downloads/ceilingflow-bestektekst.txt', ' download', 'bestek-download', 'Bestektekst als platte tekst', 'Voor in je calculatie- of besteksoftware.')))
    maten = '<dl class="specs">' + ''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in (
        ("Raster", "60×60 cm, vervangt één plaat"), ("Hoogte van de unit", "166 mm in totaal"), ("Gewicht", "5,5 kg per unit"), ("Belasting in het rastervak", "Ruim 15 kg per m² (5,5 kg op 0,36 m²)"),
        ("Ophanghoogte", "Hoger dan 2,3 m boven de vloer"), ("Aansluiting", "Kabel met stekker, 220 tot 230 V"), ("Vermogen", "27 W laag, 41 W hoog (opgave fabrikant bij 60 Hz)"), ("Vier units samen", "164 W op de hoogste stand"),
        ("Geluid op 1 meter", "Ongeveer 40, 48 en 50 dB(A)"), ("Omgeving", "Droge binnenruimtes"), ("Artikelnummers", "24-0009 wit, 24-0008 zwart"), ("Opbouwframe vast plafond", "24-0013 wit, 24-0113 zwart"))) + '</dl>'
    h = zak_head('Inbouwventilator systeemplafond 60x60: bestek · Ceilingflow', 'Maten, gewicht, aansluiting en bestektekst van de Ceilingflow inbouwventilator voor het 60x60 systeemplafond. Met productblad en projectofferte.', '/installateur/', 'Installateurs en inkoop', INST_FAQ)
    body = nav('/installateur/') + '<main>\n' + kop('Installateurs en inkoop', 'Voor installateurs, plafondbedrijven en inkoop', 'Inbouwventilator voor het <em>60×60</em> systeemplafond.', 'Maten, gewicht, aansluiting en bestektekst bij elkaar. De bestektekst kopieer je zo in je eigen document.',
        f'<a class="btn acc" href="#bestek">Naar de bestektekst</a><a class="btn ghost" href="{PRODUCTBLAD}" data-umami-event="productblad-download" data-umami-event-plek="installateur-kop">Productblad (PDF)</a>') + f'''
<section class="sec2" style="padding-top:clamp(50px,6vw,80px)"><div class="wrap kost" style="align-items:start">
  <div><h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">Maten en <em>aansluiting</em>.</h2><p class="lead" style="margin-top:18px">De rand ligt in het rooster, de ventilator steekt onder het plafond uit. Er komt geen luchtkanaal en geen buitenunit aan te pas.</p><p class="soft">Het geluid is gemeten door een onafhankelijk testlab. De belasting per m² is een berekening.</p><img src="/img/wit-hoek.webp" alt="Ceilingflow wit, schuin van onderen: de rand en het deel dat onder het plafond uitsteekt" loading="lazy" style="border-radius:28px;margin-top:26px;background:#fff;width:100%;aspect-ratio:16/9;object-fit:cover"></div>
  <div>{maten}<p class="soft" style="margin-top:18px">Mis je een gegeven voor je bestek? <a href="mailto:{MAIL}" style="text-decoration:underline">Mail ons</a> of bel <a href="tel:+31634333809" style="text-decoration:underline;white-space:nowrap">{PHONE}</a>.</p></div>
</div></section>

<section class="sec2" id="bestek" style="padding-top:0;scroll-margin-top:80px"><div class="wrap">
  <h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">Bestektekst, klaar om te <em>kopiëren</em>.</h2>
  <p class="lead" style="margin-top:18px">Vrij te gebruiken in je bestek, werkomschrijving of offerteaanvraag. Vul zelf het aantal en de ruimtes in.</p>
  <div class="bestek"><h3>{BESTEK_KOP}</h3><dl>{''.join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in BESTEK)}</dl></div>
  <textarea id="bestekTekst" hidden aria-hidden="true">{bestek_txt()}</textarea>
  <div class="bk-act"><button class="btn acc" type="button" id="bestekKopie" data-umami-event="bestek-kopie">Kopieer de bestektekst</button><a class="btn ghost" href="/projectofferte/" data-umami-event="naar-projectofferte" data-umami-event-plek="installateur-bestek">Projectofferte aanvragen</a></div>
  <p class="soft" style="margin-top:18px">Wil je Ceilingflow vast in je aanbod opnemen? Lees hoe je <a href="/dealers/" style="text-decoration:underline">dealer wordt</a>.</p>
  <div class="dl">{dls}</div>
</div></section>
''' + tekstblok('Plaatsen in een<br><em>bestaand</em> plafond.', [
        ('Voor je begint', '<p>Controleer het raster, de draagkracht en de vrije hoogte. Kijk waar armaturen, roosters, rookmelders en sprinklers zitten. Houd de luchtstroom weg van rook- en bewegingsmelders en overleg bij een brandmeldinstallatie met de beheerder.</p>'),
        ('In het raster', '<ul><li>Schakel de groep van het stopcontact uit en werk vanaf een stevige trap of rolsteiger.</li><li>Neem de plaat uit en bewaar hem, bijvoorbeeld als reserve.</li><li>Leg de kabel naar het stopcontact boven het plafond.</li><li>Breng de unit in het rastervak en controleer of de rand aan alle kanten draagt.</li><li>Hang de unit extra op als de plafondleverancier dat voorschrijft.</li><li>Zet de stroom erop en test de drie standen en de ronddraaiende luchtstroom met de afstandsbediening.</li></ul>'),
        ('Tijd per unit', '<p>Reken op ongeveer 5 minuten per unit als er een stopcontact boven het plafond zit. Een nieuw stopcontact aanleggen, extra ophanging en het afdekken van de ruimte komen daar bovenop.</p>'),
        ('Vast plafond', '<p>Voor beton, gips of hout is er een opbouwframe. Dat schroef je met bevestiging die bij het plafond past. De kabel loopt dan in het zicht naar een stopcontact.</p>'),
        ('Oplevering', '<p>Geef per unit de afstandsbediening mee aan de gebruiker en wijs aan welke groep de units voedt. Dat laatste is nodig bij het schoonmaken, want daarvoor moet de stroom eraf.</p>')]) + tekstblok('Hoeveel per <em>ruimte?</em>', [
        ('', f'<p>De fabrikant adviseert 1 unit per 12 m² bij een plafond van 2,5 tot 2,8 meter. Voor je calculatie: 20 m² is 2 units, 30 m² is 3, 50 m² is 4 en 70 m² is 6 units. Met de <a href="/rekenhulp/" data-umami-event="naar-rekenhulp" data-umami-event-plek="installateur">rekenhulp</a> zie je ook een voorbeeld van de verdeling in het raster.</p><p>De prijs is €299 excl. btw per unit. Reken je een project door met 25 units of meer, vraag dan een projectofferte aan. Daarin staat de staffelprijs en geef je per adres de gewenste maand op.</p>')]) + faq_block(INST_FAQ) + '</main>\n' + footer() + rekenscript() + '</body>\n</html>\n'
    return h + body


VERG_FAQ = [
    ("Waarom staat er geen vergelijking van het geluid?", "Omdat merken het verschillend meten. De een geeft geluidsdruk op 1 meter, de ander geeft geluidsvermogen of noemt geen afstand. Die getallen kun je niet naast elkaar leggen. Van Ceilingflow kennen we de meting: ongeveer 40, 48 en 50 dB(A) op 1 meter voor de drie standen."),
    ("Is Ceilingflow de goedkoopste?", "Nee. Zoek je de laagste prijs voor één kamer thuis, dan is een ander merk goedkoper. Ceilingflow kost €299 excl. btw. Daarvoor krijg je een unit met stekker en afstandsbediening. We rekenen het aantal per ruimte voor je uit en je hebt één Nederlandse contactpersoon."),
    ("Past elk ventilatorpaneel in mijn plafond?", "Nee. Let op de rastermaat. In Nederland is 60×60 cm gangbaar, in Duitsland kom je veel 62,5×62,5 cm tegen. Kijk ook naar de hoogte die het paneel boven het plafond nodig heeft, het gewicht en de aansluiting: een stekker of een klemblok."),
    ("Is een ventilatorpaneel met led-lamp handiger?", "Alleen als je de verlichting toch wilt vervangen. Bestaande LED-panelen blijven bij Ceilingflow gewoon hangen. Moet een combinatie worden gerepareerd, dan mis je mogelijk tijdelijk ook het licht."),
    ("Wanneer is een staande ventilator genoeg?", "Als je hem maar een paar dagen per jaar in één kleine kamer nodig hebt en er niemand langs hoeft. Voor een vaste plek in een lokaal, wachtkamer of kantoor is het plafond handiger."),
]


def vergelijken():
    es_m3 = 2600 / 60  # 43,3 m³/min
    rijen = [
        ("Prijs incl. btw", "€361,79", "€178,70 in een Duitse webwinkel", "€81,84 in een Spaanse webwinkel"),
        ("Luchtverplaatsing, eigen opgave", "130 m³ per minuut bij 60 Hz", "99 m³ per minuut bij 50 Hz", f"{rond(es_m3)} m³ per minuut (2.600 m³ per uur), zonder vermelding van de frequentie"),
        ("Vermogen", "27 tot 41 W, opgave bij 60 Hz", "39 tot 52 W", "50 tot 60 W"),
        ("Standen", "3 en een ronddraaiende luchtstroom", "3 en een draaiend rooster", "3"),
        ("Gaat vanzelf uit", "Nee", "Ja, na 2, 4 of 6 uur", "Ja, na 2 tot 4 uur"),
    ]
    tabel = naast_tabel(["Eigenschap", "Ceilingflow 60×60", "Ventilatorpaneel A", "Ventilatorpaneel B"], rijen)
    soort = naast_tabel(["Oplossing", "Sterk in", "Let op"], [
        ("Ceilingflow in het systeemplafond", "Vloer vrij, geen snoer in de ruimte, plaatsen zonder verbouwing", "Verlaagt de temperatuur niet en heeft een 60×60 raster en een stopcontact boven het plafond nodig"),
        ("Staande of tafelventilator", "Goedkoop, direct te gebruiken, mee te nemen", "Staat in de loop, snoer over de vloer, blaast vooral één kant op en moet na de zomer weer weg"),
        ("Gewone plafondventilator aan een stang", "Grote, rustige bladen", "Hangt aan de vloer boven het systeemplafond, dus er moet een beugel door het plafond. De bladen draaien vrij in de ruimte, let op de hoogte"),
        ("Airco", "Verlaagt de temperatuur echt", "Buitenunit, leidingen, koudemiddel, installateur en onderhoud nodig"),
        ("Mechanische ventilatie", "Voert buitenlucht aan en voert gebruikte lucht af", "Iets anders dan een ventilator. Ceilingflow vervangt dit niet"),
    ])
    h = zak_head('Plafondventilatoren voor 60x60 systeemplafonds vergeleken', 'Drie ventilatorpanelen voor het 60x60 systeemplafond naast elkaar: prijs, luchtverplaatsing, vermogen en functies. Met bron en datum per product.', '/vergelijken/', 'Vergelijken', VERG_FAQ)
    body = nav('/vergelijken/') + '<main>\n' + kop('Vergelijken', '', 'Drie ventilatorpanelen voor 60×60 <em>vergeleken</em>.', 'Alle drie vervangen ze één plaat in een systeemplafond. Er zijn goedkopere dan die van ons. Hieronder zie je wat je krijgt voor je geld, met de gegevens die de verkopers zelf opgeven.', onder=tabel + f'''<div class="bronnen"><p>Bekeken op {BEKEKEN}. Prijzen inclusief de btw van het land van de webwinkel en zonder verzendkosten. Ze kunnen veranderd zijn. Paneel A: {uit(PANEEL_DE[0], "gegevensblad")} en {uit(PANEEL_DE[1], "prijs")}. Paneel B: {uit(PANEEL_ES, "productpagina")}. </p><p>De luchtopbrengst en het vermogen van Ceilingflow zijn opgaven van de fabrikant bij 60 Hz. Op het Nederlandse net van 50 Hz kan de luchtopbrengst lager uitvallen en het vermogen iets afwijken. De waarden in deze tabel zijn niet volgens één meetmethode bepaald, dus gebruik ze als eerste indruk.</p></div>''') + tekstblok('Wat je aan deze<br>cijfers <em>hebt</em>.', [
        ('Voor één kamer thuis', '<p>Dan is de rekensom kort: paneel B kostte in die webwinkel minder dan een kwart van Ceilingflow. Heb je een kleine ruimte en gebruik je hem een paar weken per jaar, dan is dat een logische keuze.</p>'),
        ('Voor een lokaal of kantoor', '<p>Kijk dan niet alleen naar de prijs per stuk, maar ook naar het aantal stuks dat je nodig hebt. Paneel B geeft een kleinere luchtverplaatsing op dan de andere twee. Vraag daarom bij elk paneel hoeveel stuks de leverancier voor jouw ruimte adviseert. Bij Ceilingflow is dat 1 unit per 12 m², dus 4 units in een lokaal van 50 m². Zo vergelijk je het totaal.</p><p>Let ook op de aansluiting. Paneel A heeft volgens het gegevensblad een korte kabel die je op een klemblok aansluit. Ceilingflow heeft een kabel met stekker.</p>'),
        ('Voor meerdere locaties', '<p>Dan gaat het ook om het werk eromheen. Wie rekent de aantallen per ruimte uit, wie levert op welk adres en wie neemt de telefoon op als er iets is? Bij Ceilingflow is dat één Nederlandse contactpersoon, met een offerte en factuur op naam van je organisatie.</p>'),
        ('Waar een ander paneel beter in is', '<p>Beide andere panelen gaan vanzelf uit na een aantal uren. Dat kan Ceilingflow niet, dus iemand moet hem aan het einde van de dag uitzetten.</p><p>Paneel B is met 3,1 kg lichter dan de 5,5 kg van Ceilingflow en de verkoper geeft 3 jaar garantie. Bij paneel A zit een frame voor een grotere rastermaat. Ceilingflow is alleen voor 60×60 cm gemaakt.</p>')]) + f'''
<section class="sec2" style="padding-top:0"><div class="wrap">
  <h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">En andere <em>oplossingen?</em></h2>
  <p class="lead" style="margin-top:18px">Een ventilatorpaneel is niet voor elke ruimte de beste keuze. Dit zijn de alternatieven, met hun sterke en zwakke kant.</p>
  {soort}
  <p class="soft" style="margin-top:18px;max-width:52em">Twijfel je vooral tussen een ventilator en airco? Dat verschil staat uitgebreid op <a href="/airco-of-ventilator/">airco of ventilator</a>, met de prijzen erbij.</p>
</div></section>
''' + tekstblok('Hier let je op<br>bij het <em>kiezen</em>.', [
        ('Lucht en vermogen samen', '<p>Een hoog vermogen zegt niet dat een ventilator veel lucht verplaatst. Deel de luchtverplaatsing door het aantal watt. Hoe hoger de uitkomst, hoe zuiniger het paneel. Reken wel eerst om: 60 m³ per uur is 1 m³ per minuut. Vraag ook bij welke netfrequentie is gemeten, in Nederland is dat 50 Hz. Voor Ceilingflow hebben we alleen de opgave bij 60 Hz. Daarom rekenen we op deze pagina geen verschil in stroomkosten voor.</p>'),
        ('Rastermaat en gewicht', '<p>Meet één plaat op voordat je bestelt. Vraag na wat het plafond per vak mag dragen. Ceilingflow weegt 5,5 kg, paneel B 3,1 kg.</p>'),
        ('Geluid', '<p>Vraag altijd naar de afstand waarop is gemeten. Zonder afstand zegt een getal in dB weinig. Bestel bij twijfel één stuk en luister zelf in de ruimte waar hij komt.</p>'),
        ('Leverancier', '<p>Controleer of je een btw-factuur krijgt, wie je belt bij een storing en of je over twee jaar hetzelfde model kunt bijbestellen. Vraag dat laatste ook gerust aan ons.</p>')]) + f'<section class="sec2" style="padding-top:0"><div class="wrap"><h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">Reken het uit voor <em>jouw</em> ruimte.</h2>{snelreken("vergelijken", 50, 1)}</div></section>' + faq_block(VERG_FAQ) + '</main>\n' + footer() + '</body>\n</html>\n'
    return h + body


AIRCO_FAQ = [
    ("Kan airco in een systeemplafond?", "Ja, met een cassette-unit. Die neemt de plek in van een of meer plafondplaten en is met leidingen verbonden aan een buitenunit. Een installateur rekent uit hoeveel vermogen de ruimte nodig heeft. Reken op een vanafprijs van €2.650 per cassette, inclusief installatie en excl. btw."),
    ("Wordt het met een plafondventilator echt niet kouder?", "Nee, de thermometer blijft hetzelfde aangeven. Bewegende lucht helpt om zweet te laten verdampen en dat voelt op een warme dag verkoelend aan. Is er niemand in de ruimte, zet hem dan uit."),
    ("Heb ik een vergunning nodig voor een airco?", "Dat hangt af van de plek van de buitenunit en van je gemeente. De gemeente Utrecht vraagt bijvoorbeeld een omgevingsvergunning als de buitenunit meer dan 1 meter boven de grond komt en bij een monument of beschermd stadsgezicht. Kijk altijd bij je eigen gemeente. Voor Ceilingflow is er geen buitenunit, dus die vraag speelt niet."),
    ("Kan ik een ventilator en airco samen gebruiken?", "Ja. De airco verlaagt de temperatuur en de ventilator verdeelt de lucht door de ruimte. Zorg dat de ventilator niet recht op de airco of een sensor blaast."),
    ("Wat kiezen scholen het best?", "Dat verschilt per lokaal. Begin met zonwering, luchten in de vroege ochtend en ventilatoren. Een lokaal dat dan nog te warm blijft, bijvoorbeeld op het zuiden onder een plat dak, is een kandidaat voor airco."),
]


def airco():
    rijen = [
        ("Verlaagt de temperatuur", "Nee, de lucht beweegt en dat voelt verkoelend aan", "Ja"),
        ("Aanschaf voor één lokaal van 50 m²", f"{eur(4 * 299, 0)} excl. btw voor 4 units, zonder plaatsing", "Vanaf €1.800 voor een wandunit of €2.650 voor een cassette, excl. btw met installatie"),
        ("Aanschaf voor vier lokalen", f"{eur(16 * 299, 0)} excl. btw voor 16 units, zonder plaatsing", "Vanaf €4.500 excl. btw met installatie, met 3 of 4 ruimtes op één buitenunit"),
        ("Stroom", "27 tot 41 W per unit", "Hangt af van gebouw en weer. Thuis rekent Milieu Centraal met 80 kWh bij 110 uur voor één kamer"),
        ("Buitenunit", "Geen", "Ja, aan de gevel, op het dak of op de grond"),
        ("Toestemming", "Alleen die van de gebouweigenaar, als je huurt", "Vaak die van eigenaar of VvE, soms ook een omgevingsvergunning"),
        ("Plaatsen", "Ongeveer 5 minuten per unit met een stopcontact boven het plafond", "Door een installateur, met leidingen door plafond en gevel"),
        ("Onderhoud", "Stof verwijderen met de stroom eraf", "Regelmatig onderhoud door een vakbedrijf, vaak jaarlijks"),
    ]
    h = zak_head('Airco of ventilator voor een systeemplafond? · Ceilingflow', 'Airco in het systeemplafond of een plafondventilator? Wat ze wel en niet doen, prijzen met bron, vergunning, onderhoud en wanneer je toch voor airco kiest.', '/airco-of-ventilator/', 'Airco of ventilator', AIRCO_FAQ)
    body = nav('/airco-of-ventilator/') + '<main>\n' + kop('Airco of ventilator', '', 'Airco in je systeemplafond of een <em>ventilator?</em>', 'Kort antwoord: moet de temperatuur omlaag, neem dan airco. Wil je dat een warme ruimte prettiger aanvoelt zonder buitenunit en verbouwing, dan is een plafondventilator vaak een goede keuze.',
        '<a class="btn acc" href="/rekenhulp/#airco" data-umami-event="naar-rekenhulp" data-umami-event-plek="airco-kop">Reken de kosten uit</a><a class="btn ghost" href="#toch-airco">Wanneer toch airco?</a>', naast_tabel(["Verschil", "Ceilingflow", "Airco"], rijen) + f'''<div class="bronnen"><p>Prijzen voor airco: vanafprijzen voor scholen van {uit(AIRCO_BRON, "Aircoprofs")}. Stroom: {uit(MC_BRON, "Milieu Centraal")}. Allebei bekeken op {BEKEKEN}. Prijs van Ceilingflow zonder €9,50 verzending per bestelling.</p></div>''') + tekstblok('Wat een ventilator<br><em>niet</em> doet.', [
        ('Hij haalt geen warmte weg', '<p>Airco pompt warmte uit de ruimte naar buiten. Een ventilator doet dat niet. De lucht blijft even warm, maar beweegt. Dat helpt om zweet te laten verdampen, zo legt de ' + uit(F['ggd'], 'GGD') + ' uit. Daardoor voelt dezelfde 27 graden anders.</p>'),
        ('Hij werkt alleen voor mensen', '<p>Een serverruimte, medicijnvoorraad of lege vergaderzaal heeft niets aan een ventilator. Daar gaat het om de temperatuur zelf.</p>'),
        ('Hij ververst de lucht niet', '<p>Dat doet een gewone airco trouwens meestal ook niet. Beide gebruiken de lucht die al in de ruimte is. Voor buitenlucht heb je ramen of mechanische ventilatie nodig.</p>')]) + tekstblok('Wanneer toch<br><em>airco?</em>', [
        ('', '<p>We verkopen geen airco, toch is het soms de betere keuze. Neem hem serieus als een van deze punten geldt.</p><ul><li>De ruimte blijft ook met zonwering en luchten dagenlang erg warm.</li><li>Er moet een vaste temperatuur zijn, voor apparatuur, medicijnen of voedsel.</li><li>Er verblijven mensen die slecht tegen hitte kunnen en niet naar een andere ruimte kunnen.</li><li>Je gaat het plafond en de installaties toch al vernieuwen.</li></ul>'),
        ('Wat er dan bij komt kijken', f'<p>Een buitenunit heeft een plek nodig. In {uit(UTRECHT, "Utrecht")} mag hij zonder vergunning in de tuin staan als hij niet hoger is dan 1 meter en kleiner dan 2 m². Hangt hij hoger, dan is een omgevingsvergunning nodig. Ook mag hij op de grens met de buren niet meer dan 40 dB geluid maken. Andere gemeenten kunnen andere regels hebben.</p><p>Zit je in een gebouw met meer eigenaren of huur je, vraag dan eerst toestemming voor de gevel of het dak. Controleer ook of de stroomaansluiting het aankan. Utrecht waarschuwt dat een zwaardere aansluiting sinds 1 juli 2026 niet meer meteen te krijgen is, omdat het stroomnet vol is.</p>')], 'toch-airco') + tekstblok('Of allebei, <em>verstandig</em> verdeeld.', [
        ('Airco waar het moet, ventilatoren waar het kan', '<p>Een gebouw heeft zelden overal dezelfde warmte. Op het noorden is een ventilator vaak genoeg, onder een plat dak op het zuiden misschien niet. Door alleen de warmste ruimtes van airco te voorzien, houd je het budget en het stroomverbruik in de hand.</p>'),
        ('Rekenvoorbeeld', f'<p>Stel, je hebt acht lokalen van 50 m². Twee daarvan worden echt te warm. Twee cassette-units kosten vanaf €5.300 excl. btw. De andere zes lokalen rust je uit met 2 units boven de leerlingen: 12 units, {eur(12 * 299, 0)} excl. btw. Wil je die zes lokalen helemaal bereiken, dan worden het 24 units en {eur(24 * 299, 0)}.</p>'),
        ('Doe eerst wat gratis is', '<p>Zonwering op tijd omlaag, \'s nachts en vroeg in de ochtend luchten en apparaten uitzetten. Warmte die niet binnenkomt, hoef je ook niet weg te werken. Bij temperaturen boven 25 °C adviseert het ' + uit(F['rivm'], 'RIVM') + ' scholen en kinderopvang om een ventilator te gebruiken.</p>')]) + f'<section class="sec2" style="padding-top:0"><div class="wrap"><h2 class="h2" style="font-size:clamp(34px,4.4vw,60px)">Dit kost het met <em>ventilatoren</em>.</h2>{snelreken("airco", 50, 1)}</div></section>' + faq_block(AIRCO_FAQ) + '</main>\n' + footer() + '</body>\n</html>\n'
    return h + body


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

Luchtverplaatsing, vermogen, rendement, draaiuren en het aantal per ruimte zijn opgaven van de fabrikant. Luchtverplaatsing en vermogen zijn opgegeven bij 60 Hz, op het Nederlandse net van 50 Hz kunnen ze afwijken. Het geluid op 1 meter is gemeten door een onafhankelijk testlab.

## Wat hij wel en niet doet

- Wel: de lucht in de ruimte laten bewegen. Dat voelt op warme dagen verkoelend aan. In het stookseizoen mengt hij op de laagste stand de warme lucht onder het plafond met de rest van de ruimte.
- Niet: buitenlucht aanvoeren, CO2 verlagen, filteren of de luchttemperatuur verlagen. Hij vervangt dus geen ventilatiesysteem en geen airco.
- Geen lamp: bestaande LED-panelen blijven zitten. Uitleg: {URL}/ventilator/#met-lamp

## Luchtreinigers

- H13 HEPA en actieve kool: Groot (42 tot 74 m², €359 incl. btw) en Klein (8 tot 15 m², €132 incl. btw), {URL}/luchtreiniger/

## Bestellen en contact

- Direct bestellen (wit of zwart): {URL}/ventilator/
- Rekenhulp, aantal units en prijs per ruimte: {URL}/rekenhulp/
- Offerte voor meerdere locaties: {URL}/projectofferte/
- Bestektekst, maten en productblad: {URL}/installateur/ en {URL}{PRODUCTBLAD}
- Offerte voor meerdere ruimtes: {URL}/contact/#offerte
- {MAIL} · {PHONE}
- {BEDRIJF_REGEL.replace('&amp;', '&')}

## Dealers

- Voor groothandels, installateurs en plafondbedrijven, dealervoorwaarden op aanvraag: {URL}/dealers/

## English

Ceilingflow is an air circulation fan that takes the place of one tile in a 600 x 600 mm suspended ceiling. It keeps the air in the room moving, does not bring in outdoor air and does not lower the temperature. 27 to 41 W (manufacturer's data at 60 Hz), 5.5 kg, about 40 to 50 dB(A) measured at 1 m, one unit per 12 m² (manufacturer's recommendation). Prices on request. Overview: {URL}/en/ · specification text: {URL}/en/specification/ · become a dealer: {URL}/en/dealers/ · project quote: {URL}/en/quote/

## Français

Ceilingflow est un brasseur d'air qui prend la place d'une dalle dans un faux plafond de 600 x 600 mm. Il met l'air de la pièce en mouvement, n'apporte pas d'air neuf et n'abaisse pas la température. 27 à 41 W (donnée du fabricant à 60 Hz), 5,5 kg, environ 40 à 50 dB(A) mesurés à 1 m, un appareil pour 12 m² (recommandation du fabricant). Prix sur demande. Présentation : {URL}/fr/ · texte CCTP : {URL}/fr/cctp/ · devenir distributeur : {URL}/fr/distributeurs/ · devis : {URL}/fr/devis/

## Pagina's

''' + '\n'.join(regel) + f'''

Sitemap: {URL}/sitemap.xml
'''


def main():
    pages = {'/': index(), '/ventilator/': pdp(), '/scholen/': scholen(), '/kinderopvang/': kinderopvang(), '/kantoor/': kantoor(),
             '/winter/': winter(), '/luchtreiniger/': luchtreiniger(), '/rekenhulp/': rekenhulp(), '/projectofferte/': projectofferte(), '/zorg/': zorg(),
             '/installateur/': installateur(), '/vergelijken/': vergelijken(), '/airco-of-ventilator/': airco(), '/contact/': contact(), '/privacy/': privacy()}
    vertaald, stil = intl.paginas(sys.modules[__name__])
    pages.update(vertaald)
    for p, html_ in {**pages, **stil}.items():
        d = ROOT / p.strip('/') if p != '/' else ROOT
        d.mkdir(parents=True, exist_ok=True)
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
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nDisallow: /bedankt/\nDisallow: /en/thank-you/\nDisallow: /fr/merci/\n\nSitemap: {URL}/sitemap.xml\n')
    (ROOT / 'CNAME').write_text('ceilingflow.nl\n')
    (ROOT / 'llms.txt').write_text(llms(pages))
    sys.path.insert(0, str(ROOT / 'tools'))
    import claims
    if claims.controleer(ROOT):
        sys.exit('claims.py keurt de bouw af: niet live zetten')
    print('klaar')


if __name__ == '__main__':
    main()
