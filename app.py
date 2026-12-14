import io
import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="Refinery Simulator — Animated Flows, Blending & Material Balance",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stApp { background-color: #f4f6f9; }
.main-title { color: #1f4e79; text-align: center; font-family: Helvetica; margin-bottom: 0px; }
.signature-line { color: #555; text-align: center; font-style: italic; font-size: 14px; margin-top: 0px; }
.footer-signature { text-align: center; padding: 20px; margin-top: 40px; border-top: 2px solid #1f4e79;
                    color: #1f4e79; font-weight: bold; font-size: 16px; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# CRUDE ASSAY LIBRARY (approximate public wt% cuts)
# ============================================================
CUTS = ["LPG", "LN", "HN", "Kero", "Diesel", "VGO", "Residue"]
CUT_COLORS = {
    "LPG": "#e74c3c", "LN": "#e67e22", "HN": "#f1c40f",
    "Kero": "#7fb800", "Diesel": "#1abc9c", "VGO": "#8e44ad", "Residue": "#34495e"
}
CUT_TEMP = {
    "LPG": "40 °C", "LN": "110 °C", "HN": "160 °C", "Kero": "210 °C",
    "Diesel": "280 °C", "VGO": "340 °C", "Residue": "370 °C"
}

CRUDES = {
    "Cabinda (Angola)":    dict(region="Angola", API=32.2, sulfur=0.12, price=75.0,
                                LPG=2.5, LN=4.0, HN=8.0, Kero=12.0, Diesel=22.0, VGO=30.0, Residue=21.5),
    "Girassol (Angola)":   dict(region="Angola", API=29.9, sulfur=0.21, price=74.0,
                                LPG=2.0, LN=3.0, HN=7.0, Kero=10.0, Diesel=20.0, VGO=32.0, Residue=26.0),
    "Dalia (Angola)":      dict(region="Angola", API=23.5, sulfur=0.44, price=70.0,
                                LPG=1.5, LN=2.0, HN=5.0, Kero=8.0, Diesel=18.0, VGO=30.0, Residue=35.5),
    "Plutonio (Angola)":   dict(region="Angola", API=33.7, sulfur=0.12, price=76.0,
                                LPG=3.0, LN=5.0, HN=8.0, Kero=13.0, Diesel=24.0, VGO=28.0, Residue=19.0),
    "Kuito (Angola)":      dict(region="Angola", API=18.5, sulfur=0.65, price=65.0,
                                LPG=1.0, LN=2.0, HN=4.0, Kero=6.0, Diesel=14.0, VGO=28.0, Residue=45.0),
    "Arab Light (Saudi)":  dict(region="Middle East", API=32.8, sulfur=1.97, price=73.0,
                                LPG=2.5, LN=4.0, HN=7.0, Kero=11.0, Diesel=20.0, VGO=28.0, Residue=27.5),
    "Brent (UK)":          dict(region="North Sea", API=38.3, sulfur=0.37, price=78.0,
                                LPG=4.0, LN=6.0, HN=9.0, Kero=14.0, Diesel=25.0, VGO=25.0, Residue=17.0),
    "WTI (USA)":           dict(region="USA", API=39.6, sulfur=0.24, price=79.0,
                                LPG=4.5, LN=6.5, HN=9.0, Kero=15.0, Diesel=26.0, VGO=24.0, Residue=15.0),
    "Maya (Mexico)":       dict(region="Latin America", API=21.8, sulfur=3.33, price=68.0,
                                LPG=1.0, LN=2.0, HN=4.0, Kero=6.0, Diesel=14.0, VGO=26.0, Residue=47.0),
    "Urals (Russia)":      dict(region="Russia", API=31.0, sulfur=1.48, price=72.0,
                                LPG=2.0, LN=3.5, HN=7.0, Kero=11.0, Diesel=21.0, VGO=29.0, Residue=26.5),
    "Bonny Light (Nig.)":  dict(region="Africa", API=35.4, sulfur=0.14, price=77.0,
                                LPG=3.0, LN=5.0, HN=8.0, Kero=13.0, Diesel=23.0, VGO=28.0, Residue=20.0),
    "Basrah Light (Iraq)": dict(region="Middle East", API=30.0, sulfur=2.92, price=71.0,
                                LPG=2.0, LN=3.0, HN=6.0, Kero=10.0, Diesel=19.0, VGO=28.0, Residue=32.0),
    "Escravos (Nig.)":     dict(region="Africa", API=34.0, sulfur=0.15, price=76.0,
                                LPG=2.5, LN=4.5, HN=8.0, Kero=12.0, Diesel=23.0, VGO=29.0, Residue=21.0),
    "Saharan Blend (Alg.)":dict(region="Africa", API=45.5, sulfur=0.09, price=80.0,
                                LPG=4.0, LN=7.0, HN=10.0, Kero=16.0, Diesel=28.0, VGO=22.0, Residue=13.0),
    "Tapis (Malaysia)":    dict(region="Asia Pacific", API=44.5, sulfur=0.08, price=80.0,
                                LPG=4.0, LN=7.0, HN=10.0, Kero=15.0, Diesel=27.0, VGO=23.0, Residue=14.0),
    "Dubai (UAE)":         dict(region="Middle East", API=31.0, sulfur=2.00, price=72.0,
                                LPG=2.0, LN=3.0, HN=6.0, Kero=10.0, Diesel=19.0, VGO=28.0, Residue=32.0),
}

PRODUCT_PRICES = {
    "LPG": 30.0, "Gasoline": 95.0, "JetKero": 90.0,
    "Diesel": 92.0, "FuelOil": 45.0, "Coke": 15.0, "FuelGas": 10.0,
}

DEFAULT_CAPACITY = {
    "CDU": 150_000, "VDU": 70_000, "FCC": 38_000, "Reformer": 18_000,
    "Hydrocracker": 35_000, "Coker": 30_000, "Alkylation": 12_000,
}
UNIT_CAPACITY = DEFAULT_CAPACITY.copy()

# ============================================================
# CORE CALCULATIONS
# ============================================================
def blend_crudes(components, feed_bpd):
    total = sum(f for _, f in components) or 1.0
    b = {k: 0.0 for k in CUTS}
    b.update({"API": 0.0, "sulfur": 0.0, "price": 0.0, "name": "Blend", "bpd": feed_bpd})
    for name, f in components:
        c = CRUDES[name]
        w = f / total
        for k in CUTS:
            b[k] += c[k] * w
        b["API"] += c["API"] * w
        b["sulfur"] += c["sulfur"] * w
        b["price"] += c["price"] * w
    return b


def material_balance(blend, feed_bpd):
    cdu = {k: blend[k] * feed_bpd / 100.0 for k in CUTS}

    vdu_feed = cdu["Residue"]
    vac_resid = vdu_feed * 0.45
    coker_feed = vac_resid * 0.90
    fuel_oil = vac_resid * 0.10
    vdu = dict(
        LVGO=vdu_feed * 0.25,
        HVGO=vdu_feed * 0.30,
        VacResid=vac_resid,
        CokerFeed=coker_feed,
        FuelOil=fuel_oil,
    )

    vgo_pool = cdu["VGO"] + vdu["LVGO"] + vdu["HVGO"]
    fcc_feed = vgo_pool * 0.50
    hc_feed = vgo_pool * 0.50

    fcc = dict(
        FCC_Gasoline=fcc_feed * 0.50,
        LCO=fcc_feed * 0.20,
        FCC_LPG=fcc_feed * 0.15,
        Coke=fcc_feed * 0.05,
        FuelGas=fcc_feed * 0.10,
    )

    reformer_feed = cdu["HN"]
    reformer = dict(
        Reformate=reformer_feed * 0.80,
        Ref_H2=reformer_feed * 0.03,
        Ref_LPG=reformer_feed * 0.12,
        Ref_Loss=reformer_feed * 0.05,
    )

    hc = dict(
        HC_Naphtha=hc_feed * 0.20,
        HC_Diesel=hc_feed * 0.60,
        HC_LPG=hc_feed * 0.15,
        HC_Loss=hc_feed * 0.05,
    )

    coker = dict(
        Coker_Naphtha=coker_feed * 0.15,
        Coker_GasOil=coker_feed * 0.30,
        Coker_Coke=coker_feed * 0.45,
        Coker_Gas=coker_feed * 0.10,
    )

    alkyl_feed = fcc["FCC_LPG"] + reformer["Ref_LPG"] + hc["HC_LPG"]
    alkyl = dict(
        Alkylate=alkyl_feed * 0.70,
        Alk_LPG=alkyl_feed * 0.25,
        Alk_Loss=alkyl_feed * 0.05,
    )

    products = dict(
        LPG=cdu["LPG"] + alkyl["Alk_LPG"],
        Gasoline=(cdu["LN"] + fcc["FCC_Gasoline"] + reformer["Reformate"]
                  + alkyl["Alkylate"] + hc["HC_Naphtha"] + coker["Coker_Naphtha"]),
        JetKero=cdu["Kero"],
        Diesel=(cdu["Diesel"] + hc["HC_Diesel"] + fcc["LCO"] + coker["Coker_GasOil"]),
        FuelOil=vdu["FuelOil"],
        Coke=fcc["Coke"] + coker["Coker_Coke"],
        FuelGas=fcc["FuelGas"] + coker["Coker_Gas"] + reformer["Ref_H2"],
    )
    products["Losses"] = reformer["Ref_Loss"] + hc["HC_Loss"] + alkyl["Alk_Loss"]
    products["Total"] = sum(products[k] for k in PRODUCT_PRICES.keys())
    products["Closure"] = products["Total"] + products["Losses"]

    feeds = dict(
        CDU=feed_bpd, VDU=vdu_feed, FCC=fcc_feed, Reformer=reformer_feed,
        Hydrocracker=hc_feed, Coker=coker_feed, Alkylation=alkyl_feed,
    )
    return dict(
        CDU=cdu, VDU=vdu, FCC=fcc, Reformer=reformer, Hydrocracker=hc,
        Coker=coker, Alkylation=alkyl, Products=products, Feeds=feeds, Blend=blend
    )


def utilization_table(mb):
    rows = []
    for unit, cap in UNIT_CAPACITY.items():
        feed = mb["Feeds"][unit]
        util = 100.0 * feed / cap
        rows.append(dict(
            Unit=unit, Capacity_bpd=cap, Feed_bpd=round(feed, 0),
            Utilization_pct=round(util, 1),
            Status="OK" if util <= 100.0 else "BOTTLENECK"
        ))
    return pd.DataFrame(rows)


def evaluate_recipe(recipe):
    blend = blend_crudes(recipe, 1.0)
    mb = material_balance(blend, 1.0)
    feeds = mb["Feeds"]
    ratios = {u: UNIT_CAPACITY[u] / feeds[u] for u in UNIT_CAPACITY if feeds[u] > 0}
    Fmax = min(ratios.values())
    bottleneck = min(ratios, key=ratios.get)
    prods = {k: mb["Products"][k] for k in PRODUCT_PRICES.keys()}
    gpw = sum(prods[k] * PRODUCT_PRICES[k] for k in prods)
    margin = gpw - blend["price"]
    return dict(
        blend=blend, feeds=feeds, Fmax=Fmax, bottleneck=bottleneck,
        products=prods, gpw=gpw, margin=margin,
        daily_margin=Fmax * margin, recipe=recipe
    )


def partition_recipes(crudes, step):
    n = len(crudes)
    if n == 0:
        return
    if n == 1:
        yield [(crudes[0], 100.0)]
        return
    if n == 2:
        for a in range(0, 101, step):
            rec = []
            if 100 - a > 0:
                rec.append((crudes[0], 100 - a))
            if a > 0:
                rec.append((crudes[1], a))
            if rec:
                yield rec
        return
    if n == 3:
        for a in range(0, 101, step):
            for b in range(0, 101 - a, step):
                c = 100 - a - b
                rec = []
                if a > 0: rec.append((crudes[0], a))
                if b > 0: rec.append((crudes[1], b))
                if c > 0: rec.append((crudes[2], c))
                if rec:
                    yield rec
        return
    step4 = max(step, 10)
    c0, c1, c2, c3 = crudes[:4]
    for a in range(0, 101, step4):
        for b in range(0, 101 - a, step4):
            for c in range(0, 101 - a - b, step4):
                d = 100 - a - b - c
                rec = []
                if a > 0: rec.append((c0, a))
                if b > 0: rec.append((c1, b))
                if c > 0: rec.append((c2, c))
                if d > 0: rec.append((c3, d))
                if rec:
                    yield rec


def optimize_blend(crudes, objective="throughput", step=5):
    results = [evaluate_recipe(r) for r in partition_recipes(crudes, step)]
    if not results:
        return None, results
    if objective == "throughput":
        maxF = max(r["Fmax"] for r in results)
        cand = [r for r in results if r["Fmax"] >= maxF * 0.999]
        best = max(cand, key=lambda r: r["daily_margin"])
    else:
        best = max(results, key=lambda r: r["daily_margin"])
    return best, results

# ============================================================
# HELPERS FOR DRAWING / ANIMATION
# ============================================================
def add_capsule(fig, x0, x1, y0, y1, fill, line, lw=2):
    r = min((x1 - x0) / 2.0, (y1 - y0) / 2.0)
    cx = (x0 + x1) / 2.0
    k = 0.5523
    path = (
        f"M {x0} {y1-r} L {x0} {y0+r} "
        f"C {x0} {y0+r-k*r} {cx-k*r} {y0} {cx} {y0} "
        f"C {cx+k*r} {y0} {x1} {y0+r-k*r} {x1} {y0+r} "
        f"L {x1} {y1-r} "
        f"C {x1} {y1-r+k*r} {cx+k*r} {y1} {cx} {y1} "
        f"C {cx-k*r} {y1} {x0} {y1-r+k*r} {x0} {y1-r} Z"
    )
    fig.add_shape(type="path", path=path, fillcolor=fill,
                  line=dict(color=line, width=lw), layer="below")


def add_tank(fig, x, y, w, h, label, flow_label=None,
             color="#d9d2e9", line="#6c3483", label_size=8.0):
    fig.add_shape(type="rect", x0=x, y0=y, x1=x + w, y1=y + h,
                  fillcolor=color, line=dict(color=line, width=1.2), layer="below")
    cx, cy = x + w / 2.0, y + h
    rx, ry = w / 2.0, h * 0.16
    k = 0.5523
    path = (
        f"M {cx-rx} {cy} "
        f"C {cx-rx} {cy+k*ry} {cx-k*rx} {cy+ry} {cx} {cy+ry} "
        f"C {cx+k*rx} {cy+ry} {cx+rx} {cy+k*ry} {cx+rx} {cy} "
        f"C {cx+rx} {cy-k*ry} {cx+k*rx} {cy-ry} {cx} {cy-ry} "
        f"C {cx-k*rx} {cy-ry} {cx-rx} {cy-k*ry} {cx-rx} {cy} Z"
    )
    fig.add_shape(type="path", path=path, fillcolor=color,
                  line=dict(color=line, width=1.2), layer="below")
    fig.add_annotation(x=cx, y=y + h * 0.38, text=label, showarrow=False,
                       font=dict(size=label_size))
    if flow_label:
        fig.add_annotation(x=cx, y=y - 1.8, text=flow_label, showarrow=False,
                           font=dict(size=7.2, color="#444"))


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def interp_hex(c1, c2, t):
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_rgba(h, alpha=0.25):
    r, g, b = hex_to_rgb(h)
    return f"rgba({r},{g},{b},{alpha})"


def point_on_polyline(pts, frac):
    if frac <= 0:
        return pts[0]
    if frac >= 1:
        return pts[-1]
    lengths = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(lengths) or 1.0
    d = frac * total
    acc = 0.0
    for i, l in enumerate(lengths):
        if d <= acc + l:
            f = (d - acc) / l if l > 0 else 0.0
            x = pts[i][0] + f * (pts[i + 1][0] - pts[i][0])
            y = pts[i][1] + f * (pts[i + 1][1] - pts[i][1])
            return x, y
        acc += l
    return pts[-1]

# ============================================================
# 3D FURNACE
# ============================================================
def make_furnace_3d(outlet_temp=370):
    np.random.seed(7)
    n = 240
    bx = np.random.uniform(0.15, 0.85, n)
    by = np.random.uniform(0.15, 0.85, n)
    bz = np.random.uniform(0.02, 0.08, n)
    frames = []
    nf = 22
    for i in range(nf):
        t = i / nf
        z = bz + t * 0.85
        jx = bx + 0.02 * np.sin(2 * np.pi * t + bx * 12)
        jy = by + 0.02 * np.cos(2 * np.pi * t + by * 12)
        cv = np.clip(1 - z / 0.95, 0, 1)
        sizes = 6 + 10 * cv
        frames.append(go.Frame(
            data=[go.Scatter3d(x=jx, y=jy, z=z, mode="markers",
                               marker=dict(size=sizes, color=cv, colorscale="Hot",
                                           cmin=0, cmax=1, opacity=0.75),
                               showlegend=False)],
            name=str(i)
        ))
    fig = go.Figure(
        data=[go.Scatter3d(x=bx, y=by, z=bz, mode="markers",
                           marker=dict(size=10, color=np.ones(n), colorscale="Hot",
                                       cmin=0, cmax=1, opacity=0.75), name="Flames")],
        frames=frames
    )
    c = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    ex, ey, ez = [], [], []
    for a, b in edges:
        ex += [c[a,0], c[b,0], None]
        ey += [c[a,1], c[b,1], None]
        ez += [c[a,2], c[b,2], None]
    fig.add_trace(go.Scatter3d(x=ex, y=ey, z=ez, mode="lines",
                               line=dict(color="slategray", width=4), name="Furnace Shell"))
    t = np.linspace(0, 6 * np.pi, 350)
    fig.add_trace(go.Scatter3d(
        x=0.5 + 0.36 * np.cos(t), y=0.5 + 0.36 * np.sin(t),
        z=np.linspace(0.08, 0.95, 350), mode="lines",
        line=dict(color="gold", width=8), name="Crude Coil"
    ))
    fig.update_layout(
        scene=dict(
            xaxis=dict(range=[0, 1], visible=False),
            yaxis=dict(range=[0, 1], visible=False),
            zaxis=dict(range=[0, 1.2], title="Height", backgroundcolor="#111"),
            bgcolor="#111",
            camera=dict(eye=dict(x=1.5, y=1.5, z=1.1)),
        ),
        paper_bgcolor="#111", plot_bgcolor="#111",
        font=dict(color="white"), height=560, margin=dict(l=0, r=0, t=40, b=0),
        title=dict(text=f"3D Fired Heater — Coil Outlet ≈ {outlet_temp} °C",
                   font=dict(color="white")),
        updatemenus=[dict(
            type="buttons", showactive=False, x=0.02, y=0.05,
            buttons=[
                dict(label="▶ Play Fire", method="animate",
                     args=[None, dict(frame=dict(duration=60, redraw=True),
                                      fromcurrent=True, transition=dict(duration=0))]),
                dict(label="⏸ Pause", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False),
                                        mode="immediate")]),
            ]
        )],
    )
    return fig

# ============================================================
# ANIMATED REFINERY SCHEMATIC
# ============================================================
def make_refinery_schematic_animated(blend, mb, feed_bpd):
    fig = go.Figure()
    cdu = mb["CDU"]; vdu = mb["VDU"]; fcc = mb["FCC"]
    ref = mb["Reformer"]; hc = mb["Hydrocracker"]
    coker = mb["Coker"]; alk = mb["Alkylation"]; prods = mb["Products"]

    # ---------- CDU column ----------
    x0, x1, y0, y1 = 15, 27, 8, 80
    add_capsule(fig, x0, x1, y0, y1, "#aed6f1", "#2471a3", 2)
    zones = [
        ("Residue", 12, 24), ("VGO", 24, 36), ("Diesel", 36, 46),
        ("Kero", 46, 56), ("HN", 56, 64), ("LN", 64, 72),
        ("LPG", 72, 76)
    ]
    for cut, yb, yt in zones:
        fig.add_shape(type="rect", x0=x0 + 0.7, y0=yb, x1=x1 - 0.7, y1=yt,
                      fillcolor=CUT_COLORS[cut], opacity=0.42, line=dict(width=0))
    for y in np.arange(13, 76, 2.2):
        fig.add_shape(type="line", x0=x0 + 0.7, y0=y, x1=x1 - 0.7, y1=y,
                      line=dict(color="rgba(255,255,255,0.7)", width=0.7))
    for cut, yb, yt in zones:
        fig.add_shape(type="line", x0=x0 + 0.7, y0=yb, x1=x1 - 0.7, y1=yb,
                      line=dict(color="rgba(30,30,30,0.65)", width=1.3))
    for cut, yb, yt in zones:
        fig.add_annotation(x=x1 - 2.2, y=(yb + yt) / 2, text=CUT_TEMP[cut],
                           showarrow=False, font=dict(size=6.2, color="#111"),
                           bgcolor="rgba(255,255,255,0.35)")
    fig.add_annotation(x=21, y=43, text="Crude Distillation Unit (CDU)",
                       showarrow=False, textangle=-90, font=dict(size=10, color="#0b3c5d"))
    fig.add_annotation(x=7, y=34,
                       text=f"Crude Oil<br>{feed_bpd:,.0f} bpd<br>API {blend['API']:.1f}, S {blend['sulfur']:.2f}%",
                       showarrow=False, font=dict(size=8), bgcolor="rgba(255,255,255,0.8)")

    # ---------- Further-processing columns ----------
    add_capsule(fig, 34, 38, 64, 78, "#aed6f1", "#2471a3", 1.6)
    add_capsule(fig, 34, 38, 36, 50, "#aed6f1", "#2471a3", 1.6)
    add_capsule(fig, 34, 38, 12, 26, "#aed6f1", "#2471a3", 1.6)
    add_capsule(fig, 44, 48, 52, 62, "#aed6f1", "#2471a3", 1.4)
    fig.add_annotation(x=36, y=79.5, text="Further Processing\nNaphtha Reformer",
                       showarrow=False, font=dict(size=7.2))
    fig.add_annotation(x=36, y=51.5, text="Further Processing\nFCC / Hydrocracker",
                       showarrow=False, font=dict(size=7.2))
    fig.add_annotation(x=36, y=27.5, text="Further Processing\nVDU / Coker",
                       showarrow=False, font=dict(size=7.2))
    fig.add_annotation(x=46, y=63.5, text="Alkylation", showarrow=False, font=dict(size=7.2))

    for label, unit, x, y in [
        ("Reformer", "Reformer", 36, 62),
        ("FCC", "FCC", 36, 34),
        ("HCU", "Hydrocracker", 40.5, 34),
        ("Coker", "Coker", 36, 10),
        ("Alkyl", "Alkylation", 46, 50),
    ]:
        util = 100.0 * mb["Feeds"][unit] / UNIT_CAPACITY[unit]
        fig.add_annotation(x=x, y=y, text=f"{label} {util:.0f}%", showarrow=False,
                           font=dict(size=6.2, color="#1a5276"))

    # ---------- Intermediate tanks ----------
    int_x, int_w, int_h = 52, 8, 5.5
    int_tanks = [
        ("LPG", 72, prods["LPG"], "#f5b7b1"),
        ("Naphtha", 63, cdu["LN"], "#fad7a0"),
        ("Reformate", 54, ref["Reformate"], "#f9e79f"),
        ("Gasoline comp.", 45,
         fcc["FCC_Gasoline"] + alk["Alkylate"] + hc["HC_Naphtha"] + coker["Coker_Naphtha"],
         "#a9dfbf"),
        ("Jet / Kero", 36, cdu["Kero"], "#d2e68a"),
        ("Diesel / LCO", 27,
         cdu["Diesel"] + hc["HC_Diesel"] + fcc["LCO"] + coker["Coker_GasOil"], "#a3e4d7"),
        ("Fuel Oil / AGO", 18, vdu["FuelOil"], "#d7bde2"),
        ("Coke / Residue", 9, fcc["Coke"] + coker["Coker_Coke"], "#bdc3c7"),
    ]
    for label, yb, flow, col in int_tanks:
        add_tank(fig, int_x, yb, int_w, int_h, label,
                 flow_label=f"{flow:,.0f} bpd", color=col, line="#6c3483", label_size=7.2)

    # ---------- Finished tanks ----------
    fin_x, fin_w, fin_h = 78, 10, 5.5
    fin_tanks = [
        ("Fuel Gas", 76, prods["FuelGas"], "#d6eaf8"),
        ("LPG", 66, prods["LPG"], "#f5b7b1"),
        ("Gasoline", 56, prods["Gasoline"], "#a9dfbf"),
        ("Jet / Kero", 46, prods["JetKero"], "#d2e68a"),
        ("Diesel", 36, prods["Diesel"], "#a3e4d7"),
        ("Fuel Oil", 26, prods["FuelOil"], "#d7bde2"),
        ("Coke", 16, prods["Coke"], "#bdc3c7"),
    ]
    for label, yb, flow, col in fin_tanks:
        add_tank(fig, fin_x, yb, fin_w, fin_h, label,
                 flow_label=f"{flow:,.0f} bpd", color=col, line="#566573", label_size=7.6)

    # ---------- Streams (paths for particles) ----------
    streams = []

    def add_stream(name, pts, color, flow, n=None, gradient=None):
        if flow <= 0:
            return
        if n is None:
            n = max(2, min(5, int(flow / 8000) + 1))
        streams.append(dict(name=name, pts=pts, color=color, flow=flow,
                            n=n, gradient=gradient))

    # main feeds / draws
    add_stream("Crude feed", [(2, 30), (15, 30)], "#1a5276", feed_bpd, n=5)
    add_stream("Overhead gas", [(21, 80), (21, 88), (96, 88)], "#1f618d",
               cdu["LPG"] + prods["FuelGas"], n=5)
    add_stream("CDU LPG", [(27, 74), (52, 74.75)], "#c0392b", cdu["LPG"], n=3)
    add_stream("CDU LN", [(27, 68), (48, 68), (48, 65.75), (52, 65.75)],
               "#d35400", cdu["LN"], n=3)
    add_stream("CDU HN", [(27, 60), (30, 60), (30, 70), (34, 70)],
               "#b7950b", cdu["HN"], n=3)
    add_stream("CDU Kero", [(27, 51), (48, 51), (48, 38.75), (52, 38.75)],
               "#6c9a00", cdu["Kero"], n=3)
    add_stream("CDU Diesel", [(27, 41), (46, 41), (46, 29.75), (52, 29.75)],
               "#148f77", cdu["Diesel"], n=3)
    add_stream("CDU VGO", [(27, 30), (30, 30), (30, 44), (34, 44)],
               "#7d3c98", cdu["VGO"], n=3)
    add_stream("CDU Residue", [(27, 16), (30, 16), (30, 20), (34, 20)],
               "#2c3e50", cdu["Residue"], n=3)

    # Reformer
    add_stream("Reformate", [(38, 74), (48, 74), (48, 56.75), (52, 56.75)],
               "#b9770e", ref["Reformate"], n=3)
    add_stream("Ref LPG", [(38, 77), (41, 77), (41, 60), (44, 60)],
               "#c0392b", ref["Ref_LPG"], n=2)
    add_stream("Ref H2", [(38, 78), (40, 78), (40, 88)],
               "#566573", ref["Ref_H2"], n=2)

    # FCC / HCU
    add_stream("FCC Gasoline", [(38, 48), (46, 48), (46, 47.75), (52, 47.75)],
               "#117a65", fcc["FCC_Gasoline"], n=3)
    add_stream("FCC LCO", [(38, 46), (44, 46), (44, 29.75), (52, 29.75)],
               "#148f77", fcc["LCO"], n=3)
    add_stream("FCC LPG", [(38, 44), (42, 44), (42, 56), (44, 56)],
               "#c0392b", fcc["FCC_LPG"], n=2)
    add_stream("FCC Coke", [(38, 42), (40, 42), (40, 11.75), (52, 11.75)],
               "#5d6d7e", fcc["Coke"], n=2)
    add_stream("FCC Fuel Gas", [(38, 40), (39, 40), (39, 88)],
               "#566573", fcc["FuelGas"], n=2)
    add_stream("HC Naphtha", [(38, 38), (47, 38), (47, 47.75), (52, 47.75)],
               "#117a65", hc["HC_Naphtha"], n=3)
    add_stream("HC Diesel", [(38, 36), (43, 36), (43, 29.75), (52, 29.75)],
               "#148f77", hc["HC_Diesel"], n=3)
    add_stream("HC LPG", [(38, 37), (41, 37), (41, 54), (44, 54)],
               "#c0392b", hc["HC_LPG"], n=2)

    # VDU / Coker
    add_stream("VDU LVGO/HVGO", [(38, 24), (42, 24), (42, 44), (38, 44)],
               "#7d3c98", vdu["LVGO"] + vdu["HVGO"], n=3)
    add_stream("Coker Naphtha", [(38, 24), (45, 24), (45, 45), (52, 47.75)],
               "#117a65", coker["Coker_Naphtha"], n=3)
    add_stream("Coker Gasoil", [(38, 22), (42, 22), (42, 29.75), (52, 29.75)],
               "#148f77", coker["Coker_GasOil"], n=3)
    add_stream("Coker Coke", [(38, 18), (46, 18), (46, 11.75), (52, 11.75)],
               "#5d6d7e", coker["Coker_Coke"], n=2)
    add_stream("Fuel Oil", [(38, 14), (48, 14), (48, 20.75), (52, 20.75)],
               "#424949", vdu["FuelOil"], n=2)
    add_stream("Coker Gas", [(38, 13), (39.5, 13), (39.5, 88)],
               "#566573", coker["Coker_Gas"], n=2)

    # Alkylation
    add_stream("Alkylate", [(48, 58), (52, 58), (52, 47.75)],
               "#117a65", alk["Alkylate"], n=3)
    add_stream("Alk LPG", [(48, 60), (50, 60), (50, 74.75), (52, 74.75)],
               "#c0392b", alk["Alk_LPG"], n=2)

    # Blending lines
    blend_links = [
        ((60, 74.75), (78, 68.75), "#c0392b", prods["LPG"]),
        ((60, 65.75), (78, 58.75), "#d35400", cdu["LN"]),
        ((60, 56.75), (78, 58.75), "#b9770e", ref["Reformate"]),
        ((60, 47.75), (78, 58.75), "#117a65",
         fcc["FCC_Gasoline"] + alk["Alkylate"] + hc["HC_Naphtha"] + coker["Coker_Naphtha"]),
        ((60, 38.75), (78, 48.75), "#6c9a00", cdu["Kero"]),
        ((60, 29.75), (78, 38.75), "#148f77",
         cdu["Diesel"] + hc["HC_Diesel"] + fcc["LCO"] + coker["Coker_GasOil"]),
        ((60, 20.75), (78, 28.75), "#424949", vdu["FuelOil"]),
        ((60, 11.75), (78, 18.75), "#5d6d7e", fcc["Coke"] + coker["Coker_Coke"]),
    ]
    for (a, b, col, flow) in blend_links:
        add_stream("Blend", [a, b], col, flow, n=2)
    add_stream("Fuel gas header", [(70, 88), (83, 88), (83, 81.5)],
               "#566573", prods["FuelGas"], n=3)

    # Vapour rising through CDU trays (multiple vertical paths)
    for x in [17.0, 18.5, 20.0, 21.5, 23.0]:
        add_stream("Vapour", [(x, 10), (x, 78)], "#85c1e9",
                   feed_bpd, n=4, gradient=("#f39c12", "#85c1e9"))

    # Static faint route lines
    for s in streams:
        for i in range(len(s["pts"]) - 1):
            fig.add_shape(
                type="line",
                x0=s["pts"][i][0], y0=s["pts"][i][1],
                x1=s["pts"][i + 1][0], y1=s["pts"][i + 1][1],
                line=dict(color=hex_rgba(s["color"], 0.16), width=0.8),
                layer="below"
            )

    # Stream labels for clarity (major streams)
    label_specs = [
        (29, 76.5, f"LPG {cdu['LPG']:,.0f}", "#c0392b"),
        (29, 66.5, f"LN {cdu['LN']:,.0f}", "#d35400"),
        (29, 62, f"HN {cdu['HN']:,.0f}", "#b7950b"),
        (29, 53, f"Kero {cdu['Kero']:,.0f}", "#6c9a00"),
        (29, 43, f"Diesel {cdu['Diesel']:,.0f}", "#148f77"),
        (29, 32, f"VGO {cdu['VGO']:,.0f}", "#7d3c98"),
        (29, 18, f"Residue {cdu['Residue']:,.0f}", "#2c3e50"),
    ]
    for x, y, txt, col in label_specs:
        fig.add_annotation(x=x, y=y, text=txt, showarrow=False,
                           font=dict(size=6.8, color=col),
                           bgcolor="rgba(255,255,255,0.7)")

    # ---------- Particles ----------
    def build_particles(t):
        xs, ys, cols, sizes = [], [], [], []
        for s in streams:
            for k in range(s["n"]):
                frac = (t + k / s["n"]) % 1.0
                px, py = point_on_polyline(s["pts"], frac)
                xs.append(px); ys.append(py)
                if s.get("gradient"):
                    c = interp_hex(s["gradient"][0], s["gradient"][1], frac)
                else:
                    c = s["color"]
                cols.append(c)
                sizes.append(5 + 2 * min(1.0, s["flow"] / 50000.0))
        return xs, ys, cols, sizes

    xs0, ys0, cols0, sizes0 = build_particles(0.0)
    fig.add_trace(go.Scatter(
        x=xs0, y=ys0, mode="markers",
        marker=dict(size=sizes0, color=cols0, opacity=0.88),
        showlegend=False, name="Flow particles", hoverinfo="skip"
    ))

    n_frames = 24
    frames = []
    for fi in range(n_frames):
        t = (fi + 1) / n_frames
        xs, ys, cols, sizes = build_particles(t)
        frames.append(go.Frame(
            data=[go.Scatter(
                x=xs, y=ys, mode="markers",
                marker=dict(size=sizes, color=cols, opacity=0.88),
                showlegend=False, name="Flow particles", hoverinfo="skip"
            )],
            name=str(fi + 1)
        ))
    fig.frames = frames

    fig.update_layout(
        xaxis=dict(range=[0, 100], visible=False),
        yaxis=dict(range=[0, 100], visible=False),
        height=1000, margin=dict(l=5, r=5, t=50, b=5),
        title="Animated Refinery Schematic — Vapour Rising Through CDU Trays & Flows to Units / Tanks",
        plot_bgcolor="#fbfcfd", paper_bgcolor="white",
        updatemenus=[dict(
            type="buttons", showactive=False, x=0.02, y=0.04,
            buttons=[
                dict(label="▶ Play flow", method="animate",
                     args=[None, dict(frame=dict(duration=90, redraw=True),
                                      fromcurrent=True, transition=dict(duration=0))]),
                dict(label="⏸ Pause", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False),
                                        mode="immediate")]),
            ]
        )],
    )
    return fig

