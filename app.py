import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="Refinery Simulator — Crude Blending & Material Balance",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CSS
# ============================================================
st.markdown("""
<style>
.stApp { background-color: #f4f6f9; }
.main-title { color: #1f4e79; text-align: center; font-family: Helvetica; margin-bottom: 0px; }
.signature-line { color: #555; text-align: center; font-style: italic; font-size: 14px; margin-top: 0px; }
.metric-box { background-color: #e8f4f8; padding: 12px; border-radius: 8px; border-left: 4px solid #2980b9; }
.footer-signature { text-align: center; padding: 20px; margin-top: 40px; border-top: 2px solid #1f4e79;
                    color: #1f4e79; font-weight: bold; font-size: 16px; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# CRUDE DATABASE (approximate public assay data, wt%)
# ============================================================
CUTS = ["LPG", "LN", "HN", "Kero", "Diesel", "VGO", "Residue"]

CRUDES = {
    "Cabinda (Angola)":   dict(region="Angola",      API=32.2, sulfur=0.12, price=75.0,
                               LPG=2.5, LN=4.0, HN=8.0,  Kero=12.0, Diesel=22.0, VGO=30.0, Residue=21.5),
    "Girassol (Angola)":  dict(region="Angola",      API=29.9, sulfur=0.21, price=74.0,
                               LPG=2.0, LN=3.0, HN=7.0,  Kero=10.0, Diesel=20.0, VGO=32.0, Residue=26.0),
    "Dalia (Angola)":     dict(region="Angola",      API=23.5, sulfur=0.44, price=70.0,
                               LPG=1.5, LN=2.0, HN=5.0,  Kero=8.0,  Diesel=18.0, VGO=30.0, Residue=35.5),
    "Plutonio (Angola)":  dict(region="Angola",      API=33.7, sulfur=0.12, price=76.0,
                               LPG=3.0, LN=5.0, HN=8.0,  Kero=13.0, Diesel=24.0, VGO=28.0, Residue=19.0),
    "Kuito (Angola)":     dict(region="Angola",      API=18.5, sulfur=0.65, price=65.0,
                               LPG=1.0, LN=2.0, HN=4.0,  Kero=6.0,  Diesel=14.0, VGO=28.0, Residue=45.0),
    "Arab Light (Saudi)": dict(region="Middle East", API=32.8, sulfur=1.97, price=73.0,
                               LPG=2.5, LN=4.0, HN=7.0,  Kero=11.0, Diesel=20.0, VGO=28.0, Residue=27.5),
    "Brent (UK)":         dict(region="North Sea",   API=38.3, sulfur=0.37, price=78.0,
                               LPG=4.0, LN=6.0, HN=9.0,  Kero=14.0, Diesel=25.0, VGO=25.0, Residue=17.0),
    "WTI (USA)":          dict(region="USA",         API=39.6, sulfur=0.24, price=79.0,
                               LPG=4.5, LN=6.5, HN=9.0,  Kero=15.0, Diesel=26.0, VGO=24.0, Residue=15.0),
    "Maya (Mexico)":      dict(region="Latin Am.",   API=21.8, sulfur=3.33, price=68.0,
                               LPG=1.0, LN=2.0, HN=4.0,  Kero=6.0,  Diesel=14.0, VGO=26.0, Residue=47.0),
    "Urals (Russia)":     dict(region="Russia",      API=31.0, sulfur=1.48, price=72.0,
                               LPG=2.0, LN=3.5, HN=7.0,  Kero=11.0, Diesel=21.0, VGO=29.0, Residue=26.5),
    "Bonny Light (Nig.)": dict(region="Africa",      API=35.4, sulfur=0.14, price=77.0,
                               LPG=3.0, LN=5.0, HN=8.0,  Kero=13.0, Diesel=23.0, VGO=28.0, Residue=20.0),
    "Basrah Light (Iraq)":dict(region="Middle East", API=30.0, sulfur=2.92, price=71.0,
                               LPG=2.0, LN=3.0, HN=6.0,  Kero=10.0, Diesel=19.0, VGO=28.0, Residue=32.0),
    "Escravos (Nig.)":    dict(region="Africa",      API=34.0, sulfur=0.15, price=76.0,
                               LPG=2.5, LN=4.5, HN=8.0,  Kero=12.0, Diesel=23.0, VGO=29.0, Residue=21.0),
}

# Nominal unit capacities (bbl/day) for a medium-complexity refinery
UNIT_CAPACITY = {
    "CDU": 150_000,
    "VDU": 80_000,
    "FCC": 45_000,
    "Reformer": 20_000,
    "Hydrocracker": 40_000,
    "Coker": 30_000,
    "Alkylation": 12_000,
}

# ============================================================
# HELPER FUNCTIONS
# ============================================================
def blend_crudes(components, feed_bpd):
    """components = list of (name, fraction 0..1). Returns dict blended crude."""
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
    """
    Compute material balance (bpd) across all process units.
    Returns nested dict with feeds, unit outputs and product pools.
    """
    # CDU
    cdu = {k: blend[k] * feed_bpd / 100.0 for k in CUTS}

    # VDU on CDU residue (typical 25% LVGO / 30% HVGO / 45% VacResid)
    vdu_feed = cdu["Residue"]
    vdu = dict(
        LVGO=vdu_feed * 0.25,
        HVGO=vdu_feed * 0.30,
        VacResid=vdu_feed * 0.45,
    )

    # VGO pool → 50% FCC + 50% Hydrocracker
    vgo_pool = cdu["VGO"] + vdu["LVGO"] + vdu["HVGO"]
    fcc_feed = vgo_pool * 0.50
    hc_feed = vgo_pool * 0.50

    # FCC yields
    fcc = dict(
        FCC_Gasoline=fcc_feed * 0.50,
        LCO=fcc_feed * 0.20,
        FCC_LPG=fcc_feed * 0.15,
        Coke=fcc_feed * 0.05,
        FuelGas=fcc_feed * 0.10,
    )

    # Reformer on HN
    reformer_feed = cdu["HN"]
    reformer = dict(
        Reformate=reformer_feed * 0.80,
        Ref_H2=reformer_feed * 0.03,
        Ref_LPG=reformer_feed * 0.12,
        Ref_Loss=reformer_feed * 0.05,
    )

    # Hydrocracker
    hc = dict(
        HC_Naphtha=hc_feed * 0.20,
        HC_Diesel=hc_feed * 0.60,
        HC_LPG=hc_feed * 0.15,
        HC_Loss=hc_feed * 0.05,
    )

    # Coker on Vacuum Residue
    coker_feed = vdu["VacResid"]
    coker = dict(
        Coker_Naphtha=coker_feed * 0.15,
        Coker_GasOil=coker_feed * 0.30,
        Coker_Coke=coker_feed * 0.45,
        Coker_Gas=coker_feed * 0.10,
    )

    # Alkylation on LPG from FCC + Reformer + HC
    alkyl_feed = fcc["FCC_LPG"] + reformer["Ref_LPG"] + hc["HC_LPG"]
    alkyl = dict(
        Alkylate=alkyl_feed * 0.70,
        Alk_LPG=alkyl_feed * 0.25,
        Alk_Loss=alkyl_feed * 0.05,
    )

    # Final product pools
    products = dict(
        LPG=cdu["LPG"] + alkyl["Alk_LPG"],
        Gasoline=fcc["FCC_Gasoline"] + reformer["Reformate"] + alkyl["Alkylate"]
                 + hc["HC_Naphtha"] + coker["Coker_Naphtha"],
        JetKero=cdu["Kero"],
        Diesel=cdu["Diesel"] + hc["HC_Diesel"] + fcc["LCO"] + coker["Coker_GasOil"],
        Coke=fcc["Coke"] + coker["Coker_Coke"],
        FuelGas=fcc["FuelGas"] + coker["Coker_Gas"] + reformer["Ref_H2"],
    )
    products["Total"] = sum(products.values())
    products["Losses"] = (reformer["Ref_Loss"] + hc["HC_Loss"] + alkyl["Alk_Loss"])
    products["Closure"] = products["Total"] + products["Losses"]

    feeds = dict(
        CDU=feed_bpd,
        VDU=vdu_feed,
        FCC=fcc_feed,
        Reformer=reformer_feed,
        Hydrocracker=hc_feed,
        Coker=coker_feed,
        Alkylation=alkyl_feed,
    )
    return dict(CDU=cdu, VDU=vdu, FCC=fcc, Reformer=reformer,
                Hydrocracker=hc, Coker=coker, Alkylation=alkyl,
                Products=products, Feeds=feeds, Blend=blend)


def utilization_table(mb):
    rows = []
    for unit, cap in UNIT_CAPACITY.items():
        feed = mb["Feeds"][unit]
        util = 100.0 * feed / cap
        rows.append(dict(Unit=unit, Capacity_bpd=cap, Feed_bpd=round(feed, 0),
                         Utilization_pct=round(util, 1),
                         Status="OK" if util <= 100 else "BOTTLENECK"))
    return pd.DataFrame(rows)

# ============================================================
# VISUALIZATION FUNCTIONS
# ============================================================
def make_furnace_3d(outlet_temp=370):
    """3D fired heater with animated flame particles + helical coil."""
    np.random.seed(7)
    n_particles = 250
    base_x = np.random.uniform(0.15, 0.85, n_particles)
    base_y = np.random.uniform(0.15, 0.85, n_particles)
    base_z = np.random.uniform(0.02, 0.08, n_particles)

    frames = []
    n_frames = 24
    for i in range(n_frames):
        t = i / n_frames
        z = base_z + t * 0.85
        jitter_x = base_x + 0.02 * np.sin(2 * np.pi * t + base_x * 12)
        jitter_y = base_y + 0.02 * np.cos(2 * np.pi * t + base_y * 12)
        color_vals = np.clip(1 - z / 0.95, 0, 1)  # hot (1) → cool (0)
        sizes = 6 + 10 * color_vals
        frames.append(go.Frame(
            data=[go.Scatter3d(x=jitter_x, y=jitter_y, z=z, mode="markers",
                               marker=dict(size=sizes, color=color_vals,
                                           colorscale="Hot", cmin=0, cmax=1, opacity=0.75),
                               showlegend=False)],
            name=str(i)
        ))

    fig = go.Figure(
        data=[go.Scatter3d(x=base_x, y=base_y, z=base_z, mode="markers",
                           marker=dict(size=10, color=np.ones(n_particles),
                                       colorscale="Hot", cmin=0, cmax=1, opacity=0.75),
                           name="Flames")],
        frames=frames
    )

    # Furnace shell (edges)
    c = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    ex, ey, ez = [], [], []
    for a, b in edges:
        ex += [c[a,0], c[b,0], None]
        ey += [c[a,1], c[b,1], None]
        ez += [c[a,2], c[b,2], None]
    fig.add_trace(go.Scatter3d(x=ex, y=ey, z=ez, mode="lines",
                               line=dict(color="slategray", width=4), name="Furnace Shell"))

    # Helical coil
    t = np.linspace(0, 6 * np.pi, 350)
    cx = 0.5 + 0.36 * np.cos(t)
    cy = 0.5 + 0.36 * np.sin(t)
    cz = np.linspace(0.08, 0.95, 350)
    fig.add_trace(go.Scatter3d(x=cx, y=cy, z=cz, mode="lines",
                               line=dict(color="gold", width=8), name="Crude Coil"))

    fig.update_layout(
        scene=dict(
            xaxis=dict(range=[0, 1], visible=False),
            yaxis=dict(range=[0, 1], visible=False),
            zaxis=dict(range=[0, 1.2], title="Height", backgroundcolor="#111"),
            bgcolor="#111",
            camera=dict(eye=dict(x=1.5, y=1.5, z=1.1)),
        ),
        paper_bgcolor="#111",
        plot_bgcolor="#111",
        font=dict(color="white"),
        height=620,
        margin=dict(l=0, r=0, t=40, b=0),
        title=dict(text=f"Fired Heater — Coil Outlet ≈ {outlet_temp}°C "
                        f"(Burners at furnace floor)", font=dict(color="white")),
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


def make_tower_figure(blend, feed_bpd):
    """
    Atmospheric distillation column side-view: trays, cut zones, temperatures,
    and mass out of each cut.
    """
    cuts = [
        ("LPG / Off-Gas",      40, blend["LPG"],     "1000", "900", "#e74c3c"),
        ("Light Naphtha",     100, blend["LN"],      "900",  "750", "#e67e22"),
        ("Heavy Naphtha",     150, blend["HN"],      "750",  "600", "#f1c40f"),
        ("Kerosene / Jet",    210, blend["Kero"],    "600",  "450", "#7fb800"),
        ("Diesel / LGO",      280, blend["Diesel"],  "450",  "250", "#1abc9c"),
        ("AGO / VGO",         340, blend["VGO"],     "250",  "100", "#8e44ad"),
        ("Residue → VDU",     370, blend["Residue"], "100",  "0",   "#2c3e50"),
    ]
    fig = go.Figure()

    # Tower body
    fig.add_shape(type="rect", x0=100, y0=0, x1=180, y1=1000,
                  fillcolor="rgba(210,210,210,0.55)", line=dict(color="black", width=2))

    for name, temp, yld, ytop, ybot, color in cuts:
        ytop, ybot = int(ytop), int(ybot)
        fig.add_shape(type="rect", x0=102, y0=ybot, x1=178, y1=ytop,
                      fillcolor=color, opacity=0.65, line=dict(width=0))
        # Tray lines
        for y in range(ybot + 15, ytop, 30):
            fig.add_shape(type="line", x0=100, y0=y, x1=180, y1=y,
                          line=dict(color="white", width=1))
        ymid = (ytop + ybot) / 2.0
        bpd = yld * feed_bpd / 100.0
        fig.add_annotation(
            x=240, y=ymid,
            text=f"<b>{name}</b><br>T ≈ {temp} °C<br>Yield = {yld:.1f} wt%<br>≈ {bpd:,.0f} bpd",
            showarrow=True, arrowhead=2, ax=45, ay=0, arrowcolor=color,
            bgcolor="white", bordercolor=color, font=dict(size=11)
        )
        # Reflux/side-draw arrows
        fig.add_shape(type="line", x0=180, y0=ymid, x1=210, y1=ymid,
                      line=dict(color=color, width=3))

    # Feed inlet arrow at bottom
    fig.add_annotation(x=40, y=60, text="<b>Crude Feed</b><br>from heater<br>T ≈ 370 °C",
                       showarrow=True, arrowhead=2, ax=40, ay=0,
                       bgcolor="#f9f9f9", bordercolor="black")
    fig.add_shape(type="line", x0=40, y0=100, x1=100, y1=100,
                  line=dict(color="black", width=3))

    fig.update_layout(
        xaxis=dict(range=[0, 620], visible=False),
        yaxis=dict(range=[-30, 1030], showticklabels=False, title="Column height"),
        height=780, margin=dict(l=10, r=10, t=40, b=10),
        title="Atmospheric Distillation Column — Trays, Temperatures & Cut Mass Flows",
    )
    return fig


def make_sankey(mb):
    nodes = ["Crude Feed", "CDU", "VDU", "VGO Pool", "FCC", "Reformer",
             "Hydrocracker", "Coker", "Alkylation",
             "LPG", "Gasoline", "Jet/Kero", "Diesel", "Coke", "Fuel Gas",
             "Vac Residue", "Heavy Naphtha"]
    idx = {n: i for i, n in enumerate(nodes)}

    links = [
        ("Crude Feed", "CDU", mb["Feeds"]["CDU"]),
        ("CDU", "LPG", mb["CDU"]["LPG"]),
        ("CDU", "Jet/Kero", mb["CDU"]["Kero"]),
        ("CDU", "Diesel", mb["CDU"]["Diesel"]),
        ("CDU", "Heavy Naphtha", mb["CDU"]["HN"]),
        ("CDU", "VGO Pool", mb["CDU"]["VGO"]),
        ("CDU", "VDU", mb["CDU"]["Residue"]),
        ("VDU", "VGO Pool", mb["VDU"]["LVGO"] + mb["VDU"]["HVGO"]),
        ("VDU", "Vac Residue", mb["VDU"]["VacResid"]),
        ("VGO Pool", "FCC", mb["Feeds"]["FCC"]),
        ("VGO Pool", "Hydrocracker", mb["Feeds"]["Hydrocracker"]),
        ("Heavy Naphtha", "Reformer", mb["Feeds"]["Reformer"]),
        ("Vac Residue", "Coker", mb["Feeds"]["Coker"]),
        ("FCC", "Gasoline", mb["FCC"]["FCC_Gasoline"]),
        ("FCC", "Diesel", mb["FCC"]["LCO"]),
        ("FCC", "LPG", mb["FCC"]["FCC_LPG"]),
        ("FCC", "Coke", mb["FCC"]["Coke"]),
        ("FCC", "Fuel Gas", mb["FCC"]["FuelGas"]),
        ("Reformer", "Gasoline", mb["Reformer"]["Reformate"]),
        ("Reformer", "LPG", mb["Reformer"]["Ref_LPG"]),
        ("Reformer", "Fuel Gas", mb["Reformer"]["Ref_H2"]),
        ("Hydrocracker", "Gasoline", mb["Hydrocracker"]["HC_Naphtha"]),
        ("Hydrocracker", "Diesel", mb["Hydrocracker"]["HC_Diesel"]),
        ("Hydrocracker", "LPG", mb["Hydrocracker"]["HC_LPG"]),
        ("Coker", "Gasoline", mb["Coker"]["Coker_Naphtha"]),
        ("Coker", "Diesel", mb["Coker"]["Coker_GasOil"]),
        ("Coker", "Coke", mb["Coker"]["Coker_Coke"]),
        ("Coker", "Fuel Gas", mb["Coker"]["Coker_Gas"]),
        ("LPG", "Alkylation", mb["Feeds"]["Alkylation"]),
        ("Alkylation", "Gasoline", mb["Alkylation"]["Alkylate"]),
        ("Alkylation", "LPG", mb["Alkylation"]["Alk_LPG"]),
    ]
    # Filter zero or negative flows (Sankey rejects <=0)
    links = [l for l in links if l[2] and l[2] > 0]

    fig = go.Figure(data=[go.Sankey(
        arrangement="snap",
        node=dict(pad=18, thickness=22, line=dict(color="black", width=0.6),
                  label=nodes, color="rgba(58,121,178,0.7)"),
        link=dict(source=[idx[l[0]] for l in links],
                  target=[idx[l[1]] for l in links],
                  value=[l[2] for l in links],
                  color="rgba(200,120,60,0.45)")
    )])
    fig.update_layout(height=680, title="Refinery Material Flow (bpd)",
                      margin=dict(l=10, r=10, t=40, b=10))
    return fig


def make_yield_bar(blend, feed_bpd):
    labels = CUTS
    vals = [blend[k] for k in CUTS]
    bpd = [v * feed_bpd / 100.0 for v in vals]
    fig = go.Figure(go.Bar(
        x=labels, y=bpd, text=[f"{v:,.0f} bpd<br>({p:.1f}%)" for v, p in zip(bpd, vals)],
        textposition="outside",
        marker=dict(color=["#e74c3c", "#e67e22", "#f1c40f", "#7fb800",
                           "#1abc9c", "#8e44ad", "#2c3e50"])
    ))
    fig.update_layout(height=420, yaxis_title="bbl/day",
                      title="CDU Cut Yields from Blended Crude")
    return fig

# ============================================================
# SIDEBAR
# ============================================================
st.sidebar.title("🛢️ Refinery Simulator")
st.sidebar.markdown(
    "**Dr. Amjad A Shah**  \n"
    "BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng"
)
st.sidebar.markdown("---")
st.sidebar.header("Feed Setup")

feed_bpd = st.sidebar.number_input("Crude feed rate (bpd)", min_value=10_000,
                                   max_value=160_000, value=100_000,
                                   step=5_000, key="sb_feed")

base_crude = st.sidebar.selectbox("Base crude", list(CRUDES.keys()),
                                   index=0, key="sb_base")

enable_blend = st.sidebar.toggle("Enable crude blending", value=True, key="sb_blend_on")

blend_components = [(base_crude, 1.0)]
if enable_blend:
    st.sidebar.markdown("**Blend partner 1**")
    partner1 = st.sidebar.selectbox("Crude B", list(CRUDES.keys()),
                                     index=list(CRUDES.keys()).index("Plutonio (Angola)"),
                                     key="sb_partner1")
    ratio1 = st.sidebar.slider("Crude B share (%)", 0, 100, 30, 5, key="sb_ratio1")
    st.sidebar.markdown("**Blend partner 2 (optional)**")
    partner2 = st.sidebar.selectbox("Crude C", ["—none—"] + list(CRUDES.keys()),
                                     index=0, key="sb_partner2")
    ratio2 = st.sidebar.slider("Crude C share (%)", 0, 60, 0, 5, key="sb_ratio2")
    remaining = max(0, 100 - ratio1 - ratio2)
    if remaining <= 0:
        ratio1 = min(ratio1, 100)
    blend_components = [(base_crude, remaining / 100.0)]
    if ratio1 > 0:
        blend_components.append((partner1, ratio1 / 100.0))
    if ratio2 > 0 and partner2 != "—none—":
        blend_components.append((partner2, ratio2 / 100.0))

show_signature = st.sidebar.toggle("Show signature in footer", value=True, key="sb_sig")

st.sidebar.markdown("---")
st.sidebar.caption("Upload assays on Tab 5 to extend the crude library.")

# ============================================================
# HEADER
# ============================================================
st.markdown('<h1 class="main-title">Refinery Simulator — Crude Blending, '
            'Distillation & Material Balance</h1>', unsafe_allow_html=True)
st.markdown('<p class="signature-line">Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, '
            'FHEA, SPE, MEI, CEng</p>', unsafe_allow_html=True)

# ============================================================
# COMPUTE BLEND & MATERIAL BALANCE
# ============================================================
blend = blend_crudes(blend_components, feed_bpd)
mb = material_balance(blend, feed_bpd)
util_df = utilization_table(mb)

# ============================================================
# TABS
# ============================================================
t_vis, t_blend, t_mb, t_util, t_io = st.tabs(
    ["🔥 Refinery Visuals", "🧪 Crude & Blending", "📊 Material Balance",
     "⚙️ Utilization", "📁 Excel I/O"]
)

# ------------------------------------------------------------
# TAB 1 — VISUALS
# ------------------------------------------------------------
with t_vis:
    st.subheader("Refinery Visual Overview")
    col_a, col_b = st.columns([1, 1])
    with col_a:
        st.plotly_chart(make_furnace_3d(outlet_temp=370), use_container_width=True)
    with col_b:
        st.plotly_chart(make_tower_figure(blend, feed_bpd), use_container_width=True)

    st.markdown("---")
    st.plotly_chart(make_sankey(mb), use_container_width=True)

# ------------------------------------------------------------
# TAB 2 — CRUDE & BLENDING
# ------------------------------------------------------------
with t_blend:
    st.subheader("Crude Assay & Blend Composition")
    left, right = st.columns([1, 1])

    with left:
        st.markdown("**Blend recipe**")
        df_recipe = pd.DataFrame([
            dict(Crude=n, Share_pct=round(f * 100, 1))
            for n, f in blend_components
        ])
        st.dataframe(df_recipe, use_container_width=True, hide_index=True)

        # Assay comparison table
        rows = []
        for n, _ in blend_components:
            c = CRUDES[n]
            rows.append({
                "Crude": n,
                "API": c["API"],
                "Sulfur wt%": c["sulfur"],
                **{k: c[k] for k in CUTS},
                "$/bbl": c["price"],
            })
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
        st.plotly_chart(make_yield_bar(blend, feed_bpd), use_container_width=True)

        c1, c2, c3 = st.columns(3)
        c1.metric("Blend API", f"{blend['API']:.2f}")
        c2.metric("Blend sulfur", f"{blend['sulfur']:.3f} wt%")
        c3.metric("Blended cost", f"${blend['price']:.2f}/bbl")

# ------------------------------------------------------------
# TAB 3 — MATERIAL BALANCE
# ------------------------------------------------------------
with t_mb:
    st.subheader("Material Balance — CDU → VDU → Downstream Units")
    st.caption(f"Feed = {feed_bpd:,.0f} bpd. All flows in bpd. "
               f"Closure = {mb['Products']['Closure']:,.0f} bpd "
               f"({100*mb['Products']['Closure']/feed_bpd:.2f}% of feed).")

    # CDU
    st.markdown("#### 1. Crude Distillation Unit (CDU)")
    cdu_df = pd.DataFrame([
        {"Cut": k, "Yield wt%": round(blend[k], 2),
         "Mass flow (bpd)": round(mb["CDU"][k], 0)}
        for k in CUTS
    ])
    st.dataframe(cdu_df, use_container_width=True, hide_index=True)

    # VDU
    st.markdown("#### 2. Vacuum Distillation Unit (VDU) — fed from CDU residue")
    vdu_df = pd.DataFrame([
        {"Product": k, "Flow (bpd)": round(v, 0)}
        for k, v in mb["VDU"].items()
    ])
    st.dataframe(vdu_df, use_container_width=True, hide_index=True)

    # FCC
    st.markdown("#### 3. Fluid Catalytic Cracker (FCC) — fed from VGO pool")
    st.caption(f"FCC feed = {mb['Feeds']['FCC']:,.0f} bpd")
    fcc_df = pd.DataFrame([{"Product": k, "Flow (bpd)": round(v, 0)}
                           for k, v in mb["FCC"].items()])
    st.dataframe(fcc_df, use_container_width=True, hide_index=True)

    # Reformer
    st.markdown("#### 4. Catalytic Reformer — fed from heavy naphtha")
    st.caption(f"Reformer feed = {mb['Feeds']['Reformer']:,.0f} bpd")
    ref_df = pd.DataFrame([{"Product": k, "Flow (bpd)": round(v, 0)}
                           for k, v in mb["Reformer"].items()])
    st.dataframe(ref_df, use_container_width=True, hide_index=True)

    # Hydrocracker
    st.markdown("#### 5. Hydrocracker — fed from VGO pool")
    st.caption(f"Hydrocracker feed = {mb['Feeds']['Hydrocracker']:,.0f} bpd")
    hc_df = pd.DataFrame([{"Product": k, "Flow (bpd)": round(v, 0)}
                          for k, v in mb["Hydrocracker"].items()])
    st.dataframe(hc_df, use_container_width=True, hide_index=True)

    # Coker
    st.markdown("#### 6. Delayed Coker — fed from vacuum residue")
    st.caption(f"Coker feed = {mb['Feeds']['Coker']:,.0f} bpd")
    ck_df = pd.DataFrame([{"Product": k, "Flow (bpd)": round(v, 0)}
                          for k, v in mb["Coker"].items()])
    st.dataframe(ck_df, use_container_width=True, hide_index=True)

    # Alkylation
    st.markdown("#### 7. Alkylation — LPG from FCC + Reformer + Hydrocracker")
    st.caption(f"Alkylation feed = {mb['Feeds']['Alkylation']:,.0f} bpd")
    alk_df = pd.DataFrame([{"Product": k, "Flow (bpd)": round(v, 0)}
                           for k, v in mb["Alkylation"].items()])
    st.dataframe(alk_df, use_container_width=True, hide_index=True)

    # Products
    st.markdown("#### 8. Final Product Pools")
    prod_df = pd.DataFrame([
        {"Product": k, "Flow (bpd)": round(v, 0),
         "Yield wt% of crude": round(100*v/feed_bpd, 2)}
        for k, v in mb["Products"].items()
        if k not in ("Closure",)
    ])
    st.dataframe(prod_df, use_container_width=True, hide_index=True)

    # Bar chart
    pp = {k: v for k, v in mb["Products"].items()
          if k not in ("Total", "Losses", "Closure")}
    fig_p = go.Figure(go.Bar(x=list(pp.keys()), y=list(pp.values()),
                             marker_color=["#e67e22", "#27ae60", "#2980b9",
                                           "#8e44ad", "#7f8c8d", "#34495e"]))
    fig_p.update_layout(title="Final product slate", height=400,
                        yaxis_title="bpd")
    st.plotly_chart(fig_p, use_container_width=True)

# ------------------------------------------------------------
# TAB 4 — UTILIZATION
# ------------------------------------------------------------
with t_util:
    st.subheader("Unit Utilization vs. Design Capacity")
    st.dataframe(util_df, use_container_width=True, hide_index=True)

    fig_u = go.Figure()
    fig_u.add_trace(go.Bar(x=util_df["Unit"], y=util_df["Utilization_pct"],
                           text=[f"{v:.1f}%" for v in util_df["Utilization_pct"]],
                           textposition="outside",
                           marker=dict(color=["#2ecc71" if v <= 100 else "#e74c3c"
                                              for v in util_df["Utilization_pct"]])))
    fig_u.add_hline(y=100, line_dash="dash", line_color="red",
                    annotation_text="Design capacity")
    fig_u.update_layout(height=420, yaxis_title="Utilization %",
                        title="Utilization of each refinery unit")
    st.plotly_chart(fig_u, use_container_width=True)

    # ---- Blending improvement comparison ----
    st.markdown("---")
    st.markdown("### Blending impact: single-crude vs blended")
    if enable_blend and len(blend_components) > 1:
        base_single = blend_crudes([(base_crude, 1.0)], feed_bpd)
        mb_single = material_balance(base_single, feed_bpd)
        util_single = utilization_table(mb_single)

        # Compare high-value products (gasoline + diesel + jet)
        hv_single = (mb_single["Products"]["Gasoline"] +
                     mb_single["Products"]["Diesel"] +
                     mb_single["Products"]["JetKero"])
        hv_blend = (mb["Products"]["Gasoline"] +
                    mb["Products"]["Diesel"] +
                    mb["Products"]["JetKero"])

        c1, c2, c3 = st.columns(3)
        c1.metric("High-value products — single crude",
                  f"{hv_single:,.0f} bpd")
        c2.metric("High-value products — blend", f"{hv_blend:,.0f} bpd")
        c3.metric("Delta", f"{hv_blend - hv_single:+,.0f} bpd")

        # Side-by-side utilization
        cmp_df = util_single.merge(util_df, on="Unit", suffixes=("_single", "_blend"))
        cmp_df["delta_pct"] = cmp_df["Utilization_pct_blend"] - cmp_df["Utilization_pct_single"]
        st.dataframe(cmp_df[["Unit", "Utilization_pct_single", "Utilization_pct_blend",
                             "delta_pct"]].round(1),
                     use_container_width=True, hide_index=True)

        # Residue reduction
        res_single = mb_single["Blend"]["Residue"]
        res_blend = blend["Residue"]
        st.markdown(f"- Residue yield: **{res_single:.1f}% → {res_blend:.1f}%** "
                    f"(Δ {res_blend - res_single:+.1f} wt%)")
        # Crack spread value proxy
        base_value = hv_single * 95 + mb_single["Products"]["Coke"] * 20
        blend_value = hv_blend * 95 + mb["Products"]["Coke"] * 20
        st.markdown(f"- Estimated gross product value uplift: "
                    f"**${(blend_value - base_value)/1000:,.0f} k/day** "
                    f"(at $95/bbl high-value, $20/t coke proxy)")
    else:
        st.info("Enable blending in the sidebar to see the single-crude vs "
                "blend comparison.")

# ------------------------------------------------------------
# TAB 5 — EXCEL I/O
# ------------------------------------------------------------
with t_io:
    st.subheader("Excel Assay Upload & Material Balance Export")
    st.markdown("#### Upload a crude assay (.xlsx)")
    st.caption("Format 1 (horizontal): one row, columns "
               "`Name, API, Sulfur, LPG, LN, HN, Kero, Diesel, VGO, Residue` (all wt%).  "
               "Format 2 (vertical): two columns `Cut, Yield` — API/Sulfur/Price may be added.")
    uploaded = st.file_uploader("Upload assay Excel file",
                                 type=["xlsx", "xls"], key="io_upload")

    if uploaded is not None:
        try:
            df_up = pd.read_excel(uploaded)
            cols_lower = {c.lower(): c for c in df_up.columns}
            parsed = None

            # Detect horizontal format
            if "api" in cols_lower and "lpg" in cols_lower:
                row = df_up.iloc[0]
                parsed = {
                    "region": "Uploaded",
                    "API": float(row[cols_lower.get("api", "API")]),
                    "sulfur": float(row[cols_lower.get("sulfur", "Sulfur")]),
                    "price": float(row[cols_lower.get("price", "Price")]
                                   if "price" in cols_lower else 75.0),
                }
                for k in CUTS:
                    parsed[k] = float(row[cols_lower[k.lower()]])

            # Detect vertical format
            elif "cut" in cols_lower and "yield" in cols_lower:
                parsed = {"region": "Uploaded", "API": 32.0, "sulfur": 0.5,
                          "price": 75.0}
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
                # Normalize yields
                s = sum(parsed[k] for k in CUTS)
                if s > 0 and abs(s - 100) > 0.01:
                    for k in CUTS:
                        parsed[k] = parsed[k] * 100.0 / s
                name_key = f"Uploaded — {uploaded.name} — {len(CRUDES)+1}"
                CRUDES[name_key] = parsed
                st.success(f"Added **{name_key}** to the crude library. "
                           f"Reload or reselect to see it in the sidebar.")
            else:
                st.error("Could not parse Excel — check columns.")
        except Exception as e:
            st.error(f"Error reading file: {e}")

    st.markdown("---")
    st.markdown("#### Download current material balance workbook")

    def build_workbook():
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
            wb = writer.book
            hdr = wb.add_format({"bold": True, "bg_color": "#1f4e79",
                                  "font_color": "white", "border": 1})
            # Summary
            summary = pd.DataFrame([
                {"Field": "Feed rate (bpd)", "Value": feed_bpd},
                {"Field": "Base crude", "Value": base_crude},
                {"Field": "Blend", "Value": ", ".join(
                    f"{n} {f*100:.1f}%" for n, f in blend_components)},
                {"Field": "Blend API", "Value": round(blend["API"], 2)},
                {"Field": "Blend sulfur wt%", "Value": round(blend["sulfur"], 3)},
                {"Field": "Blended cost $/bbl", "Value": round(blend["price"], 2)},
                {"Field": "Product closure (bpd)",
                 "Value": round(mb["Products"]["Closure"], 0)},
                {"Field": "Closure % of feed",
                 "Value": round(100*mb["Products"]["Closure"]/feed_bpd, 2)},
            ])
            summary.to_excel(writer, sheet_name="Summary", index=False, startrow=1)
            for c, col in enumerate(summary.columns):
                summary_w = writer.sheets["Summary"]
                summary_w.write(0, c, col, hdr)

            # CDU
            pd.DataFrame([
                {"Cut": k, "Yield wt%": round(blend[k], 2),
                 "BPD": round(mb["CDU"][k], 0)} for k in CUTS
            ]).to_excel(writer, sheet_name="CDU", index=False)

            # Downstream units
            for unit_name in ["VDU", "FCC", "Reformer", "Hydrocracker",
                              "Coker", "Alkylation"]:
                df_u = pd.DataFrame([
                    {"Product": k, "BPD": round(v, 0)}
                    for k, v in mb[unit_name].items()
                ])
                df_u.to_excel(writer, sheet_name=unit_name, index=False)

            # Products
            pd.DataFrame([
                {"Product": k, "BPD": round(v, 0),
                 "Yield wt% of crude": round(100*v/feed_bpd, 2)}
                for k, v in mb["Products"].items()
                if k not in ("Closure",)
            ]).to_excel(writer, sheet_name="Products", index=False)

            # Utilization
            util_df.to_excel(writer, sheet_name="Utilization", index=False)

        return buf.getvalue()

    st.download_button(
        "⬇️ Download material balance workbook (.xlsx)",
        data=build_workbook(),
        file_name=f"material_balance_{feed_bpd}bpd.xlsx",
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
        'Refinery Simulator — Crude Blending, Distillation & Material Balance'
        '</span></div>',
        unsafe_allow_html=True
    )
