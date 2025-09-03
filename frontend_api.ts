import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request/Response interfaces
export interface ChatRequest {
  session_id?: string;
  text: string;
}

export interface ChatResponse {
  reply: string;
  source: string;
  lang: string;
  confidence: number;
  session_id: string;
}

export interface AdminSummary {
  total_queries: number;
  total_sessions: number;
  unresolved_count: number;
  avg_confidence: number;
  language_distribution: Record<string, number>;
  intent_distribution: Record<string, number>;
  recent_activity: Array<{
    session_id: string;
    user_text: string;
    reply_text: string;
    confidence: number;
    timestamp: string;
  }>;
}

export interface LogEntry {
  id: number;
  session_id: string;
  user_text: string;
  detected_lang: string;
  reply_text: string;
  source: string;
  confidence: number;
  timestamp: string;
}

// Chat API
export const chatAPI = {
  async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const response = await api.post<ChatResponse>('/chat', request);
    return response.data;
  },

  async getHealth(): Promise<{ status: string; timestamp: string }> {
    const response = await api.get('/health');
    return response.data;
  }
};

// Admin API
export const adminAPI = {
  async getSummary(adminToken: string): Promise<AdminSummary> {
    const response = await api.get<AdminSummary>('/admin/summary', {
      headers: {
        'X-Admin-Token': adminToken
      }
    });
    return response.data;
  },

  async getLogs(adminToken: string, limit: number = 100): Promise<{ logs: LogEntry[] }> {
    const response = await api.get(`/admin/logs?limit=${limit}`, {
      headers: {
        'X-Admin-Token': adminToken
      }
    });
    return response.data;
  },

  async getUnresolved(adminToken: string, limit: number = 50): Promise<{ unresolved: LogEntry[] }> {
    const response = await api.get(`/admin/unresolved?limit=${limit}`, {
      headers: {
        'X-Admin-Token': adminToken
      }
    });
    return response.data;
  },

  async uploadCSV(file: File, adminToken: string): Promise<{ status: string; message: string; filename: string }> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await api.post('/admin/upload_csv', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        'X-Admin-Token': adminToken
      }
    });
    return response.data;
  },

  async reindex(adminToken: string): Promise<{ status: string; message: string }> {
    const response = await api.post('/admin/reindex', {}, {
      headers: {
        'X-Admin-Token': adminToken
      }
    });
    return response.data;
  }
};

// Error handling interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem('admin_token');
    }
    
    // Create a more user-friendly error message
    const errorMessage = error.response?.data?.detail || 
                        error.response?.data?.message || 
                        error.message || 
                        'An unexpected error occurred';
    
    error.message = errorMessage;
    return Promise.reject(error);
  }
);

export default api;