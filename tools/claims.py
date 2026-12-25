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


def zichtbaar(t):
    """Tekst plus titels, beschrijvingen, alt-teksten en JSON-LD, zonder css, scripts en webadressen."""
    ld = ' '.join(re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', t))
    attr = ' '.join(re.findall(r'(?:content|alt|placeholder|aria-label|title|value)="([^"]*)"', t))
    kaal = re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', t)
    kaal = re.sub(r'<[^>]+>', ' ', kaal)
    return re.sub(r'\s+', ' ', re.sub(r'https?://\S+', ' ', html.unescape(' '.join((kaal, attr, ld)))))


def controleer(root):
    fouten = []
    paginas = sorted(p for p in root.rglob('*.html') if '.git' not in p.parts)
    for p in paginas + [root / 'llms.txt', root / 'assets' / 'shop.js', root / 'assets' / 'rekenhulp.js', root / 'downloads' / 'ceilingflow-bestektekst.txt']:
        ruw = p.read_text()
        t = zichtbaar(ruw) if p.suffix == '.html' else re.sub(r'https?://\S+', ' ', ruw)
        naam = str(p.relative_to(root))
        for patroon, uitleg in VERBODEN:
            for m in re.finditer(patroon, t):
                fouten.append(f'{naam}: "{t[max(0, m.start() - 35):m.end() + 35]}" ({uitleg})')
        for m in re.finditer(r'\b(35|47) dB\(A\)', t):  # de opgave zonder meetafstand mag alleen als opgave van de fabrikant
            if 'fabrikant' not in t[max(0, m.start() - 75):m.start()]:
                fouten.append(f'{naam}: "{t[max(0, m.start() - 35):m.end() + 20]}" (gebruik de labmeting: 40 en 50 dB(A) op 1 meter)')
        for m in re.finditer(r'CO2', t):
            if not re.search(r'\b(niet|geen|nodig)\b', t[max(0, m.start() - 90):m.end() + 60], re.I) and '?' not in t[m.start():m.end() + 8]:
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
    for f in fouten:
        print('FOUT', f)
    print(f'claims.py: {len(paginas)} pagina\'s gekeurd, {len(fouten)} fouten')
    return len(fouten)


if __name__ == '__main__':
    sys.exit(1 if controleer(pathlib.Path(__file__).resolve().parent.parent) else 0)
