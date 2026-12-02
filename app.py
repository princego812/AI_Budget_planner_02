import streamlit as st
import pandas as pd
import json
import re
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime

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
    initial_sidebar_state="expanded",
)


# ==========================================
# 2. ORIGINAL FRONTEND DESIGN
# ==========================================
def inject_custom_css():
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;700&display=swap');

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

            .stApp {
                background-color: var(--bg-base);
                color: var(--text-main);
                font-family: 'Inter', sans-serif;
            }

            h1, h2, h3, h4, h5, h6 {
                color: var(--text-main) !important;
                font-weight: 700 !important;
                letter-spacing: -0.03em;
            }

            p {
                color: var(--text-muted);
                line-height: 1.6;
            }

            [data-testid="stSidebar"] {
                background-color: var(--bg-panel);
                border-right: 1px solid var(--border-color);
            }

            [data-testid="stSidebar"] hr {
                border-color: var(--border-color);
            }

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

            [data-testid="stMetricValue"] {
                font-size: 2.5rem !important;
                font-weight: 800 !important;
                color: var(--accent-primary) !important;
                font-family: 'JetBrains Mono', monospace;
            }

            [data-testid="stMetricLabel"] {
                font-size: 1rem !important;
                color: var(--text-muted) !important;
                font-weight: 500 !important;
                text-transform: uppercase;
                letter-spacing: 1px;
            }

            [data-testid="stDataFrame"] {
                border-radius: 12px;
                overflow: hidden;
                border: 1px solid var(--border-color);
                background: var(--bg-panel);
            }

            [data-testid="stTabs"] {
                background: transparent;
            }

            [data-baseweb="tab-list"] {
                gap: 1rem;
                background-color: var(--bg-panel);
                padding: 0.5rem;
                border-radius: 12px;
                border: 1px solid var(--border-color);
            }

            [data-baseweb="tab"] {
                background-color: transparent;
                border-radius: 8px;
                padding: 0.5rem 1rem;
                color: var(--text-muted);
                font-weight: 600;
                border: none;
            }

            [aria-selected="true"] {
                background-color: rgba(16, 185, 129, 0.15) !important;
                color: var(--accent-primary) !important;
            }

            .globe-wrapper {
                display: flex;
                justify-content: center;
                align-items: center;
                flex-direction: column;
                padding: 2rem;
            }

            .hologram-globe {
                width: 240px;
                height: 240px;
                border-radius: 50%;
                background: radial-gradient(circle at 30% 30%, #34D399, #10B981, #064E3B);
                box-shadow: 0 0 40px rgba(16, 185, 129, 0.3),
                            inset -15px -15px 30px rgba(0,0,0,0.6),
                            inset 15px 15px 30px rgba(255,255,255,0.2);
                animation: float 6s ease-in-out infinite,
                           pulse-glow 4s ease-in-out infinite alternate;
                display: flex;
                justify-content: center;
                align-items: center;
                text-align: center;
                position: relative;
            }

            .hologram-globe::after {
                content: '';
                position: absolute;
                top: -10px;
                left: -10px;
                right: -10px;
                bottom: -10px;
                border-radius: 50%;
                border: 2px solid rgba(16, 185, 129, 0.1);
                animation: spin 10s linear infinite;
            }

            .globe-value {
                font-family: 'JetBrains Mono', monospace;
                color: #FFFFFF;
                font-size: 2.2rem;
                font-weight: 900;
                text-shadow: 0 4px 15px rgba(0,0,0,0.8);
                z-index: 2;
            }

            .globe-subtitle {
                margin-top: 1.5rem;
                font-size: 1rem;
                color: var(--text-muted);
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 3px;
            }

            @keyframes float {
                0% { transform: translateY(0); }
                50% { transform: translateY(-15px); }
                100% { transform: translateY(0); }
            }

            @keyframes pulse-glow {
                0% { box-shadow: 0 0 30px rgba(16, 185, 129, 0.2); }
                100% { box-shadow: 0 0 60px rgba(16, 185, 129, 0.5); }
            }

            @keyframes spin {
                100% { transform: rotate(360deg); }
            }

            [data-testid="stChatMessage"] {
                background-color: var(--bg-panel);
                border-radius: 12px;
                padding: 1rem;
                border: 1px solid var(--border-color);
                margin-bottom: 1rem;
            }

            [data-testid="stChatInput"] {
                background-color: var(--bg-panel) !important;
                border: 1px solid var(--accent-primary) !important;
                border-radius: 16px;
                box-shadow: 0 0 15px rgba(16, 185, 129, 0.1);
            }

            [data-testid="stChatInput"] textarea {
                color: #FFFFFF !important;
                font-weight: 500;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


inject_custom_css()


# ==========================================
# 3. LOCAL PERSISTENT MEMORY
# ==========================================
DB_PATH = Path(__file__).with_name("finai.sqlite3")
PROFILE_PATH = DB_PATH.with_suffix(".profile")


def get_profile_id():
    try:
        profile_id = PROFILE_PATH.read_text(encoding="utf-8").strip()
        if profile_id:
            return profile_id
    except OSError:
        pass

    profile_id = str(uuid.uuid4())

    try:
        PROFILE_PATH.write_text(profile_id, encoding="utf-8")
    except OSError:
        pass

    return profile_id


PROFILE_ID = get_profile_id()


def open_db():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS profiles (
            id TEXT PRIMARY KEY,
            expenses TEXT NOT NULL DEFAULT '[]',
            chat TEXT NOT NULL DEFAULT '[]',
            settings TEXT NOT NULL DEFAULT '{}'
        )
        """
    )
    connection.execute(
        "INSERT OR IGNORE INTO profiles (id) VALUES (?)",
        (PROFILE_ID,),
    )
    connection.commit()
    return connection


def load_memory():
    connection = open_db()
    row = connection.execute(
        "SELECT expenses, chat, settings FROM profiles WHERE id=?",
        (PROFILE_ID,),
    ).fetchone()
    connection.close()

    if not row:
        return [], [], {}

    return json.loads(row[0]), json.loads(row[1]), json.loads(row[2])


def save_memory():
    connection = open_db()
    connection.execute(
        """
        INSERT INTO profiles (id, expenses, chat, settings)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            expenses=excluded.expenses,
            chat=excluded.chat,
            settings=excluded.settings
        """,
        (
            PROFILE_ID,
            st.session_state.expenses_df.to_json(orient="records"),
            json.dumps(st.session_state.chat_history),
            json.dumps(st.session_state.user_settings),
        ),
    )
    connection.commit()
    connection.close()


saved_expenses, saved_chat, saved_settings = load_memory()


def init_state():
    defaults = {
        "setup_complete": bool(saved_expenses),
        "expenses_df": (
            pd.DataFrame(saved_expenses)
            if saved_expenses
            else pd.DataFrame([{"Category": "Pending Setup...", "Amount": 0.0}])
        ),
        "chat_history": saved_chat or [
            {
                "role": "assistant",
                "content": (
                    "💠 **Terminal Active.** Enter your income and list your "
                    "expenses. I will help organize your budget."
                ),
            }
        ],
        "wealth_tier": "Unranked",
        "user_settings": saved_settings,
        "split_ratios": {
            "Savings": 15,
            "Short_Term": 25,
            "Long_Term": 40,
            "Fun_Money": 10,
            "Entertainment": 10,
        },
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


# ==========================================
# 4. FINANCE AND EXPENSE HELPERS
# ==========================================
def get_wealth_tier(savings_rate):
    if savings_rate >= 0.50:
        return "💎 Diamond (FIRE Achiever)"
    if savings_rate >= 0.30:
        return "🥇 Gold (Wealth Builder)"
    if savings_rate >= 0.15:
        return "🥈 Silver (Solid Foundation)"
    if savings_rate > 0:
        return "🥉 Bronze (Getting Started)"
    return "⚠️ Unranked (Action Required)"


def calc_metrics(df, income):
    clean_df = df.copy()

    if "Amount" not in clean_df.columns:
        clean_df["Amount"] = 0.0
    if "Category" not in clean_df.columns:
        clean_df["Category"] = "Other"

    clean_df["Amount"] = pd.to_numeric(
        clean_df["Amount"], errors="coerce"
    ).fillna(0)

    total_allocated = float(clean_df["Amount"].sum())
    unallocated = income - total_allocated

    savings_mask = clean_df["Category"].astype(str).str.contains(
        r"invest|sav|emergency|short-term|long-term|stocks|crypto|roth",
        case=False,
        na=False,
    )

    actual_savings = float(clean_df.loc[savings_mask, "Amount"].sum())
    if unallocated > 0:
        actual_savings += unallocated

    savings_rate = actual_savings / income if income > 0 else 0
    return total_allocated, unallocated, actual_savings, savings_rate


def categorize_expense(description):
    text = description.lower()

    rules = {
        "Housing": r"rent|mortgage|housing|hostel",
        "Food": r"food|grocery|grocer|restaurant|lunch|dinner|breakfast|coffee|cafe|swiggy|zomato",
        "Transport": r"transport|uber|ola|fuel|petrol|diesel|bus|metro|train|taxi",
        "Utilities": r"electric|water|internet|phone|utility|wifi|bill",
        "Health": r"health|medical|doctor|pharmacy|medicine|gym",
        "Shopping": r"shopping|clothes|amazon|purchase",
        "Debt": r"debt|loan|emi|credit card",
        "Savings": r"saving|emergency fund",
        "Investments": r"invest|stock|mutual fund|sip|crypto",
        "Entertainment": r"entertain|movie|netflix|spotify|game",
    }

    for category, pattern in rules.items():
        if re.search(pattern, text):
            return category

    return "Other"


def parse_expenses(text):
    """Extract simple description/amount pairs without an API call."""
    found = []

    patterns = [
        r"(?P<description>[\w][\w &'/-]{0,40}?)\s*(?:[:=]|\s)\s*"
        r"(?:[$₹€£]\s*)?(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\b",
        r"(?:[$₹€£]\s*)(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\s+"
        r"(?P<description>[\w][\w &'/-]{0,40})",
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, text):
            description = match.group("description").strip(" ,.;:-")

            try:
                amount = float(match.group("amount").replace(",", ""))
            except ValueError:
                continue

            if (
                not description
                or amount <= 0
                or description.lower() in {"income", "salary", "budget", "total"}
            ):
                continue

            is_duplicate = any(
                item["Description"].lower() == description.lower()
                and item["Amount"] == amount
                for item in found
            )

            if not is_duplicate:
                found.append(
                    {
                        "Category": categorize_expense(description),
                        "Amount": amount,
                        "Description": description,
                    }
                )

    return found


def finance_only(text):
    """Reject code and unrelated requests before calling the AI."""
    blocked = re.search(
        r"\b(code|coding|script|program|python|javascript|html|css|"
        r"app|website|software|essay|poem|recipe|story)\b",
        text,
        re.IGNORECASE,
    )
    if blocked:
        return False

    finance_topics = (
        r"expense|spend|budget|income|salary|saving|invest|debt|loan|"
        r"financial|money|transaction|rent|bill|portfolio|cash flow|tax|"
        r"credit|bank|retirement|insurance|fund|stock|market|food|grocery|"
        r"transport|utility|health|medical|shopping|entertainment|coffee|"
        r"restaurant|fuel|petrol|electricity"
    )
    return bool(re.search(finance_topics, text, re.IGNORECASE))


INVESTMENT_LINKS = """
**Official investing education:**
- [Investor.gov: Investing basics](https://www.investor.gov/introduction-investing)
- [Investor.gov: Asset allocation and diversification](https://www.investor.gov/introduction-investing/getting-started/asset-allocation)
- [Investor.gov: Understanding investment fees](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/updated)
- [SEBI Investor education (India)](https://investor.sebi.gov.in/iematerial.html)
- [SEBI: Things to consider before investing](https://investor.sebi.gov.in/investment-thingsbeforeinv.html)
"""


def is_investing_question(text):
    return bool(
        re.search(
            r"invest|investment|mutual fund|\betf\b|\bsip\b|"
            r"stock market|portfolio|broker",
            text,
            re.IGNORECASE,
        )
    )


def build_finance_context(prompt):
    expenses = st.session_state.expenses_df.copy()
    if expenses.empty:
        ledger = "No expenses have been recorded yet."
    else:
        ledger = expenses.to_string(index=False)

    return f"""
You are FinAI, a personal finance assistant.
Only answer expense tracking, budgeting, savings, debt, and investing education questions.
Refuse coding, software, app modification, and unrelated requests.
Use the saved ledger; never invent or silently add expenses.
For investing, explain basic steps, diversification, time horizon, risk, fees,
and relevant local regulations. Do not promise returns or recommend a specific
security as personally suitable. Keep the answer clear and concise.
When investment guidance is relevant, include the official learning links below.

Monthly income: {st.session_state.user_settings.get("income", 5000)}
Savings target: {st.session_state.user_settings.get("savings_goal", 1500)}
Currency: {st.session_state.user_settings.get("currency_symbol", "$")}
Budget:
{ledger}

{INVESTMENT_LINKS}

User request: {prompt}
"""


def ask_finai(prompt):
    if genai is None or not st.session_state.get("api_key"):
        if is_investing_question(prompt):
            return (
                "A general learning path is to cover essential expenses, build "
                "an emergency reserve, and address high-interest debt first. "
                "For long-term goals, learn how diversified funds work and "
                "compare their risks, fees, and tax treatment. Investments can "
                "lose value; this is general education, not a personal product "
                "recommendation.\n\n"
                + INVESTMENT_LINKS
            )

        return (
            "Your expenses and chat are saved locally. Add your Gemini API key "
            "in the sidebar to enable personalized finance Q&A."
        )

    history = []
    for message in st.session_state.chat_history[-10:]:
        history.append(
            {
                "role": "user" if message["role"] == "user" else "model",
                "parts": [{"text": message["content"]}],
            }
        )

    history.append(
        {
            "role": "user",
            "parts": [{"text": build_finance_context(prompt)}],
        }
    )

    response = genai.Client(
        api_key=st.session_state.api_key
    ).models.generate_content(
        model="gemini-2.5-flash",
        contents=history,
        config={
            "system_instruction": (
                "You are FinAI. Stay strictly within personal expense tracking, "
                "budgeting, savings, debt, and investing education. Refuse code "
                "writing and unrelated requests. Never invent transactions or "
                "guarantee investment returns. Include official investment "
                "education links for investing questions."
            )
        },
    )

    answer = response.text or "I couldn't generate a response. Please try again."

    if is_investing_question(prompt) and not re.search(
        r"investor\.gov|sebi\.gov\.in", answer, re.IGNORECASE
    ):
        answer += "\n\n" + INVESTMENT_LINKS

    return answer


# ==========================================
# 5. SIDEBAR NAVIGATION & SETTINGS
# ==========================================
with st.sidebar:
    st.markdown("## 💠 FinAI Enterprise")
    st.caption("v2.2.0 | AI Wealth Architect")
    st.divider()

    st.session_state.api_key = st.text_input(
        "Gemini API Key",
        type="password",
        key="gemini_api_key",
        help="Optional. Used for finance questions, not stored in the database.",
    )

    st.markdown("### ⚙️ Global Settings")

    currency_choice = st.selectbox(
        "Base Currency",
        ["USD ($)", "INR (₹)", "EUR (€)", "GBP (£)", "Custom"],
        index=(
            ["USD ($)", "INR (₹)", "EUR (€)", "GBP (£)", "Custom"].index(
                st.session_state.user_settings.get(
                    "currency_choice", "USD ($)"
                )
            )
            if st.session_state.user_settings.get(
                "currency_choice", "USD ($)"
            )
            in ["USD ($)", "INR (₹)", "EUR (€)", "GBP (£)", "Custom"]
            else 0
        ),
    )

    if currency_choice == "Custom":
        curr = st.text_input(
            "Custom Symbol",
            value=st.session_state.user_settings.get("currency_symbol", "¤"),
        )
    else:
        curr = currency_choice.split("(")[1].replace(")", "")

    income = st.number_input(
        f"Monthly Income ({curr})",
        min_value=0.0,
        value=float(st.session_state.user_settings.get("income", 5000.0)),
        step=100.0,
    )

    savings_goal = st.number_input(
        f"Savings Target ({curr})",
        min_value=0.0,
        value=float(st.session_state.user_settings.get("savings_goal", 1500.0)),
        step=100.0,
    )

    st.session_state.user_settings.update(
        {
            "income": income,
            "savings_goal": savings_goal,
            "currency_choice": currency_choice,
            "currency_symbol": curr,
        }
    )
    save_memory()

    st.divider()
    st.markdown("### 📊 Portfolio Target Ratios")
    st.caption("How your unallocated funds are split.")

    st.session_state.split_ratios["Savings"] = st.slider(
        "Liquid Savings (%)",
        0,
        100,
        st.session_state.split_ratios["Savings"],
    )
    st.session_state.split_ratios["Short_Term"] = st.slider(
        "Short-Term Investing (%)",
        0,
        100,
        st.session_state.split_ratios["Short_Term"],
    )
    st.session_state.split_ratios["Long_Term"] = st.slider(
        "Long-Term Investing (%)",
        0,
        100,
        st.session_state.split_ratios["Long_Term"],
    )
    st.session_state.split_ratios["Fun_Money"] = st.slider(
        "Fun Money (%)",
        0,
        100,
        st.session_state.split_ratios["Fun_Money"],
    )
    st.session_state.split_ratios["Entertainment"] = st.slider(
        "Entertainment (%)",
        0,
        100,
        st.session_state.split_ratios["Entertainment"],
    )

    total_ratio = sum(st.session_state.split_ratios.values())
    if total_ratio != 100:
        st.warning(f"Ratios total {total_ratio}%. Must equal 100%.")

    st.divider()
    st.markdown("### 🔋 System Status")

    if st.session_state.api_key:
        st.success("Neural Link: ONLINE")
    else:
        st.info("Local expense memory: ONLINE")

    if st.button("Clear saved data", type="secondary"):
        st.session_state.expenses_df = pd.DataFrame(
            [{"Category": "Pending Setup...", "Amount": 0.0}]
        )
        st.session_state.chat_history = []
        st.session_state.setup_complete = False
        save_memory()
        st.rerun()


# ==========================================
# 6. DASHBOARD DATA
# ==========================================
total_alloc, unalloc, total_wealth, sav_rate = calc_metrics(
    st.session_state.expenses_df,
    income,
)
st.session_state.wealth_tier = get_wealth_tier(sav_rate)

col1, col2 = st.columns([3, 1])

with col1:
    st.title("Command Center")
    st.markdown(
        f"**Current Status:** Building Wealth | "
        f"**Tier:** {st.session_state.wealth_tier}"
    )

with col2:
    if st.button("🔄 Hard Reset Data", use_container_width=True):
        st.session_state.expenses_df = pd.DataFrame(
            [{"Category": "Pending Setup...", "Amount": 0.0}]
        )
        st.session_state.setup_complete = False
        st.session_state.chat_history = []
        save_memory()
        st.rerun()

st.markdown("<br>", unsafe_allow_html=True)


# ==========================================
# 7. ORIGINAL TABBED INTERFACE
# ==========================================
tab_dash, tab_budget, tab_wealth, tab_ai = st.tabs(
    [
        "🌐 Hologram Dashboard",
        "💰 Budget Engine",
        "📈 Wealth Allocator",
        "🤖 Neural Advisor",
    ]
)


with tab_dash:
    metric_cols = st.columns(3)
    metric_cols[0].metric("Total Income", f"{curr}{income:,.2f}")
    metric_cols[1].metric("Active Allocation", f"{curr}{total_alloc:,.2f}")
    metric_cols[2].metric(
        "Unallocated Capital",
        f"{curr}{unalloc:,.2f}",
        delta="Deficit Risk" if unalloc < 0 else "Ready for Sweep",
        delta_color="inverse" if unalloc < 0 else "normal",
    )

    st.divider()

    dash_col1, dash_col2 = st.columns([1, 1.2])

    with dash_col1:
        st.markdown(
            f"""
            <div class="globe-wrapper">
                <div class="hologram-globe">
                    <div class="globe-value">{curr}{total_wealth:,.0f}</div>
                </div>
                <div class="globe-subtitle">Secured Net Wealth</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with dash_col2:
        if (
            st.session_state.setup_complete
            and len(st.session_state.expenses_df) > 1
        ):
            st.markdown("### Expense Distribution")
            df_plot = st.session_state.expenses_df.copy()
            df_plot = df_plot[df_plot["Amount"] > 0]

            fig = px.pie(
                df_plot,
                values="Amount",
                names="Category",
                hole=0.6,
                color_discrete_sequence=px.colors.sequential.Mint,
            )
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#94A3B8"),
                margin=dict(t=20, b=20, l=0, r=0),
                showlegend=True,
            )
            fig.update_traces(
                textposition="inside",
                textinfo="percent+label",
                marker=dict(line=dict(color="#151A23", width=2)),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(
                "Chart will generate once budget is populated via the Neural Advisor."
            )


with tab_budget:
    st.subheader("Dynamic Ledger")
    st.caption("Manually adjust your entries. Changes are saved to local memory.")

    edited_df = st.data_editor(
        st.session_state.expenses_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Category": st.column_config.TextColumn(
                "Expense Category",
                required=True,
            ),
            "Amount": st.column_config.NumberColumn(
                f"Amount ({curr})",
                min_value=0.0,
                format="%.2f",
            ),
        },
    )

    if not edited_df.equals(st.session_state.expenses_df):
        st.session_state.expenses_df = edited_df
        st.session_state.setup_complete = True
        save_memory()
        st.rerun()


with tab_wealth:
    st.subheader("Automated Wealth & Lifestyle Distribution")
    st.markdown(
        "Route unallocated capital into **Savings**, **Investments**, "
        "and **Lifestyle** categories."
    )

    if unalloc > 0:
        if total_ratio != 100:
            st.error(
                f"Cannot execute sweep. Check sidebar ratios. "
                f"Current total: {total_ratio}%"
            )
        else:
            st.success(f"**{curr}{unalloc:,.2f}** is awaiting distribution.")

            val_savings = unalloc * (
                st.session_state.split_ratios["Savings"] / 100
            )
            val_short = unalloc * (
                st.session_state.split_ratios["Short_Term"] / 100
            )
            val_long = unalloc * (
                st.session_state.split_ratios["Long_Term"] / 100
            )
            val_fun = unalloc * (
                st.session_state.split_ratios["Fun_Money"] / 100
            )
            val_ent = unalloc * (
                st.session_state.split_ratios["Entertainment"] / 100
            )

            sweep_col1, sweep_col2, sweep_col3 = st.columns(3)
            sweep_col4, sweep_col5 = st.columns(2)

            sweep_col1.metric("💧 Liquid Savings", f"{curr}{val_savings:,.2f}")
            sweep_col2.metric(
                "📈 Short-Term Investing",
                f"{curr}{val_short:,.2f}",
            )
            sweep_col3.metric(
                "🏛️ Long-Term Wealth",
                f"{curr}{val_long:,.2f}",
            )
            sweep_col4.metric("🎉 Fun Money", f"{curr}{val_fun:,.2f}")
            sweep_col5.metric("🎬 Entertainment", f"{curr}{val_ent:,.2f}")

            if st.button("🚀 Execute Portfolio Sweep"):
                df = st.session_state.expenses_df.copy()

                allocations = [
                    ("Savings (Liquid)", val_savings),
                    ("Investments (Short-Term)", val_short),
                    ("Investments (Long-Term)", val_long),
                    ("Fun Money", val_fun),
                    ("Entertainment", val_ent),
                ]

                for category, amount in allocations:
                    if amount <= 0:
                        continue

                    if category in df["Category"].values:
                        df.loc[df["Category"] == category, "Amount"] += amount
                    else:
                        df = pd.concat(
                            [
                                df,
                                pd.DataFrame(
                                    [{"Category": category, "Amount": amount}]
                                ),
                            ],
                            ignore_index=True,
                        )

                st.session_state.expenses_df = df
                save_memory()
                st.rerun()

    elif unalloc < 0:
        st.error(
            f"Cannot distribute wealth. You are currently running a deficit of "
            f"{curr}{abs(unalloc):,.2f}."
        )
    else:
        st.info("Zero-Based Budget achieved. No unallocated funds remain.")

    st.divider()
    st.subheader("Current Portfolio Structure")

    df_port = st.session_state.expenses_df
    port_mask = df_port["Category"].astype(str).str.contains(
        "sav|invest|short|long|fun|entertainment",
        case=False,
        na=False,
    )
    port_data = df_port.loc[port_mask]

    if not port_data.empty and port_data["Amount"].sum() > 0:
        fig_bar = px.bar(
            port_data,
            x="Amount",
            y="Category",
            orientation="h",
            color="Category",
            color_discrete_sequence=px.colors.sequential.Emrld,
        )
        fig_bar.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8"),
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.caption(
            "No wealth or lifestyle allocations detected yet. "
            "Execute a sweep or add categories in the Budget Engine."
        )


with tab_ai:
    st.subheader("FinAI Neural Network")

    chat_container = st.container(height=400)

    with chat_container:
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    prompt = st.chat_input("Enter expenses or ask for financial advice...")

    if prompt:
        st.session_state.chat_history.append(
            {"role": "user", "content": prompt}
        )

        with chat_container:
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Processing financial data..."):
                    if not finance_only(prompt):
                        answer = (
                            "I’m FinAI, focused on expenses, budgeting, savings, "
                            "debt, and investing education. I can’t write code "
                            "or help modify apps. What would you like to know "
                            "about your finances?"
                        )
                    else:
                        parsed = parse_expenses(prompt)

                        if parsed:
                            old_df = st.session_state.expenses_df.copy()

                            if (
                                len(old_df) == 1
                                and old_df.iloc[0]["Category"] == "Pending Setup..."
                            ):
                                old_df = pd.DataFrame(
                                    columns=["Category", "Amount"]
                                )

                            new_rows = pd.DataFrame(parsed)[
                                ["Category", "Amount"]
                            ]

                            st.session_state.expenses_df = pd.concat(
                                [
                                    old_df[["Category", "Amount"]],
                                    new_rows,
                                ],
                                ignore_index=True,
                            )
                            st.session_state.setup_complete = True

                            saved_items = ", ".join(
                                f"{item['Description']} "
                                f"({curr}{item['Amount']:,.2f}, "
                                f"{item['Category']})"
                                for item in parsed
                            )

                            answer = (
                                f"Saved to expense memory: {saved_items}. "
                                "You can review the entries in Budget Engine."
                            )

                        else:
                            try:
                                answer = ask_finai(prompt)
                            except Exception:
                                answer = (
                                    "I couldn’t reach the finance assistant. "
                                    "Your saved expenses are safe. Check your "
                                    "API key and try again."
                                )

                    st.markdown(answer)

        st.session_state.chat_history.append(
            {"role": "assistant", "content": answer}
        )
        save_memory()
