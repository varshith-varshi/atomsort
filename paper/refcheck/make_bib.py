"""Generate paper/refs.bib from verified API metadata (arxiv_meta.json, crossref_meta.json).
Journal fields come from the DOI records / arXiv journal_ref; nothing typed from memory."""
import json, re
A = {d['id'].split('v')[0]: d for d in json.load(open('arxiv_meta.json'))}
C = json.load(open('crossref_meta.json'))

def tex(s):
    s = ' '.join(s.split())
    rep = {'é': r"{\'e}", 'è': r"{\`e}", 'ü': r'{\"u}', 'ö': r'{\"o}', 'ä': r'{\"a}', 'É': r"{\'E}", 'ç': r'{\c c}', 'ø': r'{\o}',
           'í': r"{\'i}", 'á': r"{\'a}", 'ó': r"{\'o}", 'ñ': r'{\~n}', 'ł': r'{\l}', 'å': r'{\aa}', '®': '', '&amp;amp;': r'\&', '&amp;': r'\&', '&': r'\&'}
    for k, v in rep.items():
        s = s.replace(k, v)
    return s

def authors_arxiv(i):
    return ' and '.join(tex(a.strip()) for a in A[i]['authors'])

def authors_cr(k):
    return ' and '.join(tex(f"{g} {f}".strip()) for g, f in C[k]['authors'])

def title(t):
    t = re.sub(r'\$\^\{171\}\$Yb', r'$^{171}$Yb', t)
    return '{' + tex(t) + '}'

import os, urllib.request, urllib.parse
DOI_CACHE = 'doi_meta.json'
DM = json.load(open(DOI_CACHE)) if os.path.exists(DOI_CACHE) else {}
def doi_meta(doi):
    if doi not in DM:
        m = json.load(urllib.request.urlopen(urllib.request.Request('https://api.crossref.org/works/' + urllib.parse.quote(doi),
                      headers={'User-Agent': 'atomsort-refcheck/1.0'}), timeout=90))['message']
        DM[doi] = dict(title=(m.get('title') or [''])[0], authors=[(a.get('given', ''), a.get('family', a.get('name', ''))) for a in m.get('author', [])])
        json.dump(DM, open(DOI_CACHE, 'w'), indent=1)
    return DM[doi]

E = []
def art(key, arx, journal=None, volume=None, pages=None, year=None, doi=None, cr=None, kind='article', extra=None):
    f = dict(author=(authors_cr(cr) if cr else authors_arxiv(arx)), title=title((C[cr]['title'] if cr else A[arx]['title'])))
    if journal and doi:
        # published version: title and author list from the DOI record (may differ from the arXiv preprint)
        dm = doi_meta(doi)
        f['title'] = title(re.sub(r'<[^>]+>', '', dm['title']))
        if dm['authors']:
            f['author'] = ' and '.join(tex(f"{g} {fam}".strip()) for g, fam in dm['authors'])
    if journal:
        f.update(journal=journal, volume=volume, pages=pages, year=year, doi=doi)
    else:
        kind = 'misc'
        f.update(year=A[arx]['published'][:4], howpublished=f'arXiv:{arx}')
    if arx:
        f.update(eprint=arx, archivePrefix='arXiv')
    if extra:
        f.update(extra)
    E.append((kind, key, {k: v for k, v in f.items() if v is not None}))

# --- rearrangement experiments / algorithms (arXiv IDs verified, journal refs from arXiv/Crossref DOI records)
art('endres2016', '1607.03044', 'Science', '354', '1024--1027', '2016', '10.1126/science.aah3752', extra=dict(title=title(C['endres2016']['title'])))
art('barredo2016', '1607.03042', 'Science', '354', '1021--1023', '2016', '10.1126/science.aah3778')
art('lee2017', '1704.07074', 'Phys. Rev. A', '95', '053424', '2017', '10.1103/PhysRevA.95.053424')
art('schymik2020', '2011.06827', 'Phys. Rev. A', '102', '063107', '2020', '10.1103/PhysRevA.102.063107')
art('wang2023', '2210.10364', 'Phys. Rev. Appl.', '19', '054032', '2023', '10.1103/PhysRevApplied.19.054032')
art('tian2023', '2209.08038', 'Phys. Rev. Appl.', '19', '034048', '2023', '10.1103/PhysRevApplied.19.034048')
art('zhu2022', '2212.03047')
art('harle2026', '2508.02670', 'Quantum', '10', '2177', '2026', '10.22331/q-2026-07-29-2177')
art('manetsch2025', '2403.12021', 'Nature', '647', '60--67', '2025', '10.1038/s41586-025-09641-4')
art('pichard2024', '2405.19503', 'Phys. Rev. Appl.', '22', '024073', '2024', '10.1103/PhysRevApplied.22.024073')
E.append(('inproceedings', 'winklmann2025', dict(author=authors_arxiv('2509.12083'), title=title(A['2509.12083']['title']),
          booktitle='2025 IEEE International Conference on Quantum Computing and Engineering (QCE)', pages='530--539', year='2025',
          doi='10.1109/QCE65121.2025.00065', eprint='2509.12083', archivePrefix='arXiv')))
