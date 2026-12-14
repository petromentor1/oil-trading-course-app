import streamlit as st
import pandas as pd
import numpy as np
import math

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="International Oil Supply, Transportation, Refining & Trade",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM CSS
# ============================================================
st.markdown("""
<style>
.stApp { background-color: #f4f6f9; }
.main-title { color: #1f4e79; text-align: center; font-family: Helvetica; margin-bottom: 0px; }
.signature-line { color: #555555; text-align: center; font-size: 14px; font-style: italic; margin-top: 0px; }
.footer-signature {
    text-align: center;
    padding: 20px;
    margin-top: 50px;
    border-top: 2px solid #1f4e79;
    color: #1f4e79;
    font-weight: bold;
    font-size: 16px;
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# HELPER FUNCTIONS
# ============================================================
def sg_from_api(api):
    return 141.5 / (api + 131.5)

def api_from_sg(sg):
    return (141.5 / sg) - 131.5

def watson_k(tb_f, sg):
    tb_r = tb_f + 459.67
    return (tb_r ** (1.0 / 3.0)) / sg

def watson_class(k):
    if k >= 12.5:
        return "Paraffinic"
    elif k >= 11.5:
        return "Naphthenic"
    else:
        return "Aromatic / Mixed"

def npv(rate, cashflows):
    return sum(cf / ((1 + rate) ** i) for i, cf in enumerate(cashflows))

def irr(cashflows):
    low, high = -0.9999, 10.0
    for _ in range(200):
        mid = (low + high) / 2
        val = npv(mid, cashflows)
        if abs(val) < 1e-7:
            return mid
        if val > 0:
            low = mid
        else:
            high = mid
    return (low + high) / 2

def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def black_scholes(S, K, T, r, sigma, option_type="call"):
    if T <= 0 or sigma <= 0:
        return max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if option_type == "call":
        return S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)
    return K * math.exp(-r * T) * norm_cdf(-d2) - S * norm_cdf(-d1)

def normalize_yields(yields):
    total = sum(yields.values())
    if total == 0:
        return {k: 0.0 for k in yields}, 0.0
    return {k: (v / total) * 100.0 for k, v in yields.items()}, total

# ============================================================
# SIDEBAR
# ============================================================
st.sidebar.image("https://img.icons8.com/color/96/000000/oil-industry.png", width=100)
st.sidebar.title("Technical Toolkit")

st.sidebar.markdown(
    "**Prepared by:**  \n"
    "**Dr. Amjad A Shah**  \n"
    "BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng"
)
st.sidebar.markdown("---")

st.sidebar.header("⚙️ Global Toggles")
show_signature = st.sidebar.toggle("Show Signature in Footer", value=True, key="sb_signature")
show_formulas = st.sidebar.toggle("Show Formulas", value=True, key="sb_formulas")
show_notes = st.sidebar.toggle("Show Technical Notes", value=True, key="sb_notes")
show_advanced = st.sidebar.toggle("Show Advanced Calculations", value=True, key="sb_advanced")
metric_units = st.sidebar.toggle("Use Metric Units where relevant", value=False, key="sb_metric")

st.sidebar.markdown("---")
st.sidebar.info(
    "Interactive technical calculations for crude quality, supply, logistics, "
    "refining valuation, pricing, hedging, risk and economics."
)

# ============================================================
# HEADER
# ============================================================
st.markdown(
    '<h1 class="main-title">International Oil Supply, Transportation, Refining & Trade</h1>',
    unsafe_allow_html=True
)
st.markdown(
    '<p class="signature-line">Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng</p>',
    unsafe_allow_html=True
)

# ============================================================
# TABS
# ============================================================
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🧪 Crude & Assay",
    "🚢 Supply & Logistics",
    "🏭 Refining & Valuation",
    "📈 Pricing & Hedging",
    "⚠️ Risk & Contracts",
    "💰 Economics & Finance"
])

# ============================================================
# TAB 1: CRUDE & ASSAY
# ============================================================
with tab1:
    st.header("Crude Oil Quality & Assay Calculations")

    with st.expander("1. API Gravity / Specific Gravity Converter", expanded=True):
        enable_api = st.toggle("Enable API / SG Calculator", value=True, key="t1_api_toggle")
        if enable_api:
            basis = st.radio("Input basis", ["API Gravity", "Specific Gravity"], horizontal=True, key="t1_basis")
            if basis == "API Gravity":
                api_in = st.number_input("API Gravity (°API)", min_value=1.0, max_value=100.0, value=32.0, step=0.1, key="t1_api_in")
                sg = sg_from_api(api_in)
            else:
                sg_in = st.number_input("Specific Gravity (water = 1.0)", min_value=0.5, max_value=1.2, value=0.865, step=0.001, key="t1_sg_in")
                sg = sg_in
                api_in = api_from_sg(sg_in)

            density_kg_m3 = sg * 999.016
            density_lb_gal = sg * 8.3454

            c1, c2, c3 = st.columns(3)
            c1.metric("API Gravity", f"{api_in:.2f} °API")
            c2.metric("Specific Gravity", f"{sg:.4f}")
            c3.metric("Density", f"{density_kg_m3:.1f} kg/m³" if metric_units else f"{density_lb_gal:.2f} lb/gal")

            if api_in >= 31.1:
                st.success("Classification: Light crude")
            elif api_in >= 22.3:
                st.info("Classification: Medium crude")
            else:
                st.warning("Classification: Heavy crude")

            if show_formulas:
                st.latex(r"SG = \frac{141.5}{API + 131.5}")
                st.latex(r"API = \frac{141.5}{SG} - 131.5")

    with st.expander("2. Crude Assay Distillation Yield Normalizer", expanded=False):
        enable_yield = st.toggle("Enable Yield Normalizer", value=True, key="t1_yield_toggle")
        if enable_yield:
            st.write("Enter raw assay yields; the tool normalizes to 100%.")
            light_ends = st.number_input("Light Ends / LPG (% vol)", 0.0, 100.0, 3.0, 0.1, key="t1_light")
            naphtha = st.number_input("Naphtha (% vol)", 0.0, 100.0, 20.0, 0.1, key="t1_naph")
            kerosene = st.number_input("Kerosene / Jet (% vol)", 0.0, 100.0, 10.0, 0.1, key="t1_ker")
            diesel = st.number_input("Diesel / Gas Oil (% vol)", 0.0, 100.0, 25.0, 0.1, key="t1_diesel")
            vgo = st.number_input("VGO (% vol)", 0.0, 100.0, 20.0, 0.1, key="t1_vgo")
            residue = st.number_input("Residue (% vol)", 0.0, 100.0, 22.0, 0.1, key="t1_res")

            raw = {
                "Light Ends": light_ends,
                "Naphtha": naphtha,
                "Kerosene": kerosene,
                "Diesel": diesel,
                "VGO": vgo,
                "Residue": residue
            }
            normalized, total = normalize_yields(raw)
            st.metric("Raw Total", f"{total:.2f}%")
            if abs(total - 100.0) > 0.01:
                st.warning("Raw total is not 100%; normalized values are shown below.")
            df = pd.DataFrame({
                "Cut": list(normalized.keys()),
                "Normalized % vol": [round(v, 2) for v in normalized.values()]
            })
            st.dataframe(df, use_container_width=True)

    with st.expander("3. Watson K / Hydrocarbon Character", expanded=False):
        enable_wk = st.toggle("Enable Watson K Calculator", value=True, key="t1_wk_toggle")
        if enable_wk:
            tb_f = st.number_input("Mean Average Boiling Point (°F)", min_value=100.0, max_value=1500.0, value=650.0, step=5.0, key="t1_tb")
            sg_wk = st.number_input("Specific Gravity for Watson K", min_value=0.5, max_value=1.2, value=0.85, step=0.001, key="t1_wk_sg")
            k = watson_k(tb_f, sg_wk)
            st.metric("Watson K", f"{k:.2f}")
            st.info(f"Character: {watson_class(k)}")
            if show_formulas:
                st.latex(r"K = \frac{(T_b + 459.67)^{1/3}}{SG}")

    with st.expander("4. Sulfur & Quality Penalty Indicator", expanded=False):
        enable_sulfur = st.toggle("Enable Sulfur Penalty Calculator", value=False, key="t1_sulfur_toggle")
        if enable_sulfur:
            sulfur = st.number_input("Sulfur (% wt)", 0.0, 6.0, 1.5, 0.05, key="t1_sulfur_in")
            base_price = st.number_input("Base crude price ($/bbl)", 0.0, 200.0, 75.0, 1.0, key="t1_base_price")
            penalty_per_pct = st.number_input("Penalty per 1% sulfur ($/bbl)", 0.0, 20.0, 2.0, 0.1, key="t1_penalty")
            penalty = sulfur * penalty_per_pct
            net_price = base_price - penalty
            st.metric("Sulfur Penalty ($/bbl)", f"${penalty:.2f}")
            st.metric("Adjusted Price ($/bbl)", f"${net_price:.2f}")

# ============================================================
# TAB 2: SUPPLY & LOGISTICS
# ============================================================
with tab2:
    st.header("Supply, Freight, Laytime & Delivered Cost")

    with st.expander("1. Freight Cost Estimator", expanded=True):
        enable_freight = st.toggle("Enable Freight Calculator", value=True, key="t2_freight_toggle")
        if enable_freight:
            volume_bbl = st.number_input("Cargo Volume (bbl)", min_value=1000.0, value=500000.0, step=10000.0, key="t2_vol")
            ws_rate = st.number_input("Worldscale Rate (WS)", min_value=1.0, value=100.0, step=5.0, key="t2_ws")
            flat_rate = st.number_input("Flat Rate (USD/tonne)", min_value=0.1, value=20.0, step=1.0, key="t2_flat")
            bbl_per_tonne = st.number_input("bbl per tonne", min_value=1.0, value=7.33, step=0.01, key="t2_bbl_t")
            tonnes = volume_bbl / bbl_per_tonne
            freight_usd = tonnes * flat_rate * (ws_rate / 100.0)
            freight_per_bbl = freight_usd / volume_bbl
            c1, c2, c3 = st.columns(3)
            c1.metric("Cargo Tonnes", f"{tonnes:,.0f}")
            c2.metric("Freight Cost (USD)", f"${freight_usd:,.0f}")
            c3.metric("Freight ($/bbl)", f"${freight_per_bbl:.2f}")
            if show_formulas:
                st.latex(r"Freight = \frac{Volume_{bbl}}{bbl/tonne} \times FlatRate \times \frac{WS}{100}")

    with st.expander("2. Laytime & Demurrage", expanded=False):
        enable_dem = st.toggle("Enable Laytime / Demurrage Calculator", value=True, key="t2_dem_toggle")
        if enable_dem:
            allowed_hours = st.number_input("Allowed Laytime (hours)", min_value=0.0, value=72.0, step=1.0, key="t2_allowed")
            actual_hours = st.number_input("Actual Time Used (hours)", min_value=0.0, value=80.0, step=1.0, key="t2_actual")
            demurrage_rate = st.number_input("Demurrage Rate (USD/day)", min_value=0.0, value=25000.0, step=1000.0, key="t2_dem_rate")
            despatch_rate = st.number_input("Despatch Rate (USD/day)", min_value=0.0, value=12500.0, step=1000.0, key="t2_desp_rate")
            diff_hours = actual_hours - allowed_hours
            if diff_hours > 0:
                amount = (diff_hours / 24.0) * demurrage_rate
                st.error(f"Demurrage due: ${amount:,.2f}")
            else:
                amount = (abs(diff_hours) / 24.0) * despatch_rate
                st.success(f"Despatch earned: ${amount:,.2f}")
            st.metric("Time Difference (hours)", f"{diff_hours:.1f}")

    with st.expander("3. Delivered Crude Cost", expanded=False):
        enable_delivered = st.toggle("Enable Delivered Cost Calculator", value=True, key="t2_del_toggle")
        if enable_delivered:
            fob_price = st.number_input("FOB Crude Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t2_fob")
            freight_bbl = st.number_input("Freight ($/bbl)", min_value=0.0, value=1.50, step=0.05, key="t2_freight_bbl")
            insurance_bbl = st.number_input("Insurance ($/bbl)", min_value=0.0, value=0.10, step=0.01, key="t2_ins")
            port_dues_bbl = st.number_input("Port / Terminal Dues ($/bbl)", min_value=0.0, value=0.20, step=0.01, key="t2_port")
            loss_bbl = st.number_input("Loss / Shrinkage ($/bbl)", min_value=0.0, value=0.05, step=0.01, key="t2_loss")
            cif = fob_price + freight_bbl + insurance_bbl + port_dues_bbl + loss_bbl
            st.metric("Delivered / CIF Price ($/bbl)", f"${cif:.2f}")

    with st.expander("4. Supply / Demand Balance", expanded=False):
        enable_balance = st.toggle("Enable Supply-Demand Balance", value=False, key="t2_bal_toggle")
        if enable_balance:
            production = st.number_input("Production (kb/d)", min_value=0.0, value=10000.0, step=100.0, key="t2_prod")
            consumption = st.number_input("Consumption (kb/d)", min_value=0.0, value=9800.0, step=100.0, key="t2_cons")
            imports = st.number_input("Imports (kb/d)", min_value=0.0, value=500.0, step=50.0, key="t2_imp")
            exports = st.number_input("Exports (kb/d)", min_value=0.0, value=700.0, step=50.0, key="t2_exp")
            balance = production + imports - consumption - exports
            st.metric("Net Balance (kb/d)", f"{balance:,.0f}")
            if balance > 0:
                st.info("Market surplus / build")
            elif balance < 0:
                st.warning("Market deficit / draw")
            else:
                st.success("Balanced")

# ============================================================
# TAB 3: REFINING & VALUATION
# ============================================================
with tab3:
    st.header("Refining Economics, GPW & Crack Spreads")

    with st.expander("1. Gross Product Worth (GPW)", expanded=True):
        enable_gpw = st.toggle("Enable GPW Calculator", value=True, key="t3_gpw_toggle")
        if enable_gpw:
            st.write("Enter product yields and prices.")
            naphtha_y = st.slider("Naphtha Yield (% vol)", 0.0, 100.0, 20.0, 0.5, key="t3_naph_y")
            distillate_y = st.slider("Distillate Yield (% vol)", 0.0, 100.0, 40.0, 0.5, key="t3_dist_y")
            fuel_oil_y = max(0.0, 100.0 - naphtha_y - distillate_y)
            st.write(f"Fuel Oil / Residue Yield: {fuel_oil_y:.1f}%")

            naphtha_p = st.number_input("Naphtha Price ($/bbl)", min_value=0.0, value=80.0, step=1.0, key="t3_naph_p")
            distillate_p = st.number_input("Distillate Price ($/bbl)", min_value=0.0, value=95.0, step=1.0, key="t3_dist_p")
            fuel_oil_p = st.number_input("Fuel Oil Price ($/bbl)", min_value=0.0, value=70.0, step=1.0, key="t3_fo_p")
            crude_cost = st.number_input("Crude Cost ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t3_crude_cost")
            refining_opex = st.number_input("Refining Opex ($/bbl)", min_value=0.0, value=4.0, step=0.25, key="t3_opex")

            gpw = (naphtha_y/100.0*naphtha_p) + (distillate_y/100.0*distillate_p) + (fuel_oil_y/100.0*fuel_oil_p)
            net_margin = gpw - crude_cost - refining_opex

            c1, c2, c3 = st.columns(3)
            c1.metric("GPW ($/bbl)", f"${gpw:.2f}")
            c2.metric("Crude + Opex ($/bbl)", f"${crude_cost + refining_opex:.2f}")
            c3.metric("Net Refining Margin ($/bbl)", f"${net_margin:.2f}")

            if show_formulas:
                st.latex(r"GPW = \sum_i (Yield_i \times Price_i)")
                st.latex(r"NetMargin = GPW - CrudeCost - Opex")

    with st.expander("2. 3-2-1 Crack Spread", expanded=False):
        enable_crack = st.toggle("Enable 3-2-1 Crack Spread", value=True, key="t3_crack_toggle")
        if enable_crack:
            crude = st.number_input("Crude Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t3_crude")
            gasoline_gal = st.number_input("Gasoline Price ($/gal)", min_value=0.0, value=2.50, step=0.01, key="t3_gas_p")
            distillate_gal = st.number_input("Distillate Price ($/gal)", min_value=0.0, value=3.00, step=0.01, key="t3_dist_gal")
            gasoline_bbl = gasoline_gal * 42.0
            distillate_bbl = distillate_gal * 42.0
            crack = ((2.0 * gasoline_bbl) + (1.0 * distillate_bbl) - (3.0 * crude)) / 3.0
            st.metric("3-2-1 Crack Spread ($/bbl)", f"${crack:.2f}")
            if show_formulas:
                st.latex(r"Crack_{3-2-1} = \frac{2P_{gasoline} + 1P_{distillate} - 3P_{crude}}{3}")

    with st.expander("3. Blending Economics", expanded=False):
        enable_blend = st.toggle("Enable Blending Calculator", value=False, key="t3_blend_toggle")
        if enable_blend:
            vol_a = st.number_input("Component A Volume (bbl)", min_value=0.0, value=10000.0, step=100.0, key="t3_ca_v")
            price_a = st.number_input("Component A Price ($/bbl)", min_value=0.0, value=70.0, step=1.0, key="t3_ca_p")
            vol_b = st.number_input("Component B Volume (bbl)", min_value=0.0, value=5000.0, step=100.0, key="t3_cb_v")
            price_b = st.number_input("Component B Price ($/bbl)", min_value=0.0, value=85.0, step=1.0, key="t3_cb_p")
            total_vol = vol_a + vol_b
            blend_value = (vol_a * price_a + vol_b * price_b) / total_vol if total_vol > 0 else 0.0
            st.metric("Blend Volume (bbl)", f"{total_vol:,.0f}")
            st.metric("Weighted Blend Value ($/bbl)", f"${blend_value:.2f}")

    with st.expander("4. Refinery Yield Normalization", expanded=False):
        enable_ref_norm = st.toggle("Enable Refinery Yield Normalizer", value=False, key="t3_refnorm_toggle")
        if enable_ref_norm:
            lpg = st.number_input("LPG (%)", 0.0, 100.0, 3.0, 0.1, key="t3_lpg")
            naph = st.number_input("Naphtha (%)", 0.0, 100.0, 15.0, 0.1, key="t3_naph")
            jet = st.number_input("Jet (%)", 0.0, 100.0, 10.0, 0.1, key="t3_jet")
            diesel_y = st.number_input("Diesel (%)", 0.0, 100.0, 30.0, 0.1, key="t3_diesel")
            vgo_y = st.number_input("VGO (%)", 0.0, 100.0, 20.0, 0.1, key="t3_vgo")
            res_y = st.number_input("Residue (%)", 0.0, 100.0, 22.0, 0.1, key="t3_res")
            raw = {"LPG": lpg, "Naphtha": naph, "Jet": jet, "Diesel": diesel_y, "VGO": vgo_y, "Residue": res_y}
            normalized, total = normalize_yields(raw)
            st.metric("Raw Total", f"{total:.2f}%")
            st.dataframe(pd.DataFrame({
                "Product": list(normalized.keys()),
                "Normalized %": [round(v, 2) for v in normalized.values()]
            }), use_container_width=True)

# ============================================================
# TAB 4: PRICING & HEDGING
# ============================================================
with tab4:
    st.header("Crude Pricing, Formula Pricing & Hedging")

    with st.expander("1. Formula Price Builder", expanded=True):
        enable_formula = st.toggle("Enable Formula Price Calculator", value=True, key="t4_formula_toggle")
        if enable_formula:
            benchmark = st.number_input("Benchmark Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t4_bench")
            differential = st.number_input("Grade / Quality Differential ($/bbl)", min_value=-50.0, value=1.50, step=0.10, key="t4_grade")
            time_diff = st.number_input("Time Differential ($/bbl)", min_value=-50.0, value=0.25, step=0.05, key="t4_time")
            location_diff = st.number_input("Location / Freight Differential ($/bbl)", min_value=-50.0, value=-0.75, step=0.05, key="t4_loc")
            final_price = benchmark + differential + time_diff + location_diff
            st.metric("Formula Price ($/bbl)", f"${final_price:.2f}")
            if show_formulas:
                st.latex(r"P = P_{benchmark} + D_{grade} + D_{time} + D_{location}")

    with st.expander("2. Futures Margin & Variation Margin", expanded=False):
        enable_margin = st.toggle("Enable Futures Margin Calculator", value=True, key="t4_margin_toggle")
        if enable_margin:
            contract_size = st.number_input("Contract Size (bbl)", min_value=1.0, value=1000.0, step=100.0, key="t4_size")
            entry_price = st.number_input("Entry Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t4_entry")
            current_price = st.number_input("Current Price ($/bbl)", min_value=0.0, value=78.0, step=1.0, key="t4_curr")
            initial_margin_pct = st.number_input("Initial Margin (%)", min_value=0.1, value=10.0, step=0.5, key="t4_im")
            maintenance_margin_pct = st.number_input("Maintenance Margin (%)", min_value=0.1, value=7.5, step=0.5, key="t4_mm")
            position = st.selectbox("Position", ["Long", "Short"], key="t4_pos")
            notional = contract_size * entry_price
            initial_margin = notional * initial_margin_pct / 100.0
            maintenance_margin = notional * maintenance_margin_pct / 100.0
            if position == "Long":
                variation = (current_price - entry_price) * contract_size
            else:
                variation = (entry_price - current_price) * contract_size
            c1, c2, c3 = st.columns(3)
            c1.metric("Notional", f"${notional:,.0f}")
            c2.metric("Initial Margin", f"${initial_margin:,.0f}")
            c3.metric("Variation Margin", f"${variation:,.0f}")
            if initial_margin + variation < maintenance_margin:
                st.warning("Margin call threshold breached.")

    with st.expander("3. Swap / Contract for Difference", expanded=False):
        enable_swap = st.toggle("Enable Swap Settlement Calculator", value=True, key="t4_swap_toggle")
        if enable_swap:
            volume = st.number_input("Volume (bbl)", min_value=0.0, value=100000.0, step=1000.0, key="t4_swap_vol")
            fixed_price = st.number_input("Fixed Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t4_fixed")
            floating_price = st.number_input("Floating / Settlement Price ($/bbl)", min_value=0.0, value=78.0, step=1.0, key="t4_float")
            payer = st.selectbox("Payer of Fixed", ["Buyer pays fixed", "Seller pays fixed"], key="t4_payer")
            settlement = (floating_price - fixed_price) * volume
            if payer == "Seller pays fixed":
                settlement = -settlement
            st.metric("Net Settlement (USD)", f"${settlement:,.2f}")
            if settlement > 0:
                st.success("Net receiver of settlement")
            else:
                st.error("Net payer of settlement")

    with st.expander("4. Black-Scholes Option Premium", expanded=False):
        enable_bs = st.toggle("Enable Black-Scholes Calculator", value=True, key="t4_bs_toggle")
        if enable_bs:
            S = st.number_input("Underlying Price ($/bbl)", min_value=0.01, value=75.0, step=1.0, key="t4_bs_s")
            K = st.number_input("Strike Price ($/bbl)", min_value=0.01, value=75.0, step=1.0, key="t4_bs_k")
            T = st.number_input("Time to Expiry (years)", min_value=0.001, value=0.25, step=0.01, key="t4_bs_t")
            r = st.number_input("Risk-free Rate (decimal)", min_value=0.0, value=0.05, step=0.01, key="t4_bs_r")
            sigma = st.number_input("Volatility (decimal)", min_value=0.001, value=0.30, step=0.01, key="t4_bs_sig")
            opt_type = st.selectbox("Option Type", ["call", "put"], key="t4_opt_type")
            premium = black_scholes(S, K, T, r, sigma, opt_type)
            st.metric("Option Premium ($/bbl)", f"${premium:.4f}")
            if show_formulas:
                st.latex(r"C = S N(d_1) - K e^{-rT} N(d_2)")
                st.latex(r"P = K e^{-rT} N(-d_2) - S N(-d_1)")

    with st.expander("5. Zero-Cost Collar Payoff", expanded=False):
        enable_collar = st.toggle("Enable Collar Payoff Calculator", value=False, key="t4_collar_toggle")
        if enable_collar:
            current = st.number_input("Current Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t4_col_curr")
            put_strike = st.number_input("Put Strike ($/bbl)", min_value=0.0, value=70.0, step=1.0, key="t4_put")
            call_strike = st.number_input("Call Strike ($/bbl)", min_value=0.0, value=85.0, step=1.0, key="t4_call")
            volume = st.number_input("Hedge Volume (bbl)", min_value=0.0, value=100000.0, step=1000.0, key="t4_hedge_vol")
            expiry_price = st.number_input("Expiry Price ($/bbl)", min_value=0.0, value=65.0, step=1.0, key="t4_exp")
            put_payoff = max(put_strike - expiry_price, 0.0)
            call_payoff = max(expiry_price - call_strike, 0.0)
            net_hedge = (put_payoff - call_payoff) * volume
            effective = expiry_price + (put_payoff - call_payoff)
            c1, c2 = st.columns(2)
            c1.metric("Net Hedge Payoff (USD)", f"${net_hedge:,.0f}")
            c2.metric("Effective Realized Price ($/bbl)", f"${effective:.2f}")

# ============================================================
# TAB 5: RISK & CONTRACTS
# ============================================================
with tab5:
    st.header("Risk, Contracts & Fiscal Terms")

    with st.expander("1. Production Sharing Contract Split", expanded=True):
        enable_psc = st.toggle("Enable PSC Profit Oil Calculator", value=True, key="t5_psc_toggle")
        if enable_psc:
            gross_prod = st.number_input("Gross Production (bbl/day)", min_value=0.0, value=100000.0, step=1000.0, key="t5_prod")
            cost_recovery_ceiling = st.number_input("Cost Recovery Ceiling (%)", min_value=0.0, max_value=100.0, value=60.0, step=1.0, key="t5_crc")
            cost_oil_claimed = st.number_input("Cost Oil Claimed (bbl/day)", min_value=0.0, value=50000.0, step=1000.0, key="t5_coc")
            profit_oil_ioc_share = st.number_input("IOC Profit Oil Share (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0, key="t5_ioc")
            royalty_pct = st.number_input("Royalty (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5, key="t5_roy_psc")
            tax_pct = st.number_input("Tax on IOC Profit Oil (%)", min_value=0.0, max_value=100.0, value=35.0, step=1.0, key="t5_tax_psc")

            royalty = gross_prod * royalty_pct / 100.0
            available = gross_prod - royalty
            cost_oil = min(cost_oil_claimed, available * cost_recovery_ceiling / 100.0)
            profit_oil = available - cost_oil
            ioc_profit = profit_oil * profit_oil_ioc_share / 100.0
            host_profit = profit_oil - ioc_profit
            ioc_tax = ioc_profit * tax_pct / 100.0
            ioc_net = ioc_profit - ioc_tax

            c1, c2, c3 = st.columns(3)
            c1.metric("Royalty (bbl/d)", f"{royalty:,.0f}")
            c2.metric("Cost Oil (bbl/d)", f"{cost_oil:,.0f}")
            c3.metric("Profit Oil (bbl/d)", f"{profit_oil:,.0f}")
            c4, c5, c6 = st.columns(3)
            c4.metric("IOC Profit Oil (bbl/d)", f"{ioc_profit:,.0f}")
            c5.metric("Host Profit Oil (bbl/d)", f"{host_profit:,.0f}")
            c6.metric("IOC Net After Tax (bbl/d)", f"{ioc_net:,.0f}")

    with st.expander("2. Basis Risk & Hedge Effectiveness", expanded=False):
        enable_basis = st.toggle("Enable Basis Risk Calculator", value=True, key="t5_basis_toggle")
        if enable_basis:
            spot_price = st.number_input("Spot Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t5_spot")
            futures_price = st.number_input("Futures Price ($/bbl)", min_value=0.0, value=76.0, step=1.0, key="t5_fut")
            basis = spot_price - futures_price
            hedge_ratio = st.number_input("Hedge Ratio", min_value=0.0, max_value=2.0, value=1.0, step=0.05, key="t5_hr")
            exposure = st.number_input("Physical Exposure (bbl)", min_value=0.0, value=100000.0, step=1000.0, key="t5_exp")
            hedge_pnl = (futures_price - spot_price) * hedge_ratio * exposure
            st.metric("Basis ($/bbl)", f"${basis:.2f}")
            st.metric("Hedge P&L (USD)", f"${hedge_pnl:,.0f}")
            if show_notes:
                st.caption("Basis = Spot - Futures. Positive basis means spot trades at a premium.")

    with st.expander("3. Royalty & Tax Netback", expanded=False):
        enable_tax = st.toggle("Enable Royalty / Tax Netback", value=False, key="t5_tax_toggle")
        if enable_tax:
            gross_revenue = st.number_input("Gross Revenue (USD)", min_value=0.0, value=10000000.0, step=100000.0, key="t5_grev")
            royalty = st.number_input("Royalty (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5, key="t5_roy_tax")
            opex = st.number_input("Operating Cost (USD)", min_value=0.0, value=2000000.0, step=100000.0, key="t5_opex")
            capex = st.number_input("Capital Cost (USD)", min_value=0.0, value=3000000.0, step=100000.0, key="t5_capex")
            tax = st.number_input("Tax (%)", min_value=0.0, max_value=100.0, value=35.0, step=1.0, key="t5_tax_rate")
            royalty_amt = gross_revenue * royalty / 100.0
            taxable = gross_revenue - royalty_amt - opex - capex
            tax_amt = max(taxable, 0.0) * tax / 100.0
            net = taxable - tax_amt
            c1, c2, c3 = st.columns(3)
            c1.metric("Royalty", f"${royalty_amt:,.0f}")
            c2.metric("Tax", f"${tax_amt:,.0f}")
            c3.metric("Net Cash", f"${net:,.0f}")

    with st.expander("4. Break-Even Price", expanded=False):
        enable_be = st.toggle("Enable Break-Even Calculator", value=True, key="t5_be_toggle")
        if enable_be:
            fixed_cost = st.number_input("Fixed Cost (USD)", min_value=0.0, value=5000000.0, step=100000.0, key="t5_fc")
            variable_cost_bbl = st.number_input("Variable Cost ($/bbl)", min_value=0.0, value=20.0, step=1.0, key="t5_vc")
            volume = st.number_input("Volume (bbl)", min_value=1.0, value=100000.0, step=1000.0, key="t5_vol_be")
            royalty_be = st.number_input("Royalty (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5, key="t5_roy_be")
            tax_be = st.number_input("Tax (%)", min_value=0.0, max_value=100.0, value=35.0, step=1.0, key="t5_tax_be")
            breakeven = variable_cost_bbl + fixed_cost / volume
            breakeven_after = breakeven / ((1 - royalty_be/100.0) * (1 - tax_be/100.0))
            st.metric("Break-Even Before Royalty/Tax ($/bbl)", f"${breakeven:.2f}")
            st.metric("Break-Even After Royalty/Tax ($/bbl)", f"${breakeven_after:.2f}")

# ============================================================
# TAB 6: ECONOMICS & FINANCE
# ============================================================
with tab6:
    st.header("Project Economics, NPV, IRR & Unit Conversions")

    with st.expander("1. NPV / IRR Calculator", expanded=True):
        enable_npv = st.toggle("Enable NPV / IRR Calculator", value=True, key="t6_npv_toggle")
        if enable_npv:
            initial = st.number_input("Initial Investment (USD)", min_value=0.0, value=10000000.0, step=100000.0, key="t6_init")
            cashflows_str = st.text_input(
                "Annual Cash Flows (comma-separated, USD)",
                value="3000000, 4000000, 5000000, 5000000, 4000000",
                key="t6_cf"
            )
            discount_rate = st.number_input("Discount Rate (decimal)", min_value=0.0, value=0.10, step=0.01, key="t6_disc")
            try:
                cashflows = [float(x.strip()) for x in cashflows_str.split(",") if x.strip()]
                full_cf = [-initial] + cashflows
                npv_val = npv(discount_rate, full_cf)
                irr_val = irr(full_cf)
                c1, c2 = st.columns(2)
                c1.metric("NPV (USD)", f"${npv_val:,.0f}")
                c2.metric("IRR", f"{irr_val*100:.2f}%")
                if show_formulas:
                    st.latex(r"NPV = \sum_{t=0}^{n} \frac{CF_t}{(1+r)^t}")
            except Exception as e:
                st.error(f"Invalid cash flow input: {e}")

    with st.expander("2. Unit Conversion Toolkit", expanded=False):
        enable_units = st.toggle("Enable Unit Conversion", value=True, key="t6_units_toggle")
        if enable_units:
            volume_bbl = st.number_input("Volume (bbl)", min_value=0.0, value=1000.0, step=10.0, key="t6_vol_u")
            bbl_per_tonne = st.number_input("bbl per tonne", min_value=1.0, value=7.33, step=0.01, key="t6_bbl_tonne")
            gallons = volume_bbl * 42.0
            cubic_meters = volume_bbl * 0.158987
            tonnes = volume_bbl / bbl_per_tonne
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Barrels", f"{volume_bbl:,.1f}")
            c2.metric("Gallons", f"{gallons:,.1f}")
            c3.metric("Cubic Meters", f"{cubic_meters:,.2f}")
            c4.metric("Tonnes", f"{tonnes:,.1f}")

    with st.expander("3. Price Unit Converter", expanded=False):
        enable_price_conv = st.toggle("Enable Price Unit Converter", value=True, key="t6_priceconv_toggle")
        if enable_price_conv:
            price_bbl = st.number_input("Price ($/bbl)", min_value=0.0, value=75.0, step=1.0, key="t6_price_bbl")
            bbl_per_tonne_conv = st.number_input("bbl per tonne for conversion", min_value=1.0, value=7.33, step=0.01, key="t6_conv")
            price_tonne = price_bbl * bbl_per_tonne_conv
            price_gal = price_bbl / 42.0
            price_m3 = price_bbl / 0.158987
            c1, c2, c3 = st.columns(3)
            c1.metric("$/tonne", f"${price_tonne:.2f}")
            c2.metric("$/gallon", f"${price_gal:.4f}")
            c3.metric("$/m³", f"${price_m3:.2f}")

    with st.expander("4. Sensitivity Table: Revenue vs Price", expanded=False):
        enable_sens = st.toggle("Enable Sensitivity Table", value=True, key="t6_sens_toggle")
        if enable_sens:
            base_volume = st.number_input("Volume (bbl)", min_value=0.0, value=100000.0, step=1000.0, key="t6_bv")
            base_cost = st.number_input("Total Cost (USD)", min_value=0.0, value=6000000.0, step=100000.0, key="t6_bc")
            low_price = st.number_input("Low Price ($/bbl)", min_value=0.0, value=60.0, step=1.0, key="t6_lp")
            high_price = st.number_input("High Price ($/bbl)", min_value=0.0, value=90.0, step=1.0, key="t6_hp")
            steps = st.slider("Number of Price Points", min_value=2, max_value=10, value=5, key="t6_steps")
            prices = np.linspace(low_price, high_price, steps)
            rows = []
            for p in prices:
                revenue = p * base_volume
                profit = revenue - base_cost
                rows.append({"Price ($/bbl)": round(p, 2), "Revenue (USD)": round(revenue, 0), "Profit (USD)": round(profit, 0)})
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ============================================================
# FOOTER SIGNATURE
# ============================================================
if show_signature:
    st.markdown(
        '<div class="footer-signature">'
        'Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng<br>'
        '<span style="font-size: 13px; font-weight: normal;">'
        'International Oil Supply, Transportation, Refining & Trade — Technical Toolkit'
        '</span>'
        '</div>',
        unsafe_allow_html=True
    )
