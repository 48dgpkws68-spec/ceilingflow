#!/usr/bin/env python3
"""Keurt de gebouwde site: geen beweringen die niet bewezen zijn, geen tegenstrijdige cijfers, altijd bedrijfsgegevens.
Draait vanzelf aan het eind van build.py. Los: python3 tools/claims.py"""
import html, json, pathlib, re, sys

# (patroon, uitleg)
VERBODEN = [
    (r'IP ?44', 'IP44 is niet bewezen'),
    (r'[Tt]imer', 'de afstandsbediening heeft geen timer'),
    (r'Pegasus Depot|direct te bestellen', 'winkelnaam niet nodig, voorraad niet bevestigd'),
    (r'[Oo]nder (de )?35', '35 dB(A) is de laagste stand, dus niet "onder 35"'),
    (r'(<|&lt;) ?35', '35 dB(A) is de laagste stand'),
    (r'[Ff]luisterstil|[Gg]eruisloos', 'niet bewezen'),
    (r'Ventilatie Unit|Ventilatieproblemen|[Vv]entilatie-oplossing|lokalen ventileren|wilt ventileren', 'het is een ventilator, geen ventilatie'),
    (r'[Ff]risse? (lucht|lokaal|kantoor|groepsruimte)|[Vv]erse lucht', 'hij voert geen buitenlucht aan'),
    (r'Duitsland( en[^.]{0,40})? ?€|DE €|24,50|34,50|overig(e)? EU', 'geen verzending buiten NL en BE aanbieden'),
    (r'\bkoelt\b|[Kk]oeling|afkoelen', 'hij verlaagt de temperatuur niet'),
    (r'richting en|snelheid, richting', 'er is geen richtingknop'),
    (r'CF-6060', 'oud artikelnummer'),
    (r'[Bb]orstelloze?|RoHS|CE-gecert', 'niet bewezen voor deze uitvoering'),
    (r'vlak in het rooster|[Nn]aadloos', 'de ventilator steekt onder het plafond uit'),
    (r'[Dd]oorslapen|virus|schimmelvrij', 'gezondheidsclaim'),
    (r'20 m² per unit|595 ?mm|34 tot 37', 'oude waarde'),
    (r'—|–', 'geen gedachtestreepjes'),
    (r', en ', 'nooit een komma voor en'),
    (r'n\.v\.t|n\.b\.|binnenkort|…', 'gat of afgekapte tekst'),
]
KVK = 'KvK 09175519'
# overal waar bezoekers een andere taal lezen: geen prijs, geen mandje en dezelfde grenzen als in het Nederlands
ALLE_TALEN = [
    (r'IP ?44|IP ?20', 'IP-klasse is niet bevestigd voor deze uitvoering'), (r'€|EUR\b|\bTVA incl|shop\.js|data-cart', 'geen prijs of mandje buiten Nederland en België'),
    (r'\b(35|47) dB', 'gebruik de labmeting: 40, 48 en 50 dB(A) op 1 m'), (r'Pegasus|Welly|WL-?9|Taiwan|gnc-systems\.com/en', 'naam hoort niet op de site'), (r'—|–', 'geen gedachtestreepjes'),
    (r'\b(het|een|wij|niet|voor|ruimtes?|plafondventilator|Offerte|Aanvraag|binnen|naar|zijn)\b', 'Nederlands woord'), (r'n\.v\.t|n\.b\.|\bTBD\b|\bN/A\b|…', 'gat of afgekapte tekst'), (r'\{\w+\}', 'plaatshouder niet ingevuld'),
]
PER_TAAL = {
    'en': [(r'\b[Tt]imer|[Ss]ilent|[Nn]oiseless|[Ww]hisper', 'niet bewezen'), (r'\bcools?\b|\bcooling\b', 'hij verlaagt de temperatuur niet'), (r'fresh air', 'hij voert geen buitenlucht aan'), (r'coming soon|in stock', 'niet bevestigd'), (r'virus|mould', 'gezondheidsclaim'), (r'warranty|guarantee', 'garantie is niet bevestigd')],
    'fr': [(r'[Mm]inuterie|[Ss]ilencieu', 'niet bewezen'), (r'rafraîchi|refroidi', 'hij verlaagt de temperatuur niet'), (r"(?<!pas d’)air neuf(?!, il faut)(?! ne )", 'hij voert geen buitenlucht aan'), (r'en stock|bientôt|disponible immédiatement', 'niet bevestigd'), (r'virus|moisissure', 'gezondheidsclaim'), (r'garanti', 'garantie is niet bevestigd'), (r"\w'\w", 'rechte apostrof')],
    'de': [(r'[Zz]eitschaltuhr|\bTimer|[Ll]autlos|geräuschlos|flüsterleise', 'niet bewezen'), (r'\bkühlt|[Kk]ühlung', 'hij verlaagt de temperatuur niet'), (r'Frischluft', 'hij voert geen buitenlucht aan'), (r'auf Lager|demnächst|sofort lieferbar', 'niet bevestigd'), (r'Viren|Schimmel', 'gezondheidsclaim'), (r'Garantie|Gewährleistung', 'garantie is niet bevestigd')],
}


def taal_van(naam):
    eerste = naam.split('/')[0]
    return eerste if eerste in PER_TAAL else 'nl'


def regels_voor(taal):
    return VERBODEN if taal == 'nl' else ALLE_TALEN + PER_TAAL[taal]


def controleer_hreflang(root, paginas):
    """Elke verwijzing naar een andere taal moet bestaan, naar zichzelf wijzen en terugkomen."""
    fouten, sets = [], {}
    for p in paginas:
        ruw = p.read_text(); canon = re.search(r'rel="canonical" href="([^"]+)"', ruw).group(1)
        alt = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', ruw))
        taal = re.search(r'<html lang="(\w+)"', ruw).group(1)
        if alt:
            sets[canon] = (taal, alt, str(p.relative_to(root)))
        elif taal != 'nl' and 'noindex' not in ruw:
            fouten.append(f'{p.relative_to(root)}: geen hreflang')
    for canon, (taal, alt, naam) in sets.items():
        if alt.get(taal) != canon:
            fouten.append(f'{naam}: hreflang {taal} wijst niet naar de pagina zelf')
        for t, u in alt.items():
            if t == 'x-default':
                if u != alt.get('en'):
                    fouten.append(f'{naam}: x-default is niet de Engelse pagina')
            elif u not in sets or sets[u][1] != alt or sets[u][0] != t:
                fouten.append(f'{naam}: hreflang {t} naar {u} komt niet terug')
    return fouten, len(sets)


def zichtbaar(t):
    """Tekst plus titels, beschrijvingen, alt-teksten en JSON-LD, zonder css, scripts en webadressen."""
    ld = ' '.join(re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', t))
    attr = ' '.join(re.findall(r'(?:content|alt|placeholder|aria-label|title|value)="([^"]*)"' if '<html lang="nl"' in t else r'(?:content|alt|placeholder|aria-label)="([^"]*)"', t))  # in andere talen zijn de waarden van formuliervelden bewust Nederlands
    kaal = re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', t)
    kaal = re.sub(r'<[^>]+>', ' ', kaal)
    return re.sub(r'\s+', ' ', re.sub(r'https?://\S+', ' ', html.unescape(' '.join((kaal, attr, ld)))))


def controleer(root):
    fouten = []
    paginas = sorted(p for p in root.rglob('*.html') if '.git' not in p.parts)
    for p in paginas + [root / 'assets' / 'form.js', root / 'llms.txt', root / 'assets' / 'shop.js', root / 'assets' / 'rekenhulp.js', root / 'downloads' / 'ceilingflow-bestektekst.txt']:
        ruw = p.read_text()
        t = zichtbaar(ruw) if p.suffix == '.html' else re.sub(r'https?://\S+', ' ', ruw)
        naam = str(p.relative_to(root))
        taal = taal_van(naam)
        if taal == 'fr':
            body = re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>', '', p.read_text(), flags=re.S)
            for m in re.finditer(r'[^\u00a0](?=[?!;](\s|$))', re.sub(r'&\w+;', '\u00a0', body)):
                fouten.append(f'{naam}: vaste spatie voor leesteken ontbreekt bij "{body[max(0, m.start() - 30):m.end() + 5]}"')
        if taal != 'nl':
            t = re.sub(r'KvK \d+|Kazemat 7|\S+@\S+', lambda m: m.group(0) if m.group(0).startswith('KvK') else ' ', t).replace('Autoriteit Persoonsgegevens', ' ')
        for patroon, uitleg in regels_voor(taal):
            for m in re.finditer(patroon, t):
                fouten.append(f'{naam}: "{t[max(0, m.start() - 35):m.end() + 35]}" ({uitleg})')
        for m in re.finditer(r'\b(35|47) dB\(A\)', t if taal == 'nl' else ''):  # de opgave zonder meetafstand mag alleen als opgave van de fabrikant
            if 'fabrikant' not in t[max(0, m.start() - 75):m.start()]:
                fouten.append(f'{naam}: "{t[max(0, m.start() - 35):m.end() + 20]}" (gebruik de labmeting: 40 en 50 dB(A) op 1 meter)')
        for m in re.finditer(r'CO[2₂]', t):
            if not re.search(r'\b(niet|geen|nodig|not|pas|nicht|verringert)\b', t[max(0, m.start() - 90):m.end() + 60], re.I) and '?' not in t[m.start():m.end() + 8]:
                fouten.append(f'{naam}: CO2 zonder ontkenning: "{t[max(0, m.start() - 60):m.end() + 40]}"')
        if p.suffix != '.html':
            continue
        if KVK not in t:
            fouten.append(f'{naam}: bedrijfsgegevens ontbreken ({KVK})')
        titel = html.unescape(re.search(r'<title>(.*?)</title>', ruw).group(1)); desc = html.unescape(re.search(r'name="description" content="(.*?)"', ruw).group(1))
        if len(titel) > 60 or len(desc) > 160:
            fouten.append(f'{naam}: titel {len(titel)} (max 60) of beschrijving {len(desc)} (max 160) te lang')
        for blok in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', ruw):
            obj = json.loads(blok)
            if isinstance(obj, dict) and obj.get('@type') == 'FAQPage':
                kaal = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', ruw))))
                for v in obj['mainEntity']:
                    for s in (v['name'], v['acceptedAnswer']['text']):
                        if re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))) not in kaal:
                            fouten.append(f'{naam}: FAQ-gegevens wijken af van de zichtbare tekst: "{s[:60]}"')
        # interne links en beelden moeten bestaan
        for u in set(re.findall(r'(?:href|src|poster)="(/[^"#?]*)', ruw)):
            if '${' in u:
                continue
            doel = root / u.strip('/')
            if not (doel.is_file() or (doel / 'index.html').is_file()):
                fouten.append(f'{naam}: verwijst naar {u}, maar dat bestaat niet')
    hf, aantal = controleer_hreflang(root, paginas)
    fouten += hf
    for f in fouten:
        print('FOUT', f)
    print(f'claims.py: {len(paginas)} pagina\'s gekeurd, {aantal} met hreflang, {len(fouten)} fouten')
    return len(fouten)


if __name__ == '__main__':
    sys.exit(1 if controleer(pathlib.Path(__file__).resolve().parent.parent) else 0)
