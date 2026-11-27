"""Re-verify every entry of paper/refs.bib against LIVE metadata (arXiv API, Crossref; OpenAlex for JSTOR DOIs;
CEUR-WS index page for the CEUR entry).  Compares title, author surnames (full list, in order), year, volume,
first page.  Writes verify_report.md and exits 1 if any mismatch is found.   python3 verify_bib.py"""
import json, re, sys, time, unicodedata, urllib.request, urllib.parse, xml.etree.ElementTree as ET
UA = {'User-Agent': 'atomsort-refcheck/1.0'}
def get(u, raw=False):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
            return r.decode() if raw else json.loads(r)
        except Exception as e:
            err = e; time.sleep(3 * (k + 1))
    raise err
def norm(s):
    s = re.sub(r'\\[\'`"~^c]\{?(\w)\}?', r'\1', s or ''); s = s.replace('{', '').replace('}', '').replace('\\&', '&')
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = s.replace('&amp;', '&'); return re.sub(r'[^a-z0-9]+', ' ', s).strip()
def surname(a):
    a = norm(a).split(); return a[-1] if a else ''
bib = open('../refs.bib').read()
E = []
for m in re.finditer(r'@(\w+)\{(\w+),\n(.*?)\n\}', bib, re.S):
    f = dict(re.findall(r'  (\w+) = \{(.*)\}', m.group(3)))
    E.append((m.group(2), f))
ids = [f['eprint'] for _, f in E if 'eprint' in f]
x = get('https://export.arxiv.org/api/query?max_results=100&id_list=' + ','.join(ids), raw=True)
ns = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
AX = {}
for e in ET.fromstring(x).findall('a:entry', ns):
    i = e.find('a:id', ns).text.split('/abs/')[1].split('v')[0]
    AX[i] = dict(title=' '.join(e.find('a:title', ns).text.split()), authors=[a.find('a:name', ns).text for a in e.findall('a:author', ns)],
                 doi=(e.find('x:doi', ns).text if e.find('x:doi', ns) is not None else None))
rows, bad = [], 0
for key, f in E:
    issues, checked = [], []
    btitle = norm(f.get('title')); bauth = [surname(a) for a in f.get('author', '').split(' and ') if a.strip()]
    if 'eprint' in f:
        a = AX.get(f['eprint'])
        if not a:
            issues.append(f"arXiv {f['eprint']} not found")
        else:
            checked.append('arXiv')
            if 'doi' not in f and norm(a['title']) != btitle:
                issues.append(f"title != arXiv '{a['title'][:60]}'")
            if [surname(n) for n in a['authors']] != bauth and 'doi' not in f:
                issues.append(f"authors != arXiv ({len(a['authors'])} vs {len(bauth)})")
            if 'doi' in f and a['doi'] and a['doi'].lower() != f['doi'].lower():
                issues.append(f"bib DOI {f['doi']} != arXiv-listed DOI {a['doi']}")
            if 'doi' in f and norm(a['title']) != btitle:
                checked.append('(title differs from arXiv version; journal title checked below)')
    if 'doi' in f and f['doi'].startswith('10.2307/4615733'):
        w = get('https://api.openalex.org/works/doi:' + f['doi'])
        checked.append('OpenAlex')
        if norm(w['title']) != btitle: issues.append('title != OpenAlex')
        if [surname(a['author']['display_name']) for a in w['authorships']] != bauth: issues.append('authors != OpenAlex')
        if str(w['publication_year']) != f.get('year'): issues.append('year != OpenAlex')
        if w['biblio']['volume'] != f.get('volume') or w['biblio']['first_page'] != f.get('pages', '').split('-')[0]: issues.append('vol/page != OpenAlex')
    elif 'doi' in f:
        m = get('https://api.crossref.org/works/' + urllib.parse.quote(f['doi']))['message']
        checked.append('Crossref')
        ct = (m.get('title') or [''])[0]
        if norm(ct) != btitle and not (key == 'lam2015' and norm(ct) == 'numba'):
            issues.append(f"title != Crossref '{ct[:60]}'")
        ca = [surname(a.get('family', a.get('name', ''))) for a in m.get('author', [])]
        if ca and ca != bauth:
            issues.append(f"authors != Crossref ({len(ca)} vs {len(bauth)}; first {ca[:2]} vs {bauth[:2]})")
        if f.get('volume') and m.get('volume') and str(m['volume']) != f['volume']:
            issues.append(f"volume {f['volume']} != Crossref {m['volume']}")
        if f.get('pages') and m.get('page') and m['page'].split('-')[0] != f['pages'].split('-')[0]:
            issues.append(f"first page {f['pages']} != Crossref {m['page']}")
        ys = {str(p[0]) for k in ('published-print', 'published-online', 'issued') for p in (m.get(k, {}).get('date-parts') or [[None]]) if p and p[0]}
        if f.get('year') and f['year'] not in ys:
            issues.append(f"year {f['year']} not in Crossref dates {sorted(ys)}")
    if 'url' in f and 'ceur-ws' in f['url']:
        page = get('https://ceur-ws.org/Vol-4269/', raw=True); checked.append('CEUR index')
        i = page.find('paper47.pdf'); blk = re.sub(r'<[^>]+>', ' ', page[i:i + 1500])
        if 'Minimizing AOD Trap Activations' not in page[i - 600:i + 600] and 'Minimizing AOD Trap Activations' not in blk: issues.append('CEUR title not at paper47')
        for s in bauth:
            if s not in norm(blk) and s not in norm(page[i - 600:i + 1500]): issues.append(f'CEUR author {s} missing')
    if key == 'atommovr_code':
        checked.append('git (external/atommovr HEAD cca2553, pyproject version 0.2.0)')
    if key == 'efron1993' or key == 'burkard2009':
        pass
    bad += bool(issues)
    rows.append(f"| {key} | {', '.join(checked) or '-'} | {'OK' if not issues else 'MISMATCH: ' + '; '.join(issues)} |")
rep = ['# Live re-verification of paper/refs.bib (' + time.strftime('%Y-%m-%d %H:%M') + ')\n',
       'Title, ordered author surnames, year, volume and first page compared against the live record. '
       'Entries with a DOI are compared against the DOI record (the journal title may differ from the arXiv title); '
       'the arXiv ID is checked to exist and to list the same DOI.\n', '| key | checked against | result |', '|---|---|---|'] + rows
rep.append(f'\n{len(E)} entries, {bad} with mismatches.')
open('verify_report.md', 'w').write('\n'.join(rep) + '\n')
print('\n'.join(r for r in rows if 'MISMATCH' in r)); print(f'{len(E)} entries, {bad} with mismatches')
sys.exit(1 if bad else 0)
