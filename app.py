import streamlit as st
import pandas as pd
import json
import re
import time
import sqlite3
import uuid
from pathlib import Path
from datetime import date, datetime
import plotly.express as px
import plotly.graph_objects as go
try:
    from google import genai
except ImportError:
    genai = None

# ==========================================
# 1. PAGE CONFIGURATION & METADATA
# ==========================================
st.set_page_config(
    page_title="FinAI | Enterprise Wealth Terminal", 
    page_icon="💠", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 2. ADVANCED CSS INJECTION (UI/UX)
# ==========================================
def inject_custom_css():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;700&display=swap');
        
        /* Global Variables & Typography */
        :root {
            --bg-base: #0B0E14;
            --bg-panel: #151A23;
            --text-main: #F8FAFC;
            --text-muted: #94A3B8;
            --accent-primary: #10B981;
            --accent-hover: #059669;
            --accent-glow: rgba(16, 185, 129, 0.3);
            --border-color: #2D3748;
        }
        
        .stApp { background-color: var(--bg-base); color: var(--text-main); font-family: 'Inter', sans-serif; }
        h1, h2, h3, h4, h5, h6 { color: var(--text-main) !important; font-weight: 700 !important; letter-spacing: -0.03em; }
        p { color: var(--text-muted); line-height: 1.6; }
        
        /* Sidebar Styling */
        [data-testid="stSidebar"] { background-color: var(--bg-panel); border-right: 1px solid var(--border-color); }
        [data-testid="stSidebar"] hr { border-color: var(--border-color); }
        
        /* Custom Buttons */
        .stButton > button {
            background: linear-gradient(135deg, #10B981 0%, #059669 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 12px !important;
            font-weight: 600 !important;
            padding: 0.75rem 2rem !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            box-shadow: 0 4px 12px var(--accent-glow);
            width: 100%;
        }
        .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px var(--accent-glow);
        }
        
        /* Metric Cards - Glassmorphism */
        [data-testid="metric-container"] {
            background: rgba(21, 26, 35, 0.7);
            border: 1px solid rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-radius: 16px;
            padding: 1.5rem;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }
        [data-testid="metric-container"]:hover {
            transform: translateY(-4px);
            border-color: rgba(16, 185, 129, 0.4);
        }
        [data-testid="stMetricValue"] { font-size: 2.5rem !important; font-weight: 800 !important; color: var(--accent-primary) !important; font-family: 'JetBrains Mono', monospace; }
        [data-testid="stMetricLabel"] { font-size: 1rem !important; color: var(--text-muted) !important; font-weight: 500 !important; text-transform: uppercase; letter-spacing: 1px; }
        
        /* Dataframes & Tables */
        [data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid var(--border-color); background: var(--bg-panel); }
        
        /* Tabs Styling */
        [data-testid="stTabs"] { background: transparent; }
        [data-baseweb="tab-list"] { gap: 1rem; background-color: var(--bg-panel); padding: 0.5rem; border-radius: 12px; border: 1px solid var(--border-color); }
        [data-baseweb="tab"] { background-color: transparent; border-radius: 8px; padding: 0.5rem 1rem; color: var(--text-muted); font-weight: 600; border: none; }
        [aria-selected="true"] { background-color: rgba(16, 185, 129, 0.15) !important; color: var(--accent-primary) !important; }
        
        /* Advanced Globe Animation */
        .globe-wrapper { display: flex; justify-content: center; align-items: center; flex-direction: column; padding: 2rem; }
        .hologram-globe {
            width: 240px; height: 240px; border-radius: 50%;
            background: radial-gradient(circle at 30% 30%, #34D399, #10B981, #064E3B);
            box-shadow: 0 0 40px rgba(16, 185, 129, 0.3), inset -15px -15px 30px rgba(0,0,0,0.6), inset 15px 15px 30px rgba(255,255,255,0.2);
            animation: float 6s ease-in-out infinite, pulse-glow 4s ease-in-out infinite alternate;
            display: flex; justify-content: center; align-items: center; text-align: center; position: relative;
        }
        .hologram-globe::after {
            content: ''; position: absolute; top: -10px; left: -10px; right: -10px; bottom: -10px;
            border-radius: 50%; border: 2px solid rgba(16, 185, 129, 0.1);
            animation: spin 10s linear infinite;
        }
        .globe-value { font-family: 'JetBrains Mono', monospace; color: #FFFFFF; font-size: 2.2rem; font-weight: 900; text-shadow: 0px 4px 15px rgba(0,0,0,0.8); z-index: 2; }
        .globe-subtitle { margin-top: 1.5rem; font-size: 1rem; color: var(--text-muted); font-weight: 600; text-transform: uppercase; letter-spacing: 3px; }
        
        @keyframes float { 0% { transform: translateY(0px); } 50% { transform: translateY(-15px); } 100% { transform: translateY(0px); } }
        @keyframes pulse-glow { 0% { box-shadow: 0 0 30px rgba(16, 185, 129, 0.2); } 100% { box-shadow: 0 0 60px rgba(16, 185, 129, 0.5); } }
        @keyframes spin { 100% { transform: rotate(360deg); } }
        
        /* Chat UI Enhancements */
        [data-testid="stChatMessage"] { background-color: var(--bg-panel); border-radius: 12px; padding: 1rem; border: 1px solid var(--border-color); margin-bottom: 1rem; }
        [data-testid="stChatInput"] { background-color: var(--bg-panel) !important; border: 1px solid var(--accent-primary) !important; border-radius: 16px; box-shadow: 0 0 15px rgba(16, 185, 129, 0.1); }
        [data-testid="stChatInput"] textarea { color: #FFFFFF !important; font-weight: 500; }
    </style>
    """, unsafe_allow_html=True)

inject_custom_css()

# ==========================================
# 3. PERSISTENT MEMORY & STATE
def init_state():
    defaults = {
        "setup_complete": False,
        "expenses_df": pd.DataFrame([{"Category": "Pending Setup...", "Amount": 0.0}]),
        "chat_history": [{"role": "assistant", "content": "💠 **Terminal Active.** Enter your income and list your expenses. I will architect your budget."}],
        "wealth_tier": "Unranked",
        "split_ratios": {"Savings": 15, "Short_Term": 25, "Long_Term": 40, "Fun_Money": 10, "Entertainment": 10}
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

init_state()

# ==========================================
# 4. CORE FINANCIAL LOGIC & HELPERS
# ==========================================
def get_wealth_tier(savings_rate):
    if savings_rate >= 0.50: return "💎 Diamond (FIRE Achiever)"
    elif savings_rate >= 0.30: return "🥇 Gold (Wealth Builder)"
    elif savings_rate >= 0.15: return "🥈 Silver (Solid Foundation)"
    elif savings_rate > 0.0: return "🥉 Bronze (Getting Started)"
    return "⚠️ Unranked (Action Required)"

def calc_metrics(df, income):
    df_clean = df.copy()
    df_clean["Amount"] = pd.to_numeric(df_clean["Amount"], errors="coerce").fillna(0)
    
    total_allocated = df_clean["Amount"].sum()
    unallocated = income - total_allocated
    
    # Identify savings/investments based on keywords
    savings_keywords = "invest|sav|emergency|short-term|long-term|stocks|crypto|roth"
    savings_mask = df_clean["Category"].str.contains(savings_keywords, case=False, na=False)
    
    actual_savings = df_clean.loc[savings_mask, "Amount"].sum() + (unallocated if unallocated > 0 else 0)
    savings_rate = actual_savings / income if income > 0 else 0
    
    return total_allocated, unallocated, actual_savings, savings_rate

def categorize_expense(description):
    text = description.lower()
    rules = {"Housing": r"rent|mortgage|housing", "Food": r"food|grocery|grocer|restaurant|lunch|dinner|coffee|cafe", "Transport": r"uber|ola|fuel|petrol|bus|metro|train|taxi", "Utilities": r"electric|water|internet|phone|wifi|bill", "Health": r"health|medical|doctor|pharmacy|medicine", "Shopping": r"shopping|clothes|amazon", "Debt": r"debt|loan|emi|credit card", "Savings": r"saving|emergency fund", "Investments": r"invest|stock|mutual fund|sip|crypto", "Entertainment": r"movie|netflix|spotify|game|entertain"}
    for category, pattern in rules.items():
        if re.search(pattern, text): return category
    return "Other"

def parse_expense_text(text):
    # Handles common forms such as "Rent 1200, groceries 350" and "$18 coffee".
    results=[]
    patterns=[r"(?P<desc>[\w][\w &\x27/-]{0,40}?)\s*(?:[:=]|\s)\s*(?:[$\u20b9\u20ac\u00a3]\s*)?(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\b", r"(?:[$\u20b9\u20ac\u00a3]\s*)(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\s+(?P<desc>[\w][\w &\x27/-]{0,40})"]
    for pattern in patterns:
        for m in re.finditer(pattern,text):
            desc=m.group("desc").strip(" ,.;:-")
            try: amount=float(m.group("amount").replace(",",""))
            except ValueError: continue
            if desc.lower() in {"income","salary","total","budget"} or amount<=0: continue
            if not any(x["Category"].lower()==desc.lower() and x["Amount"]==amount for x in results): results.append({"Category": categorize_expense(desc), "Amount": amount, "Description": desc})
    return results

INVESTMENT_LINKS = "\n\n**Official investing education:**\n- [Investor.gov: Investing basics](https://www.investor.gov/introduction-investing)\n- [Investor.gov: Asset allocation and diversification](https://www.investor.gov/introduction-investing/getting-started/asset-allocation)\n- [Investor.gov: Understanding investment fees](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/updated)\n- [SEBI Investor education (India)](https://investor.sebi.gov.in/iematerial.html)\n- [SEBI: Things to consider before investing](https://investor.sebi.gov.in/investment-thingsbeforeinv.html)"

def is_investing_question(text):
    return bool(re.search(
        r"invest|investment|mutual fund|\betf\b|\bsip\b|stock market|portfolio|broker|"
        r"where (should|can|do) i (put|invest)|where to invest|grow my money|"
        r"what to do with my money|invest my money|start investing",
        text,
        re.I,
    ))


def investment_starter_guide():
    """Offer a useful, country-aware starting framework without stock picks."""
    currency = curr
    if "INR" in currency_choice:
        local = (
            "For India, learn about broad-market index mutual funds or ETFs, "
            "government securities, and tax-advantaged options that fit your "
            "eligibility. Use a SEBI-registered intermediary and read the scheme documents."
        )
    elif "USD" in currency_choice:
        local = (
            "If you are in the US, first understand workplace retirement plans "
            "and IRAs where eligible; for a taxable account, compare diversified, "
            "low-cost index mutual funds or ETFs. Check account rules and taxes.")
    else:
        local = (
            "Choose products regulated in your country. Compare diversified, "
            "low-cost index funds or ETFs for long-term goals, and lower-volatility "
            "cash or government-bond options for shorter horizons.")

    return (
        "**A practical starting plan**\n\n"
        "1. Keep near-term spending and an emergency reserve accessible; pay down "
        "high-interest debt before taking investment risk.\n"
        "2. Decide when you need the money and how much loss you could tolerate. "
        "Money needed soon generally should not depend on volatile investments.\n"
        "3. For long-term goals, learn about diversified, low-cost index funds or "
        "ETFs rather than betting on one company. Compare fees, taxes, and the "
        "fund's holdings.\n"
        f"4. {local}\n\n"
        "I can tailor the explanation if you share your country, time horizon, "
        "and comfort with risk. I can’t identify a suitable personal product "
        "without those details, and investments can lose value.\n\n"
        + INVESTMENT_LINKS
    )

def finance_only(text):
    # Explicit coding/software requests are always rejected, even if they mention money.
    blocked = re.search(r"\b(code|coding|script|program|python|javascript|html|css|app|website|software|essay|poem|recipe|story)\b", text, re.I)
    if blocked:
        return False
    finance_topics = r"expense|spend|budget|income|salary|saving|invest|debt|loan|financial|money|transaction|rent|bill|portfolio|cash flow|tax|credit|bank|retirement|insurance|fund|stock|market|food|grocery|groceries|transport|utility|utilities|health|medical|shopping|entertainment|coffee|restaurant|fuel|petrol|electricity"
    return bool(re.search(finance_topics, text, re.I))

# ==========================================
# 5. SIDEBAR NAVIGATION & SETTINGS
# ==========================================
with st.sidebar:
    st.markdown("## 💠 FinAI Enterprise")
    st.caption("v2.1.0 | AI Wealth Architect")
    st.divider()
    
    api_key = st.text_input("Gemini API Key", type="password")
    
    st.markdown("### ⚙️ Global Settings")
    currency_choice = st.selectbox("Base Currency", ["USD ($)", "INR (₹)", "EUR (€)", "GBP (£)", "Custom"])
    curr = st.text_input("Custom Symbol", value="¤") if currency_choice == "Custom" else currency_choice.split("(")[1].replace(")", "")
    
    income = st.number_input(f"Monthly Income ({curr})", min_value=0.0, value=float(st.session_state.user_settings.get("income", 5000.0)), step=100.0)
    savings_goal = st.number_input(f"Savings Target ({curr})", min_value=0.0, value=float(st.session_state.user_settings.get("savings_goal", 1500.0)), step=100.0)
    st.session_state.user_settings.update({"income": income, "savings_goal": savings_goal, "currency_choice": currency_choice})
    save_memory()
    
    st.divider()
    st.markdown("### 📊 Portfolio Target Ratios")
    st.caption("How your unallocated funds are split.")
    st.session_state.split_ratios["Savings"] = st.slider("Liquid Savings (%)", 0, 100, st.session_state.split_ratios["Savings"])
    st.session_state.split_ratios["Short_Term"] = st.slider("Short-Term Investing (%)", 0, 100, st.session_state.split_ratios["Short_Term"])
    st.session_state.split_ratios["Long_Term"] = st.slider("Long-Term Investing (%)", 0, 100, st.session_state.split_ratios["Long_Term"])
    st.session_state.split_ratios["Fun_Money"] = st.slider("Fun Money (%)", 0, 100, st.session_state.split_ratios["Fun_Money"])
    st.session_state.split_ratios["Entertainment"] = st.slider("Entertainment (%)", 0, 100, st.session_state.split_ratios["Entertainment"])
    
    # Auto-balance validator
    total_ratio = sum(st.session_state.split_ratios.values())
    if total_ratio != 100:
        st.warning(f"Ratios total {total_ratio}%. Must equal 100%.")
    
    st.divider()
    st.markdown("### 🔋 System Status")
    if api_key: st.success("Neural Link: ONLINE")
    else: st.error("Neural Link: OFFLINE (Key Required)")

# Calculate Core Data
total_alloc, unalloc, total_wealth, sav_rate = calc_metrics(st.session_state.expenses_df, income)
st.session_state.wealth_tier = get_wealth_tier(sav_rate)

# ==========================================
# 6. MAIN DASHBOARD HEADER
# ==========================================
col1, col2 = st.columns([3, 1])
with col1:
    st.title("Command Center")
    st.markdown(f"**Current Status:** Building Wealth | **Tier:** {st.session_state.wealth_tier}")
with col2:
    if st.button("🔄 Hard Reset Data", use_container_width=True):
        st.session_state.expenses_df = pd.DataFrame([{"Category": "Pending Setup...", "Amount": 0.0}])
        st.session_state.setup_complete = False
        st.session_state.chat_history = []
        st.session_state.expenses_df = pd.DataFrame([{"Category": "Pending Setup...", "Amount": 0.0}])
        save_memory()
        st.rerun()

st.markdown("<br>", unsafe_allow_html=True)

# ==========================================
# 7. TABBED INTERFACE
# ==========================================
tab_dash, tab_budget, tab_wealth, tab_ai = st.tabs([
    "🌐 Hologram Dashboard", 
    "💰 Budget Engine", 
    "📈 Wealth Allocator", 
    "🤖 Neural Advisor"
])

# ------------------------------------------
# TAB 1: HOLOGRAM DASHBOARD & CHARTS
# ------------------------------------------
with tab_dash:
    metric_cols = st.columns(3)
    metric_cols[0].metric("Total Income", f"{curr}{income:,.2f}")
    metric_cols[1].metric("Active Allocation", f"{curr}{total_alloc:,.2f}")
    metric_cols[2].metric("Unallocated Capital", f"{curr}{unalloc:,.2f}", 
                         delta="Deficit Risk" if unalloc < 0 else "Ready for Sweep", 
                         delta_color="inverse" if unalloc < 0 else "normal")
    
    st.divider()
    
    dash_col1, dash_col2 = st.columns([1, 1.2])
    with dash_col1:
        st.markdown(f"""
        <div class="globe-wrapper">
            <div class="hologram-globe">
                <div class="globe-value">{curr}{total_wealth:,.0f}</div>
            </div>
            <div class="globe-subtitle">Secured Net Wealth</div>
        </div>
        """, unsafe_allow_html=True)
        
    with dash_col2:
        if st.session_state.setup_complete and len(st.session_state.expenses_df) > 1:
            st.markdown("### Expense Distribution")
            df_plot = st.session_state.expenses_df.copy()
            df_plot = df_plot[df_plot["Amount"] > 0]
            
            fig = px.pie(
                df_plot, 
                values='Amount', 
                names='Category', 
                hole=0.6,
                color_discrete_sequence=px.colors.sequential.Mint
            )
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#94A3B8"),
                margin=dict(t=20, b=20, l=0, r=0),
                showlegend=True
            )
            fig.update_traces(textposition='inside', textinfo='percent+label', marker=dict(line=dict(color='#151A23', width=2)))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Chart will generate once budget is populated via the Neural Advisor.")

# ------------------------------------------
# TAB 2: BUDGET ENGINE (DATA EDITOR)
# ------------------------------------------
with tab_budget:
    st.subheader("Dynamic Ledger")
    st.caption("Manually adjust your entries. AI generation will overwrite this grid.")
    
    edited_df = st.data_editor(
        st.session_state.expenses_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Category": st.column_config.TextColumn("Expense Category", required=True),
            "Amount": st.column_config.NumberColumn(f"Amount ({curr})", min_value=0.0, format="%.2f")
        }
    )
    
    if not edited_df.equals(st.session_state.expenses_df):
        st.session_state.expenses_df = edited_df
        st.session_state.setup_complete = True
        save_memory()
        st.rerun()

# ------------------------------------------
# TAB 3: WEALTH ALLOCATOR (THE SPLIT MECHANIC)
# ------------------------------------------
with tab_wealth:
    st.subheader("Automated Wealth & Lifestyle Distribution")
    st.markdown("Route unallocated capital safely into **Investments** and **Lifestyle** portfolios.")
    
    if unalloc > 0:
        if total_ratio != 100:
            st.error(f"Cannot execute sweep. Check sidebar ratios. Current total: {total_ratio}%")
        else:
            st.success(f"**{curr}{unalloc:,.2f}** is awaiting distribution.")
            
            sweep_col1, sweep_col2, sweep_col3 = st.columns(3)
            sweep_col4, sweep_col5 = st.columns(2)
            
            val_savings = unalloc * (st.session_state.split_ratios["Savings"] / 100)
            val_short = unalloc * (st.session_state.split_ratios["Short_Term"] / 100)
            val_long = unalloc * (st.session_state.split_ratios["Long_Term"] / 100)
            val_fun = unalloc * (st.session_state.split_ratios["Fun_Money"] / 100)
            val_ent = unalloc * (st.session_state.split_ratios["Entertainment"] / 100)
            
            sweep_col1.metric("💧 Liquid Savings", f"{curr}{val_savings:,.2f}", f"{st.session_state.split_ratios['Savings']}%")
            sweep_col2.metric("📈 Short-Term Investing", f"{curr}{val_short:,.2f}", f"{st.session_state.split_ratios['Short_Term']}%")
            sweep_col3.metric("🏛️ Long-Term Wealth", f"{curr}{val_long:,.2f}", f"{st.session_state.split_ratios['Long_Term']}%")
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            sweep_col4.metric("🎉 Fun Money", f"{curr}{val_fun:,.2f}", f"{st.session_state.split_ratios['Fun_Money']}%")
            sweep_col5.metric("🎬 Entertainment", f"{curr}{val_ent:,.2f}", f"{st.session_state.split_ratios['Entertainment']}%")
            
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🚀 Execute Portfolio Sweep"):
                df = st.session_state.expenses_df
                
                def add_or_update(current_df, cat, amt):
                    if cat in current_df["Category"].values:
                        current_df.loc[current_df["Category"] == cat, "Amount"] += amt
                    else:
                        new_row = pd.DataFrame([{"Category": cat, "Amount": amt}])
                        current_df = pd.concat([current_df, new_row], ignore_index=True)
                    return current_df
                
                if val_savings > 0: df = add_or_update(df, "Savings (Liquid)", val_savings)
                if val_short > 0: df = add_or_update(df, "Investments (Short-Term)", val_short)
                if val_long > 0: df = add_or_update(df, "Investments (Long-Term)", val_long)
                if val_fun > 0: df = add_or_update(df, "Fun Money", val_fun)
                if val_ent > 0: df = add_or_update(df, "Entertainment", val_ent)
                
                st.session_state.expenses_df = df
                save_memory()
                st.rerun()
                
    elif unalloc < 0:
        st.error(f"Cannot distribute wealth. You are currently running a deficit of {curr}{abs(unalloc):,.2f}.")
    else:
        st.info("Zero-Based Budget achieved. No unallocated funds remaining to sweep.")
        
    # Visualize current portfolio split
    st.divider()
    st.subheader("Current Portfolio Structure")
    df_port = st.session_state.expenses_df
    port_mask = df_port["Category"].str.contains("sav|invest|short|long|fun|entertainment", case=False, na=False)
    port_data = df_port.loc[port_mask]
    
    if not port_data.empty and port_data["Amount"].sum() > 0:
        fig_bar = px.bar(
            port_data, 
            x='Amount', 
            y='Category', 
            orientation='h',
            color='Category',
            color_discrete_sequence=px.colors.sequential.Emrld
        )
        fig_bar.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#94A3B8"))
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.caption("No wealth or lifestyle allocations detected yet. Execute a sweep or add categories in the Budget Engine.")

# ------------------------------------------
# TAB 4: NEURAL ADVISOR (AI CHAT)
# ------------------------------------------
with tab_ai:
    st.subheader("FinAI Neural Network")
    
    chat_container = st.container(height=400)
    with chat_container:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                
    if prompt := st.chat_input("Enter expenses or ask for financial advice..."):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        answer = ""
        with chat_container:
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Processing financial data..."):
                    try:
                        if not finance_only(prompt):
                            answer = "I?m FinAI, focused on expenses, budgeting, savings, debt, and investing education. I can?t write code or help modify apps. What would you like to know about your finances?"
                        else:
                            parsed = parse_expense_text(prompt)
                            if parsed:
                                old = st.session_state.expenses_df
                                if len(old) == 1 and old.iloc[0]["Category"] == "Pending Setup...": old = pd.DataFrame(columns=["Category", "Amount"])
                                add_df = pd.DataFrame(parsed)[["Category", "Amount"]]
                                st.session_state.expenses_df = pd.concat([old[["Category", "Amount"]], add_df], ignore_index=True)
                                st.session_state.setup_complete = True
                                answer = "Saved to your expense memory: " + ", ".join(f"{x['Description']} {curr}{x['Amount']:,.2f} ({x['Category']})" for x in parsed) + ". You can review these in Budget Engine."
                            elif is_investing_question(prompt) and not api_key:
                                answer = investment_starter_guide()
                            elif not api_key:
                                answer = "Your expense and chat memory are saved locally. Add your Gemini API key in the sidebar to enable personalized finance Q&A. I can still record expenses and share general investing education."
                            else:
                                exp_str = st.session_state.expenses_df.to_string(index=False)
                                system_prompt = f"""You are FinAI, strictly a personal finance assistant. Answer only expense tracking, budgeting, savings, debt, or investing education. Refuse requests to write code, change apps, or do unrelated work. Use the user's actual saved ledger and do not invent transactions. For investing, give practical beginner steps and explain diversified index funds/ETFs, account or product types that may apply in the user's country, time horizon, risk, fees, and local regulation. Do not promise returns or present a security as a personalized recommendation. Ask for country, time horizon, and risk comfort when needed. Include official learning links when relevant. Keep the answer concise.\nIncome: {curr}{income:,.2f}\nSavings target: {curr}{savings_goal:,.2f}\nUnallocated: {curr}{unalloc:,.2f}\nLedger:\n{exp_str}\n{INVESTMENT_LINKS}"""
                                history = [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in st.session_state.chat_history[-11:-1]]
                                history.append({"role": "user", "parts": [{"text": prompt}]})
                                response = genai.Client(api_key=api_key).models.generate_content(model="gemini-2.5-flash", contents=history, config={"system_instruction": system_prompt})
                                answer = response.text or "I couldn?t generate a reply. Please try again."
                                if is_investing_question(prompt):
                                    answer += "\n\n" + investment_starter_guide()
                        st.markdown(answer)
                    except Exception as e:
                        answer = "I couldn?t reach the finance assistant. Your saved expense data is safe; check your API key and try again."
                        st.error(answer)
                        st.caption(str(e))
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        save_memory()
