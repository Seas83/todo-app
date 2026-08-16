import streamlit as st
from supabase import create_client, Client
from datetime import datetime, timedelta
from streamlit_autorefresh import st_autorefresh
import bcrypt

# 1. إعدادات الصفحة
st.set_page_config(page_title="Task Management System", page_icon="📋", layout="wide")

# 2. CSS للتنسيق
st.markdown("""
    <style>
    #MainMenu, header, footer {visibility: hidden;}
    .centered-title {text-align: center; margin-bottom: 20px;}
    </style>
""", unsafe_allow_html=True)

st_autorefresh(interval=5000, key="datarefresh")

# 3. إعداد Supabase
SUPABASE_URL = st.secrets.get("SUPABASE_URL", "")
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", "")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
ADMIN_USER = "Fadi"

def verify_password(stored, provided):
    try: return bcrypt.checkpw(provided.encode('utf-8'), stored.encode('utf-8'))
    except: return stored == provided

def get_users_from_db():
    try:
        res = supabase.table("users").select("*").execute()
        return {row["username"].strip(): row["password"] for row in res.data}
    except: return {"Fadi": "Fadi@1983"}

# 4. إدارة الحالة
if "authenticated" not in st.session_state: st.session_state.authenticated = False
if "username" not in st.session_state: st.session_state.username = ""
current_users_db = get_users_from_db()

# --- شاشة الدخول ---
if not st.session_state.authenticated:
    st.markdown("<h1 class='centered-title'>Stan & Eval Division</h1>", unsafe_allow_html=True)
    with st.form("login_form"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.form_submit_button("Login"):
            if u in current_users_db and verify_password(current_users_db[u], p):
                st.session_state.authenticated = True
                st.session_state.username = u
                st.rerun()
            else: st.error("Invalid credentials")
else:
    is_admin = st.session_state.username == ADMIN_USER
    st.markdown(f"<h1 class='centered-title'>📋 Welcome {st.session_state.username}</h1>", unsafe_allow_html=True)

    if st.button("Logout"):
        st.session_state.authenticated = False
        st.rerun()

    # --- لوحة إدارة الموظفين (المحدثة) ---
    if is_admin:
        st.subheader("👥 Employee Management")
        with st.expander("Add New Employee"):
            with st.form("add_user"):
                nu = st.text_input("New Username")
                np = st.text_input("Password", type="password")
                if st.form_submit_button("Add"):
                    hp = bcrypt.hashpw(np.encode(), bcrypt.gensalt()).decode()
                    supabase.table("users").insert({"username": nu, "password": hp}).execute()
                    st.rerun()

        st.subheader("🔑 All Users & Passwords")
        for uname, upass in current_users_db.items():
            cols = st.columns([2, 2, 1, 1])
            cols[0].write(f"👤 {uname}")
            cols[1].text(f"Pass: {upass}")
            if uname != ADMIN_USER:
                if cols[3].button("🗑️ Delete", key=f"del_{uname}"):
                    supabase.table("users").delete().eq("username", uname).execute()
                    st.rerun()

    # --- لوحة التعليمات (ثابتة بدون قائمة منسدلة) ---
    st.divider()
    st.markdown("### 📌 الأوامر والتعليمات")
    try:
        inst = supabase.table("settings").select("*").eq("key", "instructions").single().execute().data['value']
    except: inst = "مرحباً بك في النظام."

    if is_admin:
        with st.form("inst_form"):
            new_inst = st.text_area("تعديل التعليمات:", value=inst)
            if st.form_submit_button("حفظ وتحديث"):
                supabase.table("settings").upsert({"key": "instructions", "value": new_inst}).execute()
                st.rerun()
    else:
        st.info(inst)
