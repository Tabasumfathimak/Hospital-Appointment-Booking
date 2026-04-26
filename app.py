import streamlit as st
import datetime
import pandas as pd
import matplotlib.pyplot as plt

from database import create_tables, connect
from models import Patient, Doctor, Admin, Appointment

# ── page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Hospital Appointments",
    page_icon="🏥",
    layout="centered",
)

create_tables()

# ── helpers ────────────────────────────────────────────────────────────────

def logout(role_key: str):
    st.session_state.pop(role_key, None)
    st.rerun()


def status_badge(status: str) -> str:
    colours = {"Booked": "🟢", "Cancelled": "🔴", "Completed": "🔵"}
    return f"{colours.get(status, '⚪')} {status}"


# ── sidebar ────────────────────────────────────────────────────────────────
st.title("🏥 Doctor Appointment System")

# Auto-detect active session and lock sidebar to that role
active_role = None
if "patient" in st.session_state:
    active_role = "Patient Login"
elif "doctor" in st.session_state:
    active_role = "Doctor Login"
elif "admin" in st.session_state:
    active_role = "Admin Login"

role = st.sidebar.selectbox(
    "Select Role",
    ["Register Patient", "Patient Login", "Doctor Login", "Admin Login"],
    index=["Register Patient", "Patient Login", "Doctor Login", "Admin Login"].index(active_role)
    if active_role else 0,
    disabled=active_role is not None,
)


# ── Register Patient ───────────────────────────────────────────────────────
if role == "Register Patient":
    st.subheader("Create an account")
    with st.form("register_form"):
        name     = st.text_input("Full Name")
        email    = st.text_input("Email")
        password = st.text_input("Password", type="password")
        confirm  = st.text_input("Confirm Password", type="password")
        phone    = st.text_input("Phone")
        submitted = st.form_submit_button("Register")

    if submitted:
        if password != confirm:
            st.error("Passwords do not match.")
        else:
            ok, msg = Patient.register(name, email, password, phone)
            if ok:
                st.success(msg + " You can now log in.")
            else:
                st.error(msg)


# ── Patient Login ──────────────────────────────────────────────────────────
elif role == "Patient Login":
    if "patient" not in st.session_state:
        st.subheader("Patient Login")
        with st.form("patient_login"):
            email    = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")

        if submitted:
            user = Patient.login(email, password)
            if user:
                st.session_state["patient"] = user
                st.rerun()
            else:
                st.error("Invalid email or password.")

    if "patient" in st.session_state:
        user = st.session_state["patient"]
        col1, col2 = st.columns([3, 1])
        col1.subheader(f"Welcome, {user[1]} 👋")
        if col2.button("Logout"):
            logout("patient")

        # ── Book Appointment ──────────────────────────────────────────────
        with st.expander("📅 Book a New Appointment", expanded=True):
            doctors = Doctor.get_all()
            if not doctors:
                st.info("No doctors are registered yet. Please check back later.")
            else:
                doctor_dict = {f"Dr. {d[1]} — {d[2]}": d[0] for d in doctors}
                with st.form("book_form"):
                    selected = st.selectbox("Select Doctor", list(doctor_dict.keys()))
                    date     = st.date_input("Date", min_value=datetime.date.today())
                    time     = st.selectbox(
                        "Time Slot",
                        ["09:00 AM", "10:00 AM", "11:00 AM",
                         "02:00 PM", "03:00 PM", "04:00 PM"],
                    )
                    reason   = st.text_area("Reason for Visit (optional)", max_chars=200)
                    book_btn = st.form_submit_button("Book Appointment")

                if book_btn:
                    ok, msg = Appointment.book(
                        user[0], doctor_dict[selected], str(date), time, reason
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        # ── My Appointments ───────────────────────────────────────────────
        st.subheader("My Appointments")
        appts = Appointment.get_by_patient(user[0])

        if not appts:
            st.info("You have no appointments yet.")
        else:
            for appt in appts:
                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        st.markdown(
                            f"**Dr. {appt['doctor_name']}** · {appt['specialization']}"
                        )
                        st.caption(
                            f"📆 {appt['date']}  🕐 {appt['time']}  "
                            f"  {status_badge(appt['status'])}"
                        )
                        if appt.get("reason"):
                            st.caption(f"📝 {appt['reason']}")
                    with c2:
                        if appt["status"] == "Booked":
                            if st.button("Cancel", key=f"cancel_{appt['id']}"):
                                Appointment.cancel(appt["id"])
                                st.success("Appointment cancelled.")
                                st.rerun()


# ── Doctor Login ───────────────────────────────────────────────────────────
elif role == "Doctor Login":
    if "doctor" not in st.session_state:
        st.subheader("Doctor Login")
        with st.form("doctor_login"):
            email    = st.text_input("Doctor Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")

        if submitted:
            doctor = Doctor.login(email, password)
            if doctor:
                st.session_state["doctor"] = doctor
                st.rerun()
            else:
                st.error("Invalid email or password.")

    if "doctor" in st.session_state:
        doctor = st.session_state["doctor"]
        col1, col2 = st.columns([3, 1])
        col1.subheader(f"Dr. {doctor[1]} — {doctor[2]}")
        if col2.button("Logout"):
            logout("doctor")

        st.caption(
            f"🗓 Available: {doctor[5] or 'N/A'}  |  "
            f"🕐 {doctor[6] or 'N/A'}"
        )

        appts = Appointment.get_by_doctor(doctor[0])
        st.subheader(f"Appointments ({len(appts)})")

        if not appts:
            st.info("No appointments scheduled.")
        else:
            # Summary metrics
            booked    = sum(1 for a in appts if a["status"] == "Booked")
            cancelled = sum(1 for a in appts if a["status"] == "Cancelled")
            m1, m2, m3 = st.columns(3)
            m1.metric("Total", len(appts))
            m2.metric("Booked", booked)
            m3.metric("Cancelled", cancelled)

            # Filter
            filt = st.radio("Show", ["All", "Booked", "Cancelled"],
                            horizontal=True)
            filtered = [a for a in appts if filt == "All" or a["status"] == filt]

            for appt in filtered:
                with st.container(border=True):
                    st.markdown(
                        f"**{appt['patient_name']}**  ·  📞 {appt['phone'] or 'N/A'}"
                    )
                    st.caption(
                        f"📆 {appt['date']}  🕐 {appt['time']}  "
                        f"  {status_badge(appt['status'])}"
                    )
                    if appt.get("reason"):
                        st.caption(f"📝 {appt['reason']}")


# ── Admin Login ────────────────────────────────────────────────────────────
elif role == "Admin Login":
    if "admin" not in st.session_state:
        st.subheader("Admin Login")
        with st.form("admin_login"):
            email    = st.text_input("Admin Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")

        if submitted:
            admin = Admin.login(email, password)
            if admin:
                st.session_state["admin"] = admin
                st.rerun()
            else:
                st.error("Invalid credentials.")

    if "admin" in st.session_state:
        col1, col2 = st.columns([3, 1])
        col1.subheader("Admin Dashboard")
        if col2.button("Logout"):
            logout("admin")

        tab_doctors, tab_analytics, tab_all = st.tabs(
            ["👨‍⚕️ Manage Doctors", "📊 Analytics", "📋 All Appointments"]
        )

        # ── Doctors tab ───────────────────────────────────────────────────
        with tab_doctors:
            st.subheader("Add New Doctor")
            with st.form("add_doctor"):
                name  = st.text_input("Full Name")
                spec  = st.text_input("Specialization")
                email = st.text_input("Email")
                dpwd  = st.text_input("Password", type="password")
                days  = st.text_input("Available Days  (e.g. Mon–Fri)")
                time  = st.text_input("Available Hours (e.g. 9 AM–5 PM)")
                add   = st.form_submit_button("Add Doctor")

            if add:
                ok, msg = Doctor.register(name, spec, email, dpwd, days, time)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

            st.subheader("Registered Doctors")
            doctors = Doctor.get_all()
            if doctors:
                df_doc = pd.DataFrame(
                    doctors,
                    columns=["ID", "Name", "Specialization", "Email",
                             "Password", "Days", "Time"],
                )
                st.dataframe(
                    df_doc[["ID", "Name", "Specialization", "Email", "Days", "Time"]],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No doctors registered yet.")

        # ── Analytics tab ─────────────────────────────────────────────────
        with tab_analytics:
            all_appts = Appointment.get_all_with_names()
            if not all_appts:
                st.info("No appointment data yet.")
            else:
                df = pd.DataFrame(all_appts)

                m1, m2, m3 = st.columns(3)
                m1.metric("Total Appointments", len(df))
                m2.metric("Booked",    int((df["status"] == "Booked").sum()))
                m3.metric("Cancelled", int((df["status"] == "Cancelled").sum()))

                st.markdown("#### Appointments per Doctor")
                doc_counts = (
                    df.groupby("doctor_name")["id"]
                    .count()
                    .sort_values(ascending=False)
                    .reset_index()
                    .rename(columns={"id": "total", "doctor_name": "Doctor"})
                )
                fig, ax = plt.subplots(figsize=(7, 3))
                ax.bar(doc_counts["Doctor"], doc_counts["total"],
                       color="#4C72B0", edgecolor="none")
                ax.set_ylabel("Appointments")
                ax.set_xlabel("")
                ax.tick_params(axis="x", rotation=20)
                ax.spines[["top", "right"]].set_visible(False)
                fig.tight_layout()
                st.pyplot(fig)

        # ── All Appointments tab ──────────────────────────────────────────
        with tab_all:
            all_appts = Appointment.get_all_with_names()
            if not all_appts:
                st.info("No appointments yet.")
            else:
                df = pd.DataFrame(all_appts)
                # Filters
                col_s, col_d = st.columns(2)
                status_filter = col_s.selectbox(
                    "Status", ["All"] + df["status"].unique().tolist()
                )
                doctor_filter = col_d.selectbox(
                    "Doctor", ["All"] + sorted(df["doctor_name"].unique().tolist())
                )
                if status_filter != "All":
                    df = df[df["status"] == status_filter]
                if doctor_filter != "All":
                    df = df[df["doctor_name"] == doctor_filter]

                st.dataframe(
                    df[["id", "patient_name", "doctor_name",
                        "specialization", "date", "time", "status"]],
                    use_container_width=True,
                    hide_index=True,
                )
