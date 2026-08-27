import csv
import os
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

script_dir = os.path.dirname(os.path.abspath(__file__))
EMP_PATH = os.path.join(script_dir, "employees.csv")
ATT_PATH = os.path.join(script_dir, "attendance.csv")
REQ_PATH = os.path.join(script_dir, "requests.csv")

# ============================================================
# تهيئة الملفات (نفس منطق البرنامج الأصلي بالضبط)
# ============================================================
def init_files():
    try:
        with open(EMP_PATH, "x", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name", "role", "base_salary", "work_start", "work_end", "required_hours"])
            writer.writerow(["101", "Main Admin", "admin", "5000", "08:00", "16:00", "8"])
    except FileExistsError:
        pass

    try:
        with open(ATT_PATH, "x", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["emp_id", "date_time", "type", "status", "overtime_hours"])
    except FileExistsError:
        pass

    try:
        with open(REQ_PATH, "x", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["req_id", "emp_id", "req_type", "details", "status"])
    except FileExistsError:
        pass


def load_employees():
    employees = []
    if os.path.exists(EMP_PATH):
        with open(EMP_PATH, "r", encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                employees.append(row)
    return employees


def load_requests():
    reqs = []
    if os.path.exists(REQ_PATH):
        with open(REQ_PATH, "r", encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                reqs.append(row)
    return reqs


def load_attendance():
    rows = []
    if os.path.exists(ATT_PATH):
        with open(ATT_PATH, "r", encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
    return rows


# ============================================================
# منطق الأعمال (نفس دوال main.py، معدّلة لترجع نتائج بدل input/print)
# ============================================================
def add_employee(emp_id, name, role, salary, work_start, work_end, required_hours):
    existing = load_employees()
    for e in existing:
        if e['id'] == emp_id:
            return False, "❌ رقم الموظف موجود مسبقاً!"

    with open(EMP_PATH, "a", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([emp_id, name, role, salary, work_start, work_end, required_hours])
    return True, f"✅ تمت إضافة الموظف '{name}' بنجاح!"


def record_attendance(user, action_type):
    now = datetime.now()
    current_time_str = now.strftime("%Y-%m-%d %H:%M:%S")
    status = "On Time"
    overtime_hours = "0"

    if action_type == "Check-In":
        work_start_str = user.get('work_start', '08:00')
        work_start = datetime.strptime(f"{now.strftime('%Y-%m-%d')} {work_start_str}", "%Y-%m-%d %H:%M")
        late_threshold = work_start + timedelta(minutes=30)
        if now > late_threshold:
            status = "Late Check-In"

    elif action_type == "Check-Out":
        last_checkin = None
        for row in load_attendance():
            row_emp_id = row.get('emp_id', '')
            row_type = row.get('type', '')
            row_datetime = row.get('date_time', '')
            if row_emp_id == user['id'] and row_type == 'Check-In' and row_datetime.startswith(now.strftime("%Y-%m-%d")):
                try:
                    last_checkin = datetime.strptime(row_datetime, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    pass

        if last_checkin:
            worked_hours = (now - last_checkin).total_seconds() / 3600.0
            req_hours = float(user.get('required_hours', 8) or 8)
            if worked_hours > req_hours:
                extra = worked_hours - req_hours
                overtime_hours = f"{extra:.2f}"
                status = f"Completed ({overtime_hours} hrs Overtime)"
            else:
                status = "Completed"

    with open(ATT_PATH, "a", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([user['id'], current_time_str, action_type, status, overtime_hours])

    return f"✅ تم تسجيل {action_type} ({status}) الساعة {current_time_str}"


def submit_request(user_id, req_type, details):
    req_id = datetime.now().strftime("%Y%m%d%H%M%S")
    with open(REQ_PATH, "a", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([req_id, user_id, req_type, details, "Pending"])
    return "✅ تم إرسال الطلب بنجاح!"


def update_request_status(req_id, new_status):
    reqs = load_requests()
    updated = False
    for req in reqs:
        if req.get('req_id') == req_id:
            req['status'] = new_status
            updated = True

    if updated:
        with open(REQ_PATH, "w", newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=["req_id", "emp_id", "req_type", "details", "status"])
            writer.writeheader()
            writer.writerows(reqs)
    return updated


def get_my_salary(user):
    base_salary = float(user['base_salary'])
    total_advances = 0.0
    for row in load_requests():
        if row.get('emp_id') == user['id'] and row.get('req_type') == 'Advance' and row.get('status') == 'Approved':
            try:
                total_advances += float(row.get('details', 0))
            except ValueError:
                pass
    return base_salary, total_advances, base_salary - total_advances


def get_company_payroll():
    employees = load_employees()
    reqs = load_requests()
    rows = []
    grand_total = 0.0
    for emp in employees:
        if emp['role'] == 'employee':
            base_sal = float(emp['base_salary'])
            advances = 0.0
            for row in reqs:
                if row.get('emp_id') == emp['id'] and row.get('req_type') == 'Advance' and row.get('status') == 'Approved':
                    try:
                        advances += float(row.get('details', 0))
                    except ValueError:
                        pass
            net_sal = base_sal - advances
            grand_total += net_sal
            rows.append({
                "رقم الموظف": emp['id'], "الاسم": emp['name'],
                "الراتب الأساسي": f"${base_sal:.2f}",
                "الخصومات": f"-${advances:.2f}",
                "الصافي المستحق": f"${net_sal:.2f}",
            })
    return rows, grand_total


# ============================================================
# واجهة Streamlit
# ============================================================
st.set_page_config(page_title="نظام دوامي", page_icon="🕒", layout="centered")
init_files()

if "user" not in st.session_state:
    st.session_state.user = None

st.title("🕒 نظام دوامي — الحضور والرواتب")

# ---------------- شاشة الدخول ----------------
if st.session_state.user is None:
    st.subheader("تسجيل الدخول")
    with st.form("login_form"):
        emp_id_input = st.text_input("رقم الموظف")
        submitted = st.form_submit_button("دخول")

    if submitted:
        found = None
        for emp in load_employees():
            if emp['id'] == emp_id_input.strip():
                found = emp
                break
        if found:
            st.session_state.user = found
            st.success(f"مرحباً بعودتك، {found['name']}! (الصلاحية: {found['role']})")
            st.rerun()
        else:
            st.error("❌ رقم الموظف غير صحيح!")

# ---------------- بعد الدخول ----------------
else:
    user = st.session_state.user
    st.sidebar.markdown(f"### 👤 {user['name']}")
    st.sidebar.markdown(f"الصلاحية: **{user['role']}**")
    if st.sidebar.button("تسجيل الخروج"):
        st.session_state.user = None
        st.rerun()

    # ---------- لوحة الأدمن ----------
    if user['role'] == 'admin':
        tab1, tab2, tab3, tab4 = st.tabs([
            "➕ إضافة موظف", "💰 تقرير الرواتب", "📋 سجل الحضور", "📨 إدارة الطلبات"
        ])

        with tab1:
            st.subheader("إضافة موظف جديد")
            with st.form("add_emp_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                new_id = c1.text_input("رقم الموظف")
                new_name = c2.text_input("الاسم")
                new_role = c1.selectbox("الصلاحية", ["employee", "admin"])
                new_salary = c2.text_input("الراتب الأساسي ($)")
                new_start = c1.text_input("بداية الدوام (HH:MM)", value="08:00")
                new_end = c2.text_input("نهاية الدوام (HH:MM)", value="16:00")
                new_required = st.text_input("عدد ساعات العمل المطلوبة يومياً", value="8")
                add_submitted = st.form_submit_button("إضافة الموظف")

            if add_submitted:
                if not new_id or not new_name or not new_salary:
                    st.error("الرجاء تعبئة رقم الموظف والاسم والراتب على الأقل.")
                else:
                    ok, msg = add_employee(new_id, new_name, new_role, new_salary, new_start, new_end, new_required)
                    st.success(msg) if ok else st.error(msg)

        with tab2:
            st.subheader("تقرير الرواتب الكلي")
            rows, grand_total = get_company_payroll()
            if rows:
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                st.metric("إجمالي الرواتب المستحقة", f"${grand_total:.2f}")
            else:
                st.info("لا يوجد موظفون مسجّلون بعد.")

        with tab3:
            st.subheader("سجل الحضور والانصراف")
            att_rows = load_attendance()
            if att_rows:
                df = pd.DataFrame(att_rows)
                df = df.rename(columns={
                    "emp_id": "رقم الموظف", "date_time": "التاريخ والوقت",
                    "type": "الإجراء", "status": "الحالة", "overtime_hours": "ساعات إضافية"
                })
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("لا توجد سجلات حضور بعد.")

        with tab4:
            st.subheader("إدارة الطلبات (سلف وإجازات)")
            reqs = load_requests()
            if not reqs:
                st.info("لا توجد طلبات بعد.")
            else:
                df = pd.DataFrame(reqs).rename(columns={
                    "req_id": "رقم الطلب", "emp_id": "رقم الموظف",
                    "req_type": "النوع", "details": "التفاصيل", "status": "الحالة"
                })
                st.dataframe(df, use_container_width=True, hide_index=True)

                pending = [r for r in reqs if r.get('status') == 'Pending']
                if pending:
                    st.markdown("#### الرد على طلب معلّق")
                    options = {f"{r['req_id']} — موظف {r['emp_id']} — {r['req_type']} ({r['details']})": r['req_id'] for r in pending}
                    choice = st.selectbox("اختر الطلب", list(options.keys()))
                    c1, c2 = st.columns(2)
                    if c1.button("✅ قبول الطلب"):
                        update_request_status(options[choice], "Approved")
                        st.success("تم قبول الطلب.")
                        st.rerun()
                    if c2.button("❌ رفض الطلب"):
                        update_request_status(options[choice], "Rejected")
                        st.warning("تم رفض الطلب.")
                        st.rerun()
                else:
                    st.success("لا توجد طلبات معلّقة حالياً.")

    # ---------- لوحة الموظف ----------
    else:
        tab1, tab2, tab3, tab4 = st.tabs([
            "🕒 حضور وانصراف", "📨 تقديم طلب", "💵 راتبي", "📋 حالة طلباتي"
        ])

        with tab1:
            st.subheader("تسجيل الحضور والانصراف")
            c1, c2 = st.columns(2)
            if c1.button("✅ تسجيل حضور", use_container_width=True):
                st.success(record_attendance(user, "Check-In"))
            if c2.button("🚪 تسجيل انصراف", use_container_width=True):
                st.success(record_attendance(user, "Check-Out"))

        with tab2:
            st.subheader("تقديم طلب جديد")
            req_kind = st.radio("نوع الطلب", ["إجازة", "سلفة على الراتب"])
            if req_kind == "إجازة":
                details = st.text_area("سبب/عدد أيام الإجازة")
                req_type = "Leave"
            else:
                details = st.text_input("مبلغ السلفة ($)")
                req_type = "Advance"

            if st.button("إرسال الطلب"):
                if not details:
                    st.error("الرجاء تعبئة تفاصيل الطلب.")
                else:
                    st.success(submit_request(user['id'], req_type, details))

        with tab3:
            st.subheader("راتبي التقديري")
            base, advances, estimated = get_my_salary(user)
            c1, c2, c3 = st.columns(3)
            c1.metric("الراتب الأساسي", f"${base:.2f}")
            c2.metric("السلف المقبولة", f"-${advances:.2f}")
            c3.metric("الصافي المتوقع", f"${estimated:.2f}")

        with tab4:
            st.subheader("حالة طلباتي")
            my_reqs = [r for r in load_requests() if r.get('emp_id') == user['id']]
            if not my_reqs:
                st.info("لم تقدّم أي طلبات بعد.")
            else:
                for r in my_reqs:
                    status = r.get('status', 'Pending')
                    label = "إجازة" if r.get('req_type') == 'Leave' else "سلفة على الراتب"
                    if status == "Approved":
                        st.success(f"**{label}** — {r.get('details')} — ✅ تم القبول")
                    elif status == "Rejected":
                        st.error(f"**{label}** — {r.get('details')} — ❌ تم الرفض")
                    else:
                        st.warning(f"**{label}** — {r.get('details')} — ⏳ قيد المراجعة")
