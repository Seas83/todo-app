 import streamlit as st
from supabase import create_client, Client
from datetime import datetime, timedelta
from streamlit_autorefresh import st_autorefresh
import bcrypt

# 1. Page Configuration
st.set_page_config(page_title="Task Management System", page_icon="📋", layout="wide")

# 2. CSS لإخفاء الشريط العلوي وتوسيط العنوان
hide_and_center_style = """
    <style>
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    [data-testid="stDecoration"] {display: none !important; visibility: hidden !important;}
    div[class*="viewerBadge"] {display: none !important; visibility: hidden !important;}
    #stStatusWidget {display: none !important; visibility: hidden !important;}
    .stAppToolbar {display: none !important; visibility: hidden !important;}
    footer[data-testid="stFooter"] {display: none !important; visibility: hidden !important;}
    
    a[href*="streamlit.cloud"] {display: none !important;}
    .builtWith {display: none !important;}
    
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 0rem !important;
    }
    
    .centered-title {
        text-align: center;
        margin-bottom: 20px;
    }

    div[data-testid="column"] {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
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

# دالة التحقق من كلمة المرور المشفرة أو النصية
def verify_password(stored_password, provided_password):
    if stored_password.startswith("$2b$") or stored_password.startswith("$2a$"):
        try:
            return bcrypt.checkpw(provided_password.encode('utf-8'), stored_password.encode('utf-8'))
        except:
            return False
    return stored_password == provided_password

# جلب المستخدمين من قاعدة البيانات وترتيبهم أبجدياً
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

# التحقق الأمني من الوجود في قاعدة البيانات لمنع التلاعب برابط الوجود
current_users_db = get_users_from_db()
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
        username_input = st.text_input("Username")
        password_input = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            clean_user = username_input.strip()
            if clean_user in current_users_db and verify_password(current_users_db[clean_user], password_input):
                st.session_state.authenticated = True
                st.session_state.username = clean_user
                st.query_params["logged_user"] = clean_user
                st.rerun()
            else:
                st.error("Invalid username or password.")

# --- Main Dashboard / Archive View ---
else:
    is_admin = st.session_state.username == ADMIN_USER
    current_user = st.session_state.username

    role_label = " (Admin)" if is_admin else ""
    st.markdown(f"<h1 class='centered-title'>📋Welcome {current_user}{role_label}</h1>", unsafe_allow_html=True)

    if is_admin:
        col_pass, col_adduser, col_nav, col_logout = st.columns([1, 1, 1, 1])
    else:
        col_pass, col_nav, col_logout = st.columns([1, 1, 1])
    
    with col_pass:
        if st.button("🔑 Change Password", use_container_width=True):
            st.session_state.show_change_pass = not st.session_state.show_change_pass
            st.session_state.show_add_user = False

    if is_admin:
        with col_adduser:
            if st.button("👥 Manage Employees", use_container_width=True):
                st.session_state.show_add_user = not st.session_state.show_add_user
                st.session_state.show_change_pass = False

    with col_nav:
        if is_admin:
            if st.session_state.view_mode == "main":
                if st.button("🗄️ Database Archive", use_container_width=True):
                    st.session_state.view_mode = "archive"
                    st.rerun()
            else:
                if st.button("🏠 Back to Main Board", use_container_width=True):
                    st.session_state.view_mode = "main"
                    st.rerun()

    with col_logout:
        if st.button("Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            if "logged_user" in st.query_params:
                del st.query_params["logged_user"]
            st.session_state.view_mode = "main"
            st.session_state.show_change_pass = False
            st.session_state.show_add_user = False
            st.rerun()

    # --- نافذة إدارة الموظفين (عرض، تعديل الاسم وكلمة المرور، وحذف) ---
    if is_admin and st.session_state.show_add_user:
        with st.expander("👥 Employee Management (Add / Edit / Delete)", expanded=True):
            st.subheader("➕ Add New Employee")
            with st.form("add_user_form"):
                new_username = st.text_input("New Username")
                new_password = st.text_input("Password", type="password")
                add_user_submit = st.form_submit_button("Create User")
                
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
                            hashed_pw = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                            supabase.table("users").insert({"username": clean_name, "password": hashed_pw}).execute()
                            st.success(f"User '{clean_name}' added successfully to database!")
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error adding user: {err}")

            st.divider()
            st.subheader("🔑 View All Users & Passwords (Manage)")
            
            for uname, upass in current_users_db.items():
                c_u, c_p, c_edit, c_del = st.columns([2, 2, 1, 1])
                c_u.write(f"👤 **{uname}**")
                
                pass_display = upass if not (upass.startswith("$2b$") or upass.startswith("$2a$")) else "🔒 [Hashed Password]"
                c_p.text(f"Pass: {pass_display}")
                
                # نموذج تعديل اسم المستخدم وكلمة المرور للموظف من قبل الأدمن
                if st.session_state.editing_emp_user == uname:
                    with st.form(key=f"edit_emp_form_{uname}"):
                        edit_name_input = st.text_input("Edit Username", value=uname, key=f"name_inp_{uname}")
                        edit_pass_input = st.text_input("New Password (Leave blank to keep old)", type="password", key=f"pass_inp_{uname}")
                        c_s, c_c = st.columns(2)
                        if c_s.form_submit_button("💾 Save"):
                            new_clean_name = edit_name_input.strip()
                            if not new_clean_name:
                                st.warning("Username cannot be empty.")
                            else:
                                try:
                                    update_data = {"username": new_clean_name}
                                    if edit_pass_input.strip():
                                        update_data["password"] = bcrypt.hashpw(edit_pass_input.strip().encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                                    
                                    supabase.table("users").update(update_data).eq("username", uname).execute()
                                    st.session_state.editing_emp_user = None
                                    st.success("User updated successfully!")
                                    st.rerun()
                                except Exception as err:
                                    st.error(f"Error updating user: {err}")
                        if c_c.form_submit_button("❌ Cancel"):
                            st.session_state.editing_emp_user = None
                            st.rerun()
                else:
                    if c_edit.button("✏️ Edit", key=f"btn_edit_emp_{uname}"):
                        st.session_state.editing_emp_user = uname
                        st.rerun()

                # زر الحذف (لا يظهر لحساب الأدمن الأساسي Fadi لحمايته)
                if uname != ADMIN_USER:
                    if c_del.button("🗑️ Delete", key=f"btn_del_emp_{uname}"):
                        try:
                            supabase.table("users").delete().eq("username", uname).execute()
                            st.warning(f"User '{uname}' deleted successfully!")
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error deleting user: {err}")
                else:
                    c_del.write("🔒 Admin")

    # --- نافذة تغيير كلمة السر ---
    if st.session_state.show_change_pass:
        with st.expander("🔑 Change Your Password", expanded=True):
            with st.form("change_pass_form"):
                current_p = st.text_input("Current Password", type="password")
                new_p = st.text_input("New Password", type="password")
                confirm_p = st.text_input("Confirm New Password", type="password")
                pass_submit = st.form_submit_button("Update Password")
                
                if pass_submit:
                    actual_p = current_users_db.get(current_user, "")
                    if not verify_password(actual_p, current_p):
                        st.error("Current password is incorrect.")
                    elif not new_p.strip():
                        st.warning("New password cannot be empty.")
                    elif new_p != confirm_p:
                        st.error("New passwords do not match.")
                    else:
                        try:
                            hashed_new_pw = bcrypt.hashpw(new_p.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                            supabase.table("users").update({"password": hashed_new_pw}).eq("username", current_user).execute()
                            st.success("Password updated successfully in database!")
                            st.session_state.show_change_pass = False
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error updating password: {err}")

    st.divider()

    # --- لوحة الأوامر والتعليمات الثابتة ---
    try:
        settings_res = supabase.table("settings").select("*").eq("key", "instructions").execute()
        current_instructions = ""
        if settings_res.data:
            current_instructions = settings_res.data[0]["value"]
        else:
            current_instructions = "- متابعة المهام بانتظام.\n- يمكن لأي مستخدم إضافة أو إنجاز المهام على مرحلتين.\n- يتم تحديث الصفحة تلقائياً كل 5 ثوانٍ."
    except:
        current_instructions = "- متابعة المهام بانتظام."

    st.markdown("### 📌 الأوامر والتعليمات")
    
    if is_admin:
        with st.form("update_instructions_form"):
            updated_text = st.text_area("تعديل التعليمات:", value=current_instructions, height=100)
            update_btn = st.form_submit_button("حفظ وتحديث التعليمات")
            if update_btn:
                try:
                    check_exist = supabase.table("settings").select("*").eq("key", "instructions").execute()
                    if check_exist.data:
                        supabase.table("settings").update({"value": updated_text}).eq("key", "instructions").execute()
                    else:
                        supabase.table("settings").insert({"key": "instructions", "value": updated_text}).execute()
                    st.success("تم تحديث التعليمات بنجاح!")
                    st.rerun()
                except Exception as err:
                    st.error(f"خطأ في حفظ التعليمات: {err}")
    else:
        st.info(current_instructions)

    st.divider()

    if not is_admin and st.session_state.view_mode == "archive":
        st.session_state.view_mode = "main"
        st.rerun()

    # === View 1: Main Active Tasks View ===
    if st.session_state.view_mode == "main":
        st.subheader("➕ Add New Task")
        with st.form("add_task_form", clear_on_submit=True):
            task_title = st.text_input("Task Title")
            assigned_user = st.selectbox("Assign To", ["عام "] + EMPLOYEES_ONLY)
            add_submit = st.form_submit_button("Add Task")
            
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

        st.subheader("📌 Active Tasks Board")
        
        try:
            response = supabase.table("tasks").select("*").order("id", desc=True).execute()
            all_tasks = response.data

            if all_tasks:
                max_id = max(task['id'] for task in all_tasks)
                
                if st.session_state.last_seen_task_id != 0 and max_id > st.session_state.last_seen_task_id:
                    new_task = next(t for t in all_tasks if t['id'] == max_id)
                    st.toast(f"🔔 New task: '{new_task['title']}' assigned to {new_task['assigned_to']}", icon="🎉")
                
                st.session_state.last_seen_task_id = max_id

                emp_filter = st.selectbox("Filter Active Tasks by Assigned Employee", ["All", "عام "] + EMPLOYEES_ONLY)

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
                                if col_edit.button("✏️ Edit", key=f"btn_edit_{task['id']}"):
                                    st.session_state.editing_task_id = task['id']
                                    st.rerun()
                        else:
                            col_title.write(task['title'])
                        
                        assignee_display = task['assigned_to']
                        if assignee_display == "عام ":
                            col_assignee.markdown("🌐 **مهمة عامة**")
                        else:
                            col_assignee.write(f"👤 {assignee_display}")
                            
                        col_date.write(f"🕒 {formatted_date}")
                        
                        current_status = task.get('status', 'Pending')
                        started_by = task.get('started_by')

                        if current_status in ["In Progress", "قيد التنفيذ"]:
                            col_status.warning(f"In Progress\n(By: {started_by})")
                            if col_action.button("✅ Complete Task", key=f"btn_comp_{task['id']}"):
                                now_utc = datetime.utcnow().isoformat()
                                supabase.table("tasks").update({
                                    "status": "Completed",
                                    "completed_by": current_user,
                                    "completed_at": now_utc
                                }).eq("id", task['id']).execute()
                                st.success(f"Task completed by {current_user} and archived.")
                                st.rerun()
                        else:
                            col_status.info("Pending")
                            if col_action.button("⏳ Start Task", key=f"btn_start_{task['id']}"):
                                supabase.table("tasks").update({
                                    "status": "In Progress",
                                    "started_by": current_user
                                }).eq("id", task['id']).execute()
                                st.success(f"Task started by {current_user}.")
                                st.rerun()
                else:
                    st.info("No active tasks found.")
            else:
                st.info("No tasks found.")
                
        except Exception as e:
            st.error(f"Error fetching tasks: {e}")

    # === View 2: Full Database Archive View (Admin Only) ===
    elif is_admin and st.session_state.view_mode == "archive":
        st.subheader("🗄️ Database Archive (Admin View)")
        
        try:
            response = supabase.table("tasks").select("*").order("id", desc=True).execute()
            all_tasks = response.data

            if all_tasks:
                col_search, col_status_f, col_emp_f = st.columns([2, 1, 1])
                with col_search:
                    search_query = st.text_input("🔍 Search task title...", "")
                with col_status_f:
                    status_filter = st.selectbox("Filter by Status", ["All", "Pending", "In Progress", "Completed"])
                with col_emp_f:
                    emp_filter = st.selectbox("Filter by Assigned Employee", ["All", "عام "] + EMPLOYEES_ONLY)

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
                        
                        creator = t.get('created_by', 'غير معروف')
                        col_assignee.write(f"👤 Assigned: {t['assigned_to']}\n✍️ Added by: **{creator}**\n🕒 Created: {created_date}")
                        
                        info_text = "—"
                        started_user = t.get('started_by')
                        completed_user = t.get('completed_by')
                        completed_at_raw = t.get('completed_at')

                        details_list = []
                        if started_user:
                            details_list.append(f"⏳ Started by: **{started_user}**")
                        
                        if completed_user and completed_at_raw:
                            comp_utc = datetime.fromisoformat(completed_at_raw.replace('Z', '+00:00'))
                            comp_gmt3 = comp_utc + timedelta(hours=3)
                            completed_date_str = comp_gmt3.strftime("%Y-%m-%d %H:%M")
                            details_list.append(f"✅ Ended by: **{completed_user}**\n🕒 End Time: {completed_date_str}")
                        
                        if details_list:
                            info_text = "\n".join(details_list)

                        col_completed_info.markdown(info_text)

                        t_status = t.get('status', 'Pending')
                        if t_status == "Completed":
                            col_status.success("Completed")
                            if col_act1.button("🔄 Reopen", key=f"btn_reopen_{t['id']}"):
                                supabase.table("tasks").update({
                                    "status": "Pending",
                                    "started_by": None,
                                    "completed_by": None,
                                    "completed_at": None
                                }).eq("id", t['id']).execute()
                                st.success("Task reopened.")
                                st.rerun()
                        elif t_status == "In Progress":
                            col_status.warning("In Progress")
                            col_act1.write("—")
                        else:
                            col_status.info("Pending")
                            col_act1.write("—")

                        if col_act2.button("🗑️ Delete", key=f"btn_del_{t['id']}"):
                            supabase.table("tasks").delete().eq("id", t['id']).execute()
                            st.warning(f"Task #{t['id']} deleted permanently.")
                            st.rerun()

                    st.caption(f"Total tasks displayed: {len(filtered_tasks)}")
                else:
                    st.info("No tasks found in archive.")
            else:
                st.info("Database is currently empty.")
                
        except Exception as e:
            st.error(f"Error loading database archive: {e}")