# ============================================================
# CDU TRAY DETAIL
# ============================================================
def make_cdu_tray_detail(blend, mb, feed_bpd):
    fig = go.Figure()
    cdu = mb["CDU"]
    x0, x1, y0, y1 = 35, 55, 5, 95
    add_capsule(fig, x0, x1, y0, y1, "#aed6f1", "#2471a3", 2.2)

    zones = [
        ("Residue", 5, 26), ("VGO", 26, 40), ("Diesel", 40, 54),
        ("Kero", 54, 66), ("HN", 66, 76), ("LN", 76, 85),
        ("LPG", 85, 92)
    ]
    for cut, yb, yt in zones:
        fig.add_shape(type="rect", x0=x0 + 0.8, y0=yb, x1=x1 - 0.8, y1=yt,
                      fillcolor=CUT_COLORS[cut], opacity=0.40, line=dict(width=0))
    tray_ys = np.linspace(8, 92, 24)
    for i, y in enumerate(tray_ys):
        fig.add_shape(type="line", x0=x0 + 0.8, y0=y, x1=x1 - 0.8, y1=y,
                      line=dict(color="rgba(255,255,255,0.85)", width=1.1))
        if i % 2 == 0:
            fig.add_annotation(x=x0 - 2.0, y=y, text=f"Tray {i+1}", showarrow=False,
                               font=dict(size=6.2, color="#333"))
    for cut, yb, yt in zones:
        fig.add_shape(type="line", x0=x0 + 0.8, y0=yb, x1=x1 - 0.8, y1=yb,
                      line=dict(color="rgba(20,20,20,0.75)", width=1.6))
    for cut, yb, yt in zones:
        fig.add_annotation(x=x1 - 2.2, y=(yb + yt) / 2, text=CUT_TEMP[cut],
                           showarrow=False, font=dict(size=7.6, color="#111"),
                           bgcolor="rgba(255,255,255,0.45)")

    draw_info = [
        ("LPG", 88.5, 40), ("LN", 80.5, 110), ("HN", 71, 160),
        ("Kero", 60, 210), ("Diesel", 47, 280), ("VGO", 33, 340), ("Residue", 15.5, 370)
    ]
    for cut, ym, temp in draw_info:
        flow = cdu[cut]
        yld = blend[cut]
        fig.add_shape(type="line", x0=x1, y0=ym, x1=72, y1=ym,
                      line=dict(color=CUT_COLORS[cut], width=2.0))
        fig.add_annotation(x=73.5, y=ym,
                           text=f"<b>{cut}</b> — {temp} °C<br>{yld:.1f} wt% | {flow:,.0f} bpd",
                           showarrow=False, font=dict(size=8.2),
                           bgcolor="rgba(255,255,255,0.85)", bordercolor=CUT_COLORS[cut])
    fig.add_shape(type="line", x0=8, y0=15.5, x1=x0, y1=15.5,
                  line=dict(color="#1a5276", width=2.5))
    fig.add_annotation(x=7, y=24,
                       text=f"Crude Feed<br>{feed_bpd:,.0f} bpd<br>T ≈ 370 °C",
                       showarrow=False, font=dict(size=9),
                       bgcolor="rgba(255,255,255,0.85)")
    fig.add_shape(type="line", x0=45, y0=95, x1=45, y1=99,
                  line=dict(color="#1f618d", width=2.2))
    fig.add_shape(type="line", x0=45, y0=99, x1=85, y1=99,
                  line=dict(color="#1f618d", width=2.2))
    fig.add_annotation(x=65, y=101.5, text="Off-gas / LPG to gas plant",
                       showarrow=False, font=dict(size=10, color="#1f618d"))
    fig.add_annotation(x=45, y=46, text="Crude Distillation Unit",
                       showarrow=False, textangle=-90, font=dict(size=14, color="#0b3c5d"))
    fig.update_layout(
        xaxis=dict(range=[0, 100], visible=False),
        yaxis=dict(range=[0, 104], visible=False),
        height=920, margin=dict(l=5, r=5, t=50, b=5),
        title="CDU Tray Detail — 24 Trays, Cut Zones, Temperatures & Side-Draw Mass Flows",
        plot_bgcolor="#fbfcfd", paper_bgcolor="white",
    )
    return fig

# ============================================================
# SIDEBAR
# ============================================================
st.sidebar.title("🛢️ Refinery Simulator")
st.sidebar.markdown(
    "**Dr. Amjad A Shah**  \n"
    "BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng  \n"
    "📧 petromentor1@gmail.com"
)
st.sidebar.markdown("---")

st.sidebar.header("Feed & Blending")
feed_input = st.sidebar.slider(
    "Crude feed rate (bpd)", min_value=10_000, max_value=200_000,
    value=100_000, step=5_000, key="sb_feed"
)
base_crude = st.sidebar.selectbox("Base crude", list(CRUDES.keys()), index=0, key="sb_base")
enable_blend = st.sidebar.toggle("Enable crude blending", value=True, key="sb_blend_on")

partner1 = base_crude
ratio1 = 0
partner2 = "—none—"
ratio2 = 0
if enable_blend:
    partner1 = st.sidebar.selectbox(
        "Crude B", list(CRUDES.keys()),
        index=list(CRUDES.keys()).index("Plutonio (Angola)"), key="sb_partner1"
    )
    ratio1 = st.sidebar.slider("Crude B share (%)", 0, 100, 30, 5, key="sb_ratio1")
    partner2 = st.sidebar.selectbox(
        "Crude C", ["—none—"] + list(CRUDES.keys()), index=0, key="sb_partner2"
    )
    ratio2 = st.sidebar.slider("Crude C share (%)", 0, 100, 0, 5, key="sb_ratio2")

autofeed = st.sidebar.toggle("Run at max feasible feed for this blend", value=False, key="sb_autofeed")
show_signature = st.sidebar.toggle("Show signature in footer", value=True, key="sb_sig")

# ---------- Refinery capacities (graphical sliders) ----------
with st.sidebar.expander("🏭 Refinery design capacities (bpd)", expanded=False):
    cap_cdu = st.slider("CDU capacity", 80_000, 250_000, 150_000, 5_000, key="cap_cdu")
    cap_vdu = st.slider("VDU capacity", 40_000, 150_000, 70_000, 5_000, key="cap_vdu")
    cap_fcc = st.slider("FCC capacity", 15_000, 80_000, 38_000, 1_000, key="cap_fcc")
    cap_ref = st.slider("Reformer capacity", 5_000, 40_000, 18_000, 1_000, key="cap_ref")
    cap_hcu = st.slider("Hydrocracker capacity", 10_000, 80_000, 35_000, 1_000, key="cap_hcu")
    cap_coker = st.slider("Coker capacity", 5_000, 60_000, 30_000, 1_000, key="cap_coker")
    cap_alk = st.slider("Alkylation capacity", 2_000, 30_000, 12_000, 500, key="cap_alk")

UNIT_CAPACITY = {
    "CDU": cap_cdu, "VDU": cap_vdu, "FCC": cap_fcc, "Reformer": cap_ref,
    "Hydrocracker": cap_hcu, "Coker": cap_coker, "Alkylation": cap_alk,
}

# Build blend components
if enable_blend:
    remaining = max(0, 100 - ratio1 - ratio2)
    components = [(base_crude, remaining / 100.0)]
    if ratio1 > 0:
        components.append((partner1, ratio1 / 100.0))
    if partner2 != "—none—" and ratio2 > 0:
        components.append((partner2, ratio2 / 100.0))
else:
    components = [(base_crude, 1.0)]

blend_unit = blend_crudes(components, 1.0)
mb_unit = material_balance(blend_unit, 1.0)
ratios_curr = {u: UNIT_CAPACITY[u] / mb_unit["Feeds"][u] for u in UNIT_CAPACITY if mb_unit["Feeds"][u] > 0}
Fmax_curr = min(ratios_curr.values())
bottleneck_curr = min(ratios_curr, key=ratios_curr.get)

effective_feed = Fmax_curr if autofeed else float(feed_input)
st.sidebar.caption(
    f"Feasible max feed for this blend: **{Fmax_curr:,.0f} bpd**  \n"
    f"Bottleneck: **{bottleneck_curr}**  \n"
    f"Effective feed used: **{effective_feed:,.0f} bpd**"
)

blend = blend_crudes(components, effective_feed)
mb = material_balance(blend, effective_feed)
util_df = utilization_table(mb)

# ============================================================
# HEADER
# ============================================================
st.markdown('<h1 class="main-title">Refinery Simulator — Animated Flows, Blending & Material Balance</h1>',
            unsafe_allow_html=True)
st.markdown('<p class="signature-line">Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng — '
            'petromentor1@gmail.com</p>', unsafe_allow_html=True)

# ============================================================
# TABS
# ============================================================
t_vis, t_blend, t_mb, t_util, t_opt, t_io = st.tabs([
    "🔥 Refinery Visuals", "🧪 Crude & Blending", "📊 Material Balance",
    "⚙️ Utilization", "🎯 Optimum Blend", "📁 Excel / Report"
])

# ------------------------------------------------------------
# TAB 1 — VISUALS
# ------------------------------------------------------------
with t_vis:
    st.subheader("Animated Refinery Production Schematic")
    st.caption("Use the ▶ Play flow button inside the chart to animate vapour rising through the CDU trays "
               "and product streams moving to the further-processing units and tanks.")
    st.plotly_chart(make_refinery_schematic_animated(blend, mb, effective_feed), use_container_width=True)
    col_a, col_b = st.columns([1, 1.2])
    with col_a:
        st.plotly_chart(make_furnace_3d(outlet_temp=370), use_container_width=True)
    with col_b:
        st.plotly_chart(make_cdu_tray_detail(blend, mb, effective_feed), use_container_width=True)

