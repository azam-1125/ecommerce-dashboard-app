import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# ── Page Config ──
st.set_page_config(
    page_title="E-commerce Dashboard",
    page_icon="🛒",
    layout="wide"
)

# ── Load Data ──
BASE = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')

@st.cache_data
def load_data():
    master   = pd.read_csv(f'{BASE}/master_orders.csv')
    rfm      = pd.read_csv(f'{BASE}/rfm_final.csv')
    delivery = pd.read_csv(f'{BASE}/delivery_final.csv')
    monthly  = pd.read_csv(f'{BASE}/monthly_revenue.csv')
    category = pd.read_csv(f'{BASE}/category_revenue.csv')

    master['order_purchase_timestamp'] = pd.to_datetime(
        master['order_purchase_timestamp'], errors='coerce'
    )
    return master, rfm, delivery, monthly, category

master, rfm, delivery, monthly, category = load_data()

# ── Sidebar ──
st.sidebar.image("https://img.icons8.com/color/96/shopping-cart.png", width=80)
st.sidebar.title("🛒 E-commerce Analytics")
st.sidebar.markdown("---")

page = st.sidebar.radio("Navigate", [
    "📊 Executive Summary",
    "🏷️ Sales Analysis",
    "👥 Customer Segments",
    "🚚 Delivery Performance"
])

st.sidebar.markdown("---")
st.sidebar.markdown("**Filters**")
years = sorted(master['order_year'].dropna().unique().tolist())
selected_year = st.sidebar.selectbox("Select Year", ["All"] + [int(y) for y in years])

if selected_year != "All":
    master   = master[master['order_year'] == selected_year]
    monthly  = monthly[monthly['month'].str.startswith(str(selected_year))]

# ── KPI Helper ──
def kpi_row(col1, col2, col3, col4):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(*col1)
    c2.metric(*col2)
    c3.metric(*col3)
    c4.metric(*col4)

# ════════════════════════════════════════
# PAGE 1 — EXECUTIVE SUMMARY
# ════════════════════════════════════════
if page == "📊 Executive Summary":
    st.title("📊 Executive Summary")
    st.markdown("---")

    # KPIs
    total_rev    = master['total_order_value'].sum()
    total_orders = master['order_id'].nunique()
    avg_order    = master['total_order_value'].mean()
    avg_delivery = master['delivery_days'].mean()

    kpi_row(
        (f"BRL {total_rev:,.0f}", "Total Revenue"),
        (f"{total_orders:,}", "Total Orders"),
        (f"BRL {avg_order:,.2f}", "Avg Order Value"),
        (f"{avg_delivery:.1f} days", "Avg Delivery Time")
    )

    st.markdown("---")

    # Revenue Trend
    monthly['month'] = pd.to_datetime(monthly['month'])
    monthly = monthly.sort_values('month')
    fig_trend = px.line(
        monthly, x='month', y='total_revenue',
        title='Monthly Revenue Trend',
        labels={'month': 'Month', 'total_revenue': 'Revenue (BRL)'},
        color_discrete_sequence=['#2E74B5']
    )
    fig_trend.update_traces(line_width=2.5)
    fig_trend.update_layout(hovermode='x unified')
    st.plotly_chart(fig_trend, use_container_width=True)

    col1, col2 = st.columns(2)

    # Top Categories
    with col1:
        top_cat = category.head(10)
        fig_cat = px.bar(
            top_cat, x='total_revenue', y='category',
            orientation='h',
            title='Top 10 Categories by Revenue',
            labels={'total_revenue': 'Revenue (BRL)', 'category': ''},
            color_discrete_sequence=['#17375E']
        )
        fig_cat.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_cat, use_container_width=True)

    # Payment Methods
    with col2:
        pay = master.groupby('payment_type')['order_id'].nunique().reset_index()
        pay.columns = ['Payment Type', 'Orders']
        fig_pay = px.pie(
            pay, names='Payment Type', values='Orders',
            title='Orders by Payment Method',
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.Blues_r
        )
        st.plotly_chart(fig_pay, use_container_width=True)

# ════════════════════════════════════════
# PAGE 2 — SALES ANALYSIS
# ════════════════════════════════════════
elif page == "🏷️ Sales Analysis":
    st.title("🏷️ Sales Analysis")
    st.markdown("---")

    col1, col2 = st.columns([2, 1])

    # Category Revenue Bar
    with col1:
        top_n = st.slider("Show Top N Categories", 5, 20, 10)
        top_cat = category.head(top_n)
        fig = px.bar(
            top_cat, x='total_revenue', y='category',
            orientation='h',
            title=f'Top {top_n} Categories by Revenue',
            labels={'total_revenue': 'Revenue (BRL)', 'category': ''},
            color='total_revenue',
            color_continuous_scale='Blues'
        )
        fig.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig, use_container_width=True)

    # Revenue by Quarter
    with col2:
        quarter_rev = master.groupby('order_quarter')['total_order_value'].sum().reset_index()
        quarter_rev.columns = ['Quarter', 'Revenue']
        quarter_rev['Quarter'] = 'Q' + quarter_rev['Quarter'].astype(str)
        fig_q = px.pie(
            quarter_rev, names='Quarter', values='Revenue',
            title='Revenue by Quarter',
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.Blues_r
        )
        st.plotly_chart(fig_q, use_container_width=True)

    # Orders vs Revenue Over Time
    monthly_raw = pd.read_csv(f'{BASE}/monthly_revenue.csv')
    monthly_raw['month'] = pd.to_datetime(monthly_raw['month'])
    monthly_raw = monthly_raw.sort_values('month')

    fig_combo = go.Figure()
    fig_combo.add_trace(go.Bar(
        x=monthly_raw['month'], y=monthly_raw['total_orders'],
        name='Total Orders', marker_color='#17375E', opacity=0.7
    ))
    fig_combo.add_trace(go.Scatter(
        x=monthly_raw['month'], y=monthly_raw['avg_order_value'],
        name='Avg Order Value', yaxis='y2',
        line=dict(color='#F4A261', width=2.5)
    ))
    fig_combo.update_layout(
        title='Orders vs Avg Order Value Over Time',
        yaxis=dict(title='Total Orders'),
        yaxis2=dict(title='Avg Order Value (BRL)', overlaying='y', side='right'),
        hovermode='x unified',
        legend=dict(x=0, y=1.1, orientation='h')
    )
    st.plotly_chart(fig_combo, use_container_width=True)

