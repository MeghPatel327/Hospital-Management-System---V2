<template>
  <div class="row justify-content-center">
    <div class="col-md-5">
      <div class="card mt-5 shadow-sm">
        <div class="card-header bg-success text-white text-center">
          <h4>Patient Registration</h4>
        </div>
        <div class="card-body">
          <div v-if="message" class="alert" :class="messageType === 'error' ? 'alert-danger' : 'alert-success'">
            {{ message }}
          </div>
          <form @submit.prevent="submitRegister">
            <div class="row g-2">
              <div class="col-md-6 mb-2">
                <label class="form-label">Username *</label>
                <input type="text" class="form-control" v-model="form.username" required />
              </div>
              <div class="col-md-6 mb-2">
                <label class="form-label">Password *</label>
                <input type="password" class="form-control" v-model="form.password" required />
              </div>
              <div class="col-md-6 mb-2">
                <label class="form-label">Full Name</label>
                <input type="text" class="form-control" v-model="form.name" />
              </div>
              <div class="col-md-6 mb-2">
                <label class="form-label">Email</label>
                <input type="email" class="form-control" v-model="form.email" />
              </div>
              <div class="col-md-6 mb-2">
                <label class="form-label">Age</label>
                <input type="number" class="form-control" v-model="form.age" min="1" max="150" />
              </div>
              <div class="col-md-6 mb-2">
                <label class="form-label">Gender</label>
                <select class="form-select" v-model="form.gender">
                  <option>Male</option>
                  <option>Female</option>
                  <option>Other</option>
                </select>
              </div>
              <div class="col-md-6 mb-2">
                <label class="form-label">Contact</label>
                <input type="text" class="form-control" v-model="form.contact" />
              </div>
            </div>
            <button type="submit" class="btn btn-success w-100 mt-3" :disabled="loading">
              <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>
              Register
            </button>
          </form>
          <div class="text-center mt-3">
            <small>Already have an account? <router-link to="/login">Login here</router-link></small>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import api from '../api';

export default {
  name: 'RegisterPage',
  data() {
    return {
      form: { username: '', password: '', name: '', age: 25, gender: 'Other', contact: '', email: '' },
      message: '',
      messageType: '',
      loading: false,
    };
  },
  methods: {
    async submitRegister() {
      this.loading = true;
      this.message = '';
      try {
        await api.post('/register', this.form);
        this.message = 'Registration successful! Redirecting to login...';
        this.messageType = 'success';
        setTimeout(() => this.$router.push('/login'), 2000);
      } catch (e) {
        this.message = e.response?.data?.error || 'Registration failed. Please try again.';
        this.messageType = 'error';
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>
