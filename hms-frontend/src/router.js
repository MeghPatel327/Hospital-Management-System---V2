import { createRouter, createWebHistory } from 'vue-router';
import store from './store';
import Login from './views/Login.vue';
import Register from './views/Register.vue';
import Admin from './views/Admin.vue';
import Patient from './views/Patient.vue';
import Doctor from './views/Doctor.vue';

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', name: 'Login', component: Login },
  { path: '/register', name: 'Register', component: Register },
  { path: '/admin', name: 'Admin', component: Admin, meta: { requiresAuth: true, role: 'admin' } },
  { path: '/patient', name: 'Patient', component: Patient, meta: { requiresAuth: true, role: 'patient' } },
  { path: '/doctor', name: 'Doctor', component: Doctor, meta: { requiresAuth: true, role: 'doctor' } },
];

const router = createRouter({
  history: createWebHistory(process.env.BASE_URL),
  routes
});

router.beforeEach((to, from, next) => {
  const isAuthenticated = store.state.isAuthenticated;
  const userRole = store.state.role;

  if (to.meta.requiresAuth && !isAuthenticated) {
    next('/login');
  } else if (to.meta.requiresAuth && to.meta.role !== userRole) {
    next(`/${userRole || 'login'}`);
  } else {
    next();
  }
});

export default router;
