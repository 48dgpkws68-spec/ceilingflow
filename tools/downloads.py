#!/usr/bin/env python3
"""Maakt de downloads opnieuw uit dezelfde gegevens als de site: productblad (PDF, 1 A4) en bestektekst (.txt en .docx).
Draaien na een wijziging van data/feiten.json, SPECS of BESTEK in build.py: python3 tools/downloads.py
Alleen andere talen: python3 tools/downloads.py en fr"""
import base64, datetime, pathlib, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build as b
import claims
import intl

UIT = ROOT / 'downloads'
UIT.mkdir(exist_ok=True)
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
PRIJSPEIL = 'december 2026'


def word_taal(d, taal):
    """Spellingcontrole van Word in de taal van de tekst, anders staat alles rood onderstreept."""
    from docx.oxml.ns import qn
    code = {'nl': 'nl-NL', 'en': 'en-GB', 'fr': 'fr-FR', 'de': 'de-DE'}[taal]
    langs = d.styles.element.findall('.//' + qn('w:lang'))
    assert langs, 'geen w:lang in de standaardstijl'
    for x in langs:
        x.set(qn('w:val'), code)
    d.core_properties.language = code


def bestek():
    from docx import Document
    from docx.shared import Pt, Cm
    (UIT / 'ceilingflow-bestektekst.txt').write_text(b.bestek_txt())
    d = Document()
    nu = datetime.datetime(2026, 12, 25, 9, 0)
    cp = d.core_properties; cp.author = cp.last_modified_by = 'Ceilingflow'; cp.title = b.BESTEK_KOP; cp.comments = ''; cp.created = cp.modified = nu
    s = d.styles['Normal']; s.font.name = 'Arial'; s.font.size = Pt(10.5); s.paragraph_format.space_after = Pt(4)
    d.sections[0].left_margin = d.sections[0].right_margin = Cm(2.2)
    p = d.add_paragraph(); r = p.add_run(b.BESTEK_KOP); r.bold = True; r.font.size = Pt(14)
    t = d.add_table(rows=0, cols=2); t.style = 'Table Grid'; t.autofit = False
    for a, w in b.BESTEK:
        c = t.add_row().cells
        c[0].width, c[1].width = Cm(4.4), Cm(12.2)
        c[0].paragraphs[0].add_run(a).bold = True; c[1].paragraphs[0].add_run(w)
    p = d.add_paragraph(); p.paragraph_format.space_before = Pt(12)
    p.add_run(f'Vragen of een projectofferte: {b.PHONE}, {b.MAIL}, ceilingflow.nl/projectofferte')
    word_taal(d, 'nl')
    d.save(UIT / 'ceilingflow-bestektekst.docx')


