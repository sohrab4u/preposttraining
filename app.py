import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO

# Page Configuration
st.set_page_config(page_title="CATB Training Dashboard", layout="wide", page_icon="📊")

# Advanced Custom CSS for Modern UI & Compact Sidebar
st.markdown("""
    <style>
    /* Main Background */
    .stApp { background-color: #f8f9fc; }
    
    /* Header Section */
    .main-header { font-size: 32px; font-weight: 800; color: #1e3a8a; margin-bottom: 5px; }
    .sub-header { font-size: 16px; color: #64748b; margin-bottom: 20px; }
    
    /* Modern Metric Cards */
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 10px 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        border-top: 4px solid #3b82f6;
    }
    
    /* Sidebar Compact Styling */
    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e2e8f0;
    }
    /* Reducing padding in sidebar to avoid scroll */
    [data-testid="stSidebar"] .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
    }
    
    .sidebar-card {
        background-color: #f1f5f9;
        padding: 12px;
        border-radius: 8px;
        margin-bottom: 10px;
        border: 1px solid #e2e8f0;
    }

    .sidebar-label {
        font-size: 13px;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 5px;
        display: block;
    }
    
    /* Custom Container for Reports */
    .report-container {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        margin-bottom: 20px;
    }
    
    /* Button Styling */
    .stButton>button {
        border-radius: 6px;
        background-color: #3b82f6;
        color: white;
        transition: 0.3s;
    }
    </style>
    """, unsafe_allow_html=True)

# App Header
st.markdown('<div class="main-header">📊 CATB Training Analytics</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Pre & Post Test Audit and Gap Analysis Dashboard</div>', unsafe_allow_html=True)

# --- SIDEBAR COMPACT DESIGN ---
with st.sidebar:
    st.markdown("### 📥 Setup & Filters")
    
    # Section 1: Uploads
    st.markdown('<div class="sidebar-card">', unsafe_allow_html=True)
    st.markdown('<span class="sidebar-label">1. PRE-TEST FILE</span>', unsafe_allow_html=True)
    pre_file = st.file_uploader("", type=['csv', 'xlsx'], key="pre_u", label_visibility="collapsed")
    
    st.markdown('<span class="sidebar-label">2. POST-TEST FILE</span>', unsafe_allow_html=True)
    post_file = st.file_uploader("", type=['csv', 'xlsx'], key="post_u", label_visibility="collapsed")
    st.markdown('</div>', unsafe_allow_html=True)

    # Logic to load data early for filters
    def load_data(file):
        if file is None: return None
        df = pd.read_csv(file) if file.name.endswith('.csv') else pd.read_excel(file)
        df.columns = df.columns.str.strip()
        if 'Timestamp' in df.columns:
            df['Timestamp'] = pd.to_datetime(df['Timestamp'])
        if 'Mobile Number' in df.columns:
            df['Mobile Number'] = df['Mobile Number'].astype(str).str.replace('.0', '', regex=False).str.strip()
        return df

    if pre_file and post_file:
        df_pre_raw = load_data(pre_file)
        df_post_raw = load_data(post_file)

        # Section 2: Filters (Visible only after upload)
        st.markdown('<div class="sidebar-card">', unsafe_allow_html=True)
        st.markdown('<span class="sidebar-label">📅 DATES</span>', unsafe_allow_html=True)
        pre_dates = df_pre_raw['Timestamp'].dt.date.unique()
        post_dates = df_post_raw['Timestamp'].dt.date.unique()
        available_dates = sorted(list(set(pre_dates) | set(post_dates)))
        selected_dates = st.multiselect("", options=available_dates, default=available_dates, label_visibility="collapsed")
        
        st.markdown('<span class="sidebar-label">📍 DISTRICTS</span>', unsafe_allow_html=True)
        districts = sorted(df_pre_raw['District Name'].unique())
        sel_districts = st.multiselect("", districts, default=districts, label_visibility="collapsed")
        st.markdown('</div>', unsafe_allow_html=True)

def generate_excel(sheets_dict):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        for sheet_name, df in sheets_dict.items():
            df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return output.getvalue()

