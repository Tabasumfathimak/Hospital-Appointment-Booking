from database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash


# ── helpers ────────────────────────────────────────────────────────────────

def _row_to_tuple(row):
    """Convert sqlite3.Row to plain tuple (keeps compatibility with app.py)."""
    return tuple(row) if row else None


# ── Patient ─────────────────────────────────────────────────────────────────

class Patient:

    @staticmethod
    def register(name: str, email: str, password: str, phone: str) -> tuple[bool, str]:
        """Returns (success, message)."""
        if not all([name.strip(), email.strip(), password, phone.strip()]):
            return False, "All fields are required."
        if "@" not in email:
            return False, "Enter a valid email address."
        if len(password) < 6:
            return False, "Password must be at least 6 characters."
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO patients (name, email, password, phone) VALUES (?, ?, ?, ?)",
                    (name.strip(), email.strip().lower(),
                     generate_password_hash(password), phone.strip()),
                )
            return True, "Registered successfully."
        except Exception as e:
            if "UNIQUE" in str(e):
                return False, "An account with that email already exists."
            return False, "Registration failed. Please try again."

    @staticmethod
    def login(email: str, password: str):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM patients WHERE email = ?", (email.strip().lower(),)
            ).fetchone()
        if row and check_password_hash(row["password"], password):
            return _row_to_tuple(row)
        return None


# ── Doctor ──────────────────────────────────────────────────────────────────

class Doctor:

    @staticmethod
    def register(name, specialization, email, password, days, time) -> tuple[bool, str]:
        if not all([name.strip(), specialization.strip(), email.strip(), password]):
            return False, "All fields are required."
        try:
            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO doctors
                       (name, specialization, email, password, available_days, available_time)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (name.strip(), specialization.strip(),
                     email.strip().lower(), generate_password_hash(password),
                     days.strip(), time.strip()),
                )
            return True, "Doctor added successfully."
        except Exception as e:
            if "UNIQUE" in str(e):
                return False, "A doctor with that email already exists."
            return False, "Failed to add doctor."

    @staticmethod
    def login(email: str, password: str):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM doctors WHERE email = ?", (email.strip().lower(),)
            ).fetchone()
        if row and check_password_hash(row["password"], password):
            return _row_to_tuple(row)
        return None

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM doctors ORDER BY name").fetchall()
        return [_row_to_tuple(r) for r in rows]

    @staticmethod
    def get_by_id(doctor_id: int):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM doctors WHERE id = ?", (doctor_id,)
            ).fetchone()
        return _row_to_tuple(row)


# ── Admin ────────────────────────────────────────────────────────────────────

class Admin:

    @staticmethod
    def login(email: str, password: str):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM admin WHERE email = ?", (email.strip().lower(),)
            ).fetchone()
        if row and check_password_hash(row["password"], password):
            return _row_to_tuple(row)
        return None


# ── Appointment ──────────────────────────────────────────────────────────────

class Appointment:

    @staticmethod
    def book(patient_id: int, doctor_id: int, date: str, time: str,
             reason: str = "") -> tuple[bool, str]:
        with get_connection() as conn:
            clash = conn.execute(
                """SELECT id FROM appointments
                   WHERE doctor_id=? AND date=? AND time=? AND status='Booked'""",
                (doctor_id, date, time),
            ).fetchone()
            if clash:
                return False, "That slot is already booked. Please choose another."
            # Also prevent the same patient double-booking the same slot
            patient_clash = conn.execute(
                """SELECT id FROM appointments
                   WHERE patient_id=? AND date=? AND time=? AND status='Booked'""",
                (patient_id, date, time),
            ).fetchone()
            if patient_clash:
                return False, "You already have an appointment at that time."
            conn.execute(
                """INSERT INTO appointments
                   (patient_id, doctor_id, date, time, status, reason)
                   VALUES (?, ?, ?, ?, 'Booked', ?)""",
                (patient_id, doctor_id, date, time, reason.strip()),
            )
        return True, "Appointment booked successfully."

    @staticmethod
    def get_by_patient(patient_id: int) -> list[dict]:
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT a.id, d.name AS doctor_name, d.specialization,
                          a.date, a.time, a.status, a.reason, a.created_at
                   FROM appointments a
                   JOIN doctors d ON d.id = a.doctor_id
                   WHERE a.patient_id = ?
                   ORDER BY a.date DESC, a.time DESC""",
                (patient_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_doctor(doctor_id: int) -> list[dict]:
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT a.id, p.name AS patient_name, p.phone,
                          a.date, a.time, a.status, a.reason
                   FROM appointments a
                   JOIN patients p ON p.id = a.patient_id
                   WHERE a.doctor_id = ?
                   ORDER BY a.date ASC, a.time ASC""",
                (doctor_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def cancel(appointment_id: int) -> None:
        with get_connection() as conn:
            conn.execute(
                "UPDATE appointments SET status='Cancelled' WHERE id=?",
                (appointment_id,),
            )

    @staticmethod
    def get_all_with_names() -> list[dict]:
        """Used by admin analytics."""
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT a.id, p.name AS patient_name, d.name AS doctor_name,
                          d.specialization, a.date, a.time, a.status
                   FROM appointments a
                   JOIN patients p ON p.id = a.patient_id
                   JOIN doctors  d ON d.id = a.doctor_id
                   ORDER BY a.date DESC""",
            ).fetchall()
        return [dict(r) for r in rows]