def productblad():
    img = lambda n: 'data:image/webp;base64,' + base64.b64encode((ROOT / 'img' / f'{n}.webp').read_bytes()).decode()
    weg = {"Geluid, opgave fabrikant", "Aantal per ruimte", "Vast plafond", "Artikelnummer"}
    specs = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in b.SPECS if k not in weg).replace('Geluid, gemeten op 1 m', 'Geluid op 1 meter')
    aantal = ''.join(f'<tr><td>{m} m²</td><td>{b.units(m)[0]}</td><td>{b.units(m)[1]}</td></tr>' for m in (12, 20, 30, 50, 70, 100))
    html = f'''<!doctype html><html lang="nl"><head><meta charset="utf-8"><title>Productblad Ceilingflow plafondventilator 60x60</title>{b.FONTS}<style>
@page{{size:A4;margin:0}}*{{box-sizing:border-box;margin:0;padding:0}}body{{width:210mm;height:297mm;font:400 9.2pt/1.36 'Inter Tight',Arial,sans-serif;color:#0d0f10;-webkit-print-color-adjust:exact;print-color-adjust:exact;position:relative;overflow:hidden}}
.top{{background:#0d0f10;color:#eef0ee;padding:8mm 14mm 7mm;display:flex;justify-content:space-between;align-items:flex-end}}.logo{{display:flex;align-items:center;gap:3mm;font-size:17pt;font-weight:700;letter-spacing:-.04em}}.logo svg{{width:9mm;height:9mm}}.logo i{{font-style:normal;color:#ff5a1f}}.top p{{font-size:9pt;opacity:.75}}
.kop{{display:grid;grid-template-columns:1fr 74mm;gap:8mm;padding:6mm 14mm 0;align-items:center}}h1{{font-size:27pt;line-height:1;letter-spacing:-.045em;font-weight:600}}.kop p{{margin-top:4mm;font-size:10.4pt;color:#444b4e}}.kop img{{width:74mm;height:46mm;object-fit:cover}}
.vier{{display:grid;grid-template-columns:repeat(4,1fr);margin:4.5mm 14mm 0;border:solid #cfd4d0;border-width:.3mm 0}}.vier div{{padding:3.4mm 3mm 3.4mm 0}}.vier div+div{{padding-left:4mm;border-left:.3mm solid #cfd4d0}}.vier b{{display:block;font-size:16pt;letter-spacing:-.04em;line-height:1.05}}.vier span{{font-size:8.6pt;color:#5d6366}}
.twee{{display:grid;grid-template-columns:1.42fr 1fr;gap:9mm;padding:6mm 14mm 0}}h2{{font-size:12.5pt;letter-spacing:-.025em;margin-bottom:2mm}}table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;vertical-align:top;padding:1.12mm 0;border-top:.2mm solid #dfe3e0}}th{{font-weight:400;color:#5d6366;width:36%;padding-right:3mm}}td{{font-weight:600}}
.aantal td+td,.aantal th+th{{text-align:right}}.aantal td{{font-weight:600}}.aantal th{{width:auto;font-size:8.4pt;border-top:0}}.blok{{margin-top:5mm}}.blok p{{color:#444b4e}}.noot{{font-size:8.2pt;color:#5d6366;margin-top:2mm}}
.voet{{position:absolute;left:0;right:0;bottom:0;background:#ff5a1f;color:#fff;padding:5mm 14mm 5.4mm;display:flex;justify-content:space-between;gap:8mm;font-size:8.8pt;line-height:1.45}}.voet b{{font-size:11pt}}.voet div+div{{text-align:right}}
</style></head><body>
<div class="top"><div class="logo">{b.LOGO}<span>Ceiling<i>flow</i></span></div><p>Productblad · {PRIJSPEIL}</p></div>
<div class="kop"><div><h1>Plafondventilator voor het 60×60 systeemplafond</h1><p>Vervangt één plafondplaat en laat de lucht in de ruimte bewegen. De vloer blijft vrij en er is geen luchtkanaal of buitenunit nodig.</p></div><img src="{img('wit-hoek')}" alt=""></div>
<div class="vier"><div><b>130 m³</b><span>lucht per minuut, hoogste stand</span></div><div><b>27 tot 41 W</b><span>laagste en hoogste stand</span></div><div><b>5,5 kg</b><span>gewicht per unit</span></div><div><b>€299</b><span>excl. btw per unit, prijspeil {PRIJSPEIL}</span></div></div>
<div class="twee"><div><h2>Technische gegevens</h2><table>{specs}</table><p class="noot">Luchtverplaatsing, vermogen, rendement en draaiuren zijn opgaven van de fabrikant. Op het Nederlandse net van 50 Hz kunnen luchtverplaatsing en vermogen afwijken. Het geluid is op 1 meter afstand gemeten door een onafhankelijk testlab. De fabrikant geeft zelf 35 dB(A) laag en 47 dB(A) hoog op, zonder meetafstand.</p></div>
<div><h2>Aantal per ruimte</h2><table class="aantal"><tr><th>Ruimte</th><th>Hele ruimte</th><th>De helft ervan</th></tr>{aantal}</table><p class="noot">Fabrikantadvies: 1 unit per 12 m² bij een plafond van 2,5 tot 2,8 meter. Afgerond op hele units.</p>
<div class="blok"><h2>Bestellen</h2><table><tr><th>24-0009</th><td>Ceilingflow wit</td></tr><tr><th>24-0008</th><td>Ceilingflow zwart</td></tr><tr><th>24-0013</th><td>Opbouwframe wit</td></tr><tr><th>24-0113</th><td>Opbouwframe zwart</td></tr></table><p class="noot">Afstandsbediening inbegrepen. Het opbouwframe is voor een vast plafond. Vanaf 25 units een staffelprijs in de offerte.</p></div>
<div class="blok"><h2>Goed om te weten</h2><p>Ceilingflow voert geen buitenlucht aan, filtert niet en verlaagt de luchttemperatuur niet. Vraag de plafondleverancier of extra ophanging nodig is.</p></div></div></div>
<div class="voet"><div><b>ceilingflow.nl</b><br>{b.PHONE} · {b.MAIL}</div><div>Ceilingflow is een merk van G&amp;C Systems B.V.<br>Kazemat 7, 3905 NR Veenendaal · KvK 09175519</div></div>
</body></html>'''
    fout = [u for pat, u in claims.VERBODEN if claims.re.search(pat, claims.zichtbaar(html))]
    if fout:
        sys.exit(f'productblad afgekeurd: {fout}')
    with tempfile.TemporaryDirectory() as t:
        bron = pathlib.Path(t) / 'blad.html'; bron.write_text(html)
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', f'--user-data-dir={t}/profiel', '--no-pdf-header-footer', '--virtual-time-budget=8000', f'--print-to-pdf={UIT / "ceilingflow-productblad.pdf"}', bron.as_uri()], check=True, capture_output=True, timeout=90)