# ------------------------------------------------------------
# TAB 2 — CRUDE & BLENDING
# ------------------------------------------------------------
with t_blend:
    st.subheader("Crude Assay & Blend Composition")
    left, right = st.columns([1, 1])
    with left:
        st.markdown("**Blend recipe (normalised)**")
        total_w = sum(f for _, f in components) or 1.0
        df_recipe = pd.DataFrame([
            dict(Crude=n, Share_pct=round(100 * f / total_w, 1))
            for n, f in components
        ])
        st.dataframe(df_recipe, use_container_width=True, hide_index=True)

        rows = []
        for n, _ in components:
            c = CRUDES[n]
            rows.append({"Crude": n, "API": c["API"], "Sulfur wt%": c["sulfur"],
                         **{k: c[k] for k in CUTS}, "$/bbl": c["price"]})
        rows.append({
            "Crude": "▶ BLEND",
            "API": round(blend["API"], 2),
            "Sulfur wt%": round(blend["sulfur"], 3),
            **{k: round(blend[k], 2) for k in CUTS},
            "$/bbl": round(blend["price"], 2),
        })
        st.markdown("**Assays (wt%)**")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    with right:
        bpd_cuts = [mb["CDU"][k] for k in CUTS]
        fig_y = go.Figure(go.Bar(
            x=CUTS, y=bpd_cuts,
            text=[f"{v:,.0f} bpd<br>({p:.1f}%)" for v, p in zip(bpd_cuts, [blend[k] for k in CUTS])],
            textposition="outside",
            marker=dict(color=[CUT_COLORS[k] for k in CUTS])
        ))
        fig_y.update_layout(height=420, yaxis_title="bbl/day",
                            title="CDU Cut Yields from Blended Crude")
        st.plotly_chart(fig_y, use_container_width=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Blend API", f"{blend['API']:.2f}")
        c2.metric("Blend sulfur", f"{blend['sulfur']:.3f} wt%")
        c3.metric("Blended cost", f"${blend['price']:.2f}/bbl")

# ------------------------------------------------------------
# TAB 3 — MATERIAL BALANCE
# ------------------------------------------------------------
with t_mb:
    st.subheader("Material Balance — CDU → VDU → Downstream Units")
    st.caption(
        f"Effective feed = {effective_feed:,.0f} bpd. Closure = "
        f"{mb['Products']['Closure']:,.0f} bpd "
        f"({100 * mb['Products']['Closure'] / effective_feed:.2f}% of feed)."
    )
    show_all = st.toggle("Show all unit tables", value=True, key="mb_show_all")
    if show_all:
        st.markdown("#### 1. Crude Distillation Unit (CDU)")
        cdu_df = pd.DataFrame([
            {"Cut": k, "Yield wt%": round(blend[k], 2),
             "Mass flow (bpd)": round(mb["CDU"][k], 0)}
            for k in CUTS
        ])
        st.dataframe(cdu_df, use_container_width=True, hide_index=True)

        st.markdown("#### 2. Vacuum Distillation Unit (VDU)")
        vdu_df = pd.DataFrame([
            {"Product": k, "Flow (bpd)": round(v, 0)}
            for k, v in mb["VDU"].items()
        ])
        st.dataframe(vdu_df, use_container_width=True, hide_index=True)

        for title, key in [
            ("3. Fluid Catalytic Cracker (FCC)", "FCC"),
            ("4. Catalytic Reformer", "Reformer"),
            ("5. Hydrocracker", "Hydrocracker"),
            ("6. Delayed Coker", "Coker"),
            ("7. Alkylation", "Alkylation"),
        ]:
            st.markdown(f"#### {title}")
            st.caption(f"Feed = {mb['Feeds'][key]:,.0f} bpd")
            st.dataframe(pd.DataFrame([
                {"Product": k, "Flow (bpd)": round(v, 0)}
                for k, v in mb[key].items()
            ]), use_container_width=True, hide_index=True)

        st.markdown("#### 8. Final Product Pools")
        prod_df = pd.DataFrame([
            {"Product": k, "Flow (bpd)": round(mb["Products"][k], 0),
             "Yield wt% of crude": round(100 * mb["Products"][k] / effective_feed, 2)}
            for k in PRODUCT_PRICES.keys()
        ])
        st.dataframe(prod_df, use_container_width=True, hide_index=True)
        st.metric("Losses (bpd)", f"{mb['Products']['Losses']:,.0f}")

    pp = {k: mb["Products"][k] for k in PRODUCT_PRICES.keys()}
    fig_p = go.Figure(go.Bar(x=list(pp.keys()), y=list(pp.values()),
                             marker_color=["#e67e22", "#27ae60", "#2980b9",
                                           "#8e44ad", "#7f8c8d", "#34495e", "#16a085"]))
    fig_p.update_layout(title="Final product slate", height=400, yaxis_title="bpd")
    st.plotly_chart(fig_p, use_container_width=True)

# ------------------------------------------------------------
# TAB 4 — UTILIZATION
# ------------------------------------------------------------
with t_util:
    st.subheader("Unit Utilization vs. Design Capacity")
    st.dataframe(util_df, use_container_width=True, hide_index=True)

    fig_u = go.Figure()
    fig_u.add_trace(go.Bar(
        x=util_df["Unit"], y=util_df["Utilization_pct"],
        text=[f"{v:.1f}%" for v in util_df["Utilization_pct"]],
        textposition="outside",
        marker=dict(color=["#2ecc71" if v <= 100 else "#e74c3c"
                           for v in util_df["Utilization_pct"]])
    ))
    fig_u.add_hline(y=100, line_dash="dash", line_color="red",
                    annotation_text="Design capacity")
    fig_u.update_layout(height=420, yaxis_title="Utilization %",
                        title="Utilization of each refinery unit")
    st.plotly_chart(fig_u, use_container_width=True)

    st.info(
        f"Current blend: max feasible feed = **{Fmax_curr:,.0f} bpd**, "
        f"bottleneck = **{bottleneck_curr}**. "
        f"Effective feed used = **{effective_feed:,.0f} bpd**."
    )

    st.markdown("---")
    st.markdown("### Blending impact: single-crude vs blended")
    compare = st.toggle("Compare with single-crude base", value=True, key="util_compare")
    if compare:
        base_sel = st.selectbox("Single-crude base for comparison",
                                list(CRUDES.keys()),
                                index=list(CRUDES.keys()).index(base_crude),
                                key="util_base_sel")
        base_single = blend_crudes([(base_sel, 1.0)], effective_feed)
        mb_single = material_balance(base_single, effective_feed)
        util_single = utilization_table(mb_single)

        hv_single = (mb_single["Products"]["Gasoline"] +
                     mb_single["Products"]["Diesel"] +
                     mb_single["Products"]["JetKero"])
        hv_blend = (mb["Products"]["Gasoline"] +
                    mb["Products"]["Diesel"] +
                    mb["Products"]["JetKero"])
        c1, c2, c3 = st.columns(3)
        c1.metric("High-value products — single", f"{hv_single:,.0f} bpd")
        c2.metric("High-value products — blend", f"{hv_blend:,.0f} bpd")
        c3.metric("Delta", f"{hv_blend - hv_single:+,.0f} bpd")

        cmp_df = util_single.merge(util_df, on="Unit", suffixes=("_single", "_blend"))
        cmp_df["delta_pct"] = cmp_df["Utilization_pct_blend"] - cmp_df["Utilization_pct_single"]
        st.dataframe(cmp_df[["Unit", "Utilization_pct_single", "Utilization_pct_blend",
                             "delta_pct"]].round(1),
                     use_container_width=True, hide_index=True)

# ------------------------------------------------------------
# TAB 5 — OPTIMUM BLEND
# ------------------------------------------------------------
with t_opt:
    st.subheader("🎯 Optimum Blend — Maximising Capacity Utilisation")
    with st.expander("Optimisation logic — how the optimum is found", expanded=True):
        st.markdown("""
        **1. Unit feeds scale linearly with crude feed for a fixed blend.**  
        For blend fraction vector **w**, each unit feed per barrel is `f_u(w)`
        (CDU = 1; VDU = residue yield; FCC = HCU = 0.5·(VGO + 0.55·Residue);
        Coker = 0.405·Residue; Reformer = HN; Alkylation = 0.15·FCC + 0.12·HN + 0.15·HCU).

        **2. Maximum feasible feed for a blend:**
        """)
        st.latex(r"F_{max}(\mathbf{w}) = \min_u \frac{Capacity_u}{f_u(\mathbf{w})}")
        st.markdown("""
        The unit achieving the minimum is the **bottleneck**. At `F_max` the
        bottleneck is at 100% utilisation and all other units are below 100%.

        **3. Blending changes the bottleneck.**  
        Heavy crudes (Kuito, Dalia, Maya) raise residue/VGO → VDU, Coker, HCU and
        FCC load, lowering `F_max`. Light crudes (WTI, Plutonio, Saharan Blend)
        reduce residue/VGO and relieve those units, allowing the CDU to reach
        100% utilisation.

        **4. Search.** The simplex of blend fractions is searched on a 5% grid
        (10% for 4 crudes). Objective options:
        - *Maximise throughput*: maximise `F_max(w)`; ties broken by daily gross margin.
        - *Maximise daily gross margin*: maximise `F_max(w) × (GPW(w) − crude cost(w))`.

        **5. Constraints.** All unit feeds ≤ design capacity; CDU ≤ design capacity;
        blend fractions sum to 1; no negative flows.
        """)

    opt_default = list(dict.fromkeys([base_crude, "Plutonio (Angola)", "Dalia (Angola)"]))
    opt_crudes = st.multiselect(
        "Crudes to consider (max 4)", list(CRUDES.keys()),
        default=opt_default, key="opt_crudes"
    )
    if len(opt_crudes) == 0:
        opt_crudes = [base_crude]
    if len(opt_crudes) > 4:
        st.warning("Using the first 4 selected crudes for the grid search.")
        opt_crudes = opt_crudes[:4]

    objective = st.radio(
        "Optimisation objective",
        ["Maximise throughput (capacity utilisation)", "Maximise daily gross margin"],
        horizontal=True, key="opt_obj"
    )
    obj_key = "throughput" if objective.startswith("Maximise throughput") else "margin"
    step = 5 if len(opt_crudes) <= 3 else 10

    best, all_results = optimize_blend(opt_crudes, obj_key, step)

    if best is None:
        st.error("No feasible recipe found.")
    else:
        recipe_txt = " + ".join(f"{p:.0f}% {n}" for n, p in best["recipe"])
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Optimum recipe", recipe_txt)
        c2.metric("Max feasible feed", f"{best['Fmax']:,.0f} bpd")
        c3.metric("Bottleneck unit", best["bottleneck"])
        c4.metric("Daily gross margin", f"${best['daily_margin']:,.0f}")

        def apply_opt(recipe):
            st.session_state["sb_base"] = recipe[0][0]
            st.session_state["sb_blend_on"] = True
            if len(recipe) >= 2:
                st.session_state["sb_partner1"] = recipe[1][0]
                st.session_state["sb_ratio1"] = int(round(recipe[1][1]))
            else:
                st.session_state["sb_partner1"] = recipe[0][0]
                st.session_state["sb_ratio1"] = 0
            if len(recipe) >= 3:
                st.session_state["sb_partner2"] = recipe[2][0]
                st.session_state["sb_ratio2"] = int(round(recipe[2][1]))
            else:
                st.session_state["sb_partner2"] = "—none—"
                st.session_state["sb_ratio2"] = 0

        st.button("Apply optimum blend to sidebar", on_click=apply_opt,
                  args=(best["recipe"],), key="opt_apply_btn")
        if len(best["recipe"]) >= 4:
            st.caption("Note: sidebar supports base + 2 partners; the 4th component "
                       "is omitted when applying — reduce to 3 crudes for exact transfer.")

        mb_opt = material_balance(best["blend"], best["Fmax"])
        util_opt = utilization_table(mb_opt)
        st.markdown("#### Unit utilisation at optimum (feed = max feasible)")
        st.dataframe(util_opt, use_container_width=True, hide_index=True)

        fig_opt = go.Figure(go.Bar(
            x=util_opt["Unit"], y=util_opt["Utilization_pct"],
            text=[f"{v:.1f}%" for v in util_opt["Utilization_pct"]],
            textposition="outside",
            marker=dict(color=["#2ecc71" if v <= 100 else "#e74c3c"
                               for v in util_opt["Utilization_pct"]])
        ))
        fig_opt.add_hline(y=100, line_dash="dash", line_color="red")
        fig_opt.update_layout(height=400, yaxis_title="Utilisation %",
                              title="Optimum blend — unit utilisation")
        st.plotly_chart(fig_opt, use_container_width=True)

        st.markdown("### Current blend vs optimum")
        cur_hv = (mb["Products"]["Gasoline"] + mb["Products"]["Diesel"] + mb["Products"]["JetKero"])
        opt_hv = (mb_opt["Products"]["Gasoline"] + mb_opt["Products"]["Diesel"] + mb_opt["Products"]["JetKero"])
        cur_gpw = sum(mb["Products"][k] * PRODUCT_PRICES[k] for k in PRODUCT_PRICES) / effective_feed
        cur_margin = (cur_gpw - blend["price"]) * effective_feed
        c1, c2, c3 = st.columns(3)
        c1.metric("Current F_max", f"{Fmax_curr:,.0f} bpd")
        c2.metric("Optimum F_max", f"{best['Fmax']:,.0f} bpd",
                  delta=f"{best['Fmax'] - Fmax_curr:+,.0f}")
        c3.metric("Current bottleneck", bottleneck_curr)
        c4, c5, c6 = st.columns(3)
        c4.metric("Current daily margin", f"${cur_margin:,.0f}")
        c5.metric("Optimum daily margin", f"${best['daily_margin']:,.0f}",
                  delta=f"${best['daily_margin'] - cur_margin:+,.0f}")
        c6.metric("High-value delta", f"{opt_hv - cur_hv:+,.0f} bpd")

        with st.expander("Why this optimum? — bottleneck diagnosis", expanded=True):
            st.markdown(f"""
            - **Current blend bottleneck:** `{bottleneck_curr}` at
              `{100 * Fmax_curr * mb_unit['Feeds'][bottleneck_curr] / UNIT_CAPACITY[bottleneck_curr]:.1f}%` utilisation,
              limiting feed to **{Fmax_curr:,.0f} bpd**.
            - **Optimum recipe:** {recipe_txt}.
            - **Optimum bottleneck:** `{best['bottleneck']}` — at `F_max` this unit reaches 100%.
            - **Mechanism:** blending changes the CDU cut slate. Heavy crudes raise
              residue and VGO, loading VDU / Coker / HCU / FCC; light crudes lower
              them. The optimiser selects the mix that keeps every unit at or below
              design capacity while pushing CDU utilisation to the highest feasible value.
            - **Throughput gain:** {best['Fmax'] - Fmax_curr:+,.0f} bpd
              ({(best['Fmax'] / Fmax_curr - 1) * 100:+.1f}%).
            - **Daily margin change:** ${best['daily_margin'] - cur_margin:+,.0f}.
            """)

# ------------------------------------------------------------
# TAB 6 — EXCEL / REPORT
# ------------------------------------------------------------
with t_io:
    st.subheader("Excel Assay Upload, Material Balance Export & Optimisation Report")
    st.markdown("#### Upload a crude assay (.xlsx)")
    st.caption(
        "Format 1 (horizontal): one row with columns "
        "`Name, API, Sulfur, LPG, LN, HN, Kero, Diesel, VGO, Residue` (wt%). "
        "Format 2 (vertical): two columns `Cut, Yield`."
    )
    uploaded = st.file_uploader("Upload assay Excel file", type=["xlsx", "xls"], key="io_upload")
    if uploaded is not None:
        try:
            df_up = pd.read_excel(uploaded)
            cols_lower = {c.lower(): c for c in df_up.columns}
            parsed = None
            if "api" in cols_lower and "lpg" in cols_lower:
                row = df_up.iloc[0]
                parsed = {
                    "region": "Uploaded",
                    "API": float(row[cols_lower.get("api", "API")]),
                    "sulfur": float(row[cols_lower.get("sulfur", "Sulfur")]),
                    "price": float(row[cols_lower.get("price", "Price")]) if "price" in cols_lower else 75.0,
                }
                for k in CUTS:
                    parsed[k] = float(row[cols_lower[k.lower()]])
            elif "cut" in cols_lower and "yield" in cols_lower:
                parsed = {"region": "Uploaded", "API": 32.0, "sulfur": 0.5, "price": 75.0}
                for k in CUTS:
                    parsed[k] = 0.0
                for _, r in df_up.iterrows():
                    cut = str(r[cols_lower["cut"]]).strip()
                    yld = float(r[cols_lower["yield"]])
                    for k in CUTS:
                        if cut.lower() == k.lower():
                            parsed[k] = yld
                            break
            if parsed:
                s = sum(parsed[k] for k in CUTS)
                if s > 0 and abs(s - 100) > 0.01:
                    for k in CUTS:
                        parsed[k] = parsed[k] * 100.0 / s
                name_key = f"Uploaded — {uploaded.name}"
                if name_key not in CRUDES:
                    CRUDES[name_key] = parsed
                    st.success(f"Added **{name_key}** to the crude library.")
                    st.rerun()
                else:
                    st.info(f"**{name_key}** already in the library.")
            else:
                st.error("Could not parse Excel — check columns.")
        except Exception as e:
            st.error(f"Error reading file: {e}")

    # ---------- Optimisation report (HTML) ----------
    st.markdown("---")
    st.markdown("#### Download optimisation report (HTML)")

    report_crudes = list(dict.fromkeys([n for n, _ in components]))
    if len(report_crudes) > 4:
        report_crudes = report_crudes[:4]
    step_rep = 10 if len(report_crudes) <= 2 else 20
    best_rep, _ = optimize_blend(report_crudes, "throughput", step_rep)

    def build_report_html():
        if best_rep is None:
            return "<h1>No feasible optimum found</h1>"
        mb_opt = material_balance(best_rep["blend"], best_rep["Fmax"])
        util_opt = utilization_table(mb_opt)
        cur_hv = mb["Products"]["Gasoline"] + mb["Products"]["Diesel"] + mb["Products"]["JetKero"]
        opt_hv = mb_opt["Products"]["Gasoline"] + mb_opt["Products"]["Diesel"] + mb_opt["Products"]["JetKero"]
        cur_gpw = sum(mb["Products"][k] * PRODUCT_PRICES[k] for k in PRODUCT_PRICES) / effective_feed
        cur_margin = (cur_gpw - blend["price"]) * effective_feed

        cap_df = pd.DataFrame([{"Unit": u, "Capacity (bpd)": c} for u, c in UNIT_CAPACITY.items()])
        recipe_df = pd.DataFrame([
            {"Crude": n, "Share (%)": round(100 * f / sum(x for _, x in components), 1)}
            for n, f in components
        ])
        blend_assay = pd.DataFrame([{
            "API": round(blend["API"], 2), "Sulfur wt%": round(blend["sulfur"], 3),
            "Cost $/bbl": round(blend["price"], 2),
            **{k: round(blend[k], 2) for k in CUTS}
        }])

        def unit_df(mbx, key):
            return pd.DataFrame([{"Product": k, "BPD": round(v, 0)} for k, v in mbx[key].items()])

        prod_df = pd.DataFrame([
            {"Product": k, "BPD": round(mb["Products"][k], 0),
             "Yield wt%": round(100 * mb["Products"][k] / effective_feed, 2)}
            for k in PRODUCT_PRICES.keys()
        ])

        comp_rows = []
        for u in UNIT_CAPACITY:
            f_cur = mb["Feeds"][u]
            f_opt = best_rep["feeds"][u] * best_rep["Fmax"]
            comp_rows.append({
                "Unit": u,
                "Capacity (bpd)": UNIT_CAPACITY[u],
                "Current feed (bpd)": round(f_cur, 0),
                "Current util %": round(100 * f_cur / UNIT_CAPACITY[u], 1),
                "Opt feed (bpd)": round(f_opt, 0),
                "Opt util %": round(100 * f_opt / UNIT_CAPACITY[u], 1),
            })
        comp_df = pd.DataFrame(comp_rows)

        html = f"""
        <html><head><meta charset="utf-8">
        <style>
        body {{ font-family: Arial, sans-serif; margin: 30px; color: #222; }}
        h1 {{ color: #1f4e79; }} h2 {{ color: #1f4e79; border-bottom: 1px solid #ccc; }}
        table {{ border-collapse: collapse; margin: 12px 0; width: 100%; font-size: 13px; }}
        th, td {{ border: 1px solid #aaa; padding: 5px 7px; text-align: left; }}
        th {{ background: #dbe9f4; }}
        .small {{ font-size: 12px; color: #555; }}
        code {{ background: #f1f1f1; padding: 2px 5px; }}
        </style></head><body>
        <h1>Refinery Optimisation Report</h1>
        <p><b>Dr. Amjad A Shah</b>, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng<br>
        Email: petromentor1@gmail.com</p>

        <h2>1. Executive summary</h2>
        <p><b>Effective feed:</b> {effective_feed:,.0f} bpd &nbsp; | &nbsp;
        <b>Blend API:</b> {blend['API']:.2f} &nbsp; | &nbsp;
        <b>Sulfur:</b> {blend['sulfur']:.3f} wt% &nbsp; | &nbsp;
        <b>Blended cost:</b> ${blend['price']:.2f}/bbl</p>
        <p><b>Product closure:</b> {mb['Products']['Closure']:,.0f} bpd
        ({100 * mb['Products']['Closure'] / effective_feed:.2f}% of feed)</p>
        <p><b>Current bottleneck:</b> {bottleneck_curr} &nbsp; | &nbsp;
        <b>Feasible max feed:</b> {Fmax_curr:,.0f} bpd</p>
        <p><b>Current daily gross margin:</b> ${cur_margin:,.0f}</p>
        <p><b>Optimum recipe:</b> {" + ".join(f"{p:.0f}% {n}" for n, p in best_rep["recipe"])}<br>
        <b>Optimum max feed:</b> {best_rep['Fmax']:,.0f} bpd &nbsp; | &nbsp;
        <b>Optimum bottleneck:</b> {best_rep['bottleneck']} &nbsp; | &nbsp;
        <b>Optimum daily margin:</b> ${best_rep['daily_margin']:,.0f}</p>

        <h2>2. Assumed refinery design capacities</h2>
        {cap_df.to_html(index=False, border=1, justify="left")}
        <p class="small">Capacities are user-adjustable in the app sidebar. Default values are shown above.</p>

        <h2>3. Current blend and assay</h2>
        {recipe_df.to_html(index=False, border=1, justify="left")}
        {blend_assay.to_html(index=False, border=1, justify="left")}

        <h2>4. Current unit utilisation</h2>
        {util_df.to_html(index=False, border=1, justify="left")}

        <h2>5. Current material balance</h2>
        <h3>CDU</h3>
        {pd.DataFrame([{"Cut": k, "Yield wt%": round(blend[k], 2), "BPD": round(mb["CDU"][k], 0)} for k in CUTS]).to_html(index=False, border=1)}
        <h3>VDU</h3>{unit_df(mb, "VDU").to_html(index=False, border=1)}
        <h3>FCC</h3>{unit_df(mb, "FCC").to_html(index=False, border=1)}
        <h3>Reformer</h3>{unit_df(mb, "Reformer").to_html(index=False, border=1)}
        <h3>Hydrocracker</h3>{unit_df(mb, "Hydrocracker").to_html(index=False, border=1)}
        <h3>Coker</h3>{unit_df(mb, "Coker").to_html(index=False, border=1)}
        <h3>Alkylation</h3>{unit_df(mb, "Alkylation").to_html(index=False, border=1)}
        <h3>Final products</h3>{prod_df.to_html(index=False, border=1)}

        <h2>6. Optimum blend and comparison</h2>
        {comp_df.to_html(index=False, border=1, justify="left")}
        <p><b>High-value products current:</b> {cur_hv:,.0f} bpd &nbsp; | &nbsp;
        <b>Optimum:</b> {opt_hv:,.0f} bpd &nbsp; | &nbsp;
        <b>Delta:</b> {opt_hv - cur_hv:+,.0f} bpd</p>
        <p><b>Throughput gain:</b> {best_rep['Fmax'] - Fmax_curr:+,.0f} bpd
        ({(best_rep['Fmax'] / Fmax_curr - 1) * 100:+.1f}%)</p>

        <h2>7. Physics and optimisation reasoning</h2>
        <p><b>Mass conservation.</b> All unit feeds and products are computed from the blended
        crude cut slate (wt%). The CDU splits the crude into LPG, light naphtha, heavy naphtha,
        kerosene, diesel, VGO and residue. The VDU splits residue into LVGO, HVGO and vacuum
        residue. The VGO pool is split 50/50 between FCC and Hydrocracker. Vacuum residue is
        split 90% to the Coker and 10% to Fuel Oil. LPG from FCC, Reformer and Hydrocracker
        feeds Alkylation. Light naphtha is routed to gasoline (isomerate).</p>

        <p><b>Capacity utilisation.</b> For unit <i>u</i> with design capacity <i>C<sub>u</sub></i>
        and feed <i>F<sub>u</sub></i>, utilisation is <code>U_u = 100 × F_u / C_u</code>.
        For a fixed blend <b>w</b>, per-barrel unit feeds <code>f_u(w)</code> are linear in the
        crude feed. Therefore the maximum feasible crude feed is
        <code>F_max(w) = min_u C_u / f_u(w)</code>. The unit achieving the minimum is the
        bottleneck.</p>

        <p><b>Why blending changes the bottleneck.</b> Heavy crudes (e.g. Kuito, Dalia, Maya)
        contain more residue and VGO, increasing VDU, Coker, Hydrocracker and FCC loads relative
        to the CDU. This lowers <code>F_max</code> because one of those downstream units reaches
        capacity before the CDU. Light crudes (e.g. WTI, Plutonio, Saharan Blend) contain less
        residue/VGO, relieving those units and allowing higher CDU throughput. Blending an
        optimum mix balances the downstream loads so the bottleneck is pushed as high as possible.</p>

        <p><b>Objective functions.</b> Two objectives are offered:
        (i) maximise <code>F_max(w)</code> (capacity utilisation), with ties broken by daily
        gross margin; and (ii) maximise daily gross margin
        <code>F_max(w) × (GPW(w) − crude cost(w))</code>, where
        <code>GPW = Σ product yield × product price</code>.</p>

        <p><b>Search method.</b> The blend simplex is searched on a grid (5% steps for up to
        3 crudes; 10% steps for 4 crudes). This is a near-global search of the feasible blend
        space under the stated linear yield assumptions.</p>

        <p><b>Assumptions and limitations.</b> Cut yields are approximate public assay data
        (wt%). No volume expansion/shrinkage, no density conversion, no hydrogen balance, no
        sulfur constraints, no energy/utility balance, no tank logistics, and no detailed
        unit hydraulic limits are modelled. Unit yield assumptions (VDU split, FCC/Reformer/HCU/
        Coker/Alkylation yields) are fixed linear factors. The model is intended for comparative
        blending and capacity-utilisation analysis, not detailed refinery LP replacement.</p>

        <hr><p class="small">Generated by the Refinery Simulator — Dr. Amjad A Shah, petromentor1@gmail.com</p>
        </body></html>
        """
        return html

    report_html = build_report_html()
    st.download_button(
        "⬇️ Download optimisation report (HTML)",
        data=report_html.encode("utf-8"),
        file_name=f"refinery_optimisation_report_{int(effective_feed)}bpd.html",
        mime="text/html",
        key="io_report"
    )

    # ---------- Excel workbook ----------
    st.markdown("---")
    st.markdown("#### Download current material balance workbook (.xlsx)")

    def build_workbook():
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
            wb = writer.book
            hdr = wb.add_format({"bold": True, "bg_color": "#1f4e79",
                                 "font_color": "white", "border": 1})
            total_w = sum(f for _, f in components) or 1.0
            summary = pd.DataFrame([
                {"Field": "Effective feed rate (bpd)", "Value": effective_feed},
                {"Field": "Base crude", "Value": base_crude},
                {"Field": "Blend", "Value": " + ".join(
                    f"{100*f/total_w:.1f}% {n}" for n, f in components)},
                {"Field": "Blend API", "Value": round(blend["API"], 2)},
                {"Field": "Blend sulfur wt%", "Value": round(blend["sulfur"], 3)},
                {"Field": "Blended cost $/bbl", "Value": round(blend["price"], 2)},
                {"Field": "Product closure (bpd)", "Value": round(mb["Products"]["Closure"], 0)},
                {"Field": "Closure % of feed",
                 "Value": round(100 * mb["Products"]["Closure"] / effective_feed, 2)},
                {"Field": "Feasible max feed (bpd)", "Value": round(Fmax_curr, 0)},
                {"Field": "Bottleneck", "Value": bottleneck_curr},
            ])
            summary.to_excel(writer, sheet_name="Summary", index=False, startrow=1)
            ws = writer.sheets["Summary"]
            for c, col in enumerate(summary.columns):
                ws.write(0, c, col, hdr)

            pd.DataFrame([
                {"Cut": k, "Yield wt%": round(blend[k], 2),
                 "BPD": round(mb["CDU"][k], 0)} for k in CUTS
            ]).to_excel(writer, sheet_name="CDU", index=False)

            for unit_name in ["VDU", "FCC", "Reformer", "Hydrocracker", "Coker", "Alkylation"]:
                pd.DataFrame([
                    {"Product": k, "BPD": round(v, 0)}
                    for k, v in mb[unit_name].items()
                ]).to_excel(writer, sheet_name=unit_name, index=False)

            prod_df_x = pd.DataFrame([
                {"Product": k, "BPD": round(mb["Products"][k], 0),
                 "Yield wt% of crude": round(100 * mb["Products"][k] / effective_feed, 2)}
                for k in PRODUCT_PRICES.keys()
            ])
            prod_df_x.to_excel(writer, sheet_name="Products", index=False)
            ws_prod = writer.sheets["Products"]
            chart = wb.add_chart({"type": "column"})
            chart.add_series({
                "name": "Product flow (bpd)",
                "categories": ["Products", 1, 0, len(prod_df_x), 0],
                "values": ["Products", 1, 1, len(prod_df_x), 1],
            })
            chart.set_title({"name": "Final product slate"})
            chart.set_y_axis({"name": "bpd"})
            ws_prod.insert_chart("E2", chart, {"x_scale": 1.3, "y_scale": 1.3})

            util_df.to_excel(writer, sheet_name="Utilization", index=False)
            ws_u = writer.sheets["Utilization"]
            chart_u = wb.add_chart({"type": "column"})
            chart_u.add_series({
                "name": "Utilization %",
                "categories": ["Utilization", 1, 0, len(util_df), 0],
                "values": ["Utilization", 1, 3, len(util_df), 3],
            })
            chart_u.set_title({"name": "Unit utilization"})
            chart_u.set_y_axis({"name": "%"})
            ws_u.insert_chart("G2", chart_u, {"x_scale": 1.3, "y_scale": 1.3})

            # Report sheet
            report_rows = [
                {"Section": "Author", "Text": "Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng"},
                {"Section": "Email", "Text": "petromentor1@gmail.com"},
                {"Section": "Effective feed", "Text": f"{effective_feed:,.0f} bpd"},
                {"Section": "Blend API", "Text": f"{blend['API']:.2f}"},
                {"Section": "Blend sulfur", "Text": f"{blend['sulfur']:.3f} wt%"},
                {"Section": "Current bottleneck", "Text": bottleneck_curr},
                {"Section": "Feasible max feed", "Text": f"{Fmax_curr:,.0f} bpd"},
                {"Section": "Optimum recipe", "Text": " + ".join(f"{p:.0f}% {n}" for n, p in best_rep["recipe"]) if best_rep else "n/a"},
                {"Section": "Optimum max feed", "Text": f"{best_rep['Fmax']:,.0f} bpd" if best_rep else "n/a"},
                {"Section": "Optimum bottleneck", "Text": best_rep["bottleneck"] if best_rep else "n/a"},
                {"Section": "Optimum daily margin", "Text": f"${best_rep['daily_margin']:,.0f}" if best_rep else "n/a"},
                {"Section": "Physics", "Text": "F_max(w) = min_u Capacity_u / f_u(w). Blending heavy/light crudes shifts residue/VGO loads and moves the bottleneck."},
                {"Section": "Assumptions", "Text": "Approximate public assays (wt%); linear unit yields; no volume expansion; no sulfur/energy balance; comparative screening model."},
            ]
            pd.DataFrame(report_rows).to_excel(writer, sheet_name="Report", index=False)

            lib_rows = []
            for name, c in CRUDES.items():
                lib_rows.append({
                    "Crude": name, "Region": c.get("region", ""),
                    "API": c["API"], "Sulfur wt%": c["sulfur"], "$/bbl": c["price"],
                    **{k: c[k] for k in CUTS}
                })
            pd.DataFrame(lib_rows).to_excel(writer, sheet_name="Crude Library", index=False)

        return buf.getvalue()

    st.download_button(
        "⬇️ Download material balance workbook (.xlsx)",
        data=build_workbook(),
        file_name=f"material_balance_{int(effective_feed)}bpd.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="io_download"
    )

# ============================================================
# FOOTER
# ============================================================
if show_signature:
    st.markdown(
        '<div class="footer-signature">'
        'Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng<br>'
        '<span style="font-size: 13px; font-weight: normal;">'
        'petromentor1@gmail.com<br>'
        'Refinery Simulator — Animated Flows, Blending & Material Balance'
        '</span></div>',
        unsafe_allow_html=True
    )
