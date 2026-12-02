"""FinAI — a local-first personal expense tracker and finance assistant."""
from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from google import genai
except ImportError:
    genai = None


st.set_page_config(
    page_title="FinAI | Personal Finance",
    page_icon="💸",
    layout="wide",
)

DB_PATH = Path(
    os.environ.get(
        "FINAI_DB_PATH",
        Path(__file__).with_name("finai.sqlite3"),
    )
)

CATEGORIES = [
    "Housing",
    "Food",
    "Transport",
    "Utilities",
    "Health",
    "Shopping",
    "Debt",
    "Savings",
    "Investments",
    "Entertainment",
    "Other",
]

CURRENCIES = {
    "USD ($)": "$",
    "INR (₹)": "₹",
    "EUR (€)": "€",
    "GBP (£)": "£",
    "CAD (C$)": "C$",
    "AUD (A$)": "A$",
}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
    .stApp {font-family:'DM Sans',sans-serif;background:#0b1020}
    [data-testid="stSidebar"]{background:#11182a;border-right:1px solid #26334b}
    [data-testid="stMetric"]{background:#111a2d;border:1px solid #26334b;padding:18px;border-radius:16px}
    [data-testid="stMetricValue"]{color:#64e6b4}
    [data-testid="stChatMessage"]{border:1px solid #26334b;border-radius:14px}
    </style>
    """,
    unsafe_allow_html=True,
)


def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses(
            id TEXT PRIMARY KEY,
            profile TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            spent_on TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS settings(
            profile TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            PRIMARY KEY(profile, key)
        )
        """
    )
    return con


def setting(con, profile, key, default):
    row = con.execute(
        "SELECT value FROM settings WHERE profile=? AND key=?",
        (profile, key),
    ).fetchone()
    return json.loads(row["value"]) if row else default


def save_setting(con, profile, key, value):
    con.execute(
        """
        INSERT INTO settings(profile, key, value)
        VALUES(?, ?, ?)
        ON CONFLICT(profile, key)
        DO UPDATE SET value=excluded.value
        """,
        (profile, key, json.dumps(value)),
    )


def load_expenses(con, profile):
    rows = con.execute(
        """
        SELECT id, description, category, amount, spent_on
        FROM expenses
        WHERE profile=?
        ORDER BY spent_on DESC, created_at DESC
        """,
        (profile,),
    ).fetchall()

    return pd.DataFrame(
        [dict(row) for row in rows],
        columns=["id", "description", "category", "amount", "spent_on"],
    )


def add_expense(con, profile, description, category, amount, spent_on):
    con.execute(
        """
        INSERT INTO expenses
        (id, profile, description, category, amount, spent_on, created_at)
        VALUES(?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            profile,
            description.strip() or category,
            category,
            float(amount),
            spent_on.isoformat(),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )


def get_messages(con, profile):
    rows = con.execute(
        """
        SELECT role, content
        FROM messages
        WHERE profile=?
        ORDER BY id
        """,
        (profile,),
    ).fetchall()
    return [dict(row) for row in rows]


def save_message(con, profile, role, content):
    con.execute(
        """
        INSERT INTO messages(profile, role, content, created_at)
        VALUES(?, ?, ?, ?)
        """,
        (
            profile,
            role,
            content,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )


def categorize(description):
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
    """Parse common natural language amount-description pairs."""
    found = []

    patterns = [
        r"(?P<desc>[\w][\w &'/-]{0,48}?)\s*(?:[:=]|\s)\s*(?:[$₹€£]\s*)?(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\b",
        r"(?:[$₹€£]\s*)(?P<amount>\d[\d,]*(?:\.\d{1,2})?)\s+(?P<desc>[\w][\w &'/-]{0,48})",
    ]

    for pattern in patterns:
        for match in re.finditer(pattern, text):
            description = match.group("desc").strip(" ,.;:-")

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

            duplicate = any(
                item["description"].lower() == description.lower()
                and item["amount"] == amount
                for item in found
            )

            if not duplicate:
                found.append(
                    {
                        "description": description,
                        "category": categorize(description),
                        "amount": amount,
                    }
                )

    return found


def finance_only(text):
    text = text.lower()

    unrelated_request = re.search(
        r"\b(write|generate|debug|review|explain|teach me)\b"
        r".{0,55}\b(code|script|program|python|javascript|html|css|app|website|software|essay|poem|recipe|story)\b"
        r"|\b(build|modify|change)\b.{0,40}\b(app|website|software|script|program)\b",
        text,
    )

    finance_terms = re.search(
        r"expense|spend|budget|income|salary|saving|invest|debt|loan|financial|money|transaction|rent|bill|portfolio|cash flow",
        text,
    )

    return not unrelated_request or bool(finance_terms)


def build_context(df, income, currency, goal):
    total = float(df.amount.sum()) if not df.empty else 0.0

    by_category = (
        df.groupby("category").amount.sum().sort_values(ascending=False).to_dict()
        if not df.empty
        else {}
    )

    return (
        f"Monthly income: {currency}{income:,.2f}. "
        f"Savings goal: {currency}{goal:,.2f}. "
        f"Recorded expenses: {currency}{total:,.2f}. "
        f"Remaining: {currency}{income - total:,.2f}. "
        f"Expenses by category: {json.dumps(by_category)}."
    )


def answer_finance(prompt, context, history, api_key):
    if genai is None or not api_key:
        return (
            "I’ve saved the transactions I could identify. Add a Gemini API key "
            "in Settings to enable personalized financial Q&A. Your ledger and "
            "dashboard work without it."
        )

    client = genai.Client(api_key=api_key)

    contents = [
        {
            "role": "user" if message["role"] == "user" else "model",
            "parts": [{"text": message["content"]}],
        }
        for message in history[-10:]
    ]

    contents.append({"role": "user", "parts": [{"text": prompt}]})

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
        config={
            "system_instruction": (
                "You are FinAI, a personal expense tracking and budgeting assistant. "
                "Answer only personal finance, expense, budget, savings, debt and "
                "investing education questions. Use the supplied ledger context, "
                "distinguish facts from estimates, never invent transactions, and "
                "do not claim to execute transactions. Keep answers clear and concise. "
                "Avoid guarantees and ask for missing context when needed.\n"
                + context
            )
        },
    )

    return response.text or "I couldn't produce a response. Please try again."


if "profile_id" not in st.session_state:
    profile_file = DB_PATH.with_suffix(".profile")

    try:
        st.session_state.profile_id = profile_file.read_text(
            encoding="utf-8"
        ).strip()
        if not st.session_state.profile_id:
            raise ValueError("Empty profile ID")
    except (OSError, ValueError):
        st.session_state.profile_id = str(uuid.uuid4())
        try:
            profile_file.write_text(
                st.session_state.profile_id,
                encoding="utf-8",
            )
        except OSError:
            pass

profile = st.session_state.profile_id
con = db()

stored_income = setting(con, profile, "income", 0.0)
stored_currency = setting(con, profile, "currency", "USD ($)")
stored_goal = setting(con, profile, "goal", 0.0)

if "income" not in st.session_state:
    st.session_state.income = float(stored_income)

if "currency_choice" not in st.session_state:
    st.session_state.currency_choice = (
        stored_currency if stored_currency in CURRENCIES else "USD ($)"
    )

if "savings_goal" not in st.session_state:
    st.session_state.savings_goal = float(stored_goal)

with st.sidebar:
    st.title("💸 FinAI")
    st.caption("Your private money workspace")

    page = st.radio(
        "Workspace",
        ["Overview", "Transactions", "Ask FinAI", "Settings"],
        label_visibility="collapsed",
    )

    st.divider()

    currency_label = st.selectbox("Currency", list(CURRENCIES))
    currency = CURRENCIES[currency_label]

    income = st.number_input(
        "Monthly take-home income",
        min_value=0.0,
        step=100.0,
    )

    goal = st.number_input(
        "Monthly savings goal",
        min_value=0.0,
        step=100.0,
    )

    st.caption("Saved on this device · SQLite")

    if st.button("Clear my data", type="secondary"):
        con.execute("DELETE FROM expenses WHERE profile=?", (profile,))
        con.execute("DELETE FROM messages WHERE profile=?", (profile,))
        con.commit()
        st.rerun()

    api_key = st.text_input(
        "Gemini API key",
        type="password",
        help="Optional. Used only for financial Q&A; not stored in the database.",
    )

    save_setting(con, profile, "income", income)
    save_setting(con, profile, "currency", currency_label)
    save_setting(con, profile, "goal", goal)
    con.commit()


df = load_expenses(con, profile)
total = float(df.amount.sum()) if not df.empty else 0.0
remaining = income - total

saved = (
    float(df.loc[df.category.isin(["Savings", "Investments"]), "amount"].sum())
    if not df.empty
    else 0.0
)

rate = saved / income if income else 0


if page == "Overview":
    st.title("Your money, made clearer")
    st.caption(f"A practical view of your spending · {date.today():%B %Y}")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Monthly income", f"{currency}{income:,.2f}")
    col2.metric("Expenses logged", f"{currency}{total:,.2f}")
    col3.metric(
        "Left this month",
        f"{currency}{remaining:,.2f}",
        delta="Over budget" if remaining < 0 else None,
        delta_color="inverse",
    )
    col4.metric(
        "Savings rate",
        f"{rate:.0%}",
        help="Based on expenses categorized as Savings or Investments.",
    )

    st.progress(
        min(max(rate, 0), 1),
        text=(
            f"Savings goal progress: {currency}{saved:,.2f} "
            f"of {currency}{goal:,.2f}"
            if goal
            else "Add a savings goal in the sidebar"
        ),
    )

    left, right = st.columns([1.3, 1])

    with left:
        st.subheader("Spending by category")

        if df.empty:
            st.info(
                "No expenses yet. Add a transaction or tell FinAI something like "
                "‘Rent 1200, groceries 340’."
            )
        else:
            by_category = (
                df.groupby("category", as_index=False)
                .amount.sum()
                .sort_values("amount", ascending=False)
            )

            fig = px.bar(
                by_category,
                x="amount",
                y="category",
                orientation="h",
                color="amount",
                color_continuous_scale=["#267e69", "#64e6b4"],
                labels={
                    "amount": f"Amount ({currency})",
                    "category": "Category",
                },
            )
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                coloraxis_showscale=False,
                yaxis={"categoryorder": "total ascending"},
                margin=dict(l=0, r=0, t=10, b=0),
            )
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Recent transactions")
        st.dataframe(
            df[["spent_on", "description", "category", "amount"]]
            .head(8)
            .rename(
                columns={
                    "spent_on": "Date",
                    "description": "Description",
                    "category": "Category",
                    "amount": f"Amount ({currency})",
                }
            ),
            hide_index=True,
            use_container_width=True,
        )
        st.caption("You control what is stored. Records stay on this device.")


elif page == "Transactions":
    st.title("Transactions")

    with st.form("new_expense", clear_on_submit=True):
        st.subheader("Add an expense")

        col1, col2, col3 = st.columns([2, 1, 1])
        description = col1.text_input("What was it?", placeholder="Groceries")
        amount = col2.number_input(
            f"Amount ({currency})",
            min_value=0.0,
            step=10.0,
        )
        category = col3.selectbox("Category", CATEGORIES)
        spent_on = st.date_input("Date", value=date.today())

        if st.form_submit_button("Save transaction", type="primary"):
            if not description.strip() or amount <= 0:
                st.error("Enter a description and an amount greater than zero.")
            else:
                add_expense(
                    con,
                    profile,
                    description,
                    category,
                    amount,
                    spent_on,
                )
                con.commit()
                st.success("Transaction saved.")
                st.rerun()

    st.subheader("Ledger")

    if df.empty:
        st.info("Your ledger is empty.")
    else:
        shown = df[
            ["id", "spent_on", "description", "category", "amount"]
        ].rename(
            columns={
                "spent_on": "Date",
                "description": "Description",
                "category": "Category",
                "amount": f"Amount ({currency})",
            }
        )

        st.dataframe(
            shown.drop(columns="id"),
            hide_index=True,
            use_container_width=True,
        )

        with st.expander("Remove a transaction"):
            options = {
                f"{row.description} · {currency}{row.amount:,.2f} · {row.spent_on}": row.id
                for row in df.itertuples()
            }
            label = st.selectbox("Select transaction", list(options))

            if st.button("Delete selected transaction"):
                con.execute(
                    "DELETE FROM expenses WHERE id=? AND profile=?",
                    (options[label], profile),
                )
                con.commit()
                st.rerun()

        csv = df[
            ["spent_on", "description", "category", "amount"]
        ].to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download CSV",
            csv,
            "finai-transactions.csv",
            "text/csv",
        )


elif page == "Ask FinAI":
    st.title("Ask FinAI")
    st.caption(
        "Expense capture and personal finance questions. "
        "Other requests are kept out of this assistant."
    )

    history = get_messages(con, profile)

    if not history:
        greeting = (
            "Hi! Tell me expenses in plain language "
            "(for example, ‘Rent 1200 and groceries 340’) "
            "or ask a question about your budget."
        )
        save_message(con, profile, "assistant", greeting)
        con.commit()
        history = get_messages(con, profile)

    for message in history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Add expenses or ask about your finances…")

    if prompt:
        save_message(con, profile, "user", prompt)
        con.commit()

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if not finance_only(prompt):
                answer = (
                    "I’m focused on your expenses and personal finances, "
                    "so I can’t help write code or modify apps. Ask me about "
                    "your budget, transactions, savings, debt, or investing instead."
                )
                st.markdown(answer)
            else:
                parsed = parse_expenses(prompt)

                if parsed:
                    for expense in parsed:
                        add_expense(
                            con,
                            profile,
                            expense["description"],
                            expense["category"],
                            expense["amount"],
                            date.today(),
                        )

                    con.commit()

                    details = ", ".join(
                        f"{expense['description']} "
                        f"({currency}{expense['amount']:,.2f}, "
                        f"{expense['category']})"
                        for expense in parsed
                    )

                    answer = (
                        f"Saved {len(parsed)} expense"
                        f"{'s' if len(parsed) != 1 else ''}: {details}. "
                        "You can review or remove them in Transactions."
                    )

                    with st.expander("Need to correct an entry?"):
                        st.caption(
                            "Open Transactions to delete an entry and add the "
                            "corrected transaction."
                        )

                    st.markdown(answer)
                else:
                    with st.spinner("Reviewing your budget…"):
                        try:
                            current_df = load_expenses(con, profile)
                            context = build_context(
                                current_df,
                                income,
                                currency,
                                goal,
                            )
                            answer = answer_finance(
                                prompt,
                                context,
                                history,
                                api_key,
                            )
                            st.markdown(answer)
                        except Exception as exc:
                            answer = (
                                "I couldn’t reach the finance assistant right now. "
                                "Your saved ledger is safe; check your API key "
                                "and try again."
                            )
                            st.error(answer)
                            st.caption(str(exc))

            save_message(con, profile, "assistant", answer)
            con.commit()


else:
    st.title("Settings & privacy")

    st.subheader("Local memory")
    st.write(
        "Transactions, preferences, and chat history are stored in a SQLite "
        "database on this device. The Gemini key is kept only in the current "
        "Streamlit session and is not written to the database."
    )
    st.code(str(DB_PATH), language=None)

    st.subheader("Finance assistant boundaries")
    st.write(
        "FinAI captures expense entries and answers personal finance questions. "
        "Requests to write code, build or modify apps, or handle unrelated tasks "
        "receive a brief redirect."
    )

    st.subheader("Your data")
    st.write(
        f"This profile has {len(df)} transaction(s) and "
        f"{len(get_messages(con, profile))} chat message(s). "
        "Use Clear my data in the sidebar to erase both."
    )

con.close()
