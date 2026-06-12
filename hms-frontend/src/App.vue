<template>
  <div>
    <nav class="navbar navbar-dark bg-dark">
      <div class="container d-flex justify-content-between align-items-center">
        <span class="navbar-brand mb-0 h1">🏥 Hospital Management System</span>
        <div v-if="isAuthenticated" class="d-flex align-items-center gap-3">
          <span class="badge bg-primary text-uppercase">{{ role }}</span>
          <button @click="handleLogout" class="btn btn-outline-light btn-sm">Logout</button>
        </div>
      </div>
    </nav>

    <div class="container mt-4">
      <router-view />
    </div>
  </div>
</template>

<script>
import { mapState, mapActions } from 'vuex';

export default {
  name: "App",
  computed: {
    ...mapState(['isAuthenticated', 'role'])
  },
  methods: {
    ...mapActions(['logout']),
    async handleLogout() {
      await this.logout();
      this.$router.push('/login');
    }
  }
};
</script>