import streamlit as st
from supabase import create_client, Client
from datetime import datetime, timedelta, timezone
from streamlit_autorefresh import st_autorefresh
import pandas as pd

# 1. Page Configuration
st.set_page_config(page_title="Stan & Eval | Task Management", page_icon="📋", layout="wide")

# 2. إدارة اللغة واتجاه الصفحة (RTL / LTR)
if "language" not in st.session_state:
    st.session_state.language = "العربية"

is_ar = st.session_state.language == "العربية"
direction = "rtl" if is_ar else "ltr"
text_align = "right" if is_ar else "left"

# 3. التنسيقات البصرية الاحترافية (Executive UI/UX CSS)
executive_css = f"""
    <style>
    #MainMenu, header, footer {{visibility: hidden;}}
    [data-testid="stDecoration"], div[class*="viewerBadge"], #stStatusWidget, .stAppToolbar, footer[data-testid="stFooter"], a[href*="streamlit.cloud"], .builtWith {{
        display: none !important; visibility: hidden !important;
    }}
    
    .block-container {{
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 1200px;
        direction: {direction} !important;
        text-align: {text_align} !important;
    }}
    
    .centered-title {{
        text-align: center;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0.5rem;
    }}

    .sub-header-badge {{
        text-align: center;
        color: #64748B;
        font-size: 0.9rem;
        margin-bottom: 1.5rem;
    }}

    input, textarea, div[data-baseweb="select"] {{
        direction: {direction} !important;
        text-align: {text_align} !important;
    }}

    /* جدول مصغر ومضغوط لنشاط الموظفين */
    .mini-table-container {{
        max-width: 550px;
        margin-bottom: 12px;
    }}
    .mini-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 12px;
        border-radius: 6px;
        overflow: hidden;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }}
    .mini-table th {{
        background-color: #1E293B;
        color: #FFFFFF;
        padding: 5px 10px;
        font-weight: 600;
        text-align: {text_align};
    }}
    .mini-table td {{
        background-color: #FFFFFF;
        padding: 4px 10px;
        border-bottom: 1px solid #E2E8F0;
        color: #334155;
        text-align: {text_align};
    }}

    /* بطاقات الإحصائيات السريعة KPI */
    .kpi-card {{
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
        text-align: center;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }}
    .kpi-num {{
        font-size: 1.5rem;
        font-weight: 700;
        color: #0F172A;
    }}
    .kpi-label {{
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 2px;
    }}

    /* شارات الحالة والتكليف */
    .assignee-badge {{
        display: inline-block;
        background-color: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.82rem;
        font-weight: 600;
    }}
    .general-badge {{
        display: inline-block;
        background-color: #F0FDF4;
        color: #15803D;
        border: 1px solid #BBF7D0;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.82rem;
        font-weight: 600;
    }}
    .recurring-tag {{
        display: inline-block;
        background-color: #FEF3C7;
        color: #B45309;
        border: 1px solid #FDE68A;
        padding: 1px 8px;
        border-radius: 8px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 6px;
        margin-left: 6px;
    }}
    </style>
"""
st.markdown(executive_css, unsafe_allow_html=True)

# 4. تهيئة الحالة (Session State)
for key, default in [
    ("authenticated", False),
    ("username", ""),
    ("last_seen_task_id", 0),
    ("view_mode", "main"),
    ("show_change_pass", False),
    ("show_add_user", False),
    ("editing_task_id", None),
    ("editing_sched_id", None),
    ("editing_emp_user", None)
]:
    if key not in st.session_state:
        st.session_state[key] = default

is_editing_now = (
    (st.session_state.editing_task_id is not None)
    or (st.session_state.editing_sched_id is not None)
    or (st.session_state.editing_emp_user is not None)
    or st.session_state.show_add_user
    or st.session_state.show_change_pass
)
if not is_editing_now:
    st_autorefresh(interval=10000, key="datarefresh")

# 5. الاتصال بقاعدة البيانات
SUPABASE_URL = st.secrets.get("SUPABASE_URL", "")
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", "")

if not SUPABASE_URL or not SUPABASE_KEY:
    st.error("⚠️ Please make sure to add SUPABASE_URL and SUPABASE_KEY in Secrets.")
    st.stop()

@st.cache_resource
def init_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)

try:
    supabase = init_supabase()
except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

SUPER_ADMIN = "Fadi"
GENERAL_LABEL = "عام"

DAYS_OF_WEEK = {
    "Sunday": "الأحد",
    "Monday": "الاثنين",
    "Tuesday": "الثلاثاء",
    "Wednesday": "الأربعاء",
    "Thursday": "الخميس",
    "Friday": "الجمعة",
    "Saturday": "السبت"
}

def log_user_entry(username):
    try:
        res = supabase.table("users").select("login_count").eq("username", username).execute()
        current_count = (res.data[0].get("login_count") or 0) if res.data else 0
        now_utc = datetime.now(timezone.utc).isoformat()
        supabase.table("users").update({
            "login_count": current_count + 1,
            "last_login": now_utc
        }).eq("username", username).execute()
    except:
        pass

def get_users_data():
    try:
        res = supabase.table("users").select("*").execute()
        users_info = {}
        if res.data:
            sorted_rows = sorted(res.data, key=lambda x: x["username"].strip().lower())
            for row in sorted_rows:
                uname = row["username"].strip()
                role_val = row.get("role") or ("Admin" if uname == SUPER_ADMIN else "Employee")
                if uname == SUPER_ADMIN:
                    role_val = "Admin"
                users_info[uname] = {
                    "password": row["password"],
                    "role": role_val,
                    "login_count": row.get("login_count") or 0,
                    "last_login": row.get("last_login")
                }
        return users_info
    except:
        return {SUPER_ADMIN: {"password": "Fadi@1983", "role": "Admin", "login_count": 0, "last_login": None}}

