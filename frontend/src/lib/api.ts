import axios from 'axios';
import { getToken } from './keycloak';

const api = axios.create();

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
  first_name: string;
  last_name: string;
  groups: string[];
  locale: 'en' | 'fr';
}

export interface InvitationResponse {
  id: string;
  email: string;
  groups: string[];
  status: 'pending' | 'accepted' | 'expired';
  expires_at: string;
  accepted_at: string | null;
  created: string;
}

export const invitationApi = {
  getGroups: async () => {
    const response = await api.get<string[]>('/api/groups');
    return response.data;
  },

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