/**
 * API service for communicating with the backend
 */
import axios from 'axios';

// Update this to your backend URL
const API_BASE_URL = __DEV__ 
  ? 'http://localhost:8000'  // For iOS simulator
  : 'http://10.0.2.2:8000';  // For Android emulator
  // In production, use your deployed backend URL

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// User Preferences API
export const getUserPreferences = async () => {
  try {
    const response = await api.get('/api/user/preferences');
    return response.data;
  } catch (error) {
    console.error('Error fetching user preferences:', error);
    throw error;
  }
};

export const updateUserPreferences = async (addressGuide) => {
  try {
    const response = await api.put('/api/user/preferences', {
      address_guide: addressGuide,
    });
    return response.data;
  } catch (error) {
    console.error('Error updating user preferences:', error);
    throw error;
  }
};

// Tasks API
export const createTask = async (action, phoneNumber = null) => {
  try {
    const response = await api.post('/api/tasks', {
      action,
      phone_number: phoneNumber,
    });
    return response.data;
  } catch (error) {
    console.error('Error creating task:', error);
    throw error;
  }
};

export const getTasks = async () => {
  try {
    const response = await api.get('/api/tasks');
    return response.data;
  } catch (error) {
    console.error('Error fetching tasks:', error);
    throw error;
  }
};

// Call Logs API
export const getCallLogs = async () => {
  try {
    const response = await api.get('/api/call-logs');
    return response.data;
  } catch (error) {
    console.error('Error fetching call logs:', error);
    throw error;
  }
};

// Contacts API
export const getContacts = async () => {
  try {
    const response = await api.get('/api/contacts');
    return response.data;
  } catch (error) {
    console.error('Error fetching contacts:', error);
    throw error;
  }
};

export const createContact = async (name, phone, role = null) => {
  try {
    const response = await api.post('/api/contacts', {
      name,
      phone,
      role,
    });
    return response.data;
  } catch (error) {
    console.error('Error creating contact:', error);
    throw error;
  }
};

export default api;

