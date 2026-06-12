import { createStore } from 'vuex';
import api from './api';

export default createStore({
  state: {
    user: null,
    role: null,
    isAuthenticated: false,
  },
  mutations: {
    setUser(state, payload) {
      state.user = payload.user;
      state.role = payload.role;
      state.isAuthenticated = true;
    },
    clearUser(state) {
      state.user = null;
      state.role = null;
      state.isAuthenticated = false;
    }
  },
  actions: {
    async login({ commit }, credentials) {
      const response = await api.post('/login', credentials);
      if (response.data) {
         commit('setUser', { user: response.data.username || credentials.username, role: response.data.role });
         return response.data;
      }
      throw new Error("Invalid response");
    },
    async logout({ commit }) {
      try {
        await api.get('/logout'); // Or post depending on backend
      } catch (error) {
        console.error("Logout error", error);
      } finally {
        commit('clearUser');
      }
    }
  }
});
