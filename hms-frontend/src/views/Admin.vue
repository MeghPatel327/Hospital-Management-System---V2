<template>
  <div>
    <h2 class="mb-4">Admin Dashboard</h2>

    <!-- Stats Row -->
    <div v-if="dashboardData" class="row mb-4">
      <div class="col-md-4">
        <div class="card bg-info text-white shadow-sm">
          <div class="card-body text-center">
            <h5>Total Doctors</h5>
            <h2>{{ dashboardData.total_doctors }}</h2>
          </div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="card bg-success text-white shadow-sm">
          <div class="card-body text-center">
            <h5>Total Patients</h5>
            <h2>{{ dashboardData.total_patients }}</h2>
          </div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="card bg-secondary text-white shadow-sm">
          <div class="card-body text-center">
            <h5>Total Appointments</h5>
            <h2>{{ dashboardData.total_appointments }}</h2>
          </div>
        </div>
      </div>
    </div>

    <!-- Tab Navigation -->
    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='departments'}" @click="tab='departments'">Departments</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='doctors'}" @click="tab='doctors'; loadDoctors()">Doctors</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='patients'}" @click="tab='patients'; loadPatients()">Patients</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='appointments'}" @click="tab='appointments'; loadAppointments()">Appointments</button>
      </li>
    </ul>

    <!-- Alert -->
    <div v-if="message" class="alert" :class="messageType === 'error' ? 'alert-danger' : 'alert-success'" role="alert">
      {{ message }}
    </div>

    <!-- DEPARTMENTS TAB -->
    <div v-if="tab === 'departments'">
      <div class="card shadow-sm mb-4">
        <div class="card-header"><strong>Add Department</strong></div>
        <div class="card-body">
          <div class="row g-2">
            <div class="col-md-5">
              <input type="text" class="form-control" v-model="dept.name" placeholder="Department Name" />
            </div>
            <div class="col-md-5">
              <input type="text" class="form-control" v-model="dept.description" placeholder="Description (optional)" />
            </div>
            <div class="col-md-2">
              <button class="btn btn-primary w-100" @click="addDepartment">Add</button>
            </div>
          </div>
        </div>
      </div>
      <div class="card shadow-sm">
        <div class="card-header"><strong>All Departments</strong></div>
        <div class="card-body p-0">
          <table class="table table-striped mb-0">
            <thead><tr><th>#</th><th>Name</th><th>Description</th></tr></thead>
            <tbody>
              <tr v-for="d in departments" :key="d.id">
                <td>{{ d.id }}</td>
                <td>{{ d.name }}</td>
                <td>{{ d.description || '—' }}</td>
              </tr>
              <tr v-if="!departments.length"><td colspan="3" class="text-center text-muted">No departments yet.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- DOCTORS TAB -->
    <div v-if="tab === 'doctors'">
      <div class="card shadow-sm mb-4">
        <div class="card-header"><strong>Add Doctor</strong></div>
        <div class="card-body">
          <div class="row g-2">
            <div class="col-md-3">
              <input type="text" class="form-control" v-model="newDoctor.username" placeholder="Username" />
            </div>
            <div class="col-md-3">
              <input type="password" class="form-control" v-model="newDoctor.password" placeholder="Password" />
            </div>
            <div class="col-md-3">
              <select class="form-select" v-model="newDoctor.department_id">
                <option value="" disabled>Select Department</option>
                <option v-for="d in departments" :key="d.id" :value="d.id">{{ d.name }}</option>
              </select>
            </div>
            <div class="col-md-3">
              <button class="btn btn-success w-100" @click="addDoctor">Add Doctor</button>
            </div>
          </div>
        </div>
      </div>
      <!-- Search -->
      <div class="input-group mb-3">
        <input type="text" class="form-control" v-model="doctorSearch" placeholder="Search by name or department..." @keyup.enter="searchDoctor" />
        <button class="btn btn-outline-secondary" @click="searchDoctor">Search</button>
        <button class="btn btn-outline-danger" @click="doctorSearch=''; loadDoctors()">Clear</button>
      </div>
      <div class="card shadow-sm">
        <div class="card-body p-0">
          <table class="table table-hover mb-0">
            <thead class="table-dark"><tr><th>ID</th><th>Username</th><th>Department</th><th>Status</th><th>Update Dept</th><th>Actions</th></tr></thead>
            <tbody>
              <tr v-for="d in doctorList" :key="d.doctor_id">
                <td>{{ d.doctor_id }}</td>
                <td>{{ d.username }}</td>
                <td>{{ d.department }}</td>
                <td>
                  <span class="badge" :class="d.active_status ? 'bg-success' : 'bg-secondary'">
                    {{ d.active_status ? 'Active' : 'Inactive' }}
                  </span>
                </td>
                <td>
                  <div class="input-group input-group-sm">
                    <select class="form-select form-select-sm" v-model="d.edit_dept_id">
                      <option v-for="dep in departments" :key="dep.id" :value="dep.id">{{ dep.name }}</option>
                    </select>
                    <button class="btn btn-sm btn-outline-primary" @click="updateDoctorDept(d)">Save</button>
                  </div>
                </td>
                <td>
                  <button class="btn btn-sm btn-danger" @click="blacklistUser(d.user_id, 'doctor')" v-if="d.active_status">Deactivate</button>
                  <span class="text-muted" v-else>Deactivated</span>
                </td>
              </tr>
              <tr v-if="!doctorList.length"><td colspan="6" class="text-center text-muted">No doctors found.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- PATIENTS TAB -->
    <div v-if="tab === 'patients'">
      <!-- Search -->
      <div class="input-group mb-3">
        <input type="text" class="form-control" v-model="patientSearch" placeholder="Search by name..." @keyup.enter="searchPatient" />
        <button class="btn btn-outline-secondary" @click="searchPatient">Search</button>
        <button class="btn btn-outline-danger" @click="patientSearch=''; loadPatients()">Clear</button>
      </div>
      <div class="card shadow-sm">
        <div class="card-body p-0">
          <table class="table table-hover mb-0">
            <thead class="table-dark"><tr><th>ID</th><th>Name</th><th>Username</th><th>Age</th><th>Gender</th><th>Contact</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>
              <tr v-for="p in patientList" :key="p.patient_id">
                <td>{{ p.patient_id }}</td>
                <td>{{ p.name }}</td>
                <td>{{ p.username }}</td>
                <td>{{ p.age }}</td>
                <td>{{ p.gender }}</td>
                <td>{{ p.contact }}</td>
                <td>
                  <span class="badge" :class="p.is_active ? 'bg-success' : 'bg-secondary'">
                    {{ p.is_active ? 'Active' : 'Inactive' }}
                  </span>
                </td>
                <td>
                  <button class="btn btn-sm btn-danger" @click="blacklistUser(p.user_id, 'patient')" v-if="p.is_active">Deactivate</button>
                  <span class="text-muted" v-else>Deactivated</span>
                </td>
              </tr>
              <tr v-if="!patientList.length"><td colspan="8" class="text-center text-muted">No patients found.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- APPOINTMENTS TAB -->
    <div v-if="tab === 'appointments'">
      <div class="card shadow-sm">
        <div class="card-body p-0">
          <table class="table table-hover mb-0">
            <thead class="table-dark"><tr><th>ID</th><th>Doctor ID</th><th>Patient ID</th><th>Date</th><th>Time</th><th>Status</th></tr></thead>
            <tbody>
              <tr v-for="a in appointments" :key="a.appointment_id">
                <td>{{ a.appointment_id }}</td>
                <td>{{ a.doctor_id }}</td>
                <td>{{ a.patient_id }}</td>
                <td>{{ a.date }}</td>
                <td>{{ a.time }}</td>
                <td>
                  <span class="badge" :class="statusClass(a.status)">{{ a.status }}</span>
                </td>
              </tr>
              <tr v-if="!appointments.length"><td colspan="6" class="text-center text-muted">No appointments found.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

  </div>
</template>

<script>
import api from '../api';

export default {
  name: 'AdminPage',
  data() {
    return {
      tab: 'departments',
      dashboardData: null,
      message: '',
      messageType: '',
      departments: [],
      dept: { name: '', description: '' },
      doctorList: [],
      doctorSearch: '',
      newDoctor: { username: '', password: '', department_id: '' },
      patientList: [],
      patientSearch: '',
      appointments: [],
    };
  },
  async created() {
    await this.loadDashboard();
    await this.loadDepartments();
  },
  methods: {
    showMsg(msg, type = 'success') {
      this.message = msg;
      this.messageType = type;
      setTimeout(() => { this.message = ''; }, 4000);
    },
    statusClass(status) {
      return { Booked: 'bg-primary', Completed: 'bg-success', Cancelled: 'bg-danger' }[status] || 'bg-secondary';
    },
    async loadDashboard() {
      try {
        const r = await api.get('/admin/dashboard');
        this.dashboardData = r.data;
      } catch { this.dashboardData = { total_doctors: 0, total_patients: 0, total_appointments: 0 }; }
    },
    async loadDepartments() {
      try {
        const r = await api.get('/departments');
        this.departments = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load departments', 'error'); }
    },
    async addDepartment() {
      if (!this.dept.name.trim()) return this.showMsg('Department name is required.', 'error');
      try {
        await api.post('/departments', this.dept);
        this.dept = { name: '', description: '' };
        await this.loadDepartments();
        this.showMsg('Department added.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to add department', 'error'); }
    },
    async loadDoctors() {
      try {
        const r = await api.get('/admin/doctors');
        this.doctorList = r.data.map(d => ({ ...d, edit_dept_id: d.department_id }));
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load doctors', 'error'); }
    },
    async searchDoctor() {
      if (!this.doctorSearch.trim()) return this.loadDoctors();
      try {
        const r = await api.get('/admin/search-doctor', { params: { name: this.doctorSearch } });
        this.doctorList = r.data.map(d => ({ ...d, edit_dept_id: d.department_id }));
      } catch (e) { this.showMsg(e.response?.data?.error || 'Search failed', 'error'); }
    },
    async addDoctor() {
      if (!this.newDoctor.username || !this.newDoctor.password || !this.newDoctor.department_id)
        return this.showMsg('All fields required to add a doctor.', 'error');
      try {
        await api.post('/admin/add-doctor', this.newDoctor);
        this.newDoctor = { username: '', password: '', department_id: '' };
        await this.loadDoctors();
        await this.loadDashboard();
        this.showMsg('Doctor added successfully.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to add doctor', 'error'); }
    },
    async updateDoctorDept(d) {
      try {
        await api.put(`/admin/update-doctor/${d.doctor_id}`, { department_id: d.edit_dept_id });
        await this.loadDoctors();
        this.showMsg('Doctor updated.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Update failed', 'error'); }
    },
    async blacklistUser(userId, role) {
      if (!confirm(`Deactivate this ${role}?`)) return;
      try {
        await api.delete(`/admin/blacklist-user/${userId}`);
        if (role === 'doctor') await this.loadDoctors();
        else await this.loadPatients();
        await this.loadDashboard();
        this.showMsg('User deactivated.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to deactivate', 'error'); }
    },
    async loadPatients() {
      try {
        const r = await api.get('/admin/patients');
        this.patientList = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load patients', 'error'); }
    },
    async searchPatient() {
      if (!this.patientSearch.trim()) return this.loadPatients();
      try {
        const r = await api.get('/admin/search-patient', { params: { name: this.patientSearch } });
        this.patientList = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Search failed', 'error'); }
    },
    async loadAppointments() {
      try {
        const r = await api.get('/admin/appointments');
        this.appointments = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load appointments', 'error'); }
    },
  }
};
</script>