# توليد نسخة يومية من قاعدة أسبوعية أو شهرية
def spawn_daily_from_rule(rule_task, today_str):
    t_type = rule_task.get("task_type")
    prefix_tag = "[أسبوعي]" if t_type == "Weekly" else "[شهري]"
    new_title = f"{prefix_tag} {rule_task['title']}"
    supabase.table("tasks").insert({
        "title": new_title,
        "assigned_to": rule_task["assigned_to"],
        "created_by": rule_task.get("created_by", SUPER_ADMIN),
        "status": "Pending",
        "task_type": "Daily"
    }).execute()
    supabase.table("tasks").update({"last_triggered": today_str}).eq("id", rule_task["id"]).execute()

# محرك توليد المهام الأسبوعية والشهرية تلقائياً في موعدها
def process_recurring_tasks(all_tasks_list):
    jordan_now = datetime.now(timezone.utc) + timedelta(hours=3)
    today_str = jordan_now.strftime("%Y-%m-%d")
    current_weekday = jordan_now.strftime("%A")
    current_day_of_month = str(jordan_now.day)

    triggered_any = False
    for t in all_tasks_list:
        t_type = t.get("task_type")
        if t_type not in ["Weekly", "Monthly"]:
            continue
        if t.get("status") in ["Completed", "مكتملة"]:
            continue
        if str(t.get("last_triggered") or "") == today_str:
            continue

        sched_day = str(t.get("schedule_day") or "").strip()
        should_trigger = False

        if t_type == "Weekly" and sched_day == current_weekday:
            should_trigger = True
        elif t_type == "Monthly" and sched_day == current_day_of_month:
            should_trigger = True

        if should_trigger:
            try:
                spawn_daily_from_rule(t, today_str)
                triggered_any = True
            except:
                pass
    return triggered_any

users_db = get_users_data()

# استرجاع الجلسة من الرابط
query_params = st.query_params
if "logged_user" in query_params and not st.session_state.authenticated:
    param_user = query_params["logged_user"]
    if param_user in users_db:
        st.session_state.authenticated = True
        st.session_state.username = param_user

ALL_USERS_LIST = list(users_db.keys())

# دالة عرض بطاقة المهمة اليومية
def render_daily_task_card(task, is_admin, current_user, is_ar, key_prefix):
    with st.container(border=True):
        if is_admin:
            c_id, c_title, c_assignee, c_date, c_status, c_edit, c_action = st.columns([0.7, 3.3, 1.8, 1.5, 1.5, 0.9, 1.3])
        else:
            c_id, c_title, c_assignee, c_date, c_status, c_action = st.columns([0.7, 3.8, 1.8, 1.6, 1.6, 1.5])

        utc_dt = datetime.fromisoformat(task['created_at'].replace('Z', '+00:00'))
        gmt3_dt = utc_dt + timedelta(hours=3)
        formatted_date = gmt3_dt.strftime("%d-%m-%Y %H:%M")

        c_id.markdown(f"**#{task['id']}**")

        if is_admin and st.session_state.editing_task_id == task['id']:
            with st.form(key=f"edit_form_{key_prefix}_{task['id']}"):
                new_title_input = st.text_input("Title", value=task['title'], label_visibility="collapsed")
                assignee_opts = [GENERAL_LABEL] + ALL_USERS_LIST
                curr_idx = assignee_opts.index(task['assigned_to'].strip()) if task['assigned_to'].strip() in assignee_opts else 0
                new_assignee_input = st.selectbox("Assignee", assignee_opts, index=curr_idx, label_visibility="collapsed")
                cs, cc = st.columns(2)
                if cs.form_submit_button("💾"):
                    if new_title_input.strip():
                        supabase.table("tasks").update({
                            "title": new_title_input.strip(),
                            "assigned_to": new_assignee_input
                        }).eq("id", task['id']).execute()
                        st.session_state.editing_task_id = None
                        st.rerun()
                if cc.form_submit_button("❌"):
                    st.session_state.editing_task_id = None
                    st.rerun()
        else:
            title_txt = task['title']
            if title_txt.startswith("[أسبوعي]"):
                clean_t = title_txt.replace("[أسبوعي]", "").strip()
                c_title.markdown(f"<span class='recurring-tag'>🔄 {'أسبوعي' if is_ar else 'Weekly'}</span> **{clean_t}**", unsafe_allow_html=True)
            elif title_txt.startswith("[شهري]"):
                clean_t = title_txt.replace("[شهري]", "").strip()
                c_title.markdown(f"<span class='recurring-tag'>🔄 {'شهري' if is_ar else 'Monthly'}</span> **{clean_t}**", unsafe_allow_html=True)
            else:
                c_title.markdown(f"**{title_txt}**")

            if is_admin:
                if c_edit.button("✏️", help="تعديل المهمة والمكلف" if is_ar else "Edit Task", key=f"btn_edit_{key_prefix}_{task['id']}"):
                    st.session_state.editing_task_id = task['id']
                    st.rerun()

        assignee_clean = task['assigned_to'].strip()
        if assignee_clean in ["عام", "General"]:
            label_gen = "🌐 مهمّة عامة" if is_ar else "🌐 General"
            c_assignee.markdown(f"<span class='general-badge'>{label_gen}</span>", unsafe_allow_html=True)
        else:
            c_assignee.markdown(f"<span class='assignee-badge'>👤 {assignee_clean}</span>", unsafe_allow_html=True)

        c_date.caption(f"🕒 {formatted_date}")

        current_status = task.get('status', 'Pending')
        started_by = task.get('started_by')

        if current_status in ["In Progress", "قيد التنفيذ"]:
            c_status.warning(f"{'قيد التنفيذ' if is_ar else 'In Progress'}\n({started_by})")
            if c_action.button("✅ إنجاز" if is_ar else "✅ Complete", key=f"btn_comp_{key_prefix}_{task['id']}", use_container_width=True):
                now_utc = datetime.now(timezone.utc).isoformat()
                supabase.table("tasks").update({
                    "status": "Completed",
                    "completed_by": current_user,
                    "completed_at": now_utc
                }).eq("id", task['id']).execute()
                st.rerun()
        else:
            c_status.info("معلقة" if is_ar else "Pending")
            if c_action.button("⏳ بدء" if is_ar else "⏳ Start", key=f"btn_start_{key_prefix}_{task['id']}", use_container_width=True):
                supabase.table("tasks").update({
                    "status": "In Progress",
                    "started_by": current_user
                }).eq("id", task['id']).execute()
                st.rerun()

# دالة عرض وتعديل بطاقة القاعدة الدورية (أسبوعية أو شهرية)
def render_schedule_rule_card(task, is_admin, is_ar, key_prefix):
    with st.container(border=True):
        # وضع التعديل للأدمن
        if is_admin and st.session_state.editing_sched_id == task['id']:
            with st.form(key=f"edit_sched_form_{key_prefix}_{task['id']}"):
                ec1, ec2, ec3, ec4 = st.columns([3, 1.5, 1.5, 1])
                new_title = ec1.text_input("عنوان المهمة" if is_ar else "Title", value=task['title'])

                t_type = task.get("task_type")
                curr_sched = str(task.get("schedule_day") or "")
                if t_type == "Weekly":
                    day_display_map = { (v if is_ar else k): k for k, v in DAYS_OF_WEEK.items() }
                    day_labels = list(day_display_map.keys())
                    curr_label = DAYS_OF_WEEK.get(curr_sched, curr_sched) if is_ar else curr_sched
                    idx_day = day_labels.index(curr_label) if curr_label in day_labels else 0
                    chosen_day_lbl = ec2.selectbox("يوم الأسبوع" if is_ar else "Day", day_labels, index=idx_day)
                    new_sched_day = day_display_map[chosen_day_lbl]
                else:
                    month_days = [str(i) for i in range(1, 32)]
                    idx_m = month_days.index(curr_sched) if curr_sched in month_days else 0
                    new_sched_day = ec2.selectbox("يوم الشهر" if is_ar else "Day of Month", month_days, index=idx_m)

                assignee_opts = [GENERAL_LABEL] + ALL_USERS_LIST
                curr_ass_idx = assignee_opts.index(task['assigned_to'].strip()) if task['assigned_to'].strip() in assignee_opts else 0
                new_assignee = ec3.selectbox("المكلف" if is_ar else "Assignee", assignee_opts, index=curr_ass_idx)

                ec4.write("")
                cs, cc = ec4.columns(2)
                if cs.form_submit_button("💾"):
                    if new_title.strip():
                        supabase.table("tasks").update({
                            "title": new_title.strip(),
                            "schedule_day": new_sched_day,
                            "assigned_to": new_assignee
                        }).eq("id", task['id']).execute()
                        st.session_state.editing_sched_id = None
                        st.rerun()
                if cc.form_submit_button("❌"):
                    st.session_state.editing_sched_id = None
                    st.rerun()
        else:
            if is_admin:
                c_id, c_title, c_sched, c_assignee, c_last, c_edit, c_run, c_del = st.columns([0.6, 3.2, 1.8, 1.6, 1.4, 0.7, 0.7, 0.7])
            else:
                c_id, c_title, c_sched, c_assignee, c_last = st.columns([0.7, 4, 2.2, 2, 2])

            c_id.markdown(f"**#{task['id']}**")
            c_title.markdown(f"**{task['title']}**")

            sched_day = str(task.get("schedule_day") or "")
            if task.get("task_type") == "Weekly":
                day_label = DAYS_OF_WEEK.get(sched_day, sched_day) if is_ar else sched_day
                c_sched.info(f"📅 {'كل يوم:' if is_ar else 'Every:'} **{day_label}**")
            else:
                c_sched.info(f"🗓️ {'يوم' if is_ar else 'Day'} **{sched_day}** {'من كل شهر' if is_ar else 'of month'}")

            assignee_clean = task['assigned_to'].strip()
            if assignee_clean in ["عام", "General"]:
                label_gen = "🌐 مهمّة عامة" if is_ar else "🌐 General"
                c_assignee.markdown(f"<span class='general-badge'>{label_gen}</span>", unsafe_allow_html=True)
            else:
                c_assignee.markdown(f"<span class='assignee-badge'>👤 {assignee_clean}</span>", unsafe_allow_html=True)

            last_trig = task.get("last_triggered")
            if last_trig:
                try:
                    dt_obj = datetime.strptime(str(last_trig), "%Y-%m-%d")
                    last_trig_fmt = dt_obj.strftime("%d-%m-%Y")
                except:
                    last_trig_fmt = str(last_trig)
            else:
                last_trig_fmt = "—"

            c_last.caption(f"{'آخر توليد:' if is_ar else 'Last run:'}\n{last_trig_fmt}")

            if is_admin:
                if c_edit.button("✏️", help="تعديل القاعدة الدورية" if is_ar else "Edit Schedule", key=f"edit_sched_{key_prefix}_{task['id']}"):
                    st.session_state.editing_sched_id = task['id']
                    st.rerun()
                if c_run.button("⚡", help="إرسال نسخة للمهام اليومية الآن" if is_ar else "Trigger Now", key=f"run_sched_{key_prefix}_{task['id']}"):
                    jordan_today = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%d")
                    spawn_daily_from_rule(task, jordan_today)
                    st.toast("✅ تم إرسال المهمة إلى قائمة المهام اليومية!" if is_ar else "✅ Task sent to Daily board!")
                    st.rerun()
                if c_del.button("🗑️", help="حذف القاعدة الدورية" if is_ar else "Delete Schedule", key=f"del_sched_{key_prefix}_{task['id']}"):
                    supabase.table("tasks").delete().eq("id", task['id']).execute()
                    st.rerun()

# ==========================================
# --- شاشة تسجيل الدخول (Login Screen) ---
# ==========================================
if not st.session_state.get("authenticated", False):
    col_l, col_m, col_r = st.columns([1, 1.5, 1])
    with col_m:
        try:
            st.image("logo.png", width=120)
        except:
            pass

        st.markdown("<h2 class='centered-title'>Stan & Eval Division</h2>", unsafe_allow_html=True)
        st.markdown("<div class='sub-header-badge'>نظام إدارة المهام والأعمال الدورية</div>", unsafe_allow_html=True)
        
        with st.container(border=True):
            with st.form("login_form"):
                username_input = st.text_input("Username / اسم المستخدم", autocomplete="username")
                password_input = st.text_input("Password / كلمة المرور", type="password", autocomplete="current-password")
                submit = st.form_submit_button("Login / تسجيل الدخول", use_container_width=True)
                
                if submit:
                    clean_user = username_input.strip()
                    if clean_user in users_db and users_db[clean_user]["password"] == password_input:
                        st.session_state.authenticated = True
                        st.session_state.username = clean_user
                        st.query_params["logged_user"] = clean_user
                        log_user_entry(clean_user)
                        st.rerun()
                    else:
                        st.error("بيانات الدخول غير صحيحة / Invalid credentials")

# ==========================================
# --- لوحة التحكم الرئيسية (Main Dashboard) ---
# ==========================================
else:
    current_user = st.session_state.username
    user_role = users_db.get(current_user, {}).get("role", "Employee")
    is_admin = (user_role == "Admin") or (current_user == SUPER_ADMIN)

    top_c1, top_c2 = st.columns([4, 1])
    with top_c2:
        lang_choice = st.selectbox("🌐", ["العربية", "English"], index=0 if is_ar else 1, label_visibility="collapsed")
        if lang_choice != st.session_state.language:
            st.session_state.language = lang_choice
            st.rerun()

    welcome_title = f"📋 أهلاً بك {current_user} {'(مدير النظام)' if is_admin else ''}" if is_ar else f"📋 Welcome {current_user} {'(Admin)' if is_admin else ''}"
    st.markdown(f"<h2 class='centered-title'>{welcome_title}</h2>", unsafe_allow_html=True)

    # أزرار التحكم الرئيسية
    if is_admin:
        col_pass, col_adduser, col_nav, col_logout = st.columns(4)
    else:
        col_pass, col_logout = st.columns(2)
    
    with col_pass:
        if st.button("🔑 تغيير كلمة المرور" if is_ar else "🔑 Change Password", use_container_width=True):
            st.session_state.show_change_pass = not st.session_state.show_change_pass
            st.session_state.show_add_user = False

    if is_admin:
        with col_adduser:
            if st.button("👥 إدارة الموظفين" if is_ar else "👥 Manage Employees", use_container_width=True):
                st.session_state.show_add_user = not st.session_state.show_add_user
                st.session_state.show_change_pass = False

        with col_nav:
            if st.session_state.view_mode == "main":
                if st.button("🗄️ سجل الأرشيف" if is_ar else "🗄️ Database Archive", use_container_width=True):
                    st.session_state.view_mode = "archive"
                    st.rerun()
            else:
                if st.button("🏠 اللوحة الرئيسية" if is_ar else "🏠 Main Board", use_container_width=True):
                    st.session_state.view_mode = "main"
                    st.rerun()

    with col_logout:
        if st.button("🚪 تسجيل خروج" if is_ar else "🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            if "logged_user" in st.query_params:
                del st.query_params["logged_user"]
            st.session_state.view_mode = "main"
            st.session_state.show_change_pass = False
            st.session_state.show_add_user = False
            st.rerun()

    # --- نافذة إدارة الموظفين والصلاحيات للأدمن ---
    if is_admin and st.session_state.show_add_user:
        with st.expander("👥 إدارة الموظفين والصلاحيات (ترقية لأدمن / تعديل / حذف)" if is_ar else "👥 Employee & Role Management", expanded=True):
            c_add, c_list = st.columns([1, 2.3])
            with c_add:
                st.markdown("**➕ إضافة موظف جديد**" if is_ar else "**➕ Add New Employee**")
                with st.form("add_user_form"):
                    new_username = st.text_input("الاسم" if is_ar else "Username")
                    new_password = st.text_input("كلمة المرور" if is_ar else "Password", type="password")
                    new_role = st.selectbox("الصلاحية" if is_ar else "Role", ["Employee", "Admin"])
                    if st.form_submit_button("إضافة" if is_ar else "Create", use_container_width=True):
                        clean_name = new_username.strip()
                        if not clean_name or not new_password.strip():
                            st.warning("يرجى تعبئة جميع الحقول.")
                        elif clean_name in users_db:
                            st.error("المستخدم موجود مسبقاً.")
                        else:
                            supabase.table("users").insert({
                                "username": clean_name,
                                "password": new_password.strip(),
                                "role": new_role,
                                "login_count": 0
                            }).execute()
                            st.success("تمت الإضافة!")
                            st.rerun()

            with c_list:
                st.markdown("**🔑 قائمة الموظفين والصلاحيات**" if is_ar else "**🔑 Users, Passwords & Roles**")
                for uname, udata in users_db.items():
                    upass = udata["password"]
                    urole = udata["role"]
                    cu, cp, cr, ce, cd = st.columns([1.8, 1.8, 1.3, 0.8, 0.8])
                    
                    role_badge = "🛡️ Admin" if urole == "Admin" else "👤 Employee"
                    cu.write(f"**{uname}**")
                    cp.code(upass, language=None)
                    cr.caption(role_badge)

                    if st.session_state.editing_emp_user == uname:
                        with st.form(key=f"edit_emp_form_{uname}"):
                            en = st.text_input("الاسم", value=uname, key=f"ni_{uname}")
                            ep = st.text_input("كلمة السر", value=upass, key=f"pi_{uname}")
                            if uname != SUPER_ADMIN:
                                er = st.selectbox("الصلاحية", ["Employee", "Admin"], index=0 if urole == "Employee" else 1, key=f"ri_{uname}")
                            else:
                                er = "Admin"
                            cs_u, cc_u = st.columns(2)
                            if cs_u.form_submit_button("💾"):
                                new_u_clean = en.strip()
                                if new_u_clean:
                                    supabase.table("users").update({
                                        "username": new_u_clean,
                                        "password": ep.strip(),
                                        "role": er
                                    }).eq("username", uname).execute()
                                    if new_u_clean != uname:
                                        supabase.table("tasks").update({"assigned_to": new_u_clean}).eq("assigned_to", uname).execute()
                                        supabase.table("tasks").update({"completed_by": new_u_clean}).eq("completed_by", uname).execute()
                                    st.session_state.editing_emp_user = None
                                    st.rerun()
                            if cc_u.form_submit_button("❌"):
                                st.session_state.editing_emp_user = None
                                st.rerun()
                    else:
                        if ce.button("✏️", help="تعديل الاسم/كلمة السر/الصلاحية" if is_ar else "Edit User & Role", key=f"be_{uname}"):
                            st.session_state.editing_emp_user = uname
                            st.rerun()

                    if uname != SUPER_ADMIN:
                        if cd.button("🗑️", key=f"bd_{uname}"):
                            supabase.table("users").delete().eq("username", uname).execute()
                            st.rerun()
                    else:
                        cd.caption("🔒")

    # --- نافذة تغيير كلمة السر الشخصية ---
    if st.session_state.show_change_pass:
        with st.expander("🔑 تغيير كلمة المرور الشخصية" if is_ar else "🔑 Change Password", expanded=True):
            with st.form("change_pass_form"):
                cp1, cp2, cp3 = st.columns(3)
                current_p = cp1.text_input("الحالية" if is_ar else "Current", type="password")
                new_p = cp2.text_input("الجديدة" if is_ar else "New", type="password")
                confirm_p = cp3.text_input("تأكيد الجديدة" if is_ar else "Confirm", type="password")
                if st.form_submit_button("تحديث" if is_ar else "Update"):
                    if current_p == users_db.get(current_user, {}).get("password", "") and new_p.strip() and new_p == confirm_p:
                        supabase.table("users").update({"password": new_p.strip()}).eq("username", current_user).execute()
                        st.success("تم التحديث بنجاح!")
                        st.session_state.show_change_pass = False
                        st.rerun()
                    else:
                        st.error("تأكد من صحة البيانات المدخلة.")

    st.divider()

    # --- القسم العلوي: للأدمن يظهر سجل الدخول + التعليمات، وللموظف التعليمات فقط ---
    try:
        settings_res = supabase.table("settings").select("*").eq("key", "instructions").execute()
        current_instructions = settings_res.data[0]["value"] if settings_res.data else "- متابعة المهام بانتظام."
    except:
        current_instructions = "- متابعة المهام بانتظام."

    if is_admin:
        top_sec_1, top_sec_2 = st.columns([1.2, 2.3])
        with top_sec_1:
            st.markdown(f"**👥 {'سجل دخول الموظفين' if is_ar else 'Staff Activity Log'}**")
            th_user = "الموظف" if is_ar else "Staff"
            th_count = "الدخول" if is_ar else "Logins"
            th_last = "آخر ظهور" if is_ar else "Last Seen"

            rows_html = ""
            for u_name, u_info in users_db.items():
                l_count = u_info.get("login_count", 0)
                last_l = u_info.get("last_login")
                if last_l:
                    utc_dt = datetime.fromisoformat(last_l.replace('Z', '+00:00'))
                    gmt3_dt = utc_dt + timedelta(hours=3)
                    formatted_last = gmt3_dt.strftime("%d-%m-%Y")
                else:
                    formatted_last = "—"
                rows_html += f"<tr><td>{u_name}</td><td>{l_count}</td><td>{formatted_last}</td></tr>"

            st.markdown(f"""
                <div class="mini-table-container">
                    <table class="mini-table">
                        <thead><tr><th>{th_user}</th><th>{th_count}</th><th>{th_last}</th></tr></thead>
                        <tbody>{rows_html}</tbody>
                    </table>
                </div>
            """, unsafe_allow_html=True)

        with top_sec_2:
            st.markdown(f"**📌 {'لوحة الأوامر والتعليمات الإدارية' if is_ar else 'Administrative Directives'}**")
            with st.form("update_instructions_form"):
                updated_text = st.text_area("التعليمات:", value=current_instructions, height=85, label_visibility="collapsed")
                if st.form_submit_button("💾 حفظ التعليمات" if is_ar else "💾 Save Directives"):
                    check_exist = supabase.table("settings").select("*").eq("key", "instructions").execute()
                    if check_exist.data:
                        supabase.table("settings").update({"value": updated_text}).eq("key", "instructions").execute()
                    else:
                        supabase.table("settings").insert({"key": "instructions", "value": updated_text}).execute()
                    st.success("تم التحديث!")
                    st.rerun()
    else:
        st.markdown(f"**📌 {'الأوامر والتعليمات' if is_ar else 'Instructions'}**")
        st.info(current_instructions)

    st.divider()

    if not is_admin and st.session_state.view_mode == "archive":
        st.session_state.view_mode = "main"
        st.rerun()

    # ==========================================
    # === العرض الرئيسي: المهام + لوحة الإنتاجية ===
    # ==========================================
    if st.session_state.view_mode == "main":
        with st.container(border=True):
            st.markdown(f"**➕ {'إضافة مهمة / تكليف جديد' if is_ar else 'Assign New Task / Schedule'}**")
            
            if is_admin:
                t_col1, t_col2, t_col3 = st.columns([1.5, 1.5, 2])
                task_type_options = {
                    "Daily": "⚡ يومية / عادية" if is_ar else "⚡ Daily / Ad-hoc",
                    "Weekly": "📅 أسبوعية (تتكرر أسبوعياً)" if is_ar else "📅 Weekly Recurring",
                    "Monthly": "🗓️ شهرية (تتكرر شهرياً)" if is_ar else "🗓️ Monthly Recurring"
                }
                selected_type_label = t_col1.selectbox("نوع الجدول" if is_ar else "Schedule Type", list(task_type_options.values()))
                selected_type_key = [k for k, v in task_type_options.items() if v == selected_type_label][0]

                schedule_day_val = ""
                if selected_type_key == "Weekly":
                    day_display_map = { (v if is_ar else k): k for k, v in DAYS_OF_WEEK.items() }
                    chosen_day_label = t_col2.selectbox("يوم التكرار الأسبوعي" if is_ar else "Repeat Every", list(day_display_map.keys()))
                    schedule_day_val = day_display_map[chosen_day_label]
                elif selected_type_key == "Monthly":
                    chosen_month_day = t_col2.selectbox("يوم التكرار الشهري" if is_ar else "Day of Month", [str(i) for i in range(1, 32)])
                    schedule_day_val = chosen_month_day
                else:
                    t_col2.text_input("التوقيت" if is_ar else "Timing", value="فوري / اليوم" if is_ar else "Immediate / Today", disabled=True)

                assigned_user = t_col3.selectbox("المكلف بالعمل" if is_ar else "Assign To", [GENERAL_LABEL] + ALL_USERS_LIST)
            else:
                selected_type_key = "Daily"
                schedule_day_val = ""
                t_col1, t_col2 = st.columns([1, 1])
                t_col1.text_input("نوع المهمة" if is_ar else "Task Type", value="⚡ مهمة يومية" if is_ar else "⚡ Daily Task", disabled=True)
                assigned_user = t_col2.selectbox("المكلف بالعمل" if is_ar else "Assign To", [current_user, GENERAL_LABEL])

            with st.form("add_task_form", clear_on_submit=True):
                f_c1, f_c2 = st.columns([4, 1])
                task_title = f_c1.text_input("عنوان المهمة" if is_ar else "Task Title", placeholder="اكتب وصف المهمة هنا..." if is_ar else "Enter task description...", label_visibility="collapsed")
                add_submit = f_c2.form_submit_button("➕ إضافة" if is_ar else "➕ Add", use_container_width=True)
                
                if add_submit:
                    if task_title.strip():
                        supabase.table("tasks").insert({
                            "title": task_title.strip(),
                            "assigned_to": assigned_user,
                            "created_by": current_user,
                            "status": "Pending",
                            "task_type": selected_type_key,
                            "schedule_day": schedule_day_val if schedule_day_val else None
                        }).execute()
                        st.success("تمت إضافة المهمة بنجاح!")
                        st.rerun()
                    else:
                        st.warning("يرجى إدخال عنوان المهمة.")

        try:
            response = supabase.table("tasks").select("*").order("id", desc=True).execute()
            all_tasks = response.data or []

            if process_recurring_tasks(all_tasks):
                st.rerun()

            if all_tasks:
                max_id = max(task['id'] for task in all_tasks)
                if st.session_state.last_seen_task_id != 0 and max_id > st.session_state.last_seen_task_id:
                    new_task = next(t for t in all_tasks if t['id'] == max_id)
                    if is_admin or new_task['assigned_to'].strip() in [current_user, GENERAL_LABEL]:
                        st.toast(f"🔔 تكليف جديد: '{new_task['title']}'", icon="📌")
                st.session_state.last_seen_task_id = max_id

            visible_active_tasks = []
            if is_admin:
                filter_col1, _ = st.columns([1.5, 3.5])
                with filter_col1:
                    emp_filter = st.selectbox(
                        "🔍 تصفية حسب الموظف المكلف:" if is_ar else "🔍 Filter by Assignee:",
                        ["الكل / All", GENERAL_LABEL] + ALL_USERS_LIST
                    )
                for t in all_tasks:
                    if t.get('status', 'Pending') not in ["Completed", "مكتملة"]:
                        t_assignee = t.get('assigned_to', '').strip()
                        if emp_filter == "الكل / All" or t_assignee == emp_filter:
                            visible_active_tasks.append(t)
            else:
                for t in all_tasks:
                    if t.get('status', 'Pending') not in ["Completed", "مكتملة"]:
                        t_assignee = t.get('assigned_to', '').strip()
                        if t_assignee in [current_user, GENERAL_LABEL]:
                            visible_active_tasks.append(t)

            daily_tasks = [t for t in visible_active_tasks if (t.get('task_type') or 'Daily') == 'Daily']
            weekly_tasks = [t for t in visible_active_tasks if t.get('task_type') == 'Weekly']
            monthly_tasks = [t for t in visible_active_tasks if t.get('task_type') == 'Monthly']

            k1, k2, k3, k4 = st.columns(4)
            k1.markdown(f"<div class='kpi-card'><div class='kpi-num'>{len(visible_active_tasks)}</div><div class='kpi-label'>{'إجمالي المهام النشطة' if is_ar else 'Total Active'}</div></div>", unsafe_allow_html=True)
            k2.markdown(f"<div class='kpi-card'><div class='kpi-num'>{len(daily_tasks)}</div><div class='kpi-label'>{'المهام اليومية' if is_ar else 'Daily Tasks'}</div></div>", unsafe_allow_html=True)
            k3.markdown(f"<div class='kpi-card'><div class='kpi-num'>{len(weekly_tasks)}</div><div class='kpi-label'>{'المجدولة أسبوعياً' if is_ar else 'Weekly Rules'}</div></div>", unsafe_allow_html=True)
            k4.markdown(f"<div class='kpi-card'><div class='kpi-num'>{len(monthly_tasks)}</div><div class='kpi-label'>{'المجدولة شهرياً' if is_ar else 'Monthly Rules'}</div></div>", unsafe_allow_html=True)

            st.write("")

            tab_daily, tab_weekly, tab_monthly, tab_stats = st.tabs([
                f"⚡ {'المهام اليومية' if is_ar else 'Daily Tasks'} ({len(daily_tasks)})",
                f"📅 {'الأعمال الأسبوعية' if is_ar else 'Weekly Schedule'} ({len(weekly_tasks)})",
                f"🗓️ {'الأعمال الشهرية' if is_ar else 'Monthly Schedule'} ({len(monthly_tasks)})",
                f"📊 {'إحصائيات الإنتاجية' if is_ar else 'Productivity Stats'}"
            ])

            with tab_daily:
                if daily_tasks:
                    for task in daily_tasks:
                        render_daily_task_card(task, is_admin, current_user, is_ar, "daily")
                else:
                    st.info("لا توجد مهام يومية نشطة حالياً." if is_ar else "No active daily tasks.")

            with tab_weekly:
                if weekly_tasks:
                    for task in weekly_tasks:
                        render_schedule_rule_card(task, is_admin, is_ar, "weekly")
                else:
                    st.info("لا توجد أعمال أسبوعية مجدولة حالياً." if is_ar else "No weekly scheduled tasks.")

            with tab_monthly:
                if monthly_tasks:
                    for task in monthly_tasks:
                        render_schedule_rule_card(task, is_admin, is_ar, "monthly")
                else:
                    st.info("لا توجد أعمال شهرية مجدولة حالياً." if is_ar else "No monthly scheduled tasks.")

            # ==========================================
            # === تبويب إحصائيات الإنتاجية والرسوم البيانية ===
            # ==========================================
            with tab_stats:
                st.subheader("📊 تقرير إنتاجية الموظفين" if is_ar else "📊 Employee Productivity Report")
                
                completed_tasks_all = [t for t in all_tasks if t.get("status") in ["Completed", "مكتملة"]]
                pending_or_prog_all = [t for t in all_tasks if t.get("status") not in ["Completed", "مكتملة"] and (t.get("task_type") or "Daily") == "Daily"]

                if is_admin:
                    stats_rows = []
                    for emp in ALL_USERS_LIST:
                        done_count = sum(1 for t in completed_tasks_all if (t.get("completed_by") or "").strip() == emp)
                        active_count = sum(1 for t in pending_or_prog_all if (t.get("assigned_to") or "").strip() == emp)
                        stats_rows.append({
                            "الموظف" if is_ar else "Employee": emp,
                            "المهام المنجزة" if is_ar else "Completed Tasks": done_count,
                            "المهام قيد العمل" if is_ar else "Active Tasks": active_count
                        })

                    df_stats = pd.DataFrame(stats_rows)
                    if not df_stats.empty:
                        col_chart, col_tbl = st.columns([1.6, 1.4])
                        with col_chart:
                            st.markdown(f"**📈 {'الرسم البياني لكمية الإنتاج (المهام المنجزة)' if is_ar else 'Completed Tasks Chart'}**")
                            chart_df = df_stats.set_index("الموظف" if is_ar else "Employee")[[
                                "المهام المنجزة" if is_ar else "Completed Tasks",
                                "المهام قيد العمل" if is_ar else "Active Tasks"
                            ]]
                            st.bar_chart(chart_df, height=300)
                        with col_tbl:
                            st.markdown(f"**📋 {'جدول تفاصيل الإنتاجية' if is_ar else 'Productivity Table'}**")
                            st.dataframe(df_stats, use_container_width=True, hide_index=True)
                else:
                    my_done = [t for t in completed_tasks_all if (t.get("completed_by") or "").strip() == current_user]
                    my_active = [t for t in pending_or_prog_all if (t.get("assigned_to") or "").strip() == current_user]

                    m1, m2 = st.columns(2)
                    m1.markdown(f"<div class='kpi-card'><div class='kpi-num'>{len(my_done)}</div><div class='kpi-label'>{'إجمالي مهامك المنجزة' if is_ar else 'Your Completed Tasks'}</div></div>", unsafe_allow_html=True)
                    m2.markdown(f"<div class='kpi-card'><div class='kpi-num'>{len(my_active)}</div><div class='kpi-label'>{'مهامك الحالية قيد التنفيذ' if is_ar else 'Your Active Tasks'}</div></div>", unsafe_allow_html=True)
                    
                    st.write("")
                    if my_done:
                        st.markdown(f"**✅ {'سجل أعمالك المنجزة' if is_ar else 'Your Completed Work Log'}**")
                        my_done_rows = []
                        for t in my_done:
                            comp_raw = t.get("completed_at")
                            if comp_raw:
                                c_dt = datetime.fromisoformat(comp_raw.replace('Z', '+00:00')) + timedelta(hours=3)
                                c_date_str = c_dt.strftime("%d-%m-%Y")
                            else:
                                c_date_str = "—"
                            my_done_rows.append({
                                "رقم المهمة" if is_ar else "ID": f"#{t['id']}",
                                "المهمة المنجزة" if is_ar else "Task": t["title"],
                                "تاريخ الإنجاز" if is_ar else "Completion Date": c_date_str
                            })
                        st.dataframe(pd.DataFrame(my_done_rows), use_container_width=True, hide_index=True)
                    else:
                        st.info("لم تقم بإنجاز أي مهمة بعد." if is_ar else "No completed tasks recorded yet.")

        except Exception as e:
            st.error(f"Error fetching tasks: {e}")

    # ==========================================
    # === عرض الأرشيف الكامل للمسؤول فقط (Archive) ===
    # ==========================================
    elif is_admin and st.session_state.view_mode == "archive":
        st.subheader("🗄️ أرشيف وسجل كافة الأعمال" if is_ar else "🗄️ Full Database Archive")
        
        try:
            response = supabase.table("tasks").select("*").order("id", desc=True).execute()
            all_tasks = response.data or []

            if all_tasks:
                col_s, col_st, col_ty, col_em = st.columns([2, 1, 1, 1])
                search_query = col_s.text_input("🔍 بحث في العنوان..." if is_ar else "🔍 Search...", "")
                status_filter = col_st.selectbox("الحالة" if is_ar else "Status", ["All", "Pending", "In Progress", "Completed"])
                type_filter = col_ty.selectbox("النوع" if is_ar else "Type", ["All", "Daily", "Weekly", "Monthly"])
                emp_filter = col_em.selectbox("المكلف" if is_ar else "Assignee", ["All", GENERAL_LABEL] + ALL_USERS_LIST)

                filtered_tasks = []
                for t in all_tasks:
                    if emp_filter != "All" and t['assigned_to'].strip() != emp_filter:
                        continue
                    if type_filter != "All" and (t.get('task_type') or 'Daily') != type_filter:
                        continue
                    if status_filter != "All" and t.get('status', 'Pending') != status_filter:
                        continue
                    if search_query.lower() not in t['title'].lower():
                        continue
                    filtered_tasks.append(t)

                if filtered_tasks:
                    type_badges = {"Daily": "⚡ يومي", "Weekly": "📅 قاعدة أسبوعية", "Monthly": "🗓️ قاعدة شهرية"}
                    for t in filtered_tasks:
                        with st.container(border=True):
                            c1, c2, c3, c4, c5, c6, c7 = st.columns([0.9, 3, 2, 2.5, 1.5, 1.2, 1])
                            utc_dt = datetime.fromisoformat(t['created_at'].replace('Z', '+00:00'))
                            created_date = (utc_dt + timedelta(hours=3)).strftime("%d-%m-%Y %H:%M")

                            c1.markdown(f"**#{t['id']}**\n`{type_badges.get(t.get('task_type') or 'Daily', '⚡')}`")
                            c2.write(t['title'])
                            c3.write(f"👤 **{t['assigned_to'].strip()}**\n✍️ {t.get('created_by', '—')}\n🕒 {created_date}")
                            
                            details = []
                            if t.get('started_by'):
                                details.append(f"⏳ بدأها: **{t['started_by']}**")
                            if t.get('completed_by') and t.get('completed_at'):
                                comp_dt = datetime.fromisoformat(t['completed_at'].replace('Z', '+00:00')) + timedelta(hours=3)
                                details.append(f"✅ أنجزها: **{t['completed_by']}**\n🕒 {comp_dt.strftime('%d-%m-%Y %H:%M')}")
                            c4.markdown("\n".join(details) if details else "—")

                            t_status = t.get('status', 'Pending')
                            if t_status == "Completed":
                                c5.success("مكتملة" if is_ar else "Completed")
                                if c6.button("🔄 إعادة", key=f"reopen_{t['id']}"):
                                    supabase.table("tasks").update({"status": "Pending", "started_by": None, "completed_by": None, "completed_at": None}).eq("id", t['id']).execute()
                                    st.rerun()
                            elif t_status == "In Progress":
                                c5.warning("قيد التنفيذ" if is_ar else "In Progress")
                                c6.write("—")
                            else:
                                c5.info("معلقة" if is_ar else "Pending")
                                c6.write("—")

                            if c7.button("🗑️", key=f"del_{t['id']}"):
                                supabase.table("tasks").delete().eq("id", t['id']).execute()
                                st.rerun()

                    st.caption(f"{'إجمالي السجلات المعروضة:' if is_ar else 'Total displayed:'} {len(filtered_tasks)}")
                else:
                    st.info("لا توجد نتائج مطابقة." if is_ar else "No matching records.")
            else:
                st.info("الأرشيف فارغ حالياً." if is_ar else "Archive is empty.")
        except Exception as e:
            st.error(f"Error loading archive: {e}")
