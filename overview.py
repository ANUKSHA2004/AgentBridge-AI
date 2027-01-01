import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sqlite3
import json
import html

from pathlib import Path
from contextlib import closing


ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "database" / "agentbridge.db"
REPORTS = ROOT / "reports"


st.set_page_config(
    page_title="AgentBridge AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("""
<style>

.stApp {
    background: #080E1C;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1700px;
}

[data-testid="stSidebar"] {
    background: #0D1526;
    border-right: 1px solid #22304A;
}

.brand {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -1px;
    color: #FFFFFF;
}

.brand span {
    color: #818CF8;
}

.brand-sub {
    font-size: 11px;
    color: #94A3B8;
    letter-spacing: 2px;
    margin-top: 4px;
    margin-bottom: 28px;
}

.hero {
    background:
        radial-gradient(circle at 90% 10%,
        rgba(45,212,191,0.20), transparent 45%),
        linear-gradient(120deg,#172554,#312E81,#134E4A);
    border: 1px solid #394B76;
    border-radius: 23px;
    padding: 31px 34px;
    margin-bottom: 24px;
}

.hero-label {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 3px;
    color: #5EEAD4;
    margin-bottom: 12px;
}

.hero-title {
    font-size: clamp(26px, 4vw, 40px);
    font-weight: 800;
    letter-spacing: -1.2px;
    color: white;
    line-height: 1.2;
}

.hero-desc {
    color: #CBD5E1;
    font-size: 15px;
    margin-top: 12px;
}

.card {
    background: linear-gradient(145deg,#142038,#10192B);
    border: 1px solid #26354E;
    border-radius: 18px;
    padding: 20px;
    min-height: 146px;
    margin-bottom: 14px;
    transition: 0.2s ease;
}

.card:hover {
    border-color: #6366F1;
    transform: translateY(-3px);
}

.card-label {
    color: #A8B6CE;
    font-size: 13px;
    font-weight: 500;
}

.card-value {
    font-size: clamp(21px,2.2vw,31px);
    font-weight: 800;
    letter-spacing: -0.7px;
    margin-top: 12px;
    overflow-wrap: anywhere;
}

.card-note {
    font-size: 12px;
    color: #94A3B8;
    margin-top: 8px;
}

.section-title {
    color: #F1F5F9;
    font-size: 20px;
    font-weight: 700;
    margin-top: 24px;
    margin-bottom: 10px;
}

.side-status {
    background: #101E32;
    border: 1px solid #263950;
    border-radius: 14px;
    padding: 16px;
    color: #CBD5E1;
    font-size: 13px;
    line-height: 2.1;
}

.agent-card {
    background: #111C30;
    border: 1px solid #26354E;
    border-radius: 15px;
    padding: 20px;
    margin-bottom: 12px;
}

.footer {
    text-align: center;
    color: #8191AA;
    padding: 30px 0 12px;
    font-size: 13px;
}

[data-testid="stPlotlyChart"] {
    border: 1px solid #24334C;
    border-radius: 18px;
    overflow: hidden;
    background: #10192B;
}

div.stButton > button {
    border-radius: 12px;
    font-weight: 600;
}

div.stDownloadButton > button {
    background: #4F46E5;
    border: 0;
    border-radius: 12px;
    color: white;
}

</style>
""", unsafe_allow_html=True)


def card(label, value, note, color):

    st.markdown(
        f"""
        <div class="card">
            <div class="card-label">
                {html.escape(str(label))}
            </div>
            <div class="card-value" style="color:{color}">
                {html.escape(str(value))}
            </div>
            <div class="card-note">
                {html.escape(str(note))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def hero(label, title, description):

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-label">{html.escape(label)}</div>
            <div class="hero-title">{html.escape(title)}</div>
            <div class="hero-desc">{html.escape(description)}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def section(title):

    st.markdown(
        f'<div class="section-title">{html.escape(title)}</div>',
        unsafe_allow_html=True
    )


def load_report(filename):

    path = REPORTS / filename

    try:

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    except (OSError, json.JSONDecodeError):

        return {}


def load_sales():

    with closing(
        sqlite3.connect(
            DB.as_uri() + "?mode=ro",
            uri=True
        )
    ) as conn:

        return pd.read_sql_query("""
            SELECT
                s.sale_id,
                s.sale_date,
                s.quantity,
                s.unit_price,
                s.quantity * s.unit_price AS revenue,
                p.product_name,
                p.category,
                c.customer_id,
                c.region
            FROM sales s
            JOIN products p
                ON s.product_id = p.product_id
            JOIN customers c
                ON s.customer_id = c.customer_id
            ORDER BY s.sale_date
        """, conn)


def style_chart(fig, height=340):

    fig.update_layout(
        height=height,
        paper_bgcolor="#10192B",
        plot_bgcolor="#10192B",
        font=dict(
            color="#CBD5E1",
            size=12
        ),
        margin=dict(l=22,r=25,t=35,b=25),
        hoverlabel=dict(
            bgcolor="#1E293B",
            font_color="white"
        ),
        legend=dict(
            orientation="h",
            y=-0.18
        )
    )

    fig.update_xaxes(
        gridcolor="#22304A",
        zeroline=False
    )

    fig.update_yaxes(
        gridcolor="#22304A",
        zeroline=False
    )

    return fig


def money(value):

    if value >= 10000000:
        return f"₹{value / 10000000:.2f} Cr"

    if value >= 100000:
        return f"₹{value / 100000:.2f} L"

    return f"₹{value:,.0f}"


def percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.1f}%"


if not DB.is_file():

    st.error("Sales database unavailable.")
    st.stop()


df = load_sales()

if df.empty:

    st.warning("The sales database is empty.")
    st.stop()


df["sale_date"] = pd.to_datetime(df["sale_date"])

df["month"] = df["sale_date"].dt.to_period("M").astype(str)


multi = load_report("multi_agent_validation.json")
ground = load_report("grounding_evaluation.json")
reliability = load_report("reliability.json")
routing = load_report("llm_routing.json")
memory = load_report("conversation_memory.json")
sql_report = load_report("sql_integration.json")

execution = multi.get("execution", {})

agent_metrics = execution.get("metrics", {})


with st.sidebar:

    st.markdown("""
    <div class="brand">⚡ AgentBridge <span>AI</span></div>
    <div class="brand-sub">INTELLIGENCE PLATFORM</div>
    """, unsafe_allow_html=True)

    st.caption("WORKSPACE")

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Business Analytics",
            "Agent Monitor",
            "AI Evaluation",
            "Reports"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("DATA FILTERS")

    region = st.selectbox(
        "Region",
        ["All Regions"] + sorted(
            df["region"].unique().tolist()
        )
    )

    category = st.selectbox(
        "Category",
        ["All Categories"] + sorted(
            df["category"].unique().tolist()
        )
    )

    dates = st.date_input(
        "Date Range",
        value=(
            df["sale_date"].min().date(),
            df["sale_date"].max().date()
        ),
        min_value=df["sale_date"].min().date(),
        max_value=df["sale_date"].max().date()
    )

    if st.button("↻ Refresh Data", use_container_width=True):
        st.rerun()

    st.divider()

    st.markdown("""
    <div class="side-status">
        <b style="color:#5EEAD4">● SQLite connected</b><br>
        Data source &nbsp; SQLite<br>
        Dataset &nbsp; Synthetic<br>
        AI provider &nbsp; IBM watsonx.ai
    </div>
    """, unsafe_allow_html=True)

    st.caption("AgentBridge AI • Development build")


filtered = df.copy()

if region != "All Regions":

    filtered = filtered[
        filtered["region"] == region
    ]

if category != "All Categories":

    filtered = filtered[
        filtered["category"] == category
    ]

if isinstance(dates, (tuple, list)) and len(dates) == 2:

    filtered = filtered[
        (filtered["sale_date"].dt.date >= dates[0])
        & (filtered["sale_date"].dt.date <= dates[1])
    ]


if filtered.empty and page in [
    "Overview",
    "Business Analytics"
]:

    st.warning("No transactions match these filters.")
    st.stop()


if page == "Overview":

    hero(
        "ENTERPRISE ANALYTICS  ·  MCP  ·  AGENTIC AI",
        "Intelligence Overview",
        "Explore business performance, agent activity and AI evaluation results."
    )

    revenue = filtered["revenue"].sum()

    transactions = len(filtered)

    customers = filtered["customer_id"].nunique()

    average = filtered["revenue"].mean()

    cols = st.columns(4)

    with cols[0]:

        card(
            "Total Revenue",
            money(revenue),
            f"₹{revenue:,.0f}",
            "#2DD4BF"
        )

    with cols[1]:

        card(
            "Transactions",
            f"{transactions:,}",
            "Sales records",
            "#60A5FA"
        )

    with cols[2]:

        card(
            "Active Customers",
            f"{customers:,}",
            "Unique purchasing customers",
            "#A78BFA"
        )

    with cols[3]:

        card(
            "Average Transaction",
            money(average),
            "Revenue per transaction",
            "#FBBF24"
        )

    left, right = st.columns([1.65, 1])

    with left:

        section("Revenue Trend")

        monthly = (
            filtered.groupby("month", as_index=False)
            ["revenue"].sum()
        )

        monthly["label"] = pd.to_datetime(
            monthly["month"]
        ).dt.strftime("%b %Y")

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=monthly["label"],
                y=monthly["revenue"],
                mode="lines+markers",
                line=dict(
                    color="#2DD4BF",
                    width=3,
                    shape="spline"
                ),
                marker=dict(
                    size=7,
                    color="#5EEAD4"
                ),
                fill="tozeroy",
                fillcolor="rgba(45,212,191,0.10)",
                hovertemplate=(
                    "%{x}<br>Revenue ₹%{y:,.0f}<extra></extra>"
                )
            )
        )

        fig.update_yaxes(
            tickprefix="₹",
            tickformat=".2s"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:

        section("Revenue by Category")

        categories = (
            filtered.groupby("category", as_index=False)
            ["revenue"].sum()
        )

        fig = px.pie(
            categories,
            names="category",
            values="revenue",
            hole=0.68,
            color_discrete_sequence=[
                "#6366F1",
                "#2DD4BF",
                "#38BDF8",
                "#A78BFA",
                "#FBBF24",
                "#FB7185"
            ]
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "%{label}<br>₹%{value:,.0f}<extra></extra>"
            )
        )

        fig.add_annotation(
            text=money(revenue),
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(
                size=20,
                color="#FFFFFF"
            )
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    section("AI System Validation")

    st.caption(
        "Latest saved evaluation results. "
        "These metrics are independent of sales filters."
    )

    cols = st.columns(4)

    with cols[0]:

        card(
            "Agents Activated",
            agent_metrics.get("agents_activated", "N/A"),
            "Latest orchestration test",
            "#818CF8"
        )

    with cols[1]:

        card(
            "MCP Tools",
            sql_report.get("available_tools", "N/A"),
            "Last SQL integration test",
            "#38BDF8"
        )

    with cols[2]:

        card(
            "LLM Routing",
            percentage(
                routing.get("llm_only_pass_rate")
            ),
            "Seven routing test cases",
            "#34D399"
        )

    with cols[3]:

        card(
            "Grounding",
            percentage(
                ground.get(
                    "positive_evaluation", {}
                ).get("structured_claim_accuracy")
            ),
            "Structured claim verification",
            "#FBBF24"
        )

    left, right = st.columns(2)

    with left:

        section("Top Performing Products")

        products = (
            filtered.groupby("product_name", as_index=False)
            ["revenue"].sum()
            .nlargest(5, "revenue")
            .sort_values("revenue")
        )

        fig = px.bar(
            products,
            x="revenue",
            y="product_name",
            orientation="h",
            color_discrete_sequence=["#818CF8"]
        )

        fig.update_layout(
            xaxis_title="Revenue (INR)",
            yaxis_title=""
        )

        st.plotly_chart(
            style_chart(fig, 310),
            use_container_width=True
        )

    with right:

        section("Regional Performance")

        regional = (
            filtered.groupby("region", as_index=False)
            ["revenue"].sum()
            .sort_values("revenue", ascending=False)
        )

        fig = px.bar(
            regional,
            x="region",
            y="revenue",
            color_discrete_sequence=["#2DD4BF"]
        )

        fig.update_layout(
            xaxis_title="",
            yaxis_title="Revenue (INR)"
        )

        st.plotly_chart(
            style_chart(fig, 310),
            use_container_width=True
        )


elif page == "Business Analytics":

    hero(
        "BUSINESS INTELLIGENCE",
        "Sales Analytics",
        "Analyze products, customers and regional revenue."
    )

    section("Product Performance")

    product_table = (
        filtered.groupby(
            ["product_name", "category"],
            as_index=False
        )
        .agg(
            Units_Sold=("quantity", "sum"),
            Revenue=("revenue", "sum"),
            Transactions=("sale_id", "count")
        )
        .sort_values("Revenue", ascending=False)
    )

    st.dataframe(
        product_table,
        use_container_width=True,
        hide_index=True
    )

    section("Regional Revenue")

    region_table = (
        filtered.groupby("region", as_index=False)
        .agg(
            Revenue=("revenue", "sum"),
            Customers=("customer_id", "nunique"),
            Transactions=("sale_id", "count")
        )
        .sort_values("Revenue", ascending=False)
    )

    fig = px.bar(
        region_table,
        x="region",
        y="Revenue",
        color="Revenue",
        color_continuous_scale=[
            "#312E81", "#6366F1", "#2DD4BF"
        ]
    )

    st.plotly_chart(
        style_chart(fig, 400),
        use_container_width=True
    )

    section("Transaction Explorer")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Sales CSV",
        filtered.to_csv(index=False),
        file_name="agentbridge_sales.csv",
        mime="text/csv"
    )


elif page == "Agent Monitor":

    hero(
        "MULTI-AGENT ORCHESTRATION",
        "Agent Control Center",
        "Review the latest saved agent execution and tool delegation."
    )

    cols = st.columns(4)

    values = [
        ("Agents Activated", "agents_activated", "#818CF8"),
        ("Successful Tools", "successful_tools", "#34D399"),
        ("Failed Tools", "failed_tools", "#FB7185"),
        ("Tokens Used", "reported_tokens", "#FBBF24")
    ]

    for col, (label, key, color) in zip(cols, values):

        with col:

            card(
                label,
                agent_metrics.get(key, "N/A"),
                "Last orchestration run",
                color
            )

    section("Agent Execution Timeline")

    trace = execution.get("trace", [])

    if trace:

        for item in trace:

            name = html.escape(str(item.get("agent", "")))
            action = html.escape(str(item.get("action", "")))
            status = html.escape(str(item.get("status", "")))

            st.markdown(
                f"""
                <div class="agent-card">
                    <span style="color:#818CF8;font-weight:700">
                        {name}
                    </span>
                    <span style="float:right;color:#5EEAD4">
                        {status}
                    </span>
                    <div style="color:#CBD5E1;margin-top:8px">
                        {action}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    else:

        st.info("No agent execution history available.")

    section("Execution Plan")

    st.json(execution.get("execution_plan", []))


elif page == "AI Evaluation":

    hero(
        "EXPLAINABILITY  ·  VALIDATION  ·  RELIABILITY",
        "AI Evaluation Center",
        "Inspect saved benchmarks and structured evidence verification."
    )

    evaluations = [
        ("LLM Routing", routing.get("llm_only_pass_rate")),
        ("Conversation Memory", memory.get("pass_rate")),
        ("Grounding Checks", ground.get("pass_rate")),
        ("Multi-Agent Tests", multi.get("pass_rate")),
        ("Reliability Tests", reliability.get("pass_rate"))
    ]

    available = [
        (name, rate)
        for name, rate in evaluations
        if rate is not None
    ]

    if available:

        table = pd.DataFrame(
            available,
            columns=["Evaluation", "Pass Rate"]
        )

        fig = px.bar(
            table,
            x="Evaluation",
            y="Pass Rate",
            text="Pass Rate",
            color_discrete_sequence=["#2DD4BF"]
        )

        fig.update_yaxes(range=[0, 110])

        st.plotly_chart(
            style_chart(fig, 380),
            use_container_width=True
        )

    section("Grounding Validation")

    claims = ground.get(
        "positive_evaluation", {}
    ).get("results", [])

    if claims:

        st.dataframe(
            pd.DataFrame(claims).astype(str),
            use_container_width=True,
            hide_index=True
        )

    section("Reliability Checks")

    checks = reliability.get("checks", {})

    for name, passed in checks.items():

        if passed:
            st.success(f"✓ {name}")
        else:
            st.error(f"✗ {name}")


elif page == "Reports":

    hero(
        "REPORT MANAGEMENT",
        "Analytics Reports",
        "Download saved project evaluation and performance reports."
    )

    allowed_reports = [
        "database_validation.json",
        "sql_integration.json",
        "llm_validation.json",
        "llm_routing.json",
        "multi_tool_reasoning.json",
        "conversation_memory.json",
        "grounding_evaluation.json",
        "multi_agent_validation.json",
        "reliability.json"
    ]

    for filename in allowed_reports:

        path = REPORTS / filename

        if path.is_file():

            title = path.stem.replace("_", " ").title()

            with st.expander(title):

                st.caption(
                    f"File size: {path.stat().st_size / 1024:.2f} KB"
                )

                st.download_button(
                    "Download JSON",
                    data=path.read_bytes(),
                    file_name=filename,
                    mime="application/json",
                    key=filename
                )


st.markdown("""
<div class="footer">
    <b>AgentBridge AI</b> · Intelligent Agent Operations Platform
    <br><br>
    IBM watsonx.ai &nbsp; · &nbsp; MCP &nbsp; · &nbsp;
    SQLite &nbsp; · &nbsp; Python &nbsp; · &nbsp; Streamlit
    <br><br>
    Developed by K. Anuksha
    <br>
    M.Tech Data Science · SRM Institute of Science and Technology, Kattankulathur
</div>
""", unsafe_allow_html=True)
