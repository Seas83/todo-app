import streamlit as st
from supabase import create_client, Client
from datetime import datetime, timedelta
from streamlit_autorefresh import st_autorefresh
import pandas as pd

# 1. Page Configuration
st.set_page_config(page_title="Task Management System", page_icon="📋", layout="wide")

# 2. إدارة اللغة واتجاه الصفحة (RTL / LTR)
if "language" not in st.session_state:
    st.session_state.language = "English"

is_ar = st.session_state.language == "العربية"
direction = "rtl" if is_ar else "ltr"
text_align = "right" if is_ar else "left"

hide_and_center_style = f"""
    <style>
    #MainMenu {{visibility: hidden;}}
    header {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    
    [data-testid="stDecoration"] {{display: none !important; visibility: hidden !important;}}
    div[class*="viewerBadge"] {{display: none !important; visibility: hidden !important;}}
    #stStatusWidget {{display: none !important; visibility: hidden !important;}}
    .stAppToolbar {{display: none !important; visibility: hidden !important;}}
    footer[data-testid="stFooter"] {{display: none !important; visibility: hidden !important;}}
    
    a[href*="streamlit.cloud"] {{display: none !important;}}
    .builtWith {{display: none !important;}}
    
    .block-container {{
        padding-top: 1rem !important;
        padding-bottom: 0rem !important;
        direction: {direction} !important;
        text-align: {text_align} !important;
    }}
    
    .centered-title {{
        text-align: center;
        margin-bottom: 20px;
    }}

    div[data-testid="column"] {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }}

    input, textarea, div[data-baseweb="select"] {{
        direction: {direction} !important;
        text-align: {text_align} !important;
    }}

    /* جدول مصغر وأنيق لنشاط الموظفين */
    .mini-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 12px;
        margin: 5px 0;
    }}
    .mini-table th {{
        background-color: #f0f2f6;
        color: #31333F;
        padding: 4px 8px;
        border: 1px solid #e0e0e0;
        text-align: {text_align};
    }}
    .mini-table td {{
        padding: 3px 8px;
        border: 1px solid #e0e0e0;
        text-align: {text_align};
    }}
    </style>
"""
st.markdown(hide_and_center_style, unsafe_allow_html=True)

# 3. Auto Refresh (Every 5 seconds)
st_autorefresh(interval=5000, key="datarefresh")

# 4. Retrieve Connection Secrets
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

ADMIN_USER = "Fadi"

# تحديث إحصائيات الدخول
def log_user_entry(username):
    try:
        res = supabase.table("users").select("login_count").eq("username", username).execute()
        current_count = 0
        if res.data and len(res.data) > 0:
            current_count = res.data[0].get("login_count") or 0
        
        now_utc = datetime.utcnow().isoformat()
        supabase.table("users").update({
            "login_count": current_count + 1,
            "last_login": now_utc
        }).eq("username", username).execute()
    except:
        pass

# جلب المستخدمين من قاعدة البيانات
def get_users_from_db():
    try:
        res = supabase.table("users").select("*").execute()
        users_dict = {}
        if res.data:
            sorted_rows = sorted(res.data, key=lambda x: x["username"].strip().lower())
            for row in sorted_rows:
                users_dict[row["username"].strip()] = row["password"]
        return users_dict
    except:
        return {"Fadi": "Fadi@1983"}

# 5. Session State Management
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = ""

current_users_db = get_users_from_db()

# استرجاع تسجيل الدخول تلقائياً من الرابط للمتصفح
query_params = st.query_params
if "logged_user" in query_params and not st.session_state.authenticated:
    param_user = query_params["logged_user"]
    if param_user in current_users_db:
        st.session_state.authenticated = True
        st.session_state.username = param_user

if "last_seen_task_id" not in st.session_state:
    st.session_state.last_seen_task_id = 0
if "view_mode" not in st.session_state:
    st.session_state.view_mode = "main"
if "show_change_pass" not in st.session_state:
    st.session_state.show_change_pass = False
if "show_add_user" not in st.session_state:
    st.session_state.show_add_user = False
if "editing_task_id" not in st.session_state:
    st.session_state.editing_task_id = None
if "editing_emp_user" not in st.session_state:
    st.session_state.editing_emp_user = None

EMPLOYEES_ONLY = [u for u in current_users_db.keys() if u != ADMIN_USER]

# --- Login Screen ---
if not st.session_state.get("authenticated", False):
    col_l, col_m, col_r = st.columns([1, 2, 1])
    with col_m:
        try:
            st.image("logo.png", width=130)
        except:
            st.warning("⚠️ Logo image 'logo.png' not found.")

    st.markdown("<h1 class='centered-title'>Stan & Eval Division</h1>", unsafe_allow_html=True)
    
    with st.form("login_form"):
        username_input = st.text_input("Username / اسم المستخدم", autocomplete="username")
        password_input = st.text_input("Password / كلمة المرور", type="password", autocomplete="current-password")
        submit = st.form_submit_button("Login / دخول")
        
        if submit:
            clean_user = username_input.strip()
            if clean_user in current_users_db and current_users_db[clean_user] == password_input:
                st.session_state.authenticated = True
                st.session_state.username = clean_user
                st.query_params["logged_user"] = clean_user
                log_user_entry(clean_user)
                st.rerun()
            else:
                st.error("Invalid username or password / خطأ في اسم المستخدم أو كلمة السر")

# --- Main Dashboard / Archive View ---
else:
    is_admin = st.session_state.username == ADMIN_USER
    current_user = st.session_state.username

    # تبديل اللغة
    lang_choice = st.selectbox("🌐 Language / اللغة", ["English", "العربية"], index=1 if is_ar else 0)
    if lang_choice != st.session_state.language:
        st.session_state.language = lang_choice
        st.rerun()

    welcome_title = f"📋 أهلاً بك {current_user} (مسؤول)" if is_ar and is_admin else (f"📋 أهلاً بك {current_user}" if is_ar else f"📋 Welcome {current_user}{' (Admin)' if is_admin else ''}")
    st.markdown(f"<h1 class='centered-title'>{welcome_title}</h1>", unsafe_allow_html=True)

    if is_admin:
        col_pass, col_adduser, col_nav, col_logout = st.columns([1, 1, 1, 1])
    else:
        col_pass, col_nav, col_logout = st.columns([1, 1, 1])
    
    with col_pass:
        btn_pass_txt = "🔑 تغيير كلمة المرور" if is_ar else "🔑 Change Password"
        if st.button(btn_pass_txt, use_container_width=True):
            st.session_state.show_change_pass = not st.session_state.show_change_pass
            st.session_state.show_add_user = False

    if is_admin:
        with col_adduser:
            btn_emp_txt = "👥 إدارة الموظفين" if is_ar else "👥 Manage Employees"
            if st.button(btn_emp_txt, use_container_width=True):
                st.session_state.show_add_user = not st.session_state.show_add_user
                st.session_state.show_change_pass = False

    with col_nav:
        if is_admin:
            if st.session_state.view_mode == "main":
                btn_arch_txt = "🗄️ الأرشيف" if is_ar else "🗄️ Database Archive"
                if st.button(btn_arch_txt, use_container_width=True):
                    st.session_state.view_mode = "archive"
                    st.rerun()
            else:
                btn_main_txt = "🏠 اللوحة الرئيسية" if is_ar else "🏠 Back to Main Board"
                if st.button(btn_main_txt, use_container_width=True):
                    st.session_state.view_mode = "main"
                    st.rerun()

    with col_logout:
        btn_out_txt = "تسجيل خروج" if is_ar else "Logout"
        if st.button(btn_out_txt, use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            if "logged_user" in st.query_params:
                del st.query_params["logged_user"]
            st.session_state.view_mode = "main"
            st.session_state.show_change_pass = False
            st.session_state.show_add_user = False
            st.rerun()

    # --- نافذة إدارة الموظفين للأدمن ---
    if is_admin and st.session_state.show_add_user:
        with st.expander("👥 Employee Management (Add / Edit / Delete)" if not is_ar else "👥 إدارة الموظفين (إضافة / تعديل / حذف)", expanded=True):
            st.subheader("➕ Add New Employee" if not is_ar else "➕ إضافة موظف جديد")
            with st.form("add_user_form"):
                new_username = st.text_input("New Username" if not is_ar else "اسم المستخدم الجديد")
                new_password = st.text_input("Password" if not is_ar else "كلمة المرور", type="password")
                add_user_submit = st.form_submit_button("Create User" if not is_ar else "إضافة المستخدم")
                
                if add_user_submit:
                    clean_name = new_username.strip()
                    if not clean_name:
                        st.warning("Username cannot be empty.")
                    elif clean_name in current_users_db:
                        st.error("User already exists.")
                    elif not new_password.strip():
                        st.warning("Password cannot be empty.")
                    else:
                        try:
                            supabase.table("users").insert({"username": clean_name, "password": new_password.strip(), "login_count": 0}).execute()
                            st.success(f"User '{clean_name}' added successfully!")
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error adding user: {err}")

            st.divider()
            st.subheader("🔑 View All Users & Passwords" if not is_ar else "🔑 عرض وتعديل الموظفين وكلمات المرور")
            
            for uname, upass in current_users_db.items():
                c_u, c_p, c_edit, c_del = st.columns([2, 2, 1, 1])
                c_u.write(f"👤 **{uname}**")
                c_p.text(f"Pass: {upass}")
                
                if st.session_state.editing_emp_user == uname:
                    with st.form(key=f"edit_emp_form_{uname}"):
                        edit_name_input = st.text_input("Edit Username" if not is_ar else "تعديل الاسم", value=uname, key=f"name_inp_{uname}")
                        edit_pass_input = st.text_input("New Password" if not is_ar else "كلمة مرور جديدة", value=upass, key=f"pass_inp_{uname}")
                        c_s, c_c = st.columns(2)
                        if c_s.form_submit_button("💾 Save" if not is_ar else "💾 حفظ"):
                            new_clean_name = edit_name_input.strip()
                            if not new_clean_name:
                                st.warning("Username cannot be empty.")
                            else:
                                try:
                                    supabase.table("users").update({"username": new_clean_name, "password": edit_pass_input.strip()}).eq("username", uname).execute()
                                    st.session_state.editing_emp_user = None
                                    st.success("User updated successfully!")
                                    st.rerun()
                                except Exception as err:
                                    st.error(f"Error updating user: {err}")
                        if c_c.form_submit_button("❌ Cancel" if not is_ar else "❌ إلغاء"):
                            st.session_state.editing_emp_user = None
                            st.rerun()
                else:
                    if c_edit.button("✏️ Edit" if not is_ar else "✏️ تعديل", key=f"btn_edit_emp_{uname}"):
                        st.session_state.editing_emp_user = uname
                        st.rerun()

                if uname != ADMIN_USER:
                    if c_del.button("🗑️ Delete" if not is_ar else "🗑️ حذف", key=f"btn_del_emp_{uname}"):
                        try:
                            supabase.table("users").delete().eq("username", uname).execute()
                            st.warning(f"User '{uname}' deleted successfully!")
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error deleting user: {err}")
                else:
                    c_del.write("🔒 Admin")

    # --- نافذة تغيير كلمة السر الشخصية ---
    if st.session_state.show_change_pass:
        with st.expander("🔑 Change Your Password" if not is_ar else "🔑 تغيير كلمة المرور الشخصية", expanded=True):
            with st.form("change_pass_form"):
                current_p = st.text_input("Current Password" if not is_ar else "كلمة المرور الحالية", type="password")
                new_p = st.text_input("New Password" if not is_ar else "كلمة المرور الجديدة", type="password")
                confirm_p = st.text_input("Confirm New Password" if not is_ar else "تأكيد كلمة المرور الجديدة", type="password")
                pass_submit = st.form_submit_button("Update Password" if not is_ar else "تحديث كلمة المرور")
                
                if pass_submit:
                    actual_p = current_users_db.get(current_user, "")
                    if current_p != actual_p:
                        st.error("Current password is incorrect.")
                    elif not new_p.strip():
                        st.warning("New password cannot be empty.")
                    elif new_p != confirm_p:
                        st.error("New passwords do not match.")
                    else:
                        try:
                            supabase.table("users").update({"password": new_p.strip()}).eq("username", current_user).execute()
                            st.success("Password updated successfully!")
                            st.session_state.show_change_pass = False
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error updating password: {err}")

    st.divider()

    # --- جدول الموظفين المصغر جداً (نشاط الدخول) فوق لوحة الأوامر ---
    try:
        users_activity_res = supabase.table("users").select("username, login_count, last_login").execute()
        if users_activity_res.data:
            st.markdown(f"**👥 {'نشاط دخول الموظفين' if is_ar else 'Employees Activity Log'}**")
            
            th_user = "الموظف" if is_ar else "Employee"
            th_count = "مرات الدخول" if is_ar else "Logins"
            th_last = "آخر ظهور" if is_ar else "Last Login"

            rows_html = ""
            for u_row in users_activity_res.data:
                u_name = u_row.get("username", "")
                l_count = u_row.get("login_count") or 0
                last_l = u_row.get("last_login")
                
                if last_l:
                    utc_dt = datetime.fromisoformat(last_l.replace('Z', '+00:00'))
                    gmt3_dt = utc_dt + timedelta(hours=3)
                    formatted_last_login = gmt3_dt.strftime("%m-%d %H:%M")
                else:
                    formatted_last_login = "—"

                rows_html += f"<tr><td>👤 {u_name}</td><td>{l_count}</td><td>🕒 {formatted_last_login}</td></tr>"

            table_html = f"""
                <table class="mini-table">
                    <thead>
                        <tr><th>{th_user}</th><th>{th_count}</th><th>{th_last}</th></tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            """
            st.markdown(table_html, unsafe_allow_html=True)
    except:
        pass

    st.write("")

    # --- لوحة الأوامر والتعليمات الثابتة ---
    try:
        settings_res = supabase.table("settings").select("*").eq("key", "instructions").execute()
        current_instructions = settings_res.data[0]["value"] if settings_res.data else "- متابعة المهام بانتظام."
    except:
        current_instructions = "- متابعة المهام بانتظام."

    st.markdown("### 📌 Instructions / الأوامر والتعليمات" if not is_ar else "### 📌 الأوامر والتعليمات")
    
    if is_admin:
        with st.form("update_instructions_form"):
            updated_text = st.text_area("Edit Instructions / تعديل التعليمات:", value=current_instructions, height=90)
            update_btn = st.form_submit_button("Save Instructions / حفظ التعليمات")
            if update_btn:
                try:
                    check_exist = supabase.table("settings").select("*").eq("key", "instructions").execute()
                    if check_exist.data:
                        supabase.table("settings").update({"value": updated_text}).eq("key", "instructions").execute()
                    else:
                        supabase.table("settings").insert({"key": "instructions", "value": updated_text}).execute()
                    st.success("Instructions updated!")
                    st.rerun()
                except Exception as err:
                    st.error(f"Error: {err}")
    else:
        st.info(current_instructions)

    st.divider()

    if not is_admin and st.session_state.view_mode == "archive":
        st.session_state.view_mode = "main"
        st.rerun()

    # === View 1: Main Active Tasks View ===
    if st.session_state.view_mode == "main":
        st.subheader("➕ Add New Task" if not is_ar else "➕ إضافة مهمة جديدة")
        with st.form("add_task_form", clear_on_submit=True):
            task_title = st.text_input("Task Title" if not is_ar else "عنوان المهمة")
            assigned_user = st.selectbox("Assign To" if not is_ar else "إسناد إلى", ["عام "] + EMPLOYEES_ONLY)
            add_submit = st.form_submit_button("Add Task" if not is_ar else "إضافة المهمة")
            
            if add_submit:
                if task_title.strip():
                    supabase.table("tasks").insert({
                        "title": task_title.strip(),
                        "assigned_to": assigned_user,
                        "created_by": current_user,
                        "status": "Pending"
                    }).execute()
                    st.success("Task added successfully!")
                    st.rerun()
                else:
                    st.warning("Please enter a task title.")

        st.divider()

        st.subheader("📌 Active Tasks Board" if not is_ar else "📌 لوحة المهام النشطة")
        
        try:
            response = supabase.table("tasks").select("*").order("id", desc=True).execute()
            all_tasks = response.data

            if all_tasks:
                max_id = max(task['id'] for task in all_tasks)
                
                if st.session_state.last_seen_task_id != 0 and max_id > st.session_state.last_seen_task_id:
                    new_task = next(t for t in all_tasks if t['id'] == max_id)
                    st.toast(f"🔔 New task: '{new_task['title']}'", icon="🎉")
                
                st.session_state.last_seen_task_id = max_id

                emp_filter = st.selectbox("Filter Active Tasks by Assigned Employee" if not is_ar else "تصفية المهام حسب الموظف", ["All", "عام "] + EMPLOYEES_ONLY)

                active_tasks = []
                for t in all_tasks:
                    task_st = t.get('status', 'Pending')
                    if task_st not in ["Completed", "مكتملة"]:
                        if emp_filter == "All" or t['assigned_to'] == emp_filter:
                            active_tasks.append(t)

                if active_tasks:
                    for task in active_tasks:
                        if is_admin:
                            col_id, col_title, col_assignee, col_date, col_status, col_edit, col_action = st.columns([1, 2.5, 1.5, 1.5, 1.5, 1, 1.5])
                        else:
                            col_id, col_title, col_assignee, col_date, col_status, col_action = st.columns([1, 3, 2, 2, 2, 2])
                        
                        utc_dt = datetime.fromisoformat(task['created_at'].replace('Z', '+00:00'))
                        gmt3_dt = utc_dt + timedelta(hours=3)
                        formatted_date = gmt3_dt.strftime("%Y-%m-%d %H:%M")

                        col_id.write(f"#{task['id']}")
                        
                        if is_admin:
                            if st.session_state.editing_task_id == task['id']:
                                with st.form(key=f"edit_form_{task['id']}"):
                                    new_title_input = st.text_input("Edit Title", value=task['title'], label_visibility="collapsed")
                                    c_save, c_cancel = st.columns(2)
                                    if c_save.form_submit_button("💾 Save"):
                                        if new_title_input.strip():
                                            supabase.table("tasks").update({"title": new_title_input.strip()}).eq("id", task['id']).execute()
                                            st.session_state.editing_task_id = None
                                            st.success("Updated!")
                                            st.rerun()
                                    if c_cancel.form_submit_button("❌ Cancel"):
                                        st.session_state.editing_task_id = None
                                        st.rerun()
                            else:
                                col_title.write(task['title'])
                                if col_edit.button("✏️ Edit" if not is_ar else "✏️ تعديل", key=f"btn_edit_{task['id']}"):
                                    st.session_state.editing_task_id = task['id']
                                    st.rerun()
                        else:
                            col_title.write(task['title'])
                        
                        assignee_display = task['assigned_to']
                        if assignee_display == "عام ":
                            col_assignee.markdown("🌐 **مهمة عامة**" if is_ar else "🌐 **General**")
                        else:
                            col_assignee.write(f"👤 {assignee_display}")
                            
                        col_date.write(f"🕒 {formatted_date}")
                        
                        current_status = task.get('status', 'Pending')
                        started_by = task.get('started_by')

                        if current_status in ["In Progress", "قيد التنفيذ"]:
                            col_status.warning(f"In Progress\n(By: {started_by})" if not is_ar else f"قيد التنفيذ\n({started_by})")
                            if col_action.button("✅ Complete" if not is_ar else "✅ إنجاز", key=f"btn_comp_{task['id']}"):
                                now_utc = datetime.utcnow().isoformat()
                                supabase.table("tasks").update({
                                    "status": "Completed",
                                    "completed_by": current_user,
                                    "completed_at": now_utc
                                }).eq("id", task['id']).execute()
                                st.success("Task completed.")
                                st.rerun()
                        else:
                            col_status.info("Pending" if not is_ar else "معلقة")
                            if col_action.button("⏳ Start" if not is_ar else "⏳ بدء", key=f"btn_start_{task['id']}"):
                                supabase.table("tasks").update({
                                    "status": "In Progress",
                                    "started_by": current_user
                                }).eq("id", task['id']).execute()
                                st.success("Task started.")
                                st.rerun()
                else:
                    st.info("No active tasks found." if not is_ar else "لا توجد مهام نشطة.")
            else:
                st.info("No tasks found." if not is_ar else "لا توجد مهام.")
                
        except Exception as e:
            st.error(f"Error fetching tasks: {e}")

    # === View 2: Full Database Archive View (Admin Only) ===
    elif is_admin and st.session_state.view_mode == "archive":
        st.subheader("🗄️ Database Archive (Admin View)" if not is_ar else "🗄️ أرشيف قاعدة البيانات (عرض المسؤول)")
        
        try:
            response = supabase.table("tasks").select("*").order("id", desc=True).execute()
            all_tasks = response.data

            if all_tasks:
                col_search, col_status_f, col_emp_f = st.columns([2, 1, 1])
                with col_search:
                    search_query = st.text_input("🔍 Search task title..." if not is_ar else "🔍 بحث في العنوان...", "")
                with col_status_f:
                    status_filter = st.selectbox("Filter by Status" if not is_ar else "الحالة", ["All", "Pending", "In Progress", "Completed"])
                with col_emp_f:
                    emp_filter = st.selectbox("Filter by Employee" if not is_ar else "الموظف", ["All", "عام "] + EMPLOYEES_ONLY)

                filtered_tasks = []
                for t in all_tasks:
                    if emp_filter != "All" and t['assigned_to'] != emp_filter:
                        continue

                    matches_search = search_query.lower() in t['title'].lower()
                    t_status = t.get('status', 'Pending')
                    matches_status = (status_filter == "All") or (t_status == status_filter)
                    
                    if matches_search and matches_status:
                        filtered_tasks.append(t)

                if filtered_tasks:
                    for t in filtered_tasks:
                        col_id, col_title, col_assignee, col_completed_info, col_status, col_act1, col_act2 = st.columns([1, 3, 2, 3, 2, 2, 2])

                        utc_dt = datetime.fromisoformat(t['created_at'].replace('Z', '+00:00'))
                        gmt3_dt = utc_dt + timedelta(hours=3)
                        created_date = gmt3_dt.strftime("%Y-%m-%d %H:%M")

                        col_id.write(f"#{t['id']}")
                        col_title.write(t['title'])
                        
                        creator = t.get('created_by', 'Unknown' if not is_ar else 'غير معروف')
                        col_assignee.write(f"👤 Assigned: {t['assigned_to']}\n✍️ Added: **{creator}**\n🕒 {created_date}")
                        
                        info_text = "—"
                        started_user = t.get('started_by')
                        completed_user = t.get('completed_by')
                        completed_at_raw = t.get('completed_at')

                        details_list = []
                        if started_user:
                            details_list.append(f"⏳ Started: **{started_user}**")
                        
                        if completed_user and completed_at_raw:
                            comp_utc = datetime.fromisoformat(completed_at_raw.replace('Z', '+00:00'))
                            comp_gmt3 = comp_utc + timedelta(hours=3)
                            completed_date_str = comp_gmt3.strftime("%Y-%m-%d %H:%M")
                            details_list.append(f"✅ Ended: **{completed_user}**\n🕒 {completed_date_str}")
                        
                        if details_list:
                            info_text = "\n".join(details_list)

                        col_completed_info.markdown(info_text)

                        t_status = t.get('status', 'Pending')
                        if t_status == "Completed":
                            col_status.success("Completed" if not is_ar else "مكتملة")
                            if col_act1.button("🔄 Reopen" if not is_ar else "🔄 إعادة فتح", key=f"btn_reopen_{t['id']}"):
                                supabase.table("tasks").update({
                                    "status": "Pending",
                                    "started_by": None,
                                    "completed_by": None,
                                    "completed_at": None
                                }).eq("id", t['id']).execute()
                                st.success("Reopened.")
                                st.rerun()
                        elif t_status == "In Progress":
                            col_status.warning("In Progress" if not is_ar else "قيد التنفيذ")
                            col_act1.write("—")
                        else:
                            col_status.info("Pending" if not is_ar else "معلقة")
                            col_act1.write("—")

                        if col_act2.button("🗑️ Delete" if not is_ar else "🗑️ حذف", key=f"btn_del_{t['id']}"):
                            supabase.table("tasks").delete().eq("id", t['id']).execute()
                            st.warning(f"Task #{t['id']} deleted.")
                            st.rerun()

                    st.caption(f"Total: {len(filtered_tasks)}")
                else:
                    st.info("No tasks found.")
            else:
                st.info("Database is empty.")
                
        except Exception as e:
            st.error(f"Error loading archive: {e}")