# --- MAIN CONTENT ---
if pre_file and post_file:
    # Filtering Logic
    def filter_df(df):
        return df[(df['Timestamp'].dt.date.isin(selected_dates)) & (df['District Name'].isin(sel_districts))]

    pre_f = filter_df(df_pre_raw)
    post_f = filter_df(df_post_raw)

    # --- CORE LOGIC ---
    pre_u = pre_f.sort_values('Timestamp').drop_duplicates('Mobile Number', keep='last')
    pre_d = pre_f[pre_f.duplicated('Mobile Number', keep=False)].sort_values('Mobile Number')
    post_u = post_f.sort_values('Timestamp').drop_duplicates('Mobile Number', keep='last')
    post_d = post_f[post_f.duplicated('Mobile Number', keep=False)].sort_values('Mobile Number')

    missing_post = pre_u[~pre_u['Mobile Number'].isin(post_u['Mobile Number'])]
    missing_pre = post_u[~post_u['Mobile Number'].isin(pre_u['Mobile Number'])]
    both_completed = pre_u[pre_u['Mobile Number'].isin(post_u['Mobile Number'])]

    # --- TOP KPI METRICS ---
    st.markdown("### 📌 Summary Metrics")
    m1, m2, m3, m4 = st.columns(4)

    with m1:
        st.metric("Total Pre Entries", len(pre_f))
        st.download_button("📥 Pre Report", generate_excel({"Unique": pre_u, "Dups": pre_d, "Missed_Post": missing_post}), "Pre_Audit.xlsx")

    with m2:
        st.metric("Total Post Entries", len(post_f))
        st.download_button("📥 Post Report", generate_excel({"Unique": post_u, "Dups": post_d, "Missed_Pre": missing_pre}), "Post_Audit.xlsx")

    with m3:
        st.metric("Both Completed", len(both_completed))
        st.download_button("📥 Success Export", generate_excel({"Both_Done": both_completed}), "Successful_Training.xlsx")

    with m4:
        st.metric("Districts", pre_f['District Name'].nunique() if not pre_f.empty else 0)

    st.markdown("---")

    # --- TABS ---
    tab_viz, tab_gap, tab_audit = st.tabs(["📈 Visualization", "🔍 Gap Analysis", "⚠️ Audit Log"])

    with tab_viz:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div class="report-container">', unsafe_allow_html=True)
            # FIX: Hole removed from Sunburst (Sunburst doesn't support hole)
            fig_pie = px.sunburst(
                names=['Both Done', 'Only Pre', 'Only Post'],
                parents=['Total', 'Total', 'Total'],
                values=[len(both_completed), len(missing_post), len(missing_pre)],
                title="Participation Mix",
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            st.plotly_chart(fig_pie, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
            
        with c2:
            st.markdown('<div class="report-container">', unsafe_allow_html=True)
            dist_data = pre_u.groupby('District Name')['Mobile Number'].count().reset_index()
            fig_bar = px.bar(dist_data, x='District Name', y='Mobile Number', color='Mobile Number', text_auto=True, 
                             title="Attendance by District")
            st.plotly_chart(fig_bar, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

    with tab_gap:
        st.markdown('<div class="report-container">', unsafe_allow_html=True)
        g1, g2 = st.columns(2)
        with g1:
            st.markdown("##### 🔴 Missed Post-Test")
            st.dataframe(missing_post[['Full Name', 'Mobile Number', 'District Name']], use_container_width=True)
        with g2:
            st.markdown("##### 🟡 Missed Pre-Test")
            st.dataframe(missing_pre[['Full Name', 'Mobile Number', 'District Name']], use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with tab_audit:
        st.markdown('<div class="report-container">', unsafe_allow_html=True)
        st.markdown("#### ⚠️ Double Entry Investigation")
        audit_data = pd.concat([pre_d, post_d])
        if not audit_data.empty:
            st.dataframe(audit_data[['Timestamp', 'Full Name', 'Mobile Number', 'District Name']], use_container_width=True)
        else:
            st.success("No duplicates found.")
        st.markdown('</div>', unsafe_allow_html=True)

else:
    st.info("👈 **Shuru Karein:** Sidebar se Pre aur Post files upload karein.")
    # Visual placeholder for guide
    st.markdown('<div class="report-container"><h3>Guide:</h3>'
                '1. Dono files upload karein.<br>'
                '2. District ya Date ke hisaab se filter karein.<br>'
                '3. Reports download karein.</div>', unsafe_allow_html=True)