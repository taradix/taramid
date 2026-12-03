import axios from 'axios';
import { getToken } from './keycloak';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
});

// Add token to requests
api.interceptors.request.use(async (config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export interface InvitationRequest {
  email: string;
  firstName: string;
  lastName: string;
  roles: string[];
}

export interface InvitationResponse {
  id: string;
  email: string;
  status: 'pending' | 'accepted' | 'expired';
  expiresAt: string;
  createdAt: string;
}

export const invitationApi = {
  createInvitation: async (data: InvitationRequest) => {
    const response = await api.post<InvitationResponse>('/api/invitations', data);
    return response.data;
  },

  getInvitations: async () => {
    const response = await api.get<InvitationResponse[]>('/api/invitations');
    return response.data;
  },

  resendInvitation: async (id: string) => {
    const response = await api.post<InvitationResponse>(`/api/invitations/${id}/resend`);
    return response.data;
  },

  revokeInvitation: async (id: string) => {
    await api.delete(`/api/invitations/${id}`);
  },
};

export default api; 