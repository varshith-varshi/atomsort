"""Fill the Build 2036 prototype-submission template with AtomSort content (python-pptx, template preserved).

  .venv/bin/python submission/build_deck.py submission submission/AtomSort_Build2036.pptx

Needs submission/Build2036_template.pptx (the organisers' template, not in git) and submission/deck_assets/.
"""
import copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

D = sys.argv[1]
OUT = sys.argv[2]
REPO = "/home/white-devil/p1"
RED = RGBColor(0xFA, 0x00, 0x00)
RED_T = RGBColor(0xC4, 0x00, 0x00)        # red for text
DARK = RGBColor(0x20, 0x27, 0x29)
GREY = RGBColor(0x61, 0x61, 0x61)
CARD = RGBColor(0xF4, 0xF4, 0xF5)
LINE = RGBColor(0xD9, 0xD9, 0xDC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Poppins"

prs = Presentation(f"{D}/Build2036_template.pptx")
S = list(prs.slides)
_n = [0]


def name(sh, label):
    _n[0] += 1
    sh.name = f"{label} {_n[0]}"
    return sh


def text(slide, x, y, w, h, paras, size=12, color=DARK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         label="Text", space_after=4, margin=0):
    """paras: list of paragraphs; each a str or a list of (text, {opts}) runs; or dict(runs=..., bullet=True)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    name(tb, label)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", Inches(margin))
    first = True
    for para in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        bullet = False
        if isinstance(para, dict):
            bullet = para.get("bullet", False)
            para = para["runs"]
        if isinstance(para, str):
            para = [(para, {})]
        p.alignment = align
        p.space_after = Pt(space_after)
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.18)))
            pPr.set("indent", str(-Inches(0.16)))
            bu = etree.SubElement(pPr, qn("a:buClr"))
            etree.SubElement(bu, qn("a:srgbClr")).set("val", "FA0000")
            etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
            etree.SubElement(pPr, qn("a:buChar")).set("char", "•")
        for t, o in para:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, label="Card", radius=0.08):
    sh = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    name(sh, label)
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    sh.text_frame.text = ""
    return sh


def badge(slide, x, y, d, label_txt, fill=RED, color=WHITE, size=11):
    c = box(slide, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL, label="Badge")
    tf = c.text_frame
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", 0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label_txt
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = color
    return c


def arrow(slide, x1, y1, x2, y2, color=GREY, width=1.5, label="Arrow"):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    name(ln, label)
    ln.line.color.rgb = color; ln.line.width = Pt(width)
    lnx = ln.line._get_or_add_ln()
    te = etree.SubElement(lnx, qn("a:tailEnd")); te.set("type", "triangle"); te.set("w", "med"); te.set("len", "med")
    return ln


def set_title(slide, title):
    """Turn the template's prompt text box into the slide title (same font family, consistent position)."""
    tb = [s for s in slide.shapes if s.has_text_frame][0]
    tb.left, tb.top, tb.width, tb.height = Inches(0.45), Inches(1.02), Inches(9.1), Inches(0.45)
    tf = tb.text_frame
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    p = tf.paragraphs[0]
    runs = p.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    pPr = p._p.find(qn("a:pPr"))
    if pPr is not None:
        for tag in ("a:buChar", "a:buAutoNum"):
            for el in pPr.findall(qn(tag)):
                pPr.remove(el)
        pPr.set("marL", "0"); pPr.set("indent", "0")
    r = runs[0]
    r.text = title
    r.font.size = Pt(18); r.font.bold = True; r.font.color.rgb = DARK; r.font.name = FONT
    tf.margin_left = tf.margin_right = 0
    tf.word_wrap = True
    return tb


def picture(slide, path, x, y, w=None, h=None, label="Picture"):
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    name(pic, label)
    return pic


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


# ============================================================== 1. title
s = S[0]
vals = {"Team Name :": "AtomSort",
        "Team Leader Name :": "Sai Varshith Indluri (BMSIT&M, Bengaluru)",
        "Problem Statement :": "Defect-free atom arrays for quantum computers, with fewer atoms lost"}
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text.strip() in vals:
        p = sh.text_frame.paragraphs[0]
        lab = p.runs[0]
        r = p.add_run(); r.text = " " + vals[sh.text_frame.text.strip()]
        r.font.name = FONT; r.font.size = lab.font.size; r.font.bold = False; r.font.color.rgb = DARK
        sh.text_frame.word_wrap = True
notes(s, "AtomSort: a loss-aware rearrangement planner for optical-tweezer atom arrays.")

# ============================================================== 2. brief
s = S[1]
set_title(s, "Brief about the prototype")
text(s, 0.45, 1.6, 5.2, 3.5, [
    [("Neutral-atom quantum computers load atoms into optical tweezers at random: only ~50–60 % of sites fill. "
      "Before every run, moving AOD tweezers must rearrange them into a defect-free array, and every move loses atoms.", {})],
    [("AtomSort", {"bold": True, "color": RED_T}),
     (" turns one camera image into a short sequence of parallel AOD moves that fills the target while losing the "
      "fewest atoms, counting even the atoms that decay while the computer is still planning.", {})],
    [("Prototype: open Python/Numba planner, strict physics checker, closed-loop simulator, browser demo and a "
      "reproducible benchmark (simulation only).", {"color": GREY})],
], size=12, space_after=9, label="Brief")
stats = [("−13 to −19 %", "atoms lost vs the best of 17 earlier reference planners (~1000 atoms, three hardware timings)"),
         ("576 / 576", "U-model timing settings won vs all 18 references incl. PSCA (P model: 571 won, 4 tied, 1 lost)"),
         ("×37 faster", "planning than v5 at 20,000 atoms (1.10 s → 30 ms, one CPU core)")]
for i, (big, small) in enumerate(stats):
    y = 1.6 + i * 1.18
    box(s, 6.0, y, 3.55, 1.05, label="Stat card")
    text(s, 6.18, y + 0.08, 3.25, 0.45, [big], size=20, bold=True, color=RED_T, label="Stat value")
    text(s, 6.18, y + 0.52, 3.25, 0.5, [small], size=9.5, color=GREY, label="Stat label")
notes(s, "Numbers: AtomSort v6 on fresh test set 2 (results/m6/V6_REPORT.md, V6_BENCHMARK.md), 1200 arrays at ~1000 atoms "
         "and 822 arrays at 1k-20k atoms, paired bootstrap 95% CIs. PSCA (Loh lab 2023) is reference #18.")

# ============================================================== 3. opportunity
s = S[2]
set_title(s, "Opportunity: what is different, how it solves it, USP")
cols = [("Different", "How it differs from existing planners",
         ["Tetris, Hungarian, PSCA and atommovr minimise moves or distance",
          "AtomSort minimises atoms actually lost: pick-ups, transport, vacuum decay during sorting",
          "Planning time is charged as atom loss too, so slow clever plans don't win by default"]),
        ("Solves", "How it solves the problem",
         ["Builds many-atom AOD moves (whole row × column blocks) instead of one atom at a time",
          "Reads the hardware's ramp time and acceleration and adapts its strategy",
          "Plans in milliseconds from the camera image, re-plans after each image"]),
        ("USP", "Unique selling point",
         ["Every plan is replayed through a strict physics checker before it is used",
          "Honest benchmark: fresh test seeds, 18 references, 192 timing settings, 1k–20k atoms",
          "Exports an AOD RF tone schedule (JSON/CSV) a lab can play"])]
for i, (tag, head, items) in enumerate(cols):
    x = 0.45 + i * 3.08
    box(s, x, 1.6, 2.92, 3.6, label="Column card")
    badge(s, x + 0.18, 1.75, 0.42, str(i + 1))
    text(s, x + 0.7, 1.75, 2.1, 0.42, [[(tag, {"bold": True, "size": 14})], [(head, {"size": 9, "color": GREY})]],
         size=12, anchor=MSO_ANCHOR.MIDDLE, space_after=0, label="Column head")
    text(s, x + 0.18, 2.35, 2.6, 2.8, [dict(runs=[(t, {})], bullet=True) for t in items], size=10.5, space_after=6,
         label="Column body")

# ============================================================== 4. features
s = S[3]
set_title(s, "Features of the solution")
feats = [("Loss-aware planning", "Optimises expected atoms lost, including vacuum decay while planning and sorting"),
         ("Line planner (v6)", "Hole-first rows, one AOD move per line, compiled: 30 ms at 20,000 atoms"),
         ("Parallel batching (S2)", "Merges independent single-atom relays into shared row × column AOD moves"),
         ("Strategy selector", "Picks line planner, core or lr1 per array from hardware timing, size and loading"),
         ("Strict legality checker", "No crossing tones, no accidental pick-ups, no flying over atoms"),
         ("Closed loop + imaging", "Bayesian occupancy tracker; re-image and repair; tone-schedule export")]
for i, (h, b) in enumerate(feats):
    r, c = divmod(i, 3)
    x, y = 0.45 + c * 3.08, 1.6 + r * 1.85
    box(s, x, y, 2.92, 1.7, label="Feature card")
    badge(s, x + 0.18, y + 0.18, 0.42, f"{i + 1:02d}", size=10)
    text(s, x + 0.72, y + 0.18, 2.1, 0.42, [h], size=11.5, bold=True, anchor=MSO_ANCHOR.MIDDLE, label="Feature title")
    text(s, x + 0.18, y + 0.72, 2.6, 0.95, [b], size=10, color=GREY, label="Feature text")

# ============================================================== 5. process flow
s = S[4]
set_title(s, "Process flow: one rearrangement cycle")
steps = [("Image", "camera → occupancy grid"), ("Features", "atoms, holes, hardware κ"),
         ("Select", "line planner / core / lr1"), ("Plan", "line moves or relay repair"),
         ("Batch + check", "merge moves, legality check"), ("Execute", "AOD tone schedule")]
w, gap, y = 1.36, 0.19, 1.95
for i, (h, b) in enumerate(steps):
    x = 0.45 + i * (w + gap)
    box(s, x, y, w, 1.25, fill=CARD if i not in (2, 3, 4) else RGBColor(0xFF, 0xEC, 0xEC), label="Flow step")
    badge(s, x + w / 2 - 0.2, y - 0.2, 0.4, str(i + 1), size=10)
    text(s, x + 0.08, y + 0.3, w - 0.16, 0.4, [h], size=11.5, bold=True, align=PP_ALIGN.CENTER, label="Step title")
    text(s, x + 0.08, y + 0.68, w - 0.16, 0.5, [b], size=9, color=GREY, align=PP_ALIGN.CENTER, label="Step text")
    if i < len(steps) - 1:
        arrow(s, x + w + 0.02, y + 0.62, x + w + gap - 0.02, y + 0.62)
# feedback loop
lx0, lx1, ly = 0.45 + 0.68, 0.45 + 5 * (w + gap) + 0.68, 3.65
for (a, b_, c_, d_) in ((lx1, y + 1.25, lx1, ly), (lx1, ly, lx0, ly)):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(a), Inches(b_), Inches(c_), Inches(d_))
    name(ln, "Loop line"); ln.line.color.rgb = RED; ln.line.width = Pt(1.5); ln.line.dash_style = 4
arrow(s, lx0, ly, lx0, y + 1.27, color=RED)
text(s, 2.6, 3.42, 4.8, 0.3, [[("Re-image → repair remaining holes (up to 3 rounds)", {"italic": True})]], size=10,
     color=RED_T, align=PP_ALIGN.CENTER, label="Loop label")
text(s, 0.45, 4.0, 9.1, 1.2, [
    dict(runs=[("Shaded steps are AtomSort; ", {"bold": True}), ("the rest is the lab's existing camera and AOD hardware.", {})], bullet=True),
    dict(runs=[("Planning budget: ", {"bold": True}), ("median 3.5 ms (U) / 0.7 ms (P) per ~1000-atom array, 30 ms at 20,000 atoms; every millisecond is charged as vacuum loss.", {})], bullet=True),
    dict(runs=[("Use case: ", {"bold": True}), ("a quantum-computing lab runs this before every experimental shot to get a defect-free register.", {})], bullet=True),
], size=10.5, space_after=4, label="Flow notes")

# ============================================================== 6. wireframes / mock
s = S[5]
set_title(s, "Prototype interface: browser demo")
picture(s, f"{D}/deck_assets/demo_a.png", 0.45, 1.6, w=4.45, label="Demo frame start")
picture(s, f"{D}/deck_assets/demo_c.png", 5.1, 1.6, w=4.45, label="Demo frame end")
text(s, 0.45, 4.18, 4.45, 0.3, ["Planning: reads the camera image (32 × 32 array)"], size=9.5, color=GREY, label="Caption")
text(s, 5.1, 4.18, 4.45, 0.3, ["Done: target filled; live loss, move and time counters"], size=9.5, color=GREY, label="Caption")
text(s, 0.45, 4.62, 9.1, 0.6, [[("demo/index.html", {"bold": True}),
                                (" runs offline in any browser: pick array size, loading, move model and hardware "
                                 "profile in the URL, and watch AtomSort and Tetris sort the same array side by side.", {})]],
     size=10.5, label="Demo text")

# ============================================================== 7. architecture
s = S[6]
set_title(s, "Architecture")
lay = [("Inputs", ["Camera occupancy grid", "Target mask (any shape)", "Hardware profile: ramps, a_max, τ"], 0.45),
       ("AtomSort v6 planner", ["Selector (κ, atoms, loading → planner)", "Line planner: hole-first rows, one move per line",
                                "Compiled executor, nested-line merging", "v5 core: A* relay repair + S2 batching"], 3.25),
       ("Outputs", ["AOD move list", "RF tone schedule (JSON/CSV)", "Expected loss + P(defect-free)"], 6.55)]
for title_, items, x in lay:
    w_ = 3.0 if x == 3.25 else 2.6
    box(s, x, 1.6, w_, 2.35, fill=RGBColor(0xFF, 0xEC, 0xEC) if x == 3.25 else CARD, label="Layer card")
    text(s, x + 0.15, 1.7, w_ - 0.3, 0.35, [title_], size=12, bold=True, color=RED_T if x == 3.25 else DARK, label="Layer title")
    text(s, x + 0.15, 2.1, w_ - 0.3, 1.8, [dict(runs=[(t, {})], bullet=True) for t in items], size=9.5, space_after=4,
         label="Layer items")
arrow(s, 3.07, 2.78, 3.23, 2.78); arrow(s, 6.27, 2.78, 6.53, 2.78)
box(s, 0.45, 4.1, 9.1, 0.5, fill=CARD, label="Model layer")
text(s, 0.6, 4.1, 8.8, 0.5, [[("Physics model  ", {"bold": True}), ("U / P AOD move models · legality checker (ground truth) · "
                                                                    "loss + time models", {"color": GREY})]],
     size=10, anchor=MSO_ANCHOR.MIDDLE, label="Model text")
box(s, 0.45, 4.7, 9.1, 0.5, fill=CARD, label="Eval layer")
text(s, 0.6, 4.7, 8.8, 0.5, [[("Evaluation harness  ", {"bold": True}), ("held-out seeds · 18 reference planners · bootstrap CIs · "
                                                                         "closed-loop Monte Carlo · demo builder", {"color": GREY})]],
     size=10, anchor=MSO_ANCHOR.MIDDLE, label="Eval text")

# ============================================================== 8. technologies
s = S[7]
set_title(s, "Technologies used")
tech = [("Python 3.12", "planner, simulator, experiments"), ("NumPy", "occupancy grids, vectorised scoring"),
        ("Numba", "compiled kernels for real-time planning"), ("SciPy", "assignment solvers (Hungarian, LSAP)"),
        ("pandas · xarray", "result tables and sweeps"), ("Matplotlib", "figures and the demo video"),
        ("pytest · Hypothesis", "322 tests incl. property-based legality"), ("Stim", "QEC co-simulation (atom loss)"),
        ("HTML / JavaScript", "offline browser demo"), ("LaTeX (tectonic)", "paper with claim checker")]
for i, (h, b) in enumerate(tech):
    r, c = divmod(i, 2)
    x, y = 0.45 + c * 4.6, 1.6 + r * 0.72
    box(s, x, y, 4.45, 0.6, label="Tech chip")
    box(s, x + 0.2, y + 0.23, 0.14, 0.14, fill=RED, shape=MSO_SHAPE.OVAL, label="Tech dot")
    text(s, x + 0.5, y + 0.05, 3.7, 0.5, [[(h + "  ", {"bold": True}), (b, {"color": GREY, "size": 9.5})]], size=11,
         anchor=MSO_ANCHOR.MIDDLE, label="Tech text")

# ============================================================== 9. cost
s = S[8]
set_title(s, "Estimated implementation cost")
rows = [("Item", "Cost", "Notes"),
        ("Software licences", "₹0", "Fully open-source stack (Python, NumPy, Numba, SciPy)"),
        ("Compute for planning", "₹0 extra", "Runs on the lab's existing control PC; ~3 ms per array on one core"),
        ("New hardware", "₹0", "Uses the lab's existing camera and AOD; outputs an RF tone schedule"),
        ("Benchmark / reproduction", "Laptop time", "Full re-run takes many CPU-hours on a 16-thread laptop"),
        ("Lab integration (next step)", "Lab time", "Calibrate loss and timing parameters on the target hardware")]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.45), Inches(1.6), Inches(9.1), Inches(3.0)).table
name(s.shapes[-1], "Cost table")
for j, wv in enumerate((2.6, 1.5, 5.0)):
    tbl.columns[j].width = Inches(wv)
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        cell = tbl.cell(i, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = RED if i == 0 else (CARD if i % 2 else WHITE)
        tf = cell.text_frame; tf.text = ""
        r = tf.paragraphs[0].add_run(); r.text = v
        r.font.name = FONT; r.font.size = Pt(10.5 if i else 11); r.font.bold = (i == 0 or j == 1)
        r.font.color.rgb = WHITE if i == 0 else (RED_T if j == 1 else DARK)
        cell.margin_left = cell.margin_right = Inches(0.1)
text(s, 0.45, 4.8, 9.1, 0.4, [[("The prototype is software only: the cost of adoption is integration time, not equipment.", {"italic": True})]],
     size=10.5, color=GREY, label="Cost note")

# ============================================================== 10. snapshots
s = S[9]
set_title(s, "Snapshots of the prototype")
picture(s, f"{D}/deck_assets/demo_b.png", 0.45, 1.55, w=5.6, label="Demo mid-run")
text(s, 0.45, 4.73, 5.6, 0.45, ["Mid-run, same array and hardware: AtomSort has lost 3 atoms, Tetris 6"],
     size=9.5, color=GREY, label="Caption")
picture(s, f"{REPO}/results/figures/example_P_lr1-loss.png", 6.25, 1.55, w=3.3, label="Plan example")
text(s, 6.25, 3.35, 3.3, 0.5, ["A planned move sequence (P model), coloured by move"], size=9.5, color=GREY, label="Caption")
box(s, 6.25, 3.95, 3.3, 1.2, label="Checker card")
text(s, 6.4, 4.02, 3.0, 1.1, [[("Every plan replayed", {"bold": True})],
                              [("through the ground-truth legality checker: 0 illegal plans in all benchmark runs", {"color": GREY, "size": 9.5})]],
     size=11, label="Checker text")

# ============================================================== 11. benchmark
s = S[10]
set_title(s, "Performance report / benchmarking")
cd = CategoryChartData()
cd.categories = ["Fast (spec)", "Darmstadt-like", "Barredo 2016-like"]
cd.add_series("U model", (-8.0, -8.8, -11.5))
cd.add_series("P model", (-4.8, -4.7, -4.5))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.45), Inches(1.55), Inches(5.6), Inches(3.3), cd)
name(gf, "Benchmark chart")
ch = gf.chart
ch.has_title = True
ch.chart_title.text_frame.text = "vs PSCA, the strongest of 18 references (%, p = 0.55)"
tr = ch.chart_title.text_frame.paragraphs[0].runs[0]; tr.font.size = Pt(11); tr.font.bold = True; tr.font.name = FONT; tr.font.color.rgb = DARK
ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
ch.legend.font.size = Pt(9); ch.legend.font.name = FONT
for ser, col in zip(ch.series, (RED, RGBColor(0x5F, 0x63, 0x68))):
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = col
    ser.invert_if_negative = False
pl = ch.plots[0]; pl.gap_width = 70; pl.overlap = -10
pl.has_data_labels = True
dl = pl.data_labels; dl.number_format = '0.0"%"'; dl.number_format_is_linked = False
dl.font.size = Pt(9); dl.font.name = FONT; dl.font.color.rgb = DARK; dl.position = XL_LABEL_POSITION.OUTSIDE_END
va = ch.value_axis; va.maximum_scale = 0; va.minimum_scale = -14; va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = LINE; va.tick_labels.font.size = Pt(9); va.tick_labels.font.name = FONT
va.format.line.fill.background()
ca = ch.category_axis; ca.tick_labels.font.size = Pt(9); ca.tick_labels.font.name = FONT
from pptx.enum.chart import XL_TICK_LABEL_POSITION
ca.tick_label_position = XL_TICK_LABEL_POSITION.HIGH
text(s, 0.45, 4.88, 5.6, 0.35, ["Negative = AtomSort v6 loses fewer atoms. Fresh test set, ~1000 atoms, CIs within ±0.6 points."],
     size=9, color=GREY, label="Chart caption")
cards = [("−1 to −7 %", "vs PSCA at 10k–20k atoms in the P model: all 36 settings won (vs v5: −5 to −26 %)"),
         ("×37 faster", "than v5 at 20,000 atoms; planning time grows as N^0.81 instead of N^1.75"),
         ("Where we lose", "U model, loading 0.55, 10k–20k atoms, fast hardware: PSCA up to 22 % better")]
for i, (big, small) in enumerate(cards):
    y = 1.55 + i * 1.12
    box(s, 6.25, y, 3.3, 1.0, label="Result card")
    text(s, 6.4, y + 0.06, 3.0, 0.4, [big], size=16 if i < 2 else 13, bold=True, color=RED_T if i < 2 else DARK, label="Result value")
    text(s, 6.4, y + 0.46, 3.0, 0.52, [small], size=9, color=GREY, label="Result label")
notes(s, "Source: results/m6/V6_BENCHMARK.md (test set 2): section 1 (psca|rel at p = 0.55), section 2 (10k-20k), "
         "section 3 (planning speed). Earlier versions: results/m3 (v5), results/m4/PSCA_BENCHMARK.md (reference #18).")

# ============================================================== 12. future
s = S[11]
set_title(s, "Additional details / future development")
fut = [("Now", "New references", "Benchmark 11 newer planners (ATLAS, HiPARS, aro, red-rec, bird, Zhang 2026, ...)"),
       ("Next", "v7 and on", "Close the gaps: U model at loading 0.55 on 10k–20k atoms, odd-shaped targets vs PSCA"),
       ("Then", "Lab validation", "Calibrate loss and timing on a real AOD system; play the exported tone schedule"),
       ("Later", "QEC co-design", "Atom-loss replacement inside error-correction cycles (Stim co-simulator built)")]
for i, (when, h, b) in enumerate(fut):
    x = 0.45 + i * 2.32
    badge(s, x + 0.82, 1.65, 0.5, str(i + 1), size=12)
    if i < 3:
        ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x + 1.36), Inches(1.9), Inches(x + 2.32 + 0.78), Inches(1.9))
        name(ln, "Timeline line"); ln.line.color.rgb = LINE; ln.line.width = Pt(2)
    box(s, x, 2.35, 2.15, 2.75, label="Timeline card")
    text(s, x + 0.15, 2.45, 1.85, 0.3, [[(when.upper(), {"bold": True, "color": RED_T, "size": 9})]], size=9, label="When")
    text(s, x + 0.15, 2.75, 1.85, 0.4, [h], size=12, bold=True, label="Milestone")
    text(s, x + 0.15, 3.2, 1.85, 1.85, [b], size=10, color=GREY, label="Milestone text")

# ============================================================== 13. links
s = S[12]
set_title(s, "GitHub & demo video")
links = [("Code", "github.com/varshith-varshi/atomsort  (public, MIT licence)"),
         ("Demo video", "demo/atomsort_judges_demo.mp4 — the simulation, start to finish (2 min)"),
         ("Live demo", "demo/index.html — runs offline in any browser"),
         ("Reproduce", "./reproduce_all.sh headline — tests + headline table (~30 min, 8 cores)")]
for i, (h, b) in enumerate(links):
    y = 1.65 + i * 0.85
    box(s, 0.45, y, 9.1, 0.7, label="Link card")
    badge(s, 0.62, y + 0.14, 0.42, str(i + 1), size=10)
    text(s, 1.25, y, 1.7, 0.7, [h], size=12, bold=True, anchor=MSO_ANCHOR.MIDDLE, label="Link label")
    text(s, 3.0, y, 6.4, 0.7, [b], size=11, color=GREY, anchor=MSO_ANCHOR.MIDDLE, label="Link value")

# ============================================================== 14. limitations
s = S[13]
set_title(s, "Honest limitations")
lim = [("Simulation only", "Loss and time models are literature-based approximations; heating build-up and tone-count-dependent loss are not modelled."),
       ("Beaten in one regime", "U model, loading 0.55, 10k–20k atoms, fast timing: PSCA loses up to 22 % fewer atoms (the selector keeps a slow planner)."),
       ("Odd shapes, closed loop", "PSCA is better on 5 of 30 odd-shape settings; closed-loop fill success is below v5's at U, p = 0.5, fast timing."),
       ("Needs costly hand-offs", "With 10× better pick-up survival (0.999) Tetris wins in many settings.")]
for i, (h, b) in enumerate(lim):
    r, c = divmod(i, 2)
    x, y = 0.45 + c * 4.6, 1.6 + r * 1.8
    box(s, x, y, 4.45, 1.65, label="Limit card")
    badge(s, x + 0.18, y + 0.18, 0.42, "!", size=13)
    text(s, x + 0.75, y + 0.18, 3.55, 0.42, [h], size=12, bold=True, anchor=MSO_ANCHOR.MIDDLE, label="Limit title")
    text(s, x + 0.18, y + 0.7, 4.1, 0.9, [b], size=10, color=GREY, label="Limit text")

prs.save(OUT)
print("saved", OUT)
