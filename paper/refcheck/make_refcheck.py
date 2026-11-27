"""Write REFCHECK.md: verification record for every entry of ../refs.bib."""
import json, re
A = {d['id'].split('v')[0]: d for d in json.load(open('arxiv_meta.json'))}
C = json.load(open('crossref_meta.json'))
bib = open('../refs.bib').read()
keys = re.findall(r'@\w+\{(\w+),', bib)
tex = open('../main.tex').read()
VR = open('verify_report.md').read()
cited = set(k.strip() for grp in re.findall(r'\\cite\{([^}]*)\}', tex) for k in grp.split(','))
gen = ''.join(open(f'../generated/{f}').read() for f in ('tab_profiles.tex',))
cited |= set(k.strip() for grp in re.findall(r'\\cite\{([^}]*)\}', gen) for k in grp.split(','))
# read status from LITERATURE.md (project notes) and what the paper uses each source for
USE = {
 'endres2016': ('arXiv HTML v1 main text verbatim + part of supplement (LITERATURE A1)', 'context: 1D parallel AOD sweep; P model'),
 'barredo2016': ('full text + supplement (A2)', 'obstacle rule; ~0.3 ms ramps, ~10 nm/us, tau ~10 s, transfer 0.993 (all verbatim) -> Barredo time setting / profile'),
 'lee2017': ('full text (A3)', 'Hungarian matching for rearrangement'),
 'schymik2020': ('~75% verbatim, end from summary (A4)', 'single-tweezer comparison; Schymik-like profile uses ~50 us per 5 um, tau ~20 s, 0.98-0.99 (read part)'),
 'wang2023': ('verbatim through Sec. III and Table I (A5); scaling fits NOT used', 'Tetris two-phase algorithm; P model'),
 'tian2023': ('full body verbatim (A6)', 'PSCA; P model; 60 us ramps / 130 um/ms quoted in DECISION_LOG P-3'),
 'zhu2022': ('full text (A7)', 'PCA, related work'),
 'harle2026': ('arXiv v1 main text + supplement VI.1-VI.3 verbatim (A8); published Quantum version not read', 'atommovr framework; algorithms run from source'),
 'atommovr_code': ('source code run (external/atommovr, commit cca2553, v0.2.0 per pyproject.toml)', 'software used as baseline'),
 'manetsch2025': ('partial: main text to Fig. 6, SI I, II.1-II.2, III.2 (A9)', '6100-site array, Tetris adapted; 99.81% one-way transfer (read section)'),
 'pichard2024': ('full text (A10)', '2000-site array, context'),
 'winklmann2025': ('full text (A11)', 'HiPARS, related work'),
 'aoyama2026': ('verbatim Secs. 1-5.1 (A12)', 'unit-step shuttle baseline after this paper'),
 'decataldo2026': ('pp. 1-6 of the PDF (A13); metadata from the CEUR-WS Vol-4269 index page', 'AOD-Cover NP-completeness'),
 'tan2024': ('full text v2 (A14)', 'row-packing heuristic; exact BMF'),
 'tan2025enola': ('Secs. 1-5 verbatim (LITERATURE G)', 'AOD packing in compilers, related work'),
 'bluvstein2024': ('Methods on transport verbatim (A16)', 'P model / rows and columns never cross'),
 'bluvstein2022': ('partial (J)', 'not cited in the final text unless listed below'),
 'sheng2021': ('full main text (F2)', 'HCA: routing through empty traps, relay generalises its obstacle clearing'),
 'tao2022': ('full main text (F3)', 'HCOA, related work'),
 'savola2025': ('full HTML, figures unread (F1)', 'ATLAS, related work'),
 'lim2026': ('full main text; appendix A from summary, not used (D1 + addendum)', 'p_move 99.05%, tau ~2000 s (cryogenic profile)'),
 'sturm2026': ('partial to mid Sec. III.2 + verbatim HTML re-check of Secs. II.1, III.1 (D2 addendum)', '478 us / 128 us single-pitch, 180 us ramps, a 5.45e3 um/ms^2, v 81.8 um/ms, tau 10 s, <=50 tweezers, >=99.3% -> Darmstadt setting / profile'),
 'chiu2025': ('main text full; Methods from summary (D3) -- the [S] 700 us/row number is NOT used', 'continuous operation, context only'),
 'norcia2024': ('main text (D6)', 'continuous/iterative assembly, context only'),
 'gyger2024': ('full main text (D4)', 'continuous operation, context only'),
 'hwang2025': ('partial, main results verbatim (H)', 'not cited in final text unless listed below'),
 'pagano2024': ('full (H)', 'not cited in final text unless listed below'),
 'knottnerus2025': ('read essentially in full (A15)', 'not cited in final text unless listed below'),
 'lu2026': ('partial (J)', 'not cited in final text unless listed below'),
 'browaeys2020': ('metadata verified; cited for general context only, no numbers taken', 'review, context'),
 'kaufman2021': ('metadata verified (Crossref); cited for general context only, no numbers taken', 'review, context'),
 'miettinen2020': ('abstract only (B)', 'BMF relation (no numbers)'),
 'peyre2019': ('abstract + ToC + first part (B)', 'not cited in final text unless listed below'),
 'kuhn1955': ('standard reference (Crossref verified)', 'Hungarian method'),
 'dijkstra1959': ('standard reference (Crossref verified)', 'shortest paths in relay routing'),
 'hart1968': ('standard reference (Crossref verified)', 'A* search in relay repair'),
 'russell1991': ('standard reference (Crossref verified)', 'value-of-computation idea'),
 'wilcoxon1945': ('standard reference (Crossref verified)', 'signed-rank test'),
 'mcnemar1947': ('standard reference (Crossref verified)', 'exact McNemar test'),
 'holm1979': ('standard reference (OpenAlex verified; JSTOR DOI)', 'Holm correction'),
 'burkard2009': ('textbook (Crossref verified)', 'not cited in final text unless listed below'),
 'efron1993': ('textbook; 1993 edition confirmed via OpenAlex record + two book reviews (no DOI for this edition)', 'bootstrap'),
 'lam2015': ('Crossref verified', 'numba'),
}
L = ['# Reference verification record (paper/refs.bib)\n',
     'Every entry was generated by `make_bib.py` from metadata returned by the arXiv API (`arxiv_meta.json`), '
     'Crossref (`crossref_meta.json`), OpenAlex (Holm 1979) or the CEUR-WS volume index (Decataldo 2026), queried on 2026-11-26. '
     'Journal fields come from the DOI record or the arXiv `journal_ref`. "Read status" is what was actually read during the project '
     '(LITERATURE.md); numbers quoted in the paper come only from read sections, never from summary-only ([S]) parts.\n',
     'Rejected during verification: arXiv 2109.10087 (resolved to an unrelated mathematics paper; the intended review, Kaufman & Ni, '
     'was cited via its Crossref-verified DOI instead); a Zilberstein "anytime algorithms" reference (no matching DOI record found; dropped). '
     'Wikipedia sources listed in LITERATURE.md (bipartite dimension, bottleneck assignment, Hopcroft-Karp, Konig, open-shop, Birkhoff) '
     'are not cited; the paper cites original papers or textbooks instead.\n',
     'Entries with a journal DOI use the title and author list of the PUBLISHED version (DOI record), which can differ from the arXiv preprint (8 entries did; fixed 2026-11-26 after the live re-check in verify_report.md). '
     'Efron & Tibshirani is cited as the 1993 Chapman & Hall edition (ISBN 0-412-04231-2; confirmed via OpenAlex and two book reviews); the DOI 10.1201/9780429246593 belongs to a 1994 CRC reissue and was removed.\n',
     '| key | cited in paper | identifier | bib title (first 70 chars) | first author (bib) | live re-check | read status | used for |', '|---|---|---|---|---|---|---|---|']
for k in keys:
    m = re.search(r'@\w+\{' + k + r',(.*?)\n\}', bib, re.S).group(1)
    eid = re.search(r'eprint = \{([^}]*)\}', m); doi = re.search(r'doi = \{([^}]*)\}', m); url = re.search(r'url = \{([^}]*)\}', m)
    ident = ' '.join(x for x in [f'arXiv:{eid.group(1)}' if eid else '', f'doi:{doi.group(1)}' if doi else '', url.group(1) if url else ''] if x)
    t = re.search(r'title = \{(.*)\}', m).group(1); fa = re.search(r'author = \{(.*)\}', m).group(1).split(' and ')[0]
    vr = re.search(r'\| ' + k + r' \| ([^|]*) \| ([^|]*) \|', VR); live = (vr.group(2).strip() + ' (' + vr.group(1).strip() + ')') if vr else '?'
    rs, use = USE.get(k, ('?', '?'))
    L.append(f'| {k} | {"yes" if k in cited else "no"} | {ident} | {t[:70]} | {fa} | {live} | {rs} | {use} |')
unc = sorted(cited - set(keys))
L.append(f'\nCitation keys used in main.tex but missing from refs.bib: {unc or "none"}.')
L.append(f'Entries in refs.bib not cited (BibTeX omits them from the bibliography): {sorted(set(keys) - cited)}.')
open('REFCHECK.md', 'w').write('\n'.join(L) + '\n')
print('\n'.join(L[-2:]))
