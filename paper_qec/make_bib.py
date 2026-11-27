"""Build refs_qec.bib from live metadata: arXiv API (authors, title, year) and Crossref (journal, volume, pages) when
the arXiv record lists a DOI. Nothing is typed from memory. Writes bib_meta.json (raw records) and refs_qec.bib."""
import json, re, time, urllib.request, xml.etree.ElementTree as ET
UA = {"User-Agent": "atomsort-refcheck/1.0"}
KEYS = {"perrin2025": "2412.07841", "baranes2026": "2502.20558", "liu2026": "2603.04156", "ac2026toric": "2606.04079",
        "muniz2025": "2506.09936", "chiu2025": "2506.20660", "li2025": "2506.15633", "perrin2026": "2603.24237",
        "kobayashi2025": "2404.12656", "wang2026": "2606.22418", "bluvstein2025": "2506.20661", "sharma2026": "2609.10079",
        "aoyama2026": "2609.38939", "licast2026": "2608.17913", "pecorari2026": "2604.21876", "nishio2026": "2607.29603",
        "dadpour2025": "2504.06528", "murali2026": "2611.17652", "elsabeh2023": "2212.05586", "gidney2021": "2103.02202",
        "higgott2025": "2303.15933", "harle2026": "2508.02670", "hartweg2026": "2607.28149", "chen2026stack": "2605.30765", "mmm2026": "2610.38283", "ellis2026": "2611.26173", "foliated2026": "2611.28219", "neat2026": "2611.19994"}
EXTRA_DOI = {"chiu2025": "10.1038/s41586-025-09596-6",   # verified earlier via Crossref (paper/refcheck)
             "muniz2025": "10.1103/v7ny-fg31"}         # PRX 15, 041040 (APS page, found in Q0 search)
def get(u):
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        except Exception as e:
            err = e; time.sleep(3 * (k + 1))
    raise err
ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
x = get("https://export.arxiv.org/api/query?max_results=50&id_list=" + ",".join(KEYS.values())).decode()
A = {}
for e in ET.fromstring(x).findall("a:entry", ns):
    i = e.find("a:id", ns).text.split("/abs/")[1].split("v")[0]
    dd = e.find("x:doi", ns)
    A[i] = dict(title=" ".join(e.find("a:title", ns).text.split()), authors=[a.find("a:name", ns).text for a in e.findall("a:author", ns)],
                year=e.find("a:published", ns).text[:4], doi=dd.text if dd is not None else None)
def tex(s):
    s = s.replace("&", r"\&").replace("%", r"\%")
    return s
out, meta = [], {}
for key, aid in KEYS.items():
    a = A[aid]
    doi = a["doi"] or EXTRA_DOI.get(key)
    f = dict(author=" and ".join(tex(n) for n in a["authors"]), title="{" + tex(a["title"]) + "}", year=a["year"],
             eprint=aid, archivePrefix="arXiv")
    kind = "misc"
    if doi:
        m = json.loads(get("https://api.crossref.org/works/" + doi))["message"]
        ct = (m.get("container-title") or [""])[0]
        if ct:
            kind = "article"
            f.update(journal=tex(ct), volume=m.get("volume"), pages=m.get("page") or m.get("article-number"),
                     year=str((m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]),
                     doi=doi, title="{" + tex(re.sub(r"<[^>]+>", "", (m.get("title") or [a["title"]])[0])) + "}")
            ca = m.get("author", [])
            if ca:
                f["author"] = " and ".join(tex(f"{c.get('given', '')} {c.get('family', c.get('name', ''))}".strip()) for c in ca)
    else:
        f["howpublished"] = f"arXiv:{aid}"
    meta[key] = f
    out.append(f"@{kind}{{{key},\n" + ",\n".join(f"  {k} = {{{v}}}" if not str(v).startswith("{") else f"  {k} = {v}"
                                                  for k, v in f.items() if v) + "\n}\n")
open("refs_qec.bib", "w").write("\n".join(out))
json.dump(meta, open("bib_meta.json", "w"), indent=1)
print(len(out), "entries;", sum(1 for v in meta.values() if "journal" in v), "with journal metadata")