art('aoyama2026', '2604.05317')
E.append(('inproceedings', 'decataldo2026', dict(author='Francesco Decataldo and Christian Bianchini and Enrico Santi',
          title='{Minimizing AOD Trap Activations for Atom Shuttling in Neutral-Atom Quantum Architectures}',
          booktitle='Proceedings of the Italian Conference on Theoretical Computer Science (ICTCS 2026)', series='CEUR Workshop Proceedings',
          volume='4269', pages='413--423', year='2026', url='https://ceur-ws.org/Vol-4269/paper47.pdf')))
E.append(('inproceedings', 'tan2024', dict(author=authors_cr('tan2024'), title=title(C['tan2024']['title']),
          booktitle='2024 Design, Automation \\& Test in Europe Conference \\& Exhibition (DATE)', pages='1--6', year='2024',
          doi='10.23919/DATE58400.2024.10546763', eprint='2401.13807', archivePrefix='arXiv')))
E.append(('inproceedings', 'tan2025enola', dict(author=authors_cr('tan2025enola'), title=title(C['tan2025enola']['title']),
          booktitle='Proceedings of the 30th Asia and South Pacific Design Automation Conference (ASP-DAC)', pages='921--929', year='2025',
          doi='10.1145/3658617.3697778', eprint='2405.15095', archivePrefix='arXiv')))
art('bluvstein2024', '2312.03982', 'Nature', '626', '58--65', '2024', '10.1038/s41586-023-06927-3')
art('bluvstein2022', '2112.03923', 'Nature', '604', '451--456', '2022', '10.1038/s41586-022-04592-6')
art('sheng2021', '2011.10390', 'Phys. Rev. Res.', '3', '023008', '2021', '10.1103/PhysRevResearch.3.023008')
art('tao2022', '2203.11890', 'Chin. Phys. Lett.', '39', '083701', '2022', '10.1088/0256-307X/39/8/083701', cr='tao2022')
art('savola2025', '2511.16303')
art('lim2026', '2604.07205', 'PRX Quantum', '7', '033032', '2026', '10.1103/45t1-vl5y')
art('sturm2026', '2608.12021')
art('chiu2025', '2506.20660', 'Nature', '646', '1075--1080', '2025', '10.1038/s41586-025-09596-6')
art('norcia2024', '2401.16177')
art('gyger2024', '2402.04994', 'Phys. Rev. Res.', '6', '033104', '2024', '10.1103/PhysRevResearch.6.033104')
art('hwang2025', '2410.22627', 'Optica Quantum', '3', '64', '2025', '10.1364/OPTICAQ.546797')
art('pagano2024', '2402.17831', 'Phys. Rev. Res.', '6', '033282', '2024', '10.1103/PhysRevResearch.6.033282')
art('knottnerus2025', '2501.01391', 'SciPost Phys.', '19', '118', '2025', '10.21468/SciPostPhys.19.4.118')
art('lu2026', '2510.11451', 'Optica Quantum', '4', '241--249', '2026', '10.1364/OPTICAQ.583554')
# --- context reviews
# --- added in v5 (Milestones 0-4); metadata fetched from the arXiv API and Crossref on 2026-11-27
art('lin2025', '2412.14647', 'Phys. Rev. Lett.', '135', '060602', '2025', '10.1103/2ym8-vs82')
art('hoare2026', '2610.21609')
art('engel2026', '2610.27053')
art('elsabeh2023', '2212.05586', 'Phys. Rev. A', '108', '023108', '2023', '10.1103/PhysRevA.108.023108')
art('zhang2026', '2604.08669')
art('dadpour2025', '2504.06528')
art('hu2026', '2607.08687')
art('tu2025', '2403.15582', 'IEEE Trans. Signal Process.', '73', '2368--2382', '2025', '10.1109/TSP.2025.3574958')
art('pause2024', '2310.09191', 'Optica', '11', '222', '2024', '10.1364/OPTICA.513551')
art('browaeys2020', '2002.07413', 'Nat. Phys.', '16', '132--142', '2020', '10.1038/s41567-019-0733-z')
E.append(('article', 'kaufman2021', dict(author='Adam M. Kaufman and Kang-Kuen Ni', title='{Quantum science with optical tweezer arrays of ultracold atoms and molecules}',
          journal='Nat. Phys.', volume='17', pages='1324--1333', year='2021', doi='10.1038/s41567-021-01357-2')))
# --- algorithms / theory / statistics / software (DOIs verified via Crossref or OpenAlex)
art('miettinen2020', '2012.03127')
art('peyre2019', '1803.00567', 'Found. Trends Mach. Learn.', '11', '355--607', '2019', '10.1561/2200000073')
def cr_art(key, k, journal, volume, pages, year):
    E.append(('article', key, dict(author=authors_cr(k), title=title(C[k]['title']), journal=journal, volume=volume, pages=pages, year=year, doi=C[k]['doi'])))
cr_art('kuhn1955', 'kuhn1955', 'Nav. Res. Logist. Q.', '2', '83--97', '1955')
cr_art('dijkstra1959', 'dijkstra1959', 'Numer. Math.', '1', '269--271', '1959')
cr_art('hart1968', 'hart1968', 'IEEE Trans. Syst. Sci. Cybern.', '4', '100--107', '1968')
cr_art('russell1991', 'russell1991', 'Artif. Intell.', '49', '361--395', '1991')
cr_art('wilcoxon1945', 'wilcoxon1945', 'Biometrics Bull.', '1', '80--83', '1945')
cr_art('mcnemar1947', 'mcnemar1947', 'Psychometrika', '12', '153--157', '1947')
E.append(('article', 'holm1979', dict(author='Sture Holm', title='{A Simple Sequentially Rejective Multiple Test Procedure}',
          journal='Scand. J. Stat.', volume='6', pages='65--70', year='1979', doi='10.2307/4615733')))
E.append(('book', 'burkard2009', dict(author=authors_cr('burkard2009'), title='{Assignment Problems}', publisher='Society for Industrial and Applied Mathematics',
          address='Philadelphia', year='2009', doi='10.1137/1.9780898717754')))
E.append(('book', 'efron1993', dict(author='Bradley Efron and R. J. Tibshirani', title='{An Introduction to the Bootstrap}',
          publisher='Chapman and Hall', address='New York', year='1993', isbn='0-412-04231-2')))
E.append(('inproceedings', 'lam2015', dict(author=authors_cr('lam2015'), title='{Numba: A LLVM-based Python JIT compiler}',
          booktitle='Proceedings of the Second Workshop on the LLVM Compiler Infrastructure in HPC', pages='1--6', year='2015', doi='10.1145/2833157.2833162')))
E.append(('misc', 'atommovr_code', dict(author='Nikhil K. Harle and Bo-Yu Chen and Bob Bao and Hannes Bernien', title='{atommovr (software), version 0.2.0}',
          howpublished='\\url{https://github.com/bernienlab/atommovr}, commit cca2553', year='2026')))

with open('../refs.bib', 'w') as f:
    f.write('% Generated by paper/refcheck/make_bib.py from verified metadata (arXiv API, Crossref, OpenAlex, CEUR-WS index).\n')
    f.write('% See paper/refcheck/REFCHECK.md for the verification record of every entry.\n\n')
    for kind, key, fl in E:
        f.write(f'@{kind}{{{key},\n' + ',\n'.join(f'  {k} = {{{v}}}' if not v.startswith('{') else f'  {k} = {{{v[1:-1]}}}' for k, v in fl.items()) + '\n}\n\n')
print(len(E), 'entries')
