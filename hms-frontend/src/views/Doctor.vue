<template>
  <div>
    <h2 class="mb-4">Doctor Dashboard</h2>

    <div v-if="message" class="alert" :class="messageType === 'error' ? 'alert-danger' : 'alert-success'">
      {{ message }}
    </div>

    <!-- Tab Nav -->
    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='appointments'}" @click="tab='appointments'">Appointments</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='treatments'}" @click="tab='treatments'; loadTreatments()">Treatment History</button>
      </li>
      <li class="nav-item">
        <button class="nav-link" :class="{active: tab==='availability'}" @click="tab='availability'">Update Availability</button>
      </li>
    </ul>

    <!-- APPOINTMENTS TAB -->
    <div v-if="tab === 'appointments'">
      <div class="table-responsive">
        <table class="table table-hover">
          <thead class="table-dark">
            <tr>
              <th>ID</th><th>Patient</th><th>Date</th><th>Time</th><th>Status</th><th>Actions</th><th>Add Treatment</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="a in appointments" :key="a.appointment_id">
              <td>{{ a.appointment_id }}</td>
              <td>{{ a.patient_name }}</td>
              <td>{{ a.date }}</td>
              <td>{{ a.time }}</td>
              <td>
                <span class="badge" :class="statusClass(a.status)">{{ a.status }}</span>
              </td>
              <td>
                <button class="btn btn-sm btn-success me-1" v-if="a.status === 'Booked'" @click="completeAppt(a.appointment_id)">Complete</button>
                <button class="btn btn-sm btn-danger" v-if="a.status === 'Booked'" @click="cancelAppt(a.appointment_id)">Cancel</button>
              </td>
              <td>
                <button class="btn btn-sm btn-outline-primary" v-if="a.status === 'Completed'" @click="openTreatmentModal(a)">+ Treatment</button>
                <span v-else class="text-muted">—</span>
              </td>
            </tr>
            <tr v-if="!appointments.length">
              <td colspan="7" class="text-center text-muted">No appointments found.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- TREATMENT HISTORY TAB -->
    <div v-if="tab === 'treatments'">
      <div class="table-responsive">
        <table class="table table-hover">
          <thead class="table-dark">
            <tr><th>ID</th><th>Patient</th><th>Appt ID</th><th>Diagnosis</th><th>Prescription</th><th>Notes</th><th>Next Visit</th></tr>
          </thead>
          <tbody>
            <tr v-for="t in treatments" :key="t.treatment_id">
              <td>{{ t.treatment_id }}</td>
              <td>{{ t.patient_name }}</td>
              <td>{{ t.appointment_id }}</td>
              <td>{{ t.diagnosis }}</td>
              <td>{{ t.prescription }}</td>
              <td>{{ t.notes }}</td>
              <td>{{ t.next_visit || 'N/A' }}</td>
            </tr>
            <tr v-if="!treatments.length">
              <td colspan="7" class="text-center text-muted">No treatment history yet.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- AVAILABILITY TAB -->
    <div v-if="tab === 'availability'">
      <div class="card shadow-sm" style="max-width:500px;">
        <div class="card-body">
          <h5 class="card-title">Set Availability</h5>
          <p class="text-muted">Enter available times for the next 7 days (e.g. "Mon 9-12, Wed 2-5")</p>
          <textarea class="form-control mb-3" rows="4" v-model="availability" placeholder="e.g. Mon 9-12, Wed 2-5, Fri All Day"></textarea>
          <button class="btn btn-primary" @click="saveAvailability">Save Availability</button>
        </div>
      </div>
    </div>

    <!-- Treatment Modal -->
    <div v-if="showTreatmentModal" class="modal d-block" style="background: rgba(0,0,0,0.5);" @click.self="showTreatmentModal=false">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Add Treatment — Appointment #{{ treatmentForm.appointment_id }}</h5>
            <button class="btn-close" @click="showTreatmentModal=false"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">Diagnosis</label>
              <textarea class="form-control" rows="2" v-model="treatmentForm.diagnosis"></textarea>
            </div>
            <div class="mb-3">
              <label class="form-label">Prescription</label>
              <textarea class="form-control" rows="2" v-model="treatmentForm.prescription"></textarea>
            </div>
            <div class="mb-3">
              <label class="form-label">Notes</label>
              <textarea class="form-control" rows="2" v-model="treatmentForm.notes"></textarea>
            </div>
            <div class="mb-3">
              <label class="form-label">Next Visit (Optional)</label>
              <input type="date" class="form-control" v-model="treatmentForm.next_visit" />
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary" @click="showTreatmentModal=false">Close</button>
            <button class="btn btn-primary" @click="submitTreatment">Save Treatment</button>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script>
import api from '../api';

export default {
  name: 'DoctorPage',
  data() {
    return {
      tab: 'appointments',
      appointments: [],
      treatments: [],
      availability: '',
      message: '',
      messageType: '',
      showTreatmentModal: false,
      treatmentForm: { appointment_id: null, diagnosis: '', prescription: '', notes: '', next_visit: '' },
    };
  },
  async created() {
    await this.loadAppointments();
  },
  methods: {
    showMsg(msg, type = 'success') {
      this.message = msg; this.messageType = type;
      setTimeout(() => { this.message = ''; }, 4000);
    },
    statusClass(status) {
      return { Booked: 'bg-primary', Completed: 'bg-success', Cancelled: 'bg-danger' }[status] || 'bg-secondary';
    },
    async loadAppointments() {
      try {
        const r = await api.get('/doctor/appointments');
        this.appointments = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load appointments', 'error'); }
    },
    async loadTreatments() {
      try {
        const r = await api.get('/doctor/treatments');
        this.treatments = r.data;
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to load treatments', 'error'); }
    },
    async completeAppt(id) {
      try {
        await api.put(`/doctor/complete-appointment/${id}`);
        await this.loadAppointments();
        this.showMsg('Appointment marked as completed.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to complete', 'error'); }
    },
    async cancelAppt(id) {
      if (!confirm('Cancel this appointment?')) return;
      try {
        await api.put(`/doctor/cancel-appointment/${id}`);
        await this.loadAppointments();
        this.showMsg('Appointment cancelled.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to cancel', 'error'); }
    },
    openTreatmentModal(a) {
      this.treatmentForm = { appointment_id: a.appointment_id, diagnosis: '', prescription: '', notes: '', next_visit: '' };
      this.showTreatmentModal = true;
    },
    async submitTreatment() {
      try {
        await api.post('/doctor/add-treatment', this.treatmentForm);
        this.showTreatmentModal = false;
        await this.loadAppointments();
        this.showMsg('Treatment recorded successfully.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to add treatment', 'error'); }
    },
    async saveAvailability() {
      try {
        await api.put('/doctor/update-availability', { availability: this.availability });
        this.showMsg('Availability updated.');
      } catch (e) { this.showMsg(e.response?.data?.error || 'Failed to update availability', 'error'); }
    },
  }
};
</script>
