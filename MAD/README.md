# 🏥 MediFlow HMS - Hospital Management System with SQLite Database

A modern, full-stack **Hospital Management System (HMS)** featuring a real relational **SQLite 3 database (`hospital.db`)**, Python REST API backend, clean medical glassmorphism portal frontend, and interactive **SQL Explorer**.

---

## 📁 Repository Layout

```
MAD/
├── README.md                      <-- Project Setup & Overview
├── LEARNING_GUIDE.md              <-- Full-Stack SQL & Database Masterclass
├── backend/
│   ├── server.py                  <-- Python REST API & SQLite Relational Database Engine
│   └── database/
│       └── hospital.db            <-- SQLite Relational Database Storage File
└── frontend/
    ├── index.html                 <-- Semantic Medical Portal Layout & Navigation Tabs
    ├── styles.css                 <-- Modern Medical Glassmorphic Theme & Responsive Cards
    └── app.js                     <-- Dynamic Async API Integration & SQL Explorer
```

---

## ⚡ Quick Start Instructions

### 1. Start the Backend REST Server & Database Engine
Open PowerShell in the project directory and run:

```bash
C:\msys64\ucrt64\bin\python.exe backend/server.py
```

Output:
```text
[ONLINE] MediFlow HMS SQLite REST API Server running at: http://127.0.0.1:8000
[DATABASE] Relational SQLite DB file: ...\backend\database\hospital.db
[WEB] Serves Hospital Frontend Portal at: http://127.0.0.1:8000/
```

### 2. Access the Hospital Portal
Open your web browser and navigate to:
👉 **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

---

## 🏥 Hospital System Modules

1. **👨‍⚕️ Patients Management**: Register new patients, view medical condition, filter by status (Admitted/Outpatient/Discharged), discharge/readmit, and delete records.
2. **🩺 Doctors Directory**: View active doctors by specialization and department, add new doctors to roster.
3. **📅 Appointments Scheduler**: Book consultation appointments linking patients to specific doctors with date and time slots.
4. **🧾 Prescriptions & Invoices**: Generate prescriptions with prescribed medicines, total bill amount, and mark payments as Paid or Pending.
5. **💻 SQL Explorer Console**: Execute live SQL queries (`SELECT`, `JOIN`, `WHERE`) directly against your `hospital.db` database in real-time!

---

## 📚 Educational Guide
Read **[LEARNING_GUIDE.md](file:///c:/Users/lalith/OneDrive/Desktop/MAD/LEARNING_GUIDE.md)** to learn relational SQL database design, tables, primary/foreign keys, SQL JOIN queries, and REST API integration.
