<template>
  <div>
    <h2 class="mb-4">Patient Dashboard</h2>

    <div v-if="message" class="alert" :class="messageType === 'error' ? 'alert-danger' : 'alert-success'">
      {{ message }}
    </div>

    <!-- Tab Nav -->
    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='doctors'}" @click="tab='doctors'">Book Appointment</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='appointments'}" @click="tab='appointments'; loadMyAppointments()">My Appointments</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='prescriptions'}" @click="tab='prescriptions'; loadPrescriptions()">Prescriptions</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='profile'}" @click="tab='profile'; loadProfile()">My Profile</button>
      </li>
    </ul>

    <!-- BOOK APPOINTMENT TAB -->
    <div v-if="tab === 'doctors'">
      <div class="input-group mb-3">
        <input type="text" class="form-control" v-model="doctorFilter" placeholder="Search doctor or department..." />
      </div>
      <div class="row">
        <div class="col-md-6 mb-3" v-for="d in filteredDoctors" :key="d.doctor_id">
          <div class="card shadow-sm h-100">
            <div class="card-body">
              <h5 class="card-title">Dr. {{ d.doctor_name }}</h5>
              <p class="text-muted mb-1"><strong>Department:</strong> {{ d.department }}</p>
              <p class="mb-2"><small class="text-muted"><strong>Availability:</strong> {{ d.availability || 'Not specified' }}</small></p>
              <button class="btn btn-sm btn-primary" @click="openBooking(d)">Book Appointment</button>
            </div>
          </div>
        </div>
        <div v-if="!filteredDoctors.length" class="col-12">
          <div class="alert alert-info">No doctors available at this time.</div>
        </div>
      </div>

      <!-- Booking Modal -->
      <div v-if="showBookModal" class="modal d-block" style="background: rgba(0,0,0,0.5);" @click.self="showBookModal=false">
        <div class="modal-dialog">
          <div class="modal-content">
            <div class="modal-header">
              <h5 class="modal-title">Book with Dr. {{ bookForm.doctor_name }}</h5>
              <button class="btn-close" @click="showBookModal=false"></button>
            </div>
            <div class="modal-body">
              <div class="mb-3">
                <label class="form-label">Date</label>
                <input type="date" class="form-control" v-model="bookForm.date" :min="today()" />
              </div>
              <div class="mb-3">
                <label class="form-label">Time</label>
                <input type="time" class="form-control" v-model="bookForm.time" />
              </div>
            </div>
            <div class="modal-footer">
              <button class="btn btn-secondary" @click="showBookModal=false">Cancel</button>
              <button class="btn btn-primary" @click="bookAppointment">Confirm Booking</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- MY APPOINTMENTS TAB -->
    <div v-if="tab === 'appointments'">
      <div v-if="!myAppointments.length" class="alert alert-info">
        You have no appointments yet. <button class="btn btn-sm btn-link p-0" @click="tab='doctors'">Book one now!</button>
      </div>
      <div class="table-responsive" v-else>
        <table class="table table-hover">
          <thead class="table-dark">
            <tr><th>ID</th><th>Doctor</th><th>Department</th><th>Date</th><th>Time</th><th>Status</th><th>Actions</th></tr>
          </thead>
          <tbody>
            <tr v-for="a in myAppointments" :key="a.appointment_id">
              <td>{{ a.appointment_id }}</td>
              <td>{{ a.doctor_name }}</td>
              <td>{{ a.department }}</td>
              <td>{{ a.date }}</td>
              <td>{{ a.time }}</td>
              <td><span class="badge" :class="statusClass(a.status)">{{ a.status }}</span></td>
              <td>
                <template v-if="a.status === 'Booked'">
                  <button class="btn btn-sm btn-warning me-1" @click="openReschedule(a)">Reschedule</button>
                  <button class="btn btn-sm btn-danger" @click="cancelAppointment(a.appointment_id)">Cancel</button>
                </template>
                <span v-else class="text-muted">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="mt-2">
        <button class="btn btn-outline-secondary btn-sm me-2" @click="exportCSV">Request CSV Export (Async)</button>
        <button class="btn btn-outline-success btn-sm" @click="downloadExport">Download Ready Export</button>
      </div>
    </div>

    <!-- PRESCRIPTIONS TAB -->
    <div v-if="tab === 'prescriptions'">
      <div v-if="!prescriptions.length" class="alert alert-info">No prescription records yet.</div>
      <div class="card mb-3" v-for="p in prescriptions" :key="p.treatment_id">
        <div class="card-body">
          <h6 class="card-title">Dr. {{ p.doctor_name }} — {{ p.department }}</h6>
          <p class="card-text text-muted mb-1">Date: {{ p.date }}</p>
          <p class="card-text"><strong>Diagnosis:</strong> {{ p.diagnosis || 'N/A' }}</p>
          <p class="card-text"><strong>Prescription:</strong> {{ p.prescription || 'N/A' }}</p>
          <p class="card-text"><strong>Notes:</strong> {{ p.notes || 'N/A' }}</p>
        </div>
      </div>
    </div>

    <!-- PROFILE TAB -->
    <div v-if="tab === 'profile'">
      <div class="card shadow-sm" style="max-width: 500px;">
        <div class="card-body">
          <h5 class="card-title mb-3">Update Profile</h5>
          <div class="mb-3">
            <label class="form-label">Full Name</label>
            <input type="text" class="form-control" v-model="profile.name" />
          </div>
          <div class="mb-3">
            <label class="form-label">Age</label>
            <input type="number" class="form-control" v-model="profile.age" />
          </div>
          <div class="mb-3">
            <label class="form-label">Gender</label>
            <select class="form-select" v-model="profile.gender">
              <option>Male</option>
              <option>Female</option>
              <option>Other</option>
            </select>
          </div>
          <div class="mb-3">
            <label class="form-label">Contact</label>
            <input type="text" class="form-control" v-model="profile.contact" />
          </div>
          <div class="mb-3">
            <label class="form-label">Email Address(for alerts/reminders)</label>
            <input type="email" class="form-control" v-model="profile.email" />
          </div>
          <button class="btn btn-primary" @click="saveProfile">Save Changes</button>
        </div>
      </div>
    </div>

    <!-- Reschedule Modal -->
    <div v-if="showRescheduleModal" class="modal d-block" style="background:rgba(0,0,0,0.5);" @click.self="showRescheduleModal=false">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Reschedule Appointment #{{ rescheduleForm.id }}</h5>
            <button class="btn-close" @click="showRescheduleModal=false"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">New Date</label>
              <input type="date" class="form-control" v-model="rescheduleForm.date" :min="today()" />
            </div>
            <div class="mb-3">
              <label class="form-label">New Time</label>
              <input type="time" class="form-control" v-model="rescheduleForm.time" />
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" @click="showRescheduleModal=false">Cancel</button>
            <button class="btn btn-warning" @click="submitReschedule">Reschedule</button>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script>
import api from '../api';

export default {
  name: 'PatientPage',
  data() {
    return {
      tab: 'doctors',
      doctors: [],
      doctorFilter: '',
      myAppointments: [],
      prescriptions: [],
      profile: { name: '', age: '', gender: '', contact: '', email: '' },
      message: '',
      messageType: '',
      showBookModal: false,
      bookForm: { doctor_id: null, doctor_name: '', date: '', time: '' },
      showRescheduleModal: false,
      rescheduleForm: { id: null, date: '', time: '' },
    };
  },
  computed: {
    filteredDoctors() {
      if (!this.doctorFilter.trim()) return this.doctors;
      const q = this.doctorFilter.toLowerCase();
      return this.doctors.filter(d =>
        d.doctor_name.toLowerCase().includes(q) || d.department.toLowerCase().includes(q)
      );
    }
  },
  async created() {
    await this.loadDoctors();
  },
  methods: {
    showMsg(msg, type = 'success') {
      this.message = msg; this.messageType = type;
      setTimeout(() => { this.message = ''; }, 4000);
    },
    statusClass(status) {
      return { Booked: 'bg-primary', Completed: 'bg-success', Cancelled: 'bg-danger' }[status] || 'bg-secondary';
    },
    today() {
      return new Date().toISOString().split('T')[0];
    },
    async loadDoctors() {
      try {
        const r = await api.get('/patient/doctors');
        this.doctors = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load doctors', 'error'); }
    },
    openBooking(d) {
      this.bookForm = { doctor_id: d.doctor_id, doctor_name: d.doctor_name, date: '', time: '' };
      this.showBookModal = true;
    },
    async bookAppointment() {
      if (!this.bookForm.date || !this.bookForm.time)
        return this.showMsg('Date and time are required.', 'error');
      try {
        await api.post('/patient/book-appointment', {
          doctor_id: this.bookForm.doctor_id,
          date: this.bookForm.date,
          time: this.bookForm.time,
        });
        this.showBookModal = false;
        this.showMsg('Appointment booked successfully!');
        this.tab = 'appointments';
        await this.loadMyAppointments();
      } catch (e) { this.showMsg(e.response?.data?.error || 'Booking failed', 'error'); }
    },
    async loadMyAppointments() {
      try {
        const r = await api.get('/patient/my-appointments');
        this.myAppointments = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load appointments', 'error'); }
    },
    async cancelAppointment(id) {
      if (!confirm('Cancel this appointment?')) return;
      try {
        await api.delete(`/patient/cancel-appointment/${id}`);
        await this.loadMyAppointments();
        this.showMsg('Appointment cancelled.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to cancel', 'error'); }
    },
    openReschedule(a) {
      this.rescheduleForm = { id: a.appointment_id, date: a.date, time: a.time };
      this.showRescheduleModal = true;
    },
    async submitReschedule() {
      try {
        await api.put(`/patient/reschedule-appointment/${this.rescheduleForm.id}`, {
          date: this.rescheduleForm.date,
          time: this.rescheduleForm.time,
        });
        this.showRescheduleModal = false;
        await this.loadMyAppointments();
        this.showMsg('Appointment rescheduled.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Reschedule failed', 'error'); }
    },
    async loadPrescriptions() {
      try {
        const r = await api.get('/patient/prescriptions');
        this.prescriptions = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load prescriptions', 'error'); }
    },
    async loadProfile() {
      try {
        const r = await api.get('/patient/profile');
        this.profile = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load profile', 'error'); }
    },
    async saveProfile() {
      try {
        await api.put('/patient/update-profile', this.profile);
        this.showMsg('Profile updated successfully.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to update profile', 'error'); }
    },
    async exportCSV() {
      try {
        await api.post('/patient/export-appointments');
        this.showMsg('Export started! You will be notified when ready via Email.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Export failed', 'error'); }
    },
    async downloadExport() {
      try {
        const response = await api.get('/patient/download-export', { responseType: 'blob' });
        // Use text/csv MIME type so the browser recognises the file type correctly
        const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' });
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', 'treatment_history.csv');
        document.body.appendChild(link);
        link.click();
        // Revoke object URL after click to free memory
        window.URL.revokeObjectURL(url);
        link.parentNode.removeChild(link);
        this.showMsg('Download successful!');
      } catch (e) {
        this.showMsg('Export not ready yet or failed to download', 'error');
      }
    },
  }
};
</script>
