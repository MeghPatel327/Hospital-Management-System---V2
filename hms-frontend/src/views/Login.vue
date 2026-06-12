<template>
  <div class="row justify-content-center">
    <div class="col-md-4">
      <div class="card mt-5 shadow-sm">
        <div class="card-header bg-primary text-white text-center">
          <h4>HMS V2 Login</h4>
        </div>
        <div class="card-body">
          <div v-if="errorMessage" class="alert alert-danger">{{ errorMessage }}</div>
          <form @submit.prevent="submitLogin">
            <div class="mb-3">
              <label class="form-label">Username</label>
              <input id="login-username" type="text" class="form-control" v-model="username" required />
            </div>
            <div class="mb-3">
              <label class="form-label">Password</label>
              <input id="login-password" type="password" class="form-control" v-model="password" required />
            </div>
            <button id="login-submit" type="submit" class="btn btn-primary w-100" :disabled="loading">
              <span v-if="loading" class="spinner-border spinner-border-sm me-2"></span>
              Login
            </button>
          </form>
          <hr />
          <div class="text-center">
            <small>New patient? <router-link to="/register">Register here</router-link></small>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { mapActions } from 'vuex';

export default {
  name: 'LoginPage',
  data() {
    return {
      username: '',
      password: '',
      errorMessage: '',
      loading: false,
    };
  },
  methods: {
    ...mapActions(['login']),
    async submitLogin() {
      this.loading = true;
      this.errorMessage = '';
      try {
        const response = await this.login({ username: this.username, password: this.password });
        if (response.role === 'admin') this.$router.push('/admin');
        else if (response.role === 'patient') this.$router.push('/patient');
        else if (response.role === 'doctor') this.$router.push('/doctor');
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Login failed. Please check your credentials.';
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>