# ════════════════════════════════════════
# PAGE 3 — CUSTOMER SEGMENTS
# ════════════════════════════════════════
elif page == "👥 Customer Segments":
    st.title("👥 Customer Segments — RFM Analysis")
    st.markdown("---")

    # Segment filter
    segments = rfm['customer_segment'].unique().tolist()
    selected_seg = st.multiselect("Filter by Segment", segments, default=segments)
    filtered_rfm = rfm[rfm['customer_segment'].isin(selected_seg)]

    col1, col2 = st.columns(2)

    # Segment Donut
    with col1:
        seg_counts = filtered_rfm['customer_segment'].value_counts().reset_index()
        seg_counts.columns = ['Segment', 'Count']
        fig_seg = px.pie(
            seg_counts, names='Segment', values='Count',
            title='Customer Segment Distribution',
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.Blues_r
        )
        st.plotly_chart(fig_seg, use_container_width=True)

    # Revenue per Segment
    with col2:
        seg_rev = filtered_rfm.groupby('customer_segment')['monetary'].sum().reset_index()
        seg_rev.columns = ['Segment', 'Total Revenue']
        seg_rev = seg_rev.sort_values('Total Revenue', ascending=True)
        fig_rev = px.bar(
            seg_rev, x='Total Revenue', y='Segment',
            orientation='h',
            title='Revenue by Customer Segment',
            color_discrete_sequence=['#2E74B5']
        )
        st.plotly_chart(fig_rev, use_container_width=True)

    # RFM Scatter
    fig_scatter = px.scatter(
        filtered_rfm, x='recency_days', y='monetary',
        size='frequency', color='customer_segment',
        title='RFM Scatter — Recency vs Monetary Value',
        labels={
            'recency_days': 'Recency (Days since last purchase)',
            'monetary': 'Total Spend (BRL)',
            'frequency': 'Purchase Frequency'
        },
        color_discrete_sequence=px.colors.sequential.Blues_r,
        hover_data=['customer_unique_id']
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # Summary Table
    st.markdown("### Segment Summary")
    summary = filtered_rfm.groupby('customer_segment').agg(
        Customers=('customer_unique_id', 'count'),
        Avg_Spend=('monetary', 'mean'),
        Avg_Recency=('recency_days', 'mean'),
        Avg_Frequency=('frequency', 'mean')
    ).round(2).reset_index()
    summary.columns = ['Segment', 'Customers', 'Avg Spend (BRL)', 'Avg Recency (Days)', 'Avg Frequency']
    st.dataframe(summary, use_container_width=True)

# ════════════════════════════════════════
# PAGE 4 — DELIVERY PERFORMANCE
# ════════════════════════════════════════
elif page == "🚚 Delivery Performance":
    st.title("🚚 Delivery Performance")
    st.markdown("---")

    # KPIs
    avg_days  = delivery['avg_delivery_days'].mean()
    late_tot  = delivery['late_deliveries'].sum()
    late_rate = delivery['late_delivery_pct'].mean()

    c1, c2, c3 = st.columns(3)
    c1.metric("Avg Delivery Days", f"{avg_days:.1f} days")
    c2.metric("Total Late Deliveries", f"{late_tot:,.0f}")
    c3.metric("Avg Late Delivery Rate", f"{late_rate:.1f}%")

    st.markdown("---")

    col1, col2 = st.columns(2)

    # Late Delivery by State
    with col1:
        top_n = st.slider("Show Top N States", 5, 27, 15)
        top_late = delivery.nlargest(top_n, 'late_delivery_pct')
        fig_late = px.bar(
            top_late, x='late_delivery_pct', y='state',
            orientation='h',
            title=f'Top {top_n} States by Late Delivery Rate (%)',
            labels={'late_delivery_pct': 'Late Delivery %', 'state': 'State'},
            color='late_delivery_pct',
            color_continuous_scale='Blues'
        )
        fig_late.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_late, use_container_width=True)

    # Avg Delivery Days by State
    with col2:
        top_days = delivery.nlargest(top_n, 'avg_delivery_days')
        fig_days = px.bar(
            top_days, x='avg_delivery_days', y='state',
            orientation='h',
            title=f'Top {top_n} States by Avg Delivery Days',
            labels={'avg_delivery_days': 'Avg Days', 'state': 'State'},
            color='avg_delivery_days',
            color_continuous_scale='Blues'
        )
        fig_days.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_days, use_container_width=True)

    # Scatter — Delivery Days vs Late Rate
    fig_scatter = px.scatter(
        delivery, x='avg_delivery_days', y='late_delivery_pct',
        text='state',
        title='Delivery Days vs Late Rate by State',
        labels={
            'avg_delivery_days': 'Avg Delivery Days',
            'late_delivery_pct': 'Late Delivery Rate (%)'
        },
        color='late_delivery_pct',
        color_continuous_scale='Blues',
        size='total_orders'
    )
    fig_scatter.update_traces(textposition='top center')
    st.plotly_chart(fig_scatter, use_container_width=True)

# ── Footer ──
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:gray; font-size:13px'>"
    "Built by Shaik Azam Hussain · E-commerce Analytics Dashboard · "
    "<a href='https://github.com/azam-1125' target='_blank'>GitHub</a>"
    "</div>",
    unsafe_allow_html=True
)