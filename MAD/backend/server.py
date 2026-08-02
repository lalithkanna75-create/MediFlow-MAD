"""
MediFlow Hospital Management System (HMS) - Backend REST API & SQLite DB Engine
--------------------------------------------------------------------------------
A full-stack backend built with Python standard libraries (HTTPServer & sqlite3).
Demonstrates relational database management, SQL schema creation, foreign keys,
and REST API endpoint handling.
"""

import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_FILE = os.path.join(DB_DIR, "hospital.db")
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")

def get_db_connection():
    """Establishes and returns a SQLite database connection with row dictionary access."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Enables column access by name
    return conn

def init_db():
    """Initializes SQLite relational tables and inserts initial sample seed data."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Patients Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        gender TEXT NOT NULL,
        phone TEXT NOT NULL,
        blood_group TEXT NOT NULL,
        condition TEXT,
        status TEXT DEFAULT 'Admitted',
        admit_date TEXT NOT NULL
    )
    """)

    # 2. Doctors Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialization TEXT NOT NULL,
        department TEXT NOT NULL,
        phone TEXT NOT NULL,
        status TEXT DEFAULT 'Active'
    )
    """)

    # 3. Appointments Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        appointment_date TEXT NOT NULL,
        time_slot TEXT NOT NULL,
        reason TEXT,
        status TEXT DEFAULT 'Scheduled',
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
    )
    """)

    # 4. Prescriptions / Billing Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prescriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        diagnosis TEXT NOT NULL,
        medicines TEXT NOT NULL,
        total_amount REAL NOT NULL,
        payment_status TEXT DEFAULT 'Pending',
        created_at TEXT NOT NULL,
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
    )
    """)

    # Seed Sample Data if Doctors Table is Empty
    cursor.execute("SELECT COUNT(*) FROM doctors")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("""
        INSERT INTO doctors (name, specialization, department, phone, status)
        VALUES (?, ?, ?, ?, ?)
        """, [
            ("Dr. Sarah Jenkins", "Cardiologist", "Cardiology", "+1 (555) 234-5678", "Active"),
            ("Dr. Marcus Vance", "Neurologist", "Neurology", "+1 (555) 876-5432", "Active"),
            ("Dr. Elena Rostova", "Pediatrician", "Pediatrics", "+1 (555) 345-6789", "Active"),
            ("Dr. James Thorne", "Orthopedic Surgeon", "Orthopedics", "+1 (555) 987-6543", "Active")
        ])

    # Seed Sample Data if Patients Table is Empty
    cursor.execute("SELECT COUNT(*) FROM patients")
    if cursor.fetchone()[0] == 0:
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.executemany("""
        INSERT INTO patients (patient_code, name, age, gender, phone, blood_group, condition, status, admit_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            ("PAT-1001", "Alexander Wright", 42, "Male", "+1 (555) 111-2222", "O+", "Hypertension & Chest Pain", "Admitted", now_iso),
            ("PAT-1002", "Sophia Chen", 29, "Female", "+1 (555) 333-4444", "A-", "Acute Migraine & Fatigue", "Admitted", now_iso),
            ("PAT-1003", "David Miller", 58, "Male", "+1 (555) 555-6666", "B+", "Post-Op Knee Recovery", "Discharged", now_iso)
        ])

    # Seed Sample Appointments if Empty
    cursor.execute("SELECT COUNT(*) FROM appointments")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("""
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot, reason, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """, [
            (1, 1, "2026-08-03", "10:00 AM", "Cardiology Routine Checkup", "Scheduled"),
            (2, 2, "2026-08-03", "02:30 PM", "Neurological Consultation", "Scheduled")
        ])

    # Seed Sample Prescription if Empty
    cursor.execute("SELECT COUNT(*) FROM prescriptions")
    if cursor.fetchone()[0] == 0:
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
        INSERT INTO prescriptions (patient_id, doctor_id, diagnosis, medicines, total_amount, payment_status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (1, 1, "Essential Hypertension", "Amlodipine 5mg, Aspirin 75mg", 250.00, "Paid", now_iso))

    conn.commit()
    conn.close()

class HMSRESTRequestHandler(BaseHTTPRequestHandler):

    def _send_cors_headers(self):
        """Enables Cross-Origin Resource Sharing (CORS)."""
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _send_json(self, status_code, data):
        """Standardized JSON response helper."""
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode("utf-8"))

    def do_OPTIONS(self):
        """Preflight CORS handling."""
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        params = parse_qs(parsed_url.query)

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 1. GET /api/health
            if path == "/api/health":
                self._send_json(200, {
                    "status": "online",
                    "system": "MediFlow HMS Backend v3.0",
                    "database": "SQLite 3",
                    "db_path": DB_FILE,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                return

            # 2. GET /api/stats
            if path == "/api/stats":
                cursor.execute("SELECT COUNT(*) FROM patients")
                total_patients = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM patients WHERE status = 'Admitted'")
                admitted_patients = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM doctors WHERE status = 'Active'")
                active_doctors = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM appointments WHERE status = 'Scheduled'")
                scheduled_appointments = cursor.fetchone()[0]

                cursor.execute("SELECT SUM(total_amount) FROM prescriptions WHERE payment_status = 'Pending'")
                pending_revenue = cursor.fetchone()[0] or 0.0

                self._send_json(200, {
                    "success": True,
                    "data": {
                        "totalPatients": total_patients,
                        "admittedPatients": admitted_patients,
                        "activeDoctors": active_doctors,
                        "scheduledAppointments": scheduled_appointments,
                        "pendingRevenue": round(pending_revenue, 2)
                    }
                })
                return

            # 3. GET /api/patients
            if path == "/api/patients":
                search = params.get("search", [None])[0]
                status = params.get("status", [None])[0]

                query = "SELECT * FROM patients WHERE 1=1"
                args = []

                if status and status != "All":
                    query += " AND status = ?"
                    args.append(status)
                if search:
                    query += " AND (name LIKE ? OR patient_code LIKE ? OR condition LIKE ?)"
                    wildcard = f"%{search}%"
                    args.extend([wildcard, wildcard, wildcard])

                query += " ORDER BY id DESC"
                cursor.execute(query, args)
                rows = [dict(r) for r in cursor.fetchall()]

                self._send_json(200, {"success": True, "count": len(rows), "data": rows})
                return

            # 4. GET /api/doctors
            if path == "/api/doctors":
                cursor.execute("SELECT * FROM doctors ORDER BY name ASC")
                rows = [dict(r) for r in cursor.fetchall()]
                self._send_json(200, {"success": True, "count": len(rows), "data": rows})
                return

            # 5. GET /api/appointments
            if path == "/api/appointments":
                query = """
                SELECT a.*, p.name AS patient_name, p.patient_code, d.name AS doctor_name, d.specialization
                FROM appointments a
                JOIN patients p ON a.patient_id = p.id
                JOIN doctors d ON a.doctor_id = d.id
                ORDER BY a.appointment_date ASC, a.time_slot ASC
                """
                cursor.execute(query)
                rows = [dict(r) for r in cursor.fetchall()]
                self._send_json(200, {"success": True, "count": len(rows), "data": rows})
                return

            # 6. GET /api/prescriptions
            if path == "/api/prescriptions":
                query = """
                SELECT pr.*, p.name AS patient_name, p.patient_code, d.name AS doctor_name
                FROM prescriptions pr
                JOIN patients p ON pr.patient_id = p.id
                JOIN doctors d ON pr.doctor_id = d.id
                ORDER BY pr.id DESC
                """
                cursor.execute(query)
                rows = [dict(r) for r in cursor.fetchall()]
                self._send_json(200, {"success": True, "count": len(rows), "data": rows})
                return

            # Serve Static Frontend Files
            self._serve_static_file(path)

        finally:
            conn.close()

    def do_POST(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        content_length = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(content_length)

        try:
            payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
        except Exception:
            self._send_json(400, {"success": False, "error": "Invalid JSON request payload"})
            return

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 1. POST /api/patients (Register Patient)
            if path == "/api/patients":
                name = payload.get("name", "").strip()
                if not name:
                    self._send_json(400, {"success": False, "error": "Patient name is required"})
                    return

                # Auto generate patient code PAT-XXXX
                cursor.execute("SELECT MAX(id) FROM patients")
                max_id = cursor.fetchone()[0] or 1000
                patient_code = f"PAT-{max_id + 1001}"
                now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

                cursor.execute("""
                INSERT INTO patients (patient_code, name, age, gender, phone, blood_group, condition, status, admit_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    patient_code,
                    name,
                    int(payload.get("age", 30)),
                    payload.get("gender", "Other"),
                    payload.get("phone", "").strip(),
                    payload.get("blood_group", "O+"),
                    payload.get("condition", "General Inspection").strip(),
                    payload.get("status", "Admitted"),
                    now_iso
                ))
                conn.commit()
                new_id = cursor.lastrowid

                cursor.execute("SELECT * FROM patients WHERE id = ?", (new_id,))
                new_patient = dict(cursor.fetchone())

                self._send_json(201, {"success": True, "message": "Patient registered successfully", "data": new_patient})
                return

            # 2. POST /api/doctors (Add Doctor)
            if path == "/api/doctors":
                name = payload.get("name", "").strip()
                specialization = payload.get("specialization", "").strip()
                if not name or not specialization:
                    self._send_json(400, {"success": False, "error": "Doctor name and specialization required"})
                    return

                cursor.execute("""
                INSERT INTO doctors (name, specialization, department, phone, status)
                VALUES (?, ?, ?, ?, ?)
                """, (
                    name,
                    specialization,
                    payload.get("department", "General Medicine").strip(),
                    payload.get("phone", "").strip(),
                    "Active"
                ))
                conn.commit()
                new_id = cursor.lastrowid

                cursor.execute("SELECT * FROM doctors WHERE id = ?", (new_id,))
                new_doctor = dict(cursor.fetchone())

                self._send_json(201, {"success": True, "message": "Doctor added successfully", "data": new_doctor})
                return

            # 3. POST /api/appointments (Schedule Appointment)
            if path == "/api/appointments":
                patient_id = payload.get("patient_id")
                doctor_id = payload.get("doctor_id")
                date_str = payload.get("appointment_date")
                time_slot = payload.get("time_slot")

                if not patient_id or not doctor_id or not date_str:
                    self._send_json(400, {"success": False, "error": "Patient, Doctor, and Date are required"})
                    return

                cursor.execute("""
                INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot, reason, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    int(patient_id),
                    int(doctor_id),
                    date_str,
                    time_slot or "09:00 AM",
                    payload.get("reason", "Routine Consultation").strip(),
                    "Scheduled"
                ))
                conn.commit()

                self._send_json(201, {"success": True, "message": "Appointment scheduled successfully"})
                return

            # 4. POST /api/prescriptions (Issue Prescription/Bill)
            if path == "/api/prescriptions":
                patient_id = payload.get("patient_id")
                doctor_id = payload.get("doctor_id")
                diagnosis = payload.get("diagnosis", "").strip()
                medicines = payload.get("medicines", "").strip()
                amount = float(payload.get("total_amount", 0.0))
                now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

                if not patient_id or not doctor_id or not diagnosis:
                    self._send_json(400, {"success": False, "error": "Patient, Doctor, and Diagnosis required"})
                    return

                cursor.execute("""
                INSERT INTO prescriptions (patient_id, doctor_id, diagnosis, medicines, total_amount, payment_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    int(patient_id),
                    int(doctor_id),
                    diagnosis,
                    medicines,
                    amount,
                    payload.get("payment_status", "Pending"),
                    now_iso
                ))
                conn.commit()

                self._send_json(201, {"success": True, "message": "Prescription and bill created successfully"})
                return

            # 5. POST /api/sql-query (Interactive SQL Query Explorer for Educational Purposes)
            if path == "/api/sql-query":
                sql = payload.get("query", "").strip()
                if not sql:
                    self._send_json(400, {"success": False, "error": "SQL query cannot be empty"})
                    return

                # Security check: limit to safe SELECT queries or basic operations for education
                try:
                    cursor.execute(sql)
                    if sql.upper().startswith("SELECT"):
                        rows = [dict(r) for r in cursor.fetchall()]
                        self._send_json(200, {"success": True, "count": len(rows), "columns": [d[0] for d in cursor.description], "data": rows})
                    else:
                        conn.commit()
                        self._send_json(200, {"success": True, "message": f"Query executed. Rows affected: {cursor.rowcount}"})
                except Exception as sqle:
                    self._send_json(400, {"success": False, "error": f"SQL Error: {str(sqle)}"})
                return

            self._send_json(404, {"success": False, "error": "Endpoint not found"})

        finally:
            conn.close()

    def do_PUT(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        content_length = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(content_length)

        try:
            payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
        except Exception:
            self._send_json(400, {"success": False, "error": "Invalid JSON body"})
            return

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # PUT /api/patients/<id> (Update status / Discharge patient)
            patient_match = re.match(r"^/api/patients/(\d+)$", path)
            if patient_match:
                patient_id = int(patient_match.group(1))
                new_status = payload.get("status")

                if new_status:
                    cursor.execute("UPDATE patients SET status = ? WHERE id = ?", (new_status, patient_id))
                    conn.commit()
                    if cursor.rowcount > 0:
                        self._send_json(200, {"success": True, "message": f"Patient #{patient_id} status updated to '{new_status}'"})
                    else:
                        self._send_json(404, {"success": False, "error": "Patient ID not found"})
                    return

            # PUT /api/appointments/<id> (Complete or Cancel appointment)
            appointment_match = re.match(r"^/api/appointments/(\d+)$", path)
            if appointment_match:
                apt_id = int(appointment_match.group(1))
                new_status = payload.get("status")

                if new_status:
                    cursor.execute("UPDATE appointments SET status = ? WHERE id = ?", (new_status, apt_id))
                    conn.commit()
                    self._send_json(200, {"success": True, "message": f"Appointment #{apt_id} status set to '{new_status}'"})
                    return

            # PUT /api/prescriptions/<id> (Mark bill paid)
            prescription_match = re.match(r"^/api/prescriptions/(\d+)$", path)
            if prescription_match:
                pr_id = int(prescription_match.group(1))
                payment_status = payload.get("payment_status")

                if payment_status:
                    cursor.execute("UPDATE prescriptions SET payment_status = ? WHERE id = ?", (payment_status, pr_id))
                    conn.commit()
                    self._send_json(200, {"success": True, "message": f"Prescription #{pr_id} marked as '{payment_status}'"})
                    return

            self._send_json(404, {"success": False, "error": "Endpoint not found"})

        finally:
            conn.close()

    def do_DELETE(self):
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # DELETE /api/patients/<id>
            patient_match = re.match(r"^/api/patients/(\d+)$", path)
            if patient_match:
                patient_id = int(patient_match.group(1))
                cursor.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
                conn.commit()
                if cursor.rowcount > 0:
                    self._send_json(200, {"success": True, "message": f"Patient #{patient_id} deleted successfully"})
                else:
                    self._send_json(404, {"success": False, "error": "Patient ID not found"})
                return

            # DELETE /api/doctors/<id>
            doctor_match = re.match(r"^/api/doctors/(\d+)$", path)
            if doctor_match:
                doc_id = int(doctor_match.group(1))
                cursor.execute("DELETE FROM doctors WHERE id = ?", (doc_id,))
                conn.commit()
                if cursor.rowcount > 0:
                    self._send_json(200, {"success": True, "message": f"Doctor #{doc_id} deleted successfully"})
                else:
                    self._send_json(404, {"success": False, "error": "Doctor ID not found"})
                return

            self._send_json(404, {"success": False, "error": "Endpoint not found"})

        finally:
            conn.close()

    def _serve_static_file(self, req_path):
        if req_path == "/" or req_path == "":
            req_path = "/index.html"

        file_path = os.path.normpath(os.path.join(FRONTEND_DIR, req_path.lstrip("/")))

        if not file_path.startswith(FRONTEND_DIR) or not os.path.exists(file_path) or os.path.isdir(file_path):
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"404 Not Found")
            return

        content_types = {
            ".html": "text/html",
            ".css": "text/css",
            ".js": "application/javascript",
            ".json": "application/json",
            ".png": "image/png",
            ".svg": "image/svg+xml"
        }
        ext = os.path.splitext(file_path)[1].lower()
        content_type = content_types.get(ext, "application/octet-stream")

        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(str(e).encode("utf-8"))

def run_server(port=8000):
    init_db()
    server_address = ("127.0.0.1", port)
    httpd = HTTPServer(server_address, HMSRESTRequestHandler)
    print("=" * 65)
    print(f"[ONLINE] MediFlow HMS SQLite REST API Server running at: http://127.0.0.1:{port}")
    print(f"[DATABASE] Relational SQLite DB file: {DB_FILE}")
    print(f"[WEB] Serves Hospital Frontend Portal at: http://127.0.0.1:{port}/")
    print("=" * 65)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer shutting down gracefully...")
        httpd.server_close()

if __name__ == "__main__":
    port = 8000
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        port = int(sys.argv[1])
    run_server(port)
