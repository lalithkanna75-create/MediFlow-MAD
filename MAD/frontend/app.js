/**
 * MediFlow HMS - Frontend Application Client
 * -------------------------------------------
 * Connects browser UI to Python REST API & SQLite Database Engine.
 */

const API_BASE = 'http://127.0.0.1:8000/api';

// Application State
let state = {
  patients: [],
  doctors: [],
  appointments: [],
  prescriptions: [],
  activeTab: 'patients',
  serverOnline: false
};

// DOM References
const elements = {
  serverStatus: document.getElementById('serverStatus'),
  statTotalPatients: document.getElementById('statTotalPatients'),
  statAdmittedPatients: document.getElementById('statAdmittedPatients'),
  statActiveDoctors: document.getElementById('statActiveDoctors'),
  statAppointments: document.getElementById('statAppointments'),
  statPendingRevenue: document.getElementById('statPendingRevenue'),

  mainNav: document.getElementById('mainNav'),
  patientSearchInput: document.getElementById('patientSearchInput'),
  patientStatusFilter: document.getElementById('patientStatusFilter'),
  patientsTableBody: document.getElementById('patientsTableBody'),

  doctorsGrid: document.getElementById('doctorsGrid'),
  appointmentsTableBody: document.getElementById('appointmentsTableBody'),
  prescriptionsTableBody: document.getElementById('prescriptionsTableBody'),

  // SQL Explorer
  sqlQueryInput: document.getElementById('sqlQueryInput'),
  runSqlBtn: document.getElementById('runSqlBtn'),
  sampleSqlBtn: document.getElementById('sampleSqlBtn'),
  sqlResultOutput: document.getElementById('sqlResultOutput'),

  toastContainer: document.getElementById('toastContainer')
};

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
  setupNavigation();
  setupModalEvents();
  setupFormSubmissions();
  setupSqlExplorer();
  
  checkHealthAndLoadData();
  setInterval(checkHealthAndLoadData, 15000);
});

// Setup Main Tab Navigation
function setupNavigation() {
  elements.mainNav.addEventListener('click', (e) => {
    const tabBtn = e.target.closest('.nav-tab');
    if (!tabBtn) return;

    document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

    tabBtn.classList.add('active');
    const tabName = tabBtn.dataset.tab;
    state.activeTab = tabName;
    
    const targetPanel = document.getElementById(`${tabName}Panel`);
    if (targetPanel) targetPanel.classList.add('active');
  });

  // Patient Filters
  elements.patientSearchInput.addEventListener('input', renderPatients);
  elements.patientStatusFilter.addEventListener('change', renderPatients);
}

// Check Health & Refresh All Data
async function checkHealthAndLoadData() {
  try {
    const healthRes = await fetch(`${API_BASE}/health`);
    if (healthRes.ok) {
      updateStatus(true);
      await Promise.all([
        fetchStats(),
        fetchPatients(),
        fetchDoctors(),
        fetchAppointments(),
        fetchPrescriptions()
      ]);
    } else {
      updateStatus(false);
    }
  } catch (err) {
    updateStatus(false);
  }
}

function updateStatus(online) {
  state.serverOnline = online;
  const dot = elements.serverStatus.querySelector('.status-dot');
  const text = elements.serverStatus.querySelector('.status-text');

  if (online) {
    dot.className = 'status-dot online';
    text.textContent = 'SQLite API Connected';
  } else {
    dot.className = 'status-dot offline';
    text.textContent = 'Server Offline';
  }
}

// Fetch Metrics Stats
async function fetchStats() {
  try {
    const res = await fetch(`${API_BASE}/stats`);
    const json = await res.json();
    if (json.success) {
      const data = json.data;
      elements.statTotalPatients.textContent = data.totalPatients;
      elements.statAdmittedPatients.textContent = data.admittedPatients;
      elements.statActiveDoctors.textContent = data.activeDoctors;
      elements.statAppointments.textContent = data.scheduledAppointments;
      elements.statPendingRevenue.textContent = `$${data.pendingRevenue.toFixed(2)}`;
    }
  } catch (err) {
    console.error('Stats error:', err);
  }
}

// --- PATIENTS SECTION ---
async function fetchPatients() {
  try {
    const res = await fetch(`${API_BASE}/patients`);
    const json = await res.json();
    if (json.success) {
      state.patients = json.data;
      renderPatients();
      populateDropdowns();
    }
  } catch (err) {
    console.error('Patients fetch error:', err);
  }
}

function renderPatients() {
  const query = elements.patientSearchInput.value.toLowerCase().trim();
  const statusFilter = elements.patientStatusFilter.value;

  const filtered = state.patients.filter(p => {
    const matchesStatus = statusFilter === 'All' || p.status === statusFilter;
    const matchesSearch = !query || 
      p.name.toLowerCase().includes(query) || 
      p.patient_code.toLowerCase().includes(query) || 
      (p.condition && p.condition.toLowerCase().includes(query));
    return matchesStatus && matchesSearch;
  });

  if (filtered.length === 0) {
    elements.patientsTableBody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding:30px; color:var(--text-muted);">No patients found matching criteria.</td></tr>`;
    return;
  }

  elements.patientsTableBody.innerHTML = filtered.map(p => `
    <tr>
      <td><strong>${escapeHTML(p.patient_code)}</strong></td>
      <td>${escapeHTML(p.name)}</td>
      <td>${p.age} y/o (${escapeHTML(p.gender)})</td>
      <td>${escapeHTML(p.phone || 'N/A')}</td>
      <td><span class="badge" style="background:rgba(255,255,255,0.1);">${escapeHTML(p.blood_group)}</span></td>
      <td>${escapeHTML(p.condition || 'General Inspection')}</td>
      <td><span class="badge badge-${p.status}">${p.status}</span></td>
      <td>
        ${p.status === 'Admitted' ? `
          <button class="btn btn-secondary btn-sm action-discharge" data-id="${p.id}" title="Discharge Patient">
            🏥 Discharge
          </button>
        ` : `
          <button class="btn btn-secondary btn-sm action-readmit" data-id="${p.id}" title="Readmit Patient">
            🛏️ Readmit
          </button>
        `}
        <button class="btn btn-secondary btn-sm action-delete-patient" data-id="${p.id}" title="Delete Record" style="color:var(--accent-rose);">
          🗑️
        </button>
      </td>
    </tr>
  `).join('');

  // Attach Table Action Handlers
  document.querySelectorAll('.action-discharge').forEach(b => {
    b.onclick = () => updatePatientStatus(b.dataset.id, 'Discharged');
  });
  document.querySelectorAll('.action-readmit').forEach(b => {
    b.onclick = () => updatePatientStatus(b.dataset.id, 'Admitted');
  });
  document.querySelectorAll('.action-delete-patient').forEach(b => {
    b.onclick = () => deletePatient(b.dataset.id);
  });
}

async function updatePatientStatus(patientId, newStatus) {
  try {
    const res = await fetch(`${API_BASE}/patients/${patientId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus })
    });
    const json = await res.json();
    if (json.success) {
      showToast(`Patient status set to ${newStatus} (PUT 200)`, 'success');
      await checkHealthAndLoadData();
    }
  } catch (err) {
    showToast('Failed to update status', 'error');
  }
}

async function deletePatient(patientId) {
  if (!confirm('Are you sure you want to delete this patient record?')) return;
  try {
    const res = await fetch(`${API_BASE}/patients/${patientId}`, { method: 'DELETE' });
    const json = await res.json();
    if (json.success) {
      showToast('Patient record deleted (DELETE 200)', 'success');
      await checkHealthAndLoadData();
    }
  } catch (err) {
    showToast('Failed to delete patient', 'error');
  }
}

// --- DOCTORS SECTION ---
async function fetchDoctors() {
  try {
    const res = await fetch(`${API_BASE}/doctors`);
    const json = await res.json();
    if (json.success) {
      state.doctors = json.data;
      renderDoctors();
      populateDropdowns();
    }
  } catch (err) {
    console.error('Doctors fetch error:', err);
  }
}

function renderDoctors() {
  if (state.doctors.length === 0) {
    elements.doctorsGrid.innerHTML = `<p style="grid-column:1/-1; text-align:center; color:var(--text-muted); padding:30px;">No doctors registered.</p>`;
    return;
  }

  elements.doctorsGrid.innerHTML = state.doctors.map(d => `
    <div class="doctor-card">
      <div style="display:flex; justify-content:space-between; align-items:flex-start;">
        <div class="doc-avatar">🩺</div>
        <span class="badge badge-${d.status}">${d.status}</span>
      </div>
      <div>
        <div class="doc-name">${escapeHTML(d.name)}</div>
        <div class="doc-spec">${escapeHTML(d.specialization)}</div>
        <div class="doc-dept">Dept: ${escapeHTML(d.department)}</div>
      </div>
      <div style="font-size:0.82rem; color:var(--text-muted); border-top:1px solid rgba(255,255,255,0.05); padding-top:10px; display:flex; justify-content:space-between; align-items:center;">
        <span>📞 ${escapeHTML(d.phone || 'N/A')}</span>
        <button class="btn btn-secondary btn-sm delete-doctor-btn" data-id="${d.id}" style="color:var(--accent-rose);" title="Remove Doctor">Remove</button>
      </div>
    </div>
  `).join('');

  document.querySelectorAll('.delete-doctor-btn').forEach(b => {
    b.onclick = () => deleteDoctor(b.dataset.id);
  });
}

async function deleteDoctor(id) {
  if (!confirm('Remove doctor from roster?')) return;
  try {
    const res = await fetch(`${API_BASE}/doctors/${id}`, { method: 'DELETE' });
    const json = await res.json();
    if (json.success) {
      showToast('Doctor removed from DB', 'success');
      await checkHealthAndLoadData();
    }
  } catch (err) {
    showToast('Failed to remove doctor', 'error');
  }
}

// --- APPOINTMENTS SECTION ---
async function fetchAppointments() {
  try {
    const res = await fetch(`${API_BASE}/appointments`);
    const json = await res.json();
    if (json.success) {
      state.appointments = json.data;
      renderAppointments();
    }
  } catch (err) {
    console.error('Appointments fetch error:', err);
  }
}

function renderAppointments() {
  if (state.appointments.length === 0) {
    elements.appointmentsTableBody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding:30px; color:var(--text-muted);">No appointments booked.</td></tr>`;
    return;
  }

  elements.appointmentsTableBody.innerHTML = state.appointments.map(a => `
    <tr>
      <td>#APT-${a.id}</td>
      <td><strong>${escapeHTML(a.patient_name)}</strong> <span style="font-size:0.75rem; color:var(--text-dim);">(${a.patient_code})</span></td>
      <td>${escapeHTML(a.doctor_name)}</td>
      <td><span class="badge" style="background:rgba(6,182,212,0.15); color:var(--accent-cyan);">${escapeHTML(a.specialization)}</span></td>
      <td>📅 ${a.appointment_date} at ${a.time_slot}</td>
      <td>${escapeHTML(a.reason || 'General Consultation')}</td>
      <td><span class="badge badge-${a.status}">${a.status}</span></td>
      <td>
        ${a.status === 'Scheduled' ? `
          <button class="btn btn-secondary btn-sm action-complete-apt" data-id="${a.id}" style="color:var(--accent-emerald);">✓ Complete</button>
        ` : '<span>-</span>'}
      </td>
    </tr>
  `).join('');

  document.querySelectorAll('.action-complete-apt').forEach(b => {
    b.onclick = () => updateAppointmentStatus(b.dataset.id, 'Completed');
  });
}

async function updateAppointmentStatus(aptId, newStatus) {
  try {
    const res = await fetch(`${API_BASE}/appointments/${aptId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: newStatus })
    });
    const json = await res.json();
    if (json.success) {
      showToast('Appointment completed', 'success');
      await checkHealthAndLoadData();
    }
  } catch (err) {
    showToast('Failed to update appointment', 'error');
  }
}

// --- PRESCRIPTIONS & BILLING SECTION ---
async function fetchPrescriptions() {
  try {
    const res = await fetch(`${API_BASE}/prescriptions`);
    const json = await res.json();
    if (json.success) {
      state.prescriptions = json.data;
      renderPrescriptions();
    }
  } catch (err) {
    console.error('Prescriptions error:', err);
  }
}

function renderPrescriptions() {
  if (state.prescriptions.length === 0) {
    elements.prescriptionsTableBody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding:30px; color:var(--text-muted);">No prescriptions or billing records.</td></tr>`;
    return;
  }

  elements.prescriptionsTableBody.innerHTML = state.prescriptions.map(rx => `
    <tr>
      <td>#RX-${rx.id}</td>
      <td><strong>${escapeHTML(rx.patient_name)}</strong></td>
      <td>${escapeHTML(rx.doctor_name)}</td>
      <td>${escapeHTML(rx.diagnosis)}</td>
      <td><code style="color:#38bdf8;">${escapeHTML(rx.medicines)}</code></td>
      <td><strong>$${rx.total_amount.toFixed(2)}</strong></td>
      <td><span class="badge badge-${rx.payment_status}">${rx.payment_status}</span></td>
      <td>
        ${rx.payment_status === 'Pending' ? `
          <button class="btn btn-secondary btn-sm action-pay-bill" data-id="${rx.id}">💳 Mark Paid</button>
        ` : `
          <span style="color:var(--accent-emerald); font-weight:bold;">Paid ✓</span>
        `}
      </td>
    </tr>
  `).join('');

  document.querySelectorAll('.action-pay-bill').forEach(b => {
    b.onclick = () => updatePaymentStatus(b.dataset.id, 'Paid');
  });
}

async function updatePaymentStatus(rxId, status) {
  try {
    const res = await fetch(`${API_BASE}/prescriptions/${rxId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ payment_status: status })
    });
    const json = await res.json();
    if (json.success) {
      showToast('Bill marked as Paid', 'success');
      await checkHealthAndLoadData();
    }
  } catch (err) {
    showToast('Failed updating bill', 'error');
  }
}

// Populate Patient & Doctor Select Dropdowns in Modals
function populateDropdowns() {
  const patientOpts = state.patients.map(p => `<option value="${p.id}">${escapeHTML(p.name)} (${p.patient_code})</option>`).join('');
  const doctorOpts = state.doctors.map(d => `<option value="${d.id}">${escapeHTML(d.name)} - ${escapeHTML(d.specialization)}</option>`).join('');

  const aptPatient = document.getElementById('aptPatient');
  const aptDoctor = document.getElementById('aptDoctor');
  const rxPatient = document.getElementById('rxPatient');
  const rxDoctor = document.getElementById('rxDoctor');

  if (aptPatient) aptPatient.innerHTML = patientOpts || '<option>No Patients Registered</option>';
  if (aptDoctor) aptDoctor.innerHTML = doctorOpts || '<option>No Doctors Registered</option>';
  if (rxPatient) rxPatient.innerHTML = patientOpts || '<option>No Patients Registered</option>';
  if (rxDoctor) rxDoctor.innerHTML = doctorOpts || '<option>No Doctors Registered</option>';
}

// Setup Form Submissions
function setupFormSubmissions() {
  // 1. Register Patient Form
  document.getElementById('registerPatientForm').onsubmit = async (e) => {
    e.preventDefault();
    const payload = {
      name: document.getElementById('patientName').value.trim(),
      age: parseInt(document.getElementById('patientAge').value),
      gender: document.getElementById('patientGender').value,
      phone: document.getElementById('patientPhone').value.trim(),
      blood_group: document.getElementById('patientBlood').value,
      condition: document.getElementById('patientCondition').value.trim()
    };

    try {
      const res = await fetch(`${API_BASE}/patients`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const json = await res.json();
      if (res.status === 201 && json.success) {
        showToast('Patient registered in SQLite DB! (POST 201)', 'success');
        document.getElementById('registerPatientForm').reset();
        toggleModal(document.getElementById('patientModal'), false);
        await checkHealthAndLoadData();
      }
    } catch (err) {
      showToast('Error registering patient', 'error');
    }
  };

  // 2. Add Doctor Form
  document.getElementById('addDoctorForm').onsubmit = async (e) => {
    e.preventDefault();
    const payload = {
      name: document.getElementById('docName').value.trim(),
      specialization: document.getElementById('docSpec').value.trim(),
      department: document.getElementById('docDept').value.trim(),
      phone: document.getElementById('docPhone').value.trim()
    };

    try {
      const res = await fetch(`${API_BASE}/doctors`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const json = await res.json();
      if (json.success) {
        showToast('Doctor added to database!', 'success');
        document.getElementById('addDoctorForm').reset();
        toggleModal(document.getElementById('doctorModal'), false);
        await checkHealthAndLoadData();
      }
    } catch (err) {
      showToast('Error adding doctor', 'error');
    }
  };

  // 3. Book Appointment Form
  document.getElementById('bookAppointmentForm').onsubmit = async (e) => {
    e.preventDefault();
    const payload = {
      patient_id: document.getElementById('aptPatient').value,
      doctor_id: document.getElementById('aptDoctor').value,
      appointment_date: document.getElementById('aptDate').value,
      time_slot: document.getElementById('aptTime').value,
      reason: document.getElementById('aptReason').value.trim()
    };

    try {
      const res = await fetch(`${API_BASE}/appointments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const json = await res.json();
      if (json.success) {
        showToast('Appointment booked in SQLite DB!', 'success');
        toggleModal(document.getElementById('appointmentModal'), false);
        await checkHealthAndLoadData();
      }
    } catch (err) {
      showToast('Error booking appointment', 'error');
    }
  };

  // 4. Create Prescription Form
  document.getElementById('createPrescriptionForm').onsubmit = async (e) => {
    e.preventDefault();
    const payload = {
      patient_id: document.getElementById('rxPatient').value,
      doctor_id: document.getElementById('rxDoctor').value,
      diagnosis: document.getElementById('rxDiagnosis').value.trim(),
      medicines: document.getElementById('rxMedicines').value.trim(),
      total_amount: parseFloat(document.getElementById('rxAmount').value),
      payment_status: document.getElementById('rxStatus').value
    };

    try {
      const res = await fetch(`${API_BASE}/prescriptions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const json = await res.json();
      if (json.success) {
        showToast('Prescription and invoice generated!', 'success');
        toggleModal(document.getElementById('prescriptionModal'), false);
        await checkHealthAndLoadData();
      }
    } catch (err) {
      showToast('Error issuing prescription', 'error');
    }
  };
}

// Modal Handlers
function setupModalEvents() {
  document.getElementById('openPatientModalBtn').onclick = () => toggleModal(document.getElementById('patientModal'), true);
  document.getElementById('openDoctorModalBtn').onclick = () => toggleModal(document.getElementById('doctorModal'), true);
  document.getElementById('openAppointmentModalBtn').onclick = () => toggleModal(document.getElementById('appointmentModal'), true);
  document.getElementById('openPrescriptionModalBtn').onclick = () => toggleModal(document.getElementById('prescriptionModal'), true);

  document.querySelectorAll('.closeModal').forEach(btn => {
    btn.onclick = () => {
      const modalId = btn.dataset.modal;
      if (modalId) toggleModal(document.getElementById(modalId), false);
    };
  });
}

function toggleModal(modal, show) {
  if (!modal) return;
  if (show) modal.classList.add('active');
  else modal.classList.remove('active');
}

// SQL Query Explorer Console
function setupSqlExplorer() {
  elements.runSqlBtn.onclick = async () => {
    const query = elements.sqlQueryInput.value.trim();
    if (!query) return;

    elements.sqlResultOutput.textContent = 'Executing query on hospital.db...';

    try {
      const res = await fetch(`${API_BASE}/sql-query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
      });
      const json = await res.json();
      elements.sqlResultOutput.textContent = JSON.stringify(json, null, 2);
    } catch (err) {
      elements.sqlResultOutput.textContent = `Execution error: ${err.message}`;
    }
  };

  elements.sampleSqlBtn.onclick = () => {
    elements.sqlQueryInput.value = `SELECT p.name AS patient_name, p.condition, d.name AS doctor_name, d.specialization, a.appointment_date, a.time_slot\nFROM appointments a\nJOIN patients p ON a.patient_id = p.id\nJOIN doctors d ON a.doctor_id = d.id;`;
  };
}

// Toast Helpers
function showToast(message, type = 'info') {
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${type === 'success' ? '✅' : '⚠️'}</span> ${escapeHTML(message)}`;
  elements.toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

function escapeHTML(str) {
  if (!str) return '';
  return String(str).replace(/[&<>'"]/g, 
    tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
  );
}
