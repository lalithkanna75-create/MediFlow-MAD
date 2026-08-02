# 🎓 Full-Stack Architecture, REST APIs & Relational Database Masterclass

Welcome! This comprehensive guide explains **modern web application architecture**, how **frontends and backends communicate**, how **REST APIs** work, and how **relational databases (SQL)** store and process data.

---

## 📑 Table of Contents
1. [Universal 3-Tier Web Architecture](#1-universal-3-tier-web-architecture)
2. [How Frontend and Backend Connect](#2-how-frontend-and-backend-connect)
3. [Structure & File Breakdown of MediFlow HMS](#3-structure--file-breakdown-of-mediflow-hms)
4. [What is a Relational Database (RDBMS)?](#4-what-is-a-relational-database-rdbms)
5. [Database Schema Design for MediFlow HMS](#5-database-schema-design-for-mediflow-hms)
6. [Essential SQL Commands Reference](#6-essential-sql-commands-reference)
7. [How Python Connects to SQLite (`sqlite3`)](#7-how-python-connects-to-sqlite-sqlite3)
8. [Connecting Database to REST API Endpoints](#8-connecting-database-to-rest-api-endpoints)
9. [Understanding Foreign Keys & SQL JOINs](#9-understanding-foreign-keys--sql-joins)
10. [Industry Standard Tech Stacks](#10-industry-standard-tech-stacks)
11. [Hands-On Beginner Exercises](#11-hands-on-beginner-exercises)

---

## 1. Universal 3-Tier Web Architecture

Whether you build an application using **Python + SQLite**, **Node.js + React + MongoDB**, or **Java + Angular + PostgreSQL**, every full-stack project follows this exact 3-tier division:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        1. FRONTEND (Client Layer)                      │
│   • What the user sees in the browser (HTML, CSS, JavaScript / React)  │
│   • Captures user inputs (Forms, Clicks, Buttons)                      │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │  HTTP Request (JSON data)
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        2. BACKEND (Server Layer)                       │
│   • Application server running business logic (Python, Node.js, Java)  │
│   • Receives requests, checks validation/security, runs SQL queries   │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │  SQL Queries (SELECT, INSERT, UPDATE)
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       3. DATABASE (Storage Layer)                      │
│   • Persistent database on disk (SQLite, PostgreSQL, MySQL, MongoDB)   │
│   • Saves records permanently so data isn't lost on restart           │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. How Frontend and Backend Connect

The connection between Frontend and Backend relies on 4 core concepts:

### A. HTTP Protocol (HyperText Transfer Protocol)
The universal communication language of the web. The frontend sends HTTP requests to the backend using standard verbs:
* **`GET`**: Retrieve data from server (e.g. Fetch patient list)
* **`POST`**: Submit new data to server (e.g. Register a new patient)
* **`PUT`**: Update existing record on server (e.g. Discharge patient)
* **`DELETE`**: Remove record from server (e.g. Delete patient)

### B. REST API Endpoints (Digital Addresses)
The backend server exposes specific URLs called **Endpoints** that listen for incoming requests:
* `GET http://127.0.0.1:8000/api/patients`
* `POST http://127.0.0.1:8000/api/patients`
* `DELETE http://127.0.0.1:8000/api/patients/4`

### C. JSON (JavaScript Object Notation)
The lightweight data format exchanged over HTTP:
```json
{
  "id": 4,
  "patient_code": "PAT-1004",
  "name": "Eleanor Vance",
  "age": 34,
  "condition": "Acute Asthma",
  "status": "Admitted"
}
```

### D. Asynchronous Frontend `fetch()` Calls
Modern web pages do not reload when you click buttons. Instead, JavaScript sends requests behind the scenes:

```javascript
// Example from frontend/app.js
async function registerPatient(patientData) {
  const response = await fetch('http://127.0.0.1:8000/api/patients', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patientData) // Convert object to JSON string
  });
  
  const result = await response.json();
  console.log(result.message); // "Patient registered successfully"
}
```

---

## 3. Structure & File Breakdown of MediFlow HMS

Here is how each file in your project fits into the 3-tier architecture:

```
MAD/
├── 📂 frontend/                  <-- TIER 1: FRONTEND (CLIENT)
│   ├── index.html               • Structure: Navigation Tabs, Tables, Modals
│   ├── styles.css               • Presentation: Healthcare Glassmorphism & Layout
│   └── app.js                   • Behavior: Event listeners & fetch() API client
│
├── 📂 backend/                   <-- TIER 2: BACKEND (SERVER)
│   ├── server.py                • Server Engine: Handles HTTP GET/POST/PUT/DELETE,
│   │                              runs SQL queries, returns JSON responses
│   │
│   └── 📂 database/             <-- TIER 3: DATABASE (PERSISTENCE)
│       └── hospital.db          • Relational SQLite database storing patients,
│                                  doctors, appointments, and prescriptions tables
│
├── LEARNING_GUIDE.md            <-- Full-Stack Architecture Masterclass
└── README.md                    <-- Project Quick Start Instructions
```

---

## 4. What is a Relational Database (RDBMS)?

A **Relational Database** organizes data into structured **tables** consisting of **rows** (records) and **columns** (attributes). 

Relational databases enforce data types, unique identifiers (**Primary Keys**), and relationships between tables (**Foreign Keys**).

```
+-------------------+            +---------------------+            +--------------------+
|  patients Table   |            | appointments Table  |            |   doctors Table    |
+-------------------+            +---------------------+            +--------------------+
| id (PK)           | <--------+ | id (PK)             | +--------> | id (PK)            |
| name              |          | | patient_id (FK)-----+            | name               |
| age               |          | | doctor_id (FK)-----------------> | specialization     |
| condition         |          | | appointment_date  |            | department         |
+-------------------+            +---------------------+            +--------------------+
```

### Why SQLite?
* **Zero Configuration**: SQLite stores the entire database inside a single file (`backend/database/hospital.db`).
* **Built into Python**: Comes standard via `import sqlite3`.
* **Standard SQL**: Uses industry standard SQL syntax.

---

## 5. Database Schema Design for MediFlow HMS

Here is the exact SQL code executed by `backend/server.py` to create the database schema:

```sql
-- 1. Patients Table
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
);

-- 2. Doctors Table
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    department TEXT NOT NULL,
    phone TEXT NOT NULL,
    status TEXT DEFAULT 'Active'
);

-- 3. Appointments Table (Relates Patients to Doctors)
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
);

-- 4. Prescriptions Table
CREATE TABLE IF NOT EXISTS prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NOT NULL,
    diagnosis TEXT NOT NULL,
    medicines TEXT NOT NULL,
    total_amount REAL NOT NULL,
    payment_status TEXT DEFAULT 'Pending',
    created_at TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id)
);
```

---

## 6. Essential SQL Commands Reference

| Operation | SQL Command Example | Purpose |
| :--- | :--- | :--- |
| **CREATE TABLE** | `CREATE TABLE doctors (id INT PRIMARY KEY, name TEXT);` | Define table structure |
| **INSERT** | `INSERT INTO patients (name, age) VALUES ('Eleanor', 34);` | Add new record |
| **SELECT** | `SELECT * FROM patients WHERE status = 'Admitted';` | Query/read records |
| **UPDATE** | `UPDATE patients SET status = 'Discharged' WHERE id = 1;` | Modify record |
| **DELETE** | `DELETE FROM doctors WHERE id = 5;` | Remove record |
| **JOIN** | `SELECT p.name, d.name FROM appointments a JOIN patients p ON a.patient_id = p.id JOIN doctors d ON a.doctor_id = d.id;` | Combine data from multiple tables |

---

## 7. How Python Connects to SQLite (`sqlite3`)

Here is how Python opens a connection and runs parameterized SQL queries:

```python
import sqlite3

# Connect to database file
conn = sqlite3.connect("backend/database/hospital.db")
conn.row_factory = sqlite3.Row  # Returns dict-like rows

cursor = conn.cursor()

# Parameterized Query using ? placeholders for security
cursor.execute(
    "INSERT INTO patients (patient_code, name, age) VALUES (?, ?, ?)",
    ("PAT-1004", "Eleanor Vance", 34)
)

# Commit changes to disk
conn.commit()
conn.close()
```

---

## 8. Connecting Database to REST API Endpoints

When your browser sends a request (e.g. `GET /api/patients`), the backend handler queries the database and transforms rows into JSON:

```
[ Browser JS: fetch('/api/patients') ]
                 │
                 ▼
[ Python HTTP Handler: do_GET() ]
   - Executes SQL: `SELECT * FROM patients`
   - Converts rows to array of JSON objects
                 │
                 ▼
[ HTTP Response: 200 OK + JSON ]
   - Returns `{ "success": true, "data": [ { "id": 1, "name": "Alexander Wright" }, ... ] }`
```

---

## 9. Understanding Foreign Keys & SQL JOINs

In MediFlow HMS, the `appointments` table stores `patient_id` and `doctor_id` numbers rather than repeating names.

To fetch patient names and doctor names together in one query, we use an **INNER JOIN**:

```sql
SELECT 
    a.id AS appointment_id,
    p.name AS patient_name,
    p.patient_code,
    d.name AS doctor_name,
    d.specialization,
    a.appointment_date,
    a.time_slot
FROM appointments a
JOIN patients p ON a.patient_id = p.id
JOIN doctors d ON a.doctor_id = d.id;
```

---

## 10. Industry Standard Tech Stacks

You can swap out tools, but the 3-tier architecture remains identical:

| Stack Name | Frontend Tier | Backend Tier | Database Tier |
| :--- | :--- | :--- | :--- |
| **Python / SQLite (Our App)** | HTML/CSS/JS | Python HTTP Server | SQLite 3 |
| **MERN Stack** | React.js | Node.js + Express | MongoDB |
| **Python Django / PostgreSQL** | Vue.js / React | Python Django / FastAPI | PostgreSQL |
| **Java Enterprise** | Angular | Java Spring Boot | MySQL / Oracle |

---

## 11. Hands-On Beginner Exercises

Try executing these queries inside the **SQL Explorer** tab of the web app:

### 🎯 Challenge 1: Find All Admitted Patients
```sql
SELECT name, age, blood_group, condition 
FROM patients 
WHERE status = 'Admitted';
```

### 🎯 Challenge 2: Total Unpaid Bills
```sql
SELECT SUM(total_amount) AS total_unpaid 
FROM prescriptions 
WHERE payment_status = 'Pending';
```

### 🎯 Challenge 3: List Cardiology Doctors
```sql
SELECT name, specialization, phone 
FROM doctors 
WHERE department = 'Cardiology';
```

---

🎉 **Congratulations!** You now understand full-stack architecture, REST APIs, and relational databases!
