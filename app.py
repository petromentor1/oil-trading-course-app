import streamlit as st
import pandas as pd
import numpy as np

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="International Oil Supply & Trading - Dr. Amjad A Shah",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS FOR TOGGLES & UI ---
st.markdown("""
    <style>
    .stApp { background-color: #f4f6f9; }
    .main-header { color: #1f4e79; text-align: center; font-family: 'Helvetica'; margin-bottom: 0px; }
    .signature-header { color: #555555; text-align: center; font-size: 14px; font-style: italic; margin-top: 0px; margin-bottom: 20px; }
    .sub-header { color: #d35400; font-weight: bold; }
    .worked-example { background-color: #e8f4f8; padding: 15px; border-radius: 10px; border-left: 5px solid #2980b9; }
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

# --- SIDEBAR CONTROLS & TOGGLES ---
st.sidebar.image("https://img.icons8.com/color/96/000000/oil-industry.png", width=100)
st.sidebar.title("Course Dashboard")

# Instructor Signature in Sidebar
st.sidebar.markdown(
    "**Instructor:**  \n"
    "**Dr. Amjad A Shah**  \n"
    "BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng  \n\n"
    "**Date:** 14 - 18 Dec 2026  \n"
    "**Location:** Cape Town, South Africa"
)
st.sidebar.markdown("---")

st.sidebar.header("⚙️ Global Toggles")
show_examples = st.sidebar.toggle("Show Worked Examples", value=True)
show_research = st.sidebar.toggle("Show Research Cases", value=True)
show_math = st.sidebar.toggle("Show Advanced Calculations", value=False)
show_signature = st.sidebar.toggle("Show Instructor Signature in Footer", value=True)

st.sidebar.header("📅 Course Navigation")
selected_day = st.sidebar.radio(
    "Select Day:",
    ("Day 1: Essential Upstream", 
     "Day 2: Crude Oil Trading", 
     "Day 3: Refined Products", 
     "Day 4: Risk Management", 
     "Day 5: Legal & Regulatory")
)

# --- MAIN APP LOGIC ---

if selected_day == "Day 1: Essential Upstream":
    st.markdown('<h1 class="main-header">📅 Day 1: Essential Upstream Practices</h1>', unsafe_allow_html=True)
    st.markdown('<p class="signature-header">Prepared & Delivered by Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng</p>', unsafe_allow_html=True)
    st.markdown("### Origin, Geology, Drilling & Reserves")
    
    with st.expander("🔍 1. Origin of Petroleum & Traps", expanded=False):
        st.write("Covers structural and stratigraphic traps, petroleum in place, and recoverable reserves.")
        st.markdown("* **Structural Traps:** Anticlines, Faults.")
        st.markdown("* **Stratigraphic Traps:** Pinch-outs, Reefs.")
        if show_examples:
            st.markdown('<div class="worked-example"><b>Worked Example:</b> Simple Anticline Structural Trap. Draw a cross-section of a reservoir.</div>', unsafe_allow_html=True)
    
    with st.expander("🛠️ 2. Drilling & Well Logging", expanded=False):
        st.write("Exploration, appraisal, and development wells. Managed-Pressure Drilling, well control, and environmental consequences.")
        if show_examples:
            st.markdown('<div class="worked-example"><b>Worked Example:</b> Evaluate open-hole vs cased-hole measurements using the Integrated Formation-Evaluation Decision Matrix.</div>', unsafe_allow_html=True)
            
    with st.expander("🛢️ 3. International Oil Supply & Crude Quality", expanded=False):
        st.write("From subsurface resources to international cargoes. API gravity, sulfur, and crude assays.")
        
        # TOGGLE: Interactive API Gravity Calculator
        st.subheader("Interactive Tool: API Gravity Calculator")
        api_toggle = st.toggle("Enable API Calculator", key="api_calc")
        if api_toggle:
            sg = st.slider("Specific Gravity of Crude (Water = 1.0)", 0.7, 1.0, 0.85, 0.01)
            api_gravity = (141.5 / sg) - 131.5
            st.metric(label="Calculated API Gravity", value=f"{api_gravity:.2f} °API")
            if api_gravity > 31.1:
                st.success("Light Crude")
            elif api_gravity > 22.3:
                st.info("Medium Crude")
            else:
                st.warning("Heavy Crude")
                
        if show_examples:
            st.markdown('<div class="worked-example"><b>Table 2:</b> Crude-Assay to Refinery-Value Control Matrix. Calculate preliminary refinery economics.</div>', unsafe_allow_html=True)

    with st.expander("💰 4. Petroleum Economics", expanded=False):
        st.write("Cash flow, net present value (NPV), break-even price, and value chain exposure.")
        if show_math:
            st.code("NPV = Σ (Cash Flow_t / (1 + r)^t) - Initial Investment", language="python")
            st.latex(r"NPV = \sum_{t=1}^{n} \frac{CF_t}{(1+r)^t} - C_0")

elif selected_day == "Day 2: Crude Oil Trading":
    st.markdown('<h1 class="main-header">📅 Day 2: Crude Oil Trading</h1>', unsafe_allow_html=True)
    st.markdown('<p class="signature-header">Prepared & Delivered by Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng</p>', unsafe_allow_html=True)
    
    with st.expander("📈 1. Evolution of Pricing Systems", expanded=False):
        st.write("Posted Price Era → OPEC Administered Pricing → Net Back Pricing → Market-Related Pricing & Formulae Pricing.")
        st.write("**Spot Markets, Long Term Contracts, and Formula Pricing.**")
        
    with st.expander("🌍 2. Benchmarks & Price Reporting Agencies", expanded=False):
        st.write("Brent, WTI, Dubai-Oman, ASCI, TAPIS, ESPO.")
        st.write("Criteria for ideal benchmarks and determination of absolute value of crude.")
        
    with st.expander("📝 3. Contracts & Fiscal Tools", expanded=False):
        st.write("Production Sharing Contracts (PSC), Joint Operating Agreements, Cost Recovery, Profit Oil, Royalty and Tax.")
        if show_examples:
            st.markdown('<div class="worked-example"><b>Worked Example:</b> Profit Oil Component calculation. Given Cost Recovery ceiling and Total Production, split profit oil between IOC and NOC.</div>', unsafe_allow_html=True)
            
    with st.expander("🚢 4. Logistics & Freight", expanded=False):
        st.write("Terminal logistics, floating platform storage, crude oil lifting agreements, marine vessel nomination, laytime, and demurrage.")
        
        # TOGGLE: Interactive Freight Calculator
        st.subheader("Interactive Tool: Freight Cost Estimator")
        freight_toggle = st.toggle("Enable Freight Calculator", key="freight_calc")
        if freight_toggle:
            volume = st.number_input("Cargo Volume (Barrels)", min_value=1000, value=500000, step=10000)
            rate = st.number_input("Worldscale Rate (WS)", min_value=10.0, value=100.0, step=5.0)
            flat_rate = st.number_input("Flat Rate (USD/ton)", min_value=1.0, value=20.0, step=1.0)
            
            # Simplified freight calculation
            freight_cost = volume * (rate / 100) * (flat_rate / 7.33) # Assuming 7.33 bbl/ton
            st.metric(label="Estimated Freight Cost (USD)", value=f"${freight_cost:,.2f}")

elif selected_day == "Day 3: Refined Products Trading":
    st.markdown('<h1 class="main-header">📅 Day 3: Refined Products Trading</h1>', unsafe_allow_html=True)
    st.markdown('<p class="signature-header">Prepared & Delivered by Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng</p>', unsafe_allow_html=True)
    
    with st.expander("⚗️ 1. Refining I - Basics", expanded=False):
        st.write("Hydrocarbons (Paraffins, Olefins, Naphthenes, Aromatics), Catalysts, API and Sulfur, Separation, Treatment, Upgrading Conversion.")
        st.write("**The Crude Oil Assay** and basic refining processes.")
        
    with st.expander("🏭 2. Refining II - Upgrading", expanded=False):
        st.write("Cat Cracking, Hydrocracking, Visbreaking, Coking.")
        if show_research:
            st.info("Research evidence on hydrocracking efficiency and integrated refinery optimization.")
            
    with st.expander("⛽ 3. Oil Products & Qualities", expanded=False):
        st.write("Methane, Ethane, Propane, Butane, Naphtha, Gasoline, Kerosene, Gas Oil, Diesel, Lubes, Waxes, Bitumen, Coke.")
        st.write("Physical oil products and the grade value of crude.")
        
    with st.expander("💵 4. Gross Product Worth (GPW) & Blending", expanded=False):
        st.write("Gross Product Worth, GPW and Refiner Margin, Blending Refinery Economics.")
        
        # TOGGLE: Interactive GPW Calculator
        st.subheader("Interactive Tool: Simple GPW Calculator")
        gpw_toggle = st.toggle("Enable GPW Calculator", key="gpw_calc")
        if gpw_toggle:
            st.write("Calculate the Gross Product Worth based on product yields.")
            naphtha_yield = st.slider("Naphtha Yield (%)", 0, 100, 20)
            distillate_yield = st.slider("Distillate Yield (%)", 0, 100, 40)
            fuel_oil_yield = 100 - naphtha_yield - distillate_yield
            st.write(f"Fuel Oil Yield: {fuel_oil_yield}%")
            
            naphtha_price = st.number_input("Naphtha Price ($/bbl)", value=80.0)
            distillate_price = st.number_input("Distillate Price ($/bbl)", value=90.0)
            fuel_oil_price = st.number_input("Fuel Oil Price ($/bbl)", value=70.0)
            
            gpw = (naphtha_yield/100 * naphtha_price) + (distillate_yield/100 * distillate_price) + (fuel_oil_yield/100 * fuel_oil_price)
            st.metric(label="Calculated GPW ($/bbl)", value=f"${gpw:.2f}")

elif selected_day == "Day 4: Risk Management":
    st.markdown('<h1 class="main-header">📅 Day 4: Risk Management</h1>', unsafe_allow_html=True)
    st.markdown('<p class="signature-header">Prepared & Delivered by Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng</p>', unsafe_allow_html=True)
    
    with st.expander("📉 1. Measuring Risk & Hedging Principles", expanded=False):
        st.write("Strategic vs Operational Hedging, Basis Risk, Forward Market, Future Market.")
        
    with st.expander("🛡️ 2. Hedging Tools", expanded=False):
        st.write("Swaps, Options, Premiums, Option Style, Zero Cost Collar.")
        
    with st.expander("📊 3. Crack Spreads & Refinery Risk", expanded=False):
        st.write("Crack Spreads (e.g., 3-2-1 crack spread), Observed market structure.")
        
        # TOGGLE: Interactive 3-2-1 Crack Spread Calculator
        st.subheader("Interactive Tool: 3-2-1 Crack Spread")
        crack_toggle = st.toggle("Enable Crack Spread Calculator", key="crack_calc")
        if crack_toggle:
            crude_price = st.number_input("Crude Oil Price ($/bbl)", value=75.0)
            gasoline_price = st.number_input("Gasoline Price ($/gal)", value=2.50)
            distillate_price = st.number_input("Distillate Price ($/gal)", value=3.00)
            
            # Convert gallons to barrels (1 bbl = 42 gal)
            gasoline_bbl = gasoline_price * 42
            distillate_bbl = distillate_price * 42
            
            # 3-2-1 Formula: (2 * Gasoline + 1 * Distillate - 3 * Crude) / 3
            crack_spread = ((2 * gasoline_bbl) + (1 * distillate_bbl) - (3 * crude_price)) / 3
            st.metric(label="3-2-1 Crack Spread ($/bbl)", value=f"${crack_spread:.2f}")
            
    with st.expander("⚖️ 4. Strategic vs Operational Hedging", expanded=False):
        st.write("Risk Management Considerations, Tax Basis Risk, Choosing the Right Tools, Company Risk Profile and Appetite.")
        if show_examples:
            st.markdown('<div class="worked-example"><b>Worked Example:</b> Zero Cost Collar. Design a collar to protect against price drops without paying a premium.</div>', unsafe_allow_html=True)

elif selected_day == "Day 5: Legal & Regulatory":
    st.markdown('<h1 class="main-header">📅 Day 5: Legal and Regulatory</h1>', unsafe_allow_html=True)
    st.markdown('<p class="signature-header">Prepared & Delivered by Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng</p>', unsafe_allow_html=True)
    
    with st.expander("📜 1. Legal & Contractual Issues", expanded=False):
        st.write("Standardization of Terms, International Sales of Goods, Trade-rule interpretation, General Trade Laws, World Trade Organization.")
        
    with st.expander("🏦 2. Financial & Shipping Laws", expanded=False):
        st.write("Bank's Role, Irrevocable Documentary Letter of Credit, Standby Letter of Credit, Marine Insurance, Dispute Resolution.")
        
    with st.expander("🌐 3. International Sanctions & Compliance", expanded=False):
        st.write("Impact of National Laws, US and UN Trade Sanctions, Sovereign Immunity, Foreign Corrupt Practices Act (FCPA).")
        if show_research:
            st.warning("Research case: Compliance evidence from maritime trade and documentation, shipping and commercial feasibility.")
            
    with st.expander("🇺🇸🇬🇧🇸🇬 4. Regional Trading Hubs", expanded=False):
        st.write("**US:** Anti-Trust Legislation, Commodity Trading Law, Futures & Options Contracts, EFP.\n")
        st.write("**UK:** General Commercial Law, Competitive Law, Financial Services Law, IPE.\n")
        st.write("**Singapore:** Singapore Exchange, Comparison with London and New York, Controlling Financial Risk.")

# --- FOOTER WITH INSTRUCTOR SIGNATURE ---
if show_signature:
    st.markdown(
        '<div class="footer-signature">'
        'Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng<br>'
        '<span style="font-size: 13px; font-weight: normal;">Senior Consultant | International Oil Supply, Transportation, Refining & Trade</span>'
        '</div>', 
        unsafe_allow_html=True
    )

st.sidebar.markdown("---")
st.sidebar.info("Developed based on the syllabus of Dr. Amjad A Shah, BSc, MSc, MPhil, PhD, FHEA, SPE, MEI, CEng. Built with Python & Streamlit.")