def bestek_taal(T, uit=UIT):
    """Specificatietekst in een andere taal, .txt en .docx."""
    from docx import Document
    from docx.shared import Pt, Cm
    s, naam = T['spectekst'], intl.FILES[T['taal']]['tekst']
    (uit / f'{naam}.txt').write_text(intl.spectekst(T))
    d = Document()
    nu = datetime.datetime(2026, 12, 25, 9, 0)
    cp = d.core_properties; cp.author = cp.last_modified_by = 'Ceilingflow'; cp.title = s['kop']; cp.comments = ''; cp.created = cp.modified = nu
    st = d.styles['Normal']; st.font.name = 'Arial'; st.font.size = Pt(10.5); st.paragraph_format.space_after = Pt(4)
    d.sections[0].page_width, d.sections[0].page_height = Cm(21), Cm(29.7)
    d.sections[0].left_margin = d.sections[0].right_margin = Cm(2.2)
    r = d.add_paragraph().add_run(s['kop']); r.bold = True; r.font.size = Pt(14)
    t = d.add_table(rows=0, cols=2); t.style = 'Table Grid'; t.autofit = False
    for a, w in s['regels']:
        c = t.add_row().cells
        c[0].width, c[1].width = Cm(4.8), Cm(11.8)
        c[0].paragraphs[0].add_run(a).bold = True; c[1].paragraphs[0].add_run(w)
    p = d.add_paragraph(); p.paragraph_format.space_before = Pt(12)
    p.add_run(f"{T['bladtekst']['vraag']}{T['dubbel']}{b.PHONE}, {b.MAIL}, {T['bladtekst']['pad']}")
    word_taal(d, T['taal'])
    d.save(uit / f'{naam}.docx')


def productblad_taal(T, uit=UIT):
    """Productblad in een andere taal, zelfde opmaak als het Nederlandse, zonder prijs."""
    x, taal, bd = T['bladtekst'], T['taal'], b.BEDRIJF
    bron_nl = pathlib.Path(__file__).read_text()
    css = bron_nl.split('<style>\n@page', 1)[1].split('</style>', 1)[0].replace('{{', '{').replace('}}', '}')
    img = 'data:image/webp;base64,' + base64.b64encode((ROOT / 'img' / 'wit-hoek.webp').read_bytes()).decode()
    weg = {T['specs'][i][0] for i in (11, 13, 14)}  # aantal, artikelnummers en frame staan in de rechterkolom
    specs = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in T['specs'] if k not in weg)
    aantal = ''.join(f'<tr><td>{m} m²</td><td>{b.units(m)[0]}</td><td>{b.units(m)[1]}</td></tr>' for m in (12, 20, 30, 50, 70, 100))
    html = f'''<!doctype html><html lang="{taal}"><head><meta charset="utf-8"><title>{x['soort']} Ceilingflow</title>{b.FONTS}<style>
@page{css}</style></head><body>
<div class="top"><div class="logo">{b.LOGO}<span>Ceiling<i>flow</i></span></div><p>{x['soort']} · {x['datum']}</p></div>
<div class="kop"><div><h1>{x['h1']}</h1><p>{x['p']}</p></div><img src="{img}" alt=""></div>
<div class="vier">{''.join(f"<div><b>{a}</b><span>{c}</span></div>" for a, c in x['cijfers'])}</div>
<div class="twee"><div><h2>{x['data']}</h2><table>{specs}</table><p class="noot">{T['specnoot']}</p></div>
<div><h2>{x['aantal']}</h2><table class="aantal"><tr>{''.join(f"<th>{k}</th>" for k in x['aantalkop'])}</tr>{aantal}</table><p class="noot">{x['aantalnoot']}</p>
<div class="blok"><h2>{x['bestel']}</h2><table>{''.join(f"<tr><th>{a}</th><td>{c}</td></tr>" for a, c in x['artikelen'])}</table><p class="noot">{x['bestelnoot']}</p></div>
<div class="blok"><h2>{x['goed']}</h2><p>{x['goedp']}</p></div></div></div>
<div class="voet"><div style="white-space:nowrap"><b>{x['pad']}</b><br>{b.PHONE} · {b.MAIL}</div><div>{T['voet']['bedrijf'].format(naam='G&amp;C Systems B.V.', adres=f"{bd['straat']}, {bd['postcode']} {bd['plaats']}", kvk='KvK ' + bd['kvk'], btw=bd['btw']).replace('. ', '.<br>', 2).replace('B.V.<br>', 'B.V. ').replace('B.<br>V', 'B.V')}</div></div>
</body></html>'''
    zicht = claims.re.sub(r'\S+@\S+', ' ', claims.zichtbaar(html))
    fout = [(u, m.group(0)) for pat, u in claims.regels_voor(taal) for m in [claims.re.search(pat, zicht)] if m]
    if fout:
        sys.exit(f'productblad {taal} afgekeurd: {fout}')
    with tempfile.TemporaryDirectory() as t:
        bron = pathlib.Path(t) / 'blad.html'; bron.write_text(html)
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', f'--user-data-dir={t}/profiel', '--no-pdf-header-footer', '--virtual-time-budget=8000', f'--print-to-pdf={uit / intl.FILES[taal]["blad"]}', bron.as_uri()], check=True, capture_output=True, timeout=90)


if __name__ == '__main__':
    talen = sys.argv[1:]
    if not talen:
        bestek(); productblad()
    T = intl.teksten(b)
    for x in talen or ['en', 'fr']:
        bestek_taal(T[x]); productblad_taal(T[x])
    print('klaar:', *(f'{p.name} {p.stat().st_size // 1024} kB' for p in sorted(UIT.iterdir())))
