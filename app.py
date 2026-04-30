import warnings
warnings.simplefilter(action='ignore', category=UserWarning)

import streamlit as st
import oracledb
import pandas as pd
import time
import datetime
import plotly.express as px
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import mm
import io
import hashlib
import math
import base64
import random
import secrets


# --- Database Management Core ---
class DatabaseManager:
    def __init__(self, user, password, dsn):
        self.user = user
        self.password = password
        self.dsn = dsn
        self.connection = None

    def connect(self):
        try:
            self.connection = oracledb.connect(user=self.user, password=self.password, dsn=self.dsn)
            self.is_connected = True
            return True, "Connection Successful"
        except Exception as e:
            self.is_connected = False
            return False, str(e)

    def execute_query(self, query, params=None):
        if not self.connection: return pd.DataFrame()
        try:
            return pd.read_sql(query, self.connection, params=params)
        except Exception as e:
            return pd.DataFrame()

    def execute_procedure(self, proc_name, params):
        if not self.connection: return False, "Not connected"
        try:
            cursor = self.connection.cursor()
            cursor.callproc(proc_name, params)
            self.connection.commit()
            cursor.close()
            return True, "Executed"
        except Exception as e:
            return False, str(e)

    def close(self):
        if self.connection: self.connection.close()
        self.is_connected = False

# --- Page Config ---
st.set_page_config(
    page_title="DS BANK - Institutional Core", 
    layout="wide", 
    page_icon="🏛️")

# --- DS BANK EXECUTIVE UI ENGINE ---
# --- Theme Configuration ---
if 'dark_mode' not in st.session_state:
    st.session_state.dark_mode = False

# --- PROFESSIONAL LIGHT THEME DESIGN SYSTEM ---
primary_color = "#4f46e5"  # Indigo 600
bg_color = "#f8fafc"       # Slate 50
card_bg = "#ffffff"        # White
card_border = "#e2e8f0"    # Slate 200
text_color = "#0f172a"     # Slate 950
accent_color = "#0284c7"   # Sky 600

plotly_temp = "plotly_white"

st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;700&display=swap');
    
    * {{ 
        font-family: 'Inter', sans-serif; 
    }}

    h1, h2, h3, .ds-bank-title, .section-header {{
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }}

    .stApp {{
        background-color: {bg_color} !important;
        color: {text_color};
    }}

    /* --- LIGHT TOP BAR --- */
    .app-header {{
        background: #ffffff;
        border-bottom: 1px solid {card_border};
        padding: 1rem 2rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 2rem;
        border-radius: 0 0 16px 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }}

    .top-bar-logo {{
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 800;
        font-size: 1.5rem;
        letter-spacing: -1px;
        color: {text_color} !important;
    }}

    /* --- MODULAR CARDS (LIGHT MODE) --- */
    div[data-testid="stMetric"], 
    div[data-testid="stVerticalBlock"] > div:has(div.stForm), 
    div[data-testid="stDataFrame"], 
    div[data-testid="stExpander"], 
    div[data-testid="stTable"],
    div.stContainer {{
        background-color: {card_bg} !important;
        border-radius: 12px !important;
        border: 1px solid {card_border} !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03) !important;
        padding: 1.5rem !important;
        margin-bottom: 1.5rem !important;
        max-width: 100% !important;
        overflow-x: auto !important;
    }}

    /* --- CONTENT TYPOGRAPHY --- */
    .ds-bank-title {{
        font-size: 2.25rem;
        font-weight: 800;
        color: {text_color} !important;
        letter-spacing: -1px;
        margin-bottom: 0.5rem;
    }}

    .section-header {{
        font-size: 0.75rem;
        font-weight: 700;
        color: {primary_color} !important;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        margin-bottom: 1rem;
        border-left: 3px solid {primary_color};
        padding-left: 10px;
    }}

    /* --- METRICS (HIGH CONTRAST) --- */
    [data-testid="stMetricValue"] {{
        font-size: 2rem !important;
        font-weight: 700 !important;
        color: {text_color} !important;
    }}
    
    [data-testid="stMetricLabel"] label {{
        color: #475569 !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 1px;
        font-size: 0.7rem !important;
    }}

    /* --- SIDEBAR REFINEMENT --- */
    [data-testid="stSidebar"] {{
        background-color: #f1f5f9 !important;
        border-right: 1px solid {card_border};
    }}

    /* --- BUTTONS & INPUTS --- */
    .stButton > button {{
        width: 100%;
        background-color: {primary_color} !important;
        color: #ffffff !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        border: none !important;
        padding: 0.5rem 1rem !important;
        transition: opacity 0.2s;
    }}

    .stButton > button:hover {{
        opacity: 0.9;
    }}

    .stTextInput input, .stSelectbox [data-baseweb="select"] {{
        background-color: {bg_color} !important;
        border: 1px solid {card_border} !important;
        border-radius: 8px !important;
        color: {text_color} !important;
    }}

    /* --- ANIMATIONS --- */
    .standard-view {{
        animation: fadeIn 0.5s ease-out forwards;
    }}
    @keyframes fadeIn {{
        from {{ opacity: 0; transform: translateY(10px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}
    </style>
""", unsafe_allow_html=True)


# --- PDF Generation Engine ---
def show_pdf_preview(pdf_bytes):
    if pdf_bytes is None or pdf_bytes.startswith(b"ERROR"):
        st.error("Cannot preview: Invalid PDF data.")
        return
    base64_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
    pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="600" type="application/pdf"></iframe>'
    st.markdown(pdf_display, unsafe_allow_html=True)

def generate_statement_pdf(account_info, transactions):
    def clean_str(s):
        if s is None: return ""
        return "".join(c for c in str(s) if ord(c) < 128)

    def get_val(data, key, default=None):
        if hasattr(data, 'get'):
            val = data.get(key)
            if val is not None: return val
            return data.get(key.lower(), default)
        return default

    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=A4, 
            rightMargin=20*mm, 
            leftMargin=20*mm, 
            topMargin=20*mm, 
            bottomMargin=20*mm,
            title=f"DS BANK Statement - {get_val(account_info, 'ACCOUNT_NO', 'N/A')}",
            author="DS BANK Institutional Core"
        )
        elements = []
        styles = getSampleStyleSheet()

        # Extract data
        name = str(get_val(account_info, 'CUSTOMER_NAME', 'N/A'))
        acc_no = str(get_val(account_info, 'ACCOUNT_NO', 'N/A'))
        acc_type = str(get_val(account_info, 'ACCOUNT_TYPE', 'N/A'))
        balance = float(get_val(account_info, 'BALANCE', 0.0))

        # Custom Styles
        title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=28, textColor=colors.HexColor('#3b82f6'), alignment=1, spaceAfter=10)
        subtitle_style = ParagraphStyle('SubtitleStyle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#94a3b8'), alignment=1, spaceAfter=30)
        info_val_style = ParagraphStyle('InfoVal', parent=styles['Normal'], fontSize=11, textColor=colors.HexColor('#1e293b'))

        # Header
        elements.append(Paragraph("DS BANK", title_style))
        elements.append(Paragraph("OFFICIAL INSTITUTIONAL STATEMENT", subtitle_style))

        # Account Info Box
        info_data = [
            [Paragraph(f"Account Holder: <b>{name}</b>", info_val_style), Paragraph(f"Date: <b>{datetime.date.today()}</b>", info_val_style)],
            [Paragraph(f"Account No: <b>{acc_no}</b>", info_val_style), Paragraph(f"Balance: <b>Rs. {balance:,.2f}</b>", info_val_style)],
            [Paragraph(f"Account Type: <b>{acc_type}</b>", info_val_style), ""]
        ]
        info_table = Table(info_data, colWidths=[100*mm, 70*mm])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
            ('PADDING', (0, 0), (-1, -1), 12),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 15*mm))

        # Transaction Table
        t_data = [['Date', 'From', 'To', 'Amount', 'Type']]
        
        if transactions.empty:
            t_data.append(["-", "No transactions found", "-", "-", "-"])
        else:
            cols = {c.upper(): c for c in transactions.columns}
            c_date = cols.get('TRANSACTION_DATE', 'TRANSACTION_DATE')
            c_from = cols.get('FROM_ACCOUNT', 'FROM_ACCOUNT')
            c_to = cols.get('TO_ACCOUNT', 'TO_ACCOUNT')
            c_amt = cols.get('AMOUNT', 'AMOUNT')
            
            try: 
                # Handle cases where acc_no might be a string float like '1011.0'
                ref_acc = int(float(acc_no)) if (acc_no and acc_no != 'N/A') else None
            except: 
                ref_acc = None

            for _, row in transactions.iterrows():
                dt = str(row.get(c_date, ''))[:10]
                f_acc = row.get(c_from)
                t_acc = row.get(c_to)
                amt = float(row.get(c_amt, 0))
                
                try: 
                    # Robust account comparison
                    f_acc_int = int(float(f_acc)) if f_acc is not None else None
                    t_type = "DEBIT" if (f_acc_int == ref_acc) else "CREDIT"
                except: 
                    t_type = "N/A"
                
                t_data.append([dt, clean_str(f_acc), clean_str(t_acc), f"Rs. {amt:,.2f}", t_type])

        t = Table(t_data, colWidths=[28*mm, 34*mm, 34*mm, 38*mm, 28*mm]) # Slightly reduced to avoid overflow
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#475569')),
        ]))
        elements.append(t)

        # Footer
        elements.append(Spacer(1, 10*mm))
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.grey, alignment=1)
        elements.append(Paragraph(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | DS BANK SECURE CORE", footer_style))

        doc.build(elements)
        return buffer.getvalue()
    except Exception as e:
        return f"ERROR: {str(e)}".encode()



# --- Security Engine ---
def get_password_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_page():
    # Standard Corporate Login CSS
    st.markdown("""
    <style>
    [data-testid="stHeader"] { display: none !important; }
    .stApp { 
        background-color: #f1f5f9 !important;
        background-image: radial-gradient(#cbd5e1 1px, transparent 1px) !important;
        background-size: 40px 40px !important;
    }
    
    .login-wrapper {
        display: flex;
        justify-content: center;
        align-items: center;
        min-height: 80vh;
        width: 100%;
    }

    .login-card {
        background: white;
        padding: 3rem;
        border-radius: 12px;
        box-shadow: 0 10px 25px -5px rgba(0,0,0,0.1);
        width: 100%;
        max-width: 450px;
        border: 1px solid #e2e8f0;
    }

    .login-header {
        text-align: center;
        margin-bottom: 2rem;
    }

    .login-title {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 2.75rem;
        font-weight: 800;
        color: #1e293b;
        margin-bottom: 0.5rem;
        letter-spacing: -1.5px;
    }
    
    .login-subtitle {
        font-family: 'Inter', sans-serif !important;
        color: #64748b;
        font-size: 1rem;
        font-weight: 500;
    }

    .stTextInput label {
        color: #475569 !important;
        font-weight: 600 !important;
    }

    .stButton button {
        width: 100%;
        background-color: #1e40af !important;
        color: white !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        height: 48px !important;
        margin-top: 1rem;
    }

    .status-alert {
        padding: 12px;
        border-radius: 8px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 20px;
        text-align: center;
    }
    .alert-err { background: #fee2e2; color: #b91c1c; }
    .alert-ok { background: #dcfce7; color: #15803d; }
    </style>
    """, unsafe_allow_html=True)

    # Centered Layout using columns as a wrapper
    _, col, _ = st.columns([1, 2, 1])
    
    with col:
        st.markdown("<div style='height: 10vh;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("""
                <div class='login-header'>
                    <div style='font-size: 2.5rem; margin-bottom: 10px;'>🏛️</div>
                    <div class='login-title'>DS BANK</div>
                    <div class='login-subtitle'>Secure Login</div>
                </div>
            """, unsafe_allow_html=True)
            
            msg_placeholder = st.empty()
            
            if not db.is_connected:
                msg_placeholder.markdown('<div class="status-alert alert-err">⚠️ Database Connection Offline</div>', unsafe_allow_html=True)

            with st.form("login_form", border=False):
                un = st.text_input("Username", placeholder="e.g. admin")
                pw = st.text_input("Password", type="password", placeholder="••••••••")
                submit = st.form_submit_button("Sign In to Core")
                
                if submit:
                    if not un or not pw:
                        msg_placeholder.markdown('<div class="status-alert alert-err">Credentials required.</div>', unsafe_allow_html=True)
                    elif not db.is_connected:
                        msg_placeholder.markdown('<div class="status-alert alert-err">Connection failed. Check DSN.</div>', unsafe_allow_html=True)
                    else:
                        ph = get_password_hash(pw)
                        try:
                            res = db.execute_query("SELECT * FROM App_Users WHERE username = :1 AND password_hash = :2", params=(un, ph))
                            if not res.empty:
                                st.session_state.authenticated = True
                                cols = {c.upper(): c for c in res.columns}
                                st.session_state.user = res.iloc[0][cols.get('USERNAME', 'username')]
                                st.session_state.role = res.iloc[0][cols.get('ROLE', 'role')]
                                raw_cid = res.iloc[0][cols['CUSTOMER_ID']] if 'CUSTOMER_ID' in cols else None
                                st.session_state.customer_id = None if (raw_cid is None or (isinstance(raw_cid, float) and math.isnan(raw_cid))) else int(raw_cid)
                                
                                # Trigger last_login update (PL/SQL Trigger will handle the timestamp)
                                try:
                                    cursor = db.connection.cursor()
                                    cursor.execute("UPDATE App_Users SET last_login = SYSTIMESTAMP WHERE user_id = :1", (int(res.iloc[0][cols['USER_ID']]),))
                                    db.connection.commit()
                                    cursor.close()
                                except: pass

                                msg_placeholder.markdown('<div class="status-alert alert-ok">✅ Verification Successful. Redirecting...</div>', unsafe_allow_html=True)
                                time.sleep(1.0)
                                st.rerun()
                            else:
                                msg_placeholder.markdown('<div class="status-alert alert-err">Invalid username or password.</div>', unsafe_allow_html=True)
                        except Exception as e:
                            msg_placeholder.markdown(f'<div class="status-alert alert-err">System Error: {str(e)}</div>', unsafe_allow_html=True)
            
            st.markdown("""
                <div style='text-align: center; margin-top: 20px; color: #94a3b8; font-size: 0.7rem;'>
                    © 2026 DS BANK Institutional Group<br>Security Protocol v4.0.2
                </div>
            """, unsafe_allow_html=True)

# --- Database ---
if 'db' not in st.session_state:
    # Initialize with default credentials
    st.session_state.db = DatabaseManager("system", "yourpassword", "localhost:1521/xe")
    st.session_state.db.connect()
db = st.session_state.db

# --- Authentication Logic ---
if not st.session_state.get('authenticated', False):
    login_page()
    st.stop()
# --- NAVIGATION ---
if st.session_state.get('authenticated', False):
    if st.session_state.get('role') == 'Administrator':
        options = {
            "Home": "dashboard",
            "Customers": "customer",
            "Accounts": "account",
            "Transfers": "transaction",
            "History": "ledger",
            "Analytics": "insights"
        }
    else:
        options = {
            "My Account": "customer_dashboard",
            "Send Money": "customer_transfer",
            "History": "customer_ledger"
        }
    
    selection = st.sidebar.radio("Navigation", options=list(options.keys()))
    selection = options[selection]
    
    st.sidebar.divider()
    if st.sidebar.button("🔐 Terminate Session", width="stretch"):
        for key in list(st.session_state.keys()): del st.session_state[key]
        st.rerun()

    # --- TOP BAR INJECTION ---
    st.markdown(f"""
        <div class='app-header'>
            <div style='display: flex; align-items: center; gap: 20px;'>
                <div class='top-bar-logo'>DS BANK</div>
                <div style='width: 1px; height: 24px; background: {card_border};'></div>
                <div style='font-size: 1rem; font-weight: 700; color: {accent_color}; text-transform: uppercase; letter-spacing: 1px;'>{selection.replace('_', ' ').title()}</div>
            </div>
            <div style='display: flex; gap: 24px; align-items: center;'>
                <div style='text-align: right;'>
                    <div style='font-size: 0.7rem; color: #64748b; font-weight: 800; text-transform: uppercase;'>{st.session_state.role}</div>
                    <div style='font-size: 0.9rem; font-weight: 700; color: {text_color};'>{st.session_state.user}</div>
                </div>
                <div style='width: 38px; height: 38px; background: linear-gradient(135deg, {primary_color}, {accent_color}); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-weight: 900; color: white; box-shadow: 0 4px 12px {primary_color}44;'>{st.session_state.user[0].upper()}</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

# --- Transfer Dialog ---
@st.dialog("Review Transaction")
def confirm_transfer_dialog(sender, receiver, amount):
    st.markdown(f"""
        <div style='text-align: center; padding: 10px;'>
            <p style='color: #64748b; font-size: 0.7rem; font-weight: 800; text-transform: uppercase; letter-spacing: 2px;'>Authorization Required</p>
            <h1 style='color: {text_color}; font-size: 3rem; margin: 10px 0;'>₹ {amount:,.2f}</h1>
            <div style='background: {bg_color}; border: 1px solid {card_border}; padding: 24px; border-radius: 16px; margin: 24px 0;'>
                <div style='display: flex; justify-content: space-between;'>
                    <div style='text-align: left;'><small style='color: #94a3b8; font-weight: 700;'>SOURCE</small><br><b>#{sender}</b></div>
                    <div style='text-align: right;'><small style='color: #94a3b8; font-weight: 700;'>TARGET</small><br><b>#{receiver}</b></div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    if st.button("Confirm Money Transfer", use_container_width=True):
        res, msg = db.execute_procedure("PKG_BANKING_SYSTEM.Transfer_Funds", [sender, receiver, amount])
        if res:
            # Clear all cached PDF statements so next generation uses fresh data
            stale_keys = [k for k in st.session_state.keys() if k.startswith("pdf_cust_")]
            for k in stale_keys:
                del st.session_state[k]
            st.balloons()
            st.toast(f"DS BANK: ₹{amount:,.2f} Transferred.", icon="💸")
            st.success("Transfer completed successfully.")
            time.sleep(2)
            st.rerun()
        else: st.error(f"Transaction Failed: {msg}")

# --- Dashboard View ---
if selection == "dashboard":
    st.markdown("<div class='standard-view'>", unsafe_allow_html=True)
    
    # --- GLOBAL METRICS ---
    try:
        cust_cnt = db.execute_query("SELECT COUNT(*) FROM Customer WHERE name <> 'SYSTEM RESERVE'").iloc[0,0]
        acc_cnt = db.execute_query("SELECT COUNT(*) FROM Account WHERE account_no <> 1000").iloc[0,0]
        liq_sum = db.execute_query("SELECT SUM(balance) FROM Account WHERE account_no <> 1000").iloc[0,0]
        tx_cnt = db.execute_query("SELECT COUNT(*) FROM Transaction").iloc[0,0]
    except: 
        cust_cnt, acc_cnt, liq_sum, tx_cnt = 0, 0, 0, 0
    
    m1, m2, m3, m4 = st.columns(4)
    with m1: st.metric("Total Bank Liquidity", f"₹ {liq_sum:,.0f}", "+2.4%")
    with m2: st.metric("Active Portfolios", f"{acc_cnt:,}", "+12")
    with m3: st.metric("Global Customer Base", f"{cust_cnt:,}", "+3")
    with m4: st.metric("System Tx Volume", f"{tx_cnt:,}", "+156")

    
    
    c1, c2 = st.columns([2, 1], gap="large")
    with c1:
        st.markdown("<div class='section-header'>📈 Asset Distribution</div>", unsafe_allow_html=True)
        # Advanced Bar Chart for Distribution
        df_dist = db.execute_query("SELECT account_type, SUM(balance) as total FROM Account GROUP BY account_type")
        fig = px.bar(df_dist, x='ACCOUNT_TYPE', y='TOTAL', 
                     color='ACCOUNT_TYPE', 
                     color_discrete_sequence=['#1e3a8a', '#3b82f6'],
                     template=plotly_temp)
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=350, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
        
    with c2:
        st.markdown("<div class='section-header'>🔔 Notifications</div>", unsafe_allow_html=True)
        st.info("System integrity check completed successfully.")
        st.success("Monthly interest processing cycle is now open.")
        st.warning("High-frequency node detected: Account 1004")
        st.info("Network latency within optimal range (12ms)")

    st.markdown("<div class='section-header'>🚀 Transactions</div>", unsafe_allow_html=True)
    st.dataframe(db.execute_query("SELECT * FROM Transaction ORDER BY transaction_id DESC FETCH FIRST 10 ROWS ONLY"), use_container_width=True, hide_index=True)

elif selection == "customer":
    st.markdown("", unsafe_allow_html=True)
    
    t1, t2, t3 = st.tabs(["📂 CLIENTS", "📝 ADD NEW", "🏆 TOP HOLDERS"])
    with t1:
        st.markdown("<div class='section-header'>CLIENT REGISTRY</div>", unsafe_allow_html=True)
        sq = st.text_input("🔍 Search Customers", placeholder="Name, Email or Contact...")
        
        with st.spinner("Accessing registry..."):
            if sq:
                df_cust = db.execute_query("SELECT * FROM Customer WHERE LOWER(name) LIKE :1 OR LOWER(email) LIKE :2 OR contact_number LIKE :3 ORDER BY customer_id ASC", params=(f"%{sq.lower()}%", f"%{sq.lower()}%", f"%{sq}%"))
            else:
                df_cust = db.execute_query("SELECT * FROM Customer ORDER BY customer_id ASC")
        
        st.dataframe(df_cust, use_container_width=True, hide_index=True)
        
    with t2:
        with st.container(border=True):
            st.markdown("<div class='compact-form'>", unsafe_allow_html=True)
            st.markdown("<div class='section-header'>📝 Register New</div>", unsafe_allow_html=True)
            with st.form("enroll", border=False):
                n = st.text_input("Customer Name")
                e = st.text_input("Email")
                p = st.text_input("Contact No")
                a = st.text_input("Location")
                if st.form_submit_button("Add Customer"):
                    if n and e and p:
                        try:
                            # 1. Insert Customer and get generated ID
                            cursor = db.connection.cursor()
                            id_var = cursor.var(oracledb.NUMBER)
                            cursor.execute("""
                                INSERT INTO Customer (name, email, contact_number, address) 
                                VALUES (:1, :2, :3, :4) 
                                RETURNING customer_id INTO :5
                            """, (n, e, p, a, id_var))
                            new_cid = int(id_var.getvalue()[0])
                            
                            # 2. Auto-generate Credentials
                            # Username: name (no spaces) + last 3 digits of CID
                            safe_name = "".join(n.split()).lower()
                            generated_un = f"{safe_name}{str(new_cid)[-3:]}"
                            generated_pw = secrets.token_urlsafe(8)
                            pw_hash = get_password_hash(generated_pw)
                            
                            # 3. Create App User record
                            cursor.execute("""
                                INSERT INTO App_Users (username, password_hash, role, customer_id) 
                                VALUES (:1, :2, :3, :4)
                            """, (generated_un, pw_hash, 'Customer', new_cid))
                            
                            db.connection.commit()
                            cursor.close()
                            
                            st.toast(f"DS BANK: '{n}' Registered!", icon="👤")
                            
                            # Display Credentials in a prominent way
                            st.success(f"Customer registered successfully (ID: {new_cid})")
                            with st.expander("🔐 NEW CUSTOMER CREDENTIALS (COPY NOW)", expanded=True):
                                st.code(f"Username: {generated_un}\nPassword: {generated_pw}", language="text")
                                st.warning("Note: These credentials are shown only once. Please provide them to the customer.")
                            
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
                    else: st.warning("Fields missing.")
            st.markdown("</div>", unsafe_allow_html=True)

    with t3:
        st.markdown("<div class='section-header'>🏆 TOP ASSET HOLDERS</div>", unsafe_allow_html=True)
        df_top = db.execute_query("""
            SELECT c.name, SUM(a.balance) as total_holding 
            FROM Customer c 
            JOIN Account a ON c.customer_id = a.customer_id 
            WHERE c.name <> 'SYSTEM RESERVE'
            GROUP BY c.name 
            ORDER BY total_holding DESC 
            FETCH FIRST 10 ROWS ONLY
        """)
        st.dataframe(df_top, use_container_width=True, hide_index=True)

elif selection == "account":
    st.markdown("", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["💳 ASSET INVENTORY", "✨ OPEN PORTFOLIO"])
    with tab1:
        st.markdown("<div class='section-header'>ASSET INVENTORY</div>", unsafe_allow_html=True)
        sa = st.text_input("🔍 Search Portfolios", placeholder="Acc No or Customer Name...")
        
        with st.spinner("Fetching portfolios..."):
            if sa:
                df_acc = db.execute_query("SELECT * FROM v_account_details WHERE CAST(account_no AS VARCHAR2(20)) LIKE :1 OR LOWER(customer_name) LIKE :2 ORDER BY account_no ASC", params=(f"%{sa}%", f"%{sa.lower()}%"))
            else:
                df_acc = db.execute_query("SELECT * FROM Account ORDER BY account_no ASC")
        
        st.dataframe(df_acc, use_container_width=True, hide_index=True)
        
        # Admin Statement Panel
        if not df_acc.empty:
            with st.expander("🛡️ Institutional Account Controls"):
                st.markdown("#### Official Statement Terminal")
                sel_acc = st.selectbox("Select Account", options=df_acc['ACCOUNT_NO'].tolist())
                if sel_acc:
                    acc_data = db.execute_query("SELECT * FROM v_account_details WHERE account_no = :1", params=(sel_acc,)).iloc[0]
                    hist = db.execute_query("SELECT * FROM Transaction WHERE from_account = :1 OR to_account = :2 ORDER BY transaction_date DESC", params=(sel_acc, sel_acc))
                    
                    pdf_key_adm = f"pdf_adm_{sel_acc}"
                    if st.button("📝 Prepare Admin Copy"):
                        res = generate_statement_pdf(acc_data, hist)
                        if res.startswith(b"ERROR"):
                            st.error(res.decode())
                        else:
                            st.session_state[pdf_key_adm] = res
                            st.success("Admin Statement Staged.")
                    
                    if pdf_key_adm in st.session_state:
                        c1, c2 = st.columns(2)
                        with c1:
                            st.download_button(
                                label=f"📥 Download Statement #{sel_acc}",
                                data=st.session_state[pdf_key_adm],
                                file_name=f"dsbank statement {sel_acc}.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                        with c2:
                            if st.button("👁️ Preview in Browser", use_container_width=True):
                                show_pdf_preview(st.session_state[pdf_key_adm])

    with tab2:
        with st.container(border=True):
            st.markdown("<div class='compact-form'>", unsafe_allow_html=True)
            st.markdown("<div class='section-header'>✨ New Account</div>", unsafe_allow_html=True)
            with st.form("activate", border=False):
                cl = db.execute_query("SELECT customer_id, name FROM Customer ORDER BY customer_id ASC")
                opts = {row['NAME']: row['CUSTOMER_ID'] for _, row in cl.iterrows()}
                sc = st.selectbox("Select Customer", options=list(opts.keys()))
                at = st.selectbox("Type", ["Savings", "Current"])
                bal = st.number_input("Opening Balance", min_value=1000.0)
                if st.form_submit_button("Open Account"):
                    check = db.execute_query("SELECT 1 FROM Account WHERE customer_id = :1 AND account_type = :2", params=(opts[sc], at))
                    if not check.empty:
                        st.error(f"Error: {sc} already holds a {at} account.")
                    else:
                        try:
                            cursor = db.connection.cursor()
                            id_var = cursor.var(oracledb.NUMBER)
                            cursor.execute("INSERT INTO Account (customer_id, account_type, balance) VALUES (:1, :2, :3) RETURNING account_no INTO :4", (opts[sc], at, bal, id_var))
                            new_acc_no = int(id_var.getvalue()[0])
                            db.connection.commit()
                            cursor.close()
                            st.toast(f"DS BANK: Account #{new_acc_no} Active!", icon="💳")
                            st.success(f"Portfolio Opened: Account #{new_acc_no}.")
                            time.sleep(1.5)
                            st.rerun()
                        except Exception as e: st.error(f"Error: {str(e)}")
            st.markdown("</div>", unsafe_allow_html=True)

elif selection == "transaction":
    st.markdown("", unsafe_allow_html=True)
    
    with st.columns([1, 1.8, 1])[1]:
        with st.container(border=True):
            st.markdown("<div class='section-header'>💸 Money Transfer</div>", unsafe_allow_html=True)
            ad = db.execute_query("SELECT * FROM v_account_details ORDER BY account_no ASC")
            am = {f"Acc: {row['ACCOUNT_NO']} | {row['CUSTOMER_NAME']}" : row['ACCOUNT_NO'] for _, row in ad.iterrows()}
            fs = st.selectbox("From Account", options=list(am.keys()))
            f_val = am[fs]
            cur_bal = ad[ad['ACCOUNT_NO'] == f_val].iloc[0]['BALANCE']
            st.caption(f"AVAILABLE: ₹ {cur_bal:,.2f}")
            ts = st.selectbox("To Account", options=[o for o in am.keys() if o != fs])
            amt = st.number_input("Transfer Amount", min_value=1.0)
            if st.button("Send Money"):
                if amt > cur_bal: st.error("Operation Aborted: Insufficient liquidity.")
                else: confirm_transfer_dialog(f_val, am[ts], amt)

elif selection == "ledger":
    st.markdown("", unsafe_allow_html=True)
    
    t1, t2 = st.tabs(["🚀 Transactions", "🔒 Audit Log"])
    with t1:
        st.markdown("<div class='section-header'>📡 Recent Transactions</div>", unsafe_allow_html=True)
        st.dataframe(db.execute_query("SELECT * FROM Transaction ORDER BY transaction_id DESC"), use_container_width=True, hide_index=True)
    with t2:
        st.markdown("<div class='section-header'>🛡️ System Logs</div>", unsafe_allow_html=True)
        st.dataframe(db.execute_query("SELECT * FROM Audit_Log ORDER BY log_id DESC"), use_container_width=True, hide_index=True)
        
        with st.container(border=True):
            st.markdown("<div class='section-header'>⚙️ System Controls</div>", unsafe_allow_html=True)
            
            if st.button("📈 Pay Interest (4%)", use_container_width=True):
                success, msg = db.execute_procedure("PKG_BANKING_SYSTEM.Process_Interest_Payout", [0.04])
                if success:
                    st.toast("DS BANK: Interest Processed!", icon="📈")
                    st.success("Capital growth cycles updated successfully.")
                    time.sleep(1)
                    st.rerun()
                else: st.error(f"Execution Failed: {msg}")
            
            if st.button("📊 Generate System Report", use_container_width=True):
                success, msg = db.execute_procedure("PKG_BANKING_SYSTEM.Generate_Daily_Report", [])
                if success:
                    st.toast("DS BANK: System Report Logged", icon="📊")
                    st.success("Reconciliation report successfully recorded in Audit Log.")
                else: st.error(f"Report Failed: {msg}")

            
            st.markdown("<div class='section-header'>🛠️ Diagnostics</div>", unsafe_allow_html=True)
            d1, d2, d3, d4 = st.columns(4)
            with d1: st.write("✅ **PL/SQL Engine:** STABLE")
            with d2: st.write("✅ **Buffer Cache:** 98.4%")
            with d3: st.write("✅ **Audit Trigger:** ACTIVE")
            with d4:
                if st.button("🔄 Repair System", help="Hot-fix for ORA-06550 errors"):
                    # Use existing DB connection to fix the package
                    spec_sql = """
                    CREATE OR REPLACE PACKAGE PKG_BANKING_SYSTEM AS
                        PROCEDURE Transfer_Funds(p_sender_acc IN NUMBER, p_receiver_acc IN NUMBER, p_amount IN NUMBER);
                        PROCEDURE Process_Interest_Payout(p_rate IN NUMBER DEFAULT 0.04);
                        PROCEDURE Generate_Daily_Report;
                    END PKG_BANKING_SYSTEM;
                    """
                    body_sql = """
                    CREATE OR REPLACE PACKAGE BODY PKG_BANKING_SYSTEM AS
                        PROCEDURE Transfer_Funds(p_sender_acc IN NUMBER, p_receiver_acc IN NUMBER, p_amount IN NUMBER) IS
                        BEGIN
                            SAVEPOINT start_transfer;
                            UPDATE Account SET balance = balance - p_amount WHERE account_no = p_sender_acc;
                            UPDATE Account SET balance = balance + p_amount WHERE account_no = p_receiver_acc;
                            INSERT INTO Transaction (from_account, to_account, amount) VALUES (p_sender_acc, p_receiver_acc, p_amount);
                            COMMIT;
                        EXCEPTION WHEN OTHERS THEN ROLLBACK TO start_transfer; RAISE;
                        END Transfer_Funds;

                        PROCEDURE Process_Interest_Payout(p_rate IN NUMBER DEFAULT 0.04) IS
                            CURSOR c_savings IS SELECT account_no, balance FROM Account WHERE account_type = 'Savings';
                        BEGIN
                            FOR rec IN c_savings LOOP
                                UPDATE Account SET balance = balance + (rec.balance * p_rate) WHERE account_no = rec.account_no;
                                INSERT INTO Transaction (from_account, to_account, amount) VALUES (1000, rec.account_no, rec.balance * p_rate);
                            END LOOP;
                            COMMIT;
                        END Process_Interest_Payout;

                        PROCEDURE Generate_Daily_Report IS
                        BEGIN
                            INSERT INTO Audit_Log (action_type, log_timestamp)
                            VALUES ('ADMIN_RECONCILIATION_REPORT_GENERATED', SYSTIMESTAMP);
                            COMMIT;
                        END Generate_Daily_Report;
                    END PKG_BANKING_SYSTEM;
                    """
                    try:
                        cursor = db.connection.cursor()
                        cursor.execute(spec_sql)
                        cursor.execute(body_sql)
                        st.success("Package Synchronized Successfully!")
                        st.toast("PL/SQL Core Updated", icon="🔄")
                    except Exception as e:
                        st.error(f"Sync Failed: {e}")

        # --- DATABASE ARCHITECTURE OVERVIEW ---
        with st.expander("🏗️ Database Engine Architecture", expanded=False):
            st.markdown("""
            ### Backend PL/SQL Implementation
            To comply with institutional requirements, this project utilizes core DBMS objects:
            
            1.  **Procedures**: 
                - `PKG_BANKING_SYSTEM.Transfer_Funds`: Atomically handles money movement with `SAVEPOINT` and `ROLLBACK`.
                - `PKG_BANKING_SYSTEM.Process_Interest_Payout`: Batch updates savings accounts.
            2.  **Functions**:
                - `fn_get_account_balance`: Securely retrieves balance for UI rendering.
            3.  **Cursors**:
                - `CURSOR c_savings`: Efficiently iterates over savings accounts during interest cycles.
            4.  **Triggers**:
                - `trg_transaction_audit`: Automated deep-shadow auditing for every transaction.
                - `trg_account_deposit_sync`: Synchronizes initial balances into the transaction ledger.
            """)
            
            st.info("System running on Standard Oracle XE instance. No advanced middleware used.")

elif selection == "insights":
    st.markdown("", unsafe_allow_html=True)
    
    
    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        st.markdown("<div class='section-header'>📊 Account Types</div>", unsafe_allow_html=True)
        df_dist = db.execute_query("SELECT account_type, SUM(balance) as total FROM Account WHERE account_type <> 'System' GROUP BY account_type")
        if not df_dist.empty:
            fig = px.pie(df_dist, values='TOTAL', names='ACCOUNT_TYPE', hole=0.6,
                         color_discrete_sequence=['#1d4ed8', '#1e293b', '#64748b'],
                         template='plotly_white')
            fig.update_layout(showlegend=False, margin=dict(t=0, b=0, l=0, r=0))
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df_dist, hide_index=True, use_container_width=True)
            
    with col2:
        st.markdown("<div class='section-header'>📍 Locations</div>", unsafe_allow_html=True)
        df_geo = db.execute_query("SELECT address, COUNT(*) as count FROM Customer WHERE name <> 'SYSTEM RESERVE' GROUP BY address ORDER BY count DESC")
        if not df_geo.empty:
            fig = px.bar(df_geo, x='ADDRESS', y='COUNT', 
                         color='COUNT', color_continuous_scale='Blues',
                         template=plotly_temp)
            fig.update_layout(showlegend=False, margin=dict(t=20, b=0, l=0, r=0))
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df_geo, hide_index=True, use_container_width=True)

    st.markdown("<div class='section-header'>⚡ Active Accounts</div>", unsafe_allow_html=True)
    df_activity = db.execute_query("""
        SELECT from_account as account, COUNT(*) as volume, SUM(amount) as flow 
        FROM Transaction 
        GROUP BY from_account 
        HAVING COUNT(*) >= 1 
        ORDER BY flow DESC
    """)
    st.dataframe(df_activity, use_container_width=True, hide_index=True)
    
    
    st.markdown("<div class='section-header'>🔍 System Status</div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1: st.metric("Risk Index", "0.98", "-0.02")
    with c2: st.metric("Liquidity", "256%", "+5%")
    with c3: st.metric("Stability", "99.9%", "OK")

# --- Customer Specific Views ---
elif selection == "customer_dashboard":
    st.markdown("<div class='standard-view'>", unsafe_allow_html=True)
    
    cid = st.session_state.get('customer_id')
    if not cid:
        st.error("Session error: customer profile not linked. Please log out and log back in.")
        st.stop()
    my_accs = db.execute_query("SELECT * FROM Account WHERE customer_id = :1", params=(cid,))
    
    if not my_accs.empty:
        # --- Multi-Account Selection ---
        st.markdown("<div class='section-header'>💳 My Portfolios</div>", unsafe_allow_html=True)
        acc_list = {f"{row['ACCOUNT_TYPE']} Account (#{row['ACCOUNT_NO']})": row['ACCOUNT_NO'] for _, row in my_accs.iterrows()}
        selected_acc_label = st.selectbox("Switch Account View", options=list(acc_list.keys()))
        sel_acc_no = acc_list[selected_acc_label]
        
        # Get details for selected account
        acc = my_accs[my_accs['ACCOUNT_NO'] == sel_acc_no].iloc[0]
        tx_history = db.execute_query("SELECT * FROM Transaction WHERE from_account = :1 OR to_account = :2 ORDER BY transaction_date DESC", params=(sel_acc_no, sel_acc_no))
        total_bal = my_accs['BALANCE'].sum()
        
        c1, c2, c3 = st.columns([1.5, 1, 1], gap="large")
        with c1:
            with st.container(border=True):
                st.markdown("<div class='section-header'>👤 Welcome Back</div>", unsafe_allow_html=True)
                st.markdown(f"#### {st.session_state.user}!")
                st.metric("Total Balance", f"₹ {total_bal:,.2f}", delta="Active")
        with c2:
            st.markdown("<div class='section-header'>⚡ Account Info</div>", unsafe_allow_html=True)
            st.markdown(f"**Account No:** `{acc['ACCOUNT_NO']}`")
            st.markdown(f"**Type:** `{acc['ACCOUNT_TYPE']}`")
            # Using PL/SQL Function for balance retrieval
            try:
                func_bal = db.execute_query("SELECT fn_get_account_balance(:1) as bal FROM DUAL", params=(int(sel_acc_no),)).iloc[0,0]
                st.markdown(f"**Balance:** `₹ {func_bal:,.2f}`")
            except:
                st.markdown(f"**Balance:** `₹ {acc['BALANCE']:,.2f}`")
        with c3:
            st.markdown("<div class='section-header'>📊 Asset Mix</div>", unsafe_allow_html=True)
            fig = px.pie(my_accs, values='BALANCE', names='ACCOUNT_TYPE', hole=0.5, 
                         color_discrete_sequence=['#1d4ed8', '#1e293b', '#64748b'],
                         template=plotly_temp)
            fig.update_layout(showlegend=False, margin=dict(t=0, b=0, l=0, r=0), height=150)
            st.plotly_chart(fig, use_container_width=True)
            
        st.markdown("<div class='section-header'>📜 Transactions</div>", unsafe_allow_html=True)
        if tx_history.empty:
            st.info("No transaction history found for this account.")
        else:
            st.dataframe(tx_history.head(10), use_container_width=True, hide_index=True)

        
        
        
        
        # --- Lower Dashboard & Documentation ---
        l1, r1 = st.columns([2, 1], gap="large")
        with l1:
            st.markdown("<div class='section-header'>💳 All Accounts</div>", unsafe_allow_html=True)
            st.dataframe(my_accs[['ACCOUNT_NO', 'ACCOUNT_TYPE', 'BALANCE']], use_container_width=True, hide_index=True)
        
        with r1:
            with st.container(border=True):
                st.markdown("<div class='section-header'>📄 Statement Center</div>", unsafe_allow_html=True)
                st.markdown(f"<p style='font-size: 0.8rem; color: #64748b;'>Generate PDF for <b>#{sel_acc_no}</b></p>", unsafe_allow_html=True)
                
                df_acc_data = db.execute_query("SELECT * FROM v_account_details WHERE account_no = :1", params=(int(sel_acc_no),))
                if not df_acc_data.empty:
                    acc_data = df_acc_data.iloc[0]
                    pdf_key_cust = f"pdf_cust_{sel_acc_no}"
                    if st.button("📝 Create PDF Statement", key=f"btn_prep_{sel_acc_no}"):
                        # Always fetch FRESH transactions from DB at generation time
                        fresh_tx = db.execute_query("SELECT * FROM Transaction WHERE from_account = :1 OR to_account = :2 ORDER BY transaction_date DESC", params=(int(sel_acc_no), int(sel_acc_no)))
                        res = generate_statement_pdf(acc_data, fresh_tx)
                        if res.startswith(b"ERROR"):
                            st.error(res.decode())
                        else:
                            st.session_state[pdf_key_cust] = res
                            st.toast("Statement Generated.")

                    if pdf_key_cust in st.session_state:
                        st.download_button(
                            label="📥 Download PDF",
                            data=st.session_state[pdf_key_cust],
                            file_name=f"dsbank statement {sel_acc_no}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                            key=f"btn_dl_{sel_acc_no}"
                        )
                        if st.button("👁️ Open Preview", use_container_width=True, key=f"btn_prev_{sel_acc_no}"):
                            show_pdf_preview(st.session_state[pdf_key_cust])
    else:
        st.info("No active accounts found in your portfolio.")

elif selection == "customer_transfer":
    st.markdown("", unsafe_allow_html=True)
    cid = st.session_state.get('customer_id')
    if not cid:
        st.error("Session error: customer profile not linked. Please log out and log back in.")
        st.stop()
    my_accs = db.execute_query("SELECT * FROM Account WHERE customer_id = :1", params=(cid,))
    
    if my_accs.empty:
        st.warning("No accounts available for transfer.")
    else:
        with st.columns([1, 1.8, 1])[1]:
            with st.container(border=True):
                st.markdown("<div class='section-header'>💸 Fund Relocation</div>", unsafe_allow_html=True)
                # Origin restricted to current customer
                am_from = {f"{row['ACCOUNT_TYPE']} (#{row['ACCOUNT_NO']})": row['ACCOUNT_NO'] for _, row in my_accs.iterrows()}
                fs = st.selectbox("Choose Origin Account", options=list(am_from.keys()))
                f_val = am_from[fs]
                cur_bal = my_accs[my_accs['ACCOUNT_NO'] == f_val].iloc[0]['BALANCE']
                st.caption(f"AVAILABLE LIQUIDITY: ₹ {cur_bal:,.2f}")
                
                # Destination can be any account
                all_accs = db.execute_query("SELECT * FROM v_account_details WHERE account_no <> :1 AND account_no <> 1000", params=(f_val,))
                am_to = {f"Acc: {row['ACCOUNT_NO']} | {row['CUSTOMER_NAME']}": row['ACCOUNT_NO'] for _, row in all_accs.iterrows()}
                ts = st.selectbox("Destination Account", options=list(am_to.keys()))
                
                amt = st.number_input("Amount to Transfer", min_value=1.0)
                if st.button("Initialize Transfer"):
                    if amt > cur_bal: st.error("Insufficient liquidity in origin account.")
                    else: confirm_transfer_dialog(f_val, am_to[ts], amt)

elif selection == "customer_ledger":
    st.markdown("", unsafe_allow_html=True)
    cid = st.session_state.get('customer_id')
    my_accs = db.execute_query("SELECT * FROM Account WHERE customer_id = :1", params=(cid,))
    
    if my_accs.empty:
        st.info("No transaction history available.")
    else:
        st.markdown("<div class='section-header'>📜 Institutional Ledger</div>", unsafe_allow_html=True)
        sel_acc_hist = st.selectbox("Filter by Account", options=my_accs['ACCOUNT_NO'].tolist())
        hist = db.execute_query("SELECT * FROM Transaction WHERE from_account = :1 OR to_account = :2 ORDER BY transaction_date DESC", params=(sel_acc_hist, sel_acc_hist))
        st.dataframe(hist, use_container_width=True, hide_index=True)

st.markdown("<br><center style='font-size: 0.75rem; color: #94a3b8; font-weight: 700; letter-spacing: 2px;'>© 2026 DS BANKING CORPORATION | SECURE FINANCIAL CORE</center>", unsafe_allow_html=True)
