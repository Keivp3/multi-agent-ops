/** API service for communicating with the backend. */

const BASE_URL = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!response.ok) {
    const error = await response.text();
    throw new Error(`API Error: ${response.status} - ${error}`);
  }
  return response.json();
}

export const api = {
  // Dashboard
  getDashboard: () => request<any>('/dashboard'),
  healthCheck: () => request<any>('/health'),

  // Tasks
  getTasks: (params?: string) => request<any>(`/tasks${params || ''}`),
  getTask: (id: string) => request<any>(`/tasks/${id}`),
  createTask: (task: any) => request<any>('/tasks', { method: 'POST', body: JSON.stringify(task) }),
  reviewTask: (id: string, approved: boolean, comment?: string) =>
    request<any>(`/tasks/${id}/review?approved=${approved}${comment ? `&comment=${comment}` : ''}`, { method: 'POST' }),
  cancelTask: (id: string) => request<any>(`/tasks/${id}/cancel`, { method: 'POST' }),
  getDispatcherStatus: () => request<any>('/tasks/dispatcher/status'),

  // Agents
  getAgents: () => request<any>('/agents'),

  // Workflows
  getWorkflows: () => request<any>('/workflows'),
  createWorkflow: (name: string, description?: string) =>
    request<any>(`/workflows?name=${name}${description ? `&description=${description}` : ''}`, { method: 'POST' }),
  getWorkflow: (id: string) => request<any>(`/workflows/${id}`),
  getWorkflowStatus: (id: string) => request<any>(`/workflows/${id}/status`),
  executeWorkflow: (id: string) => request<any>(`/workflows/${id}/execute`, { method: 'POST' }),
  createReportPipeline: (config: any) => {
    const params = new URLSearchParams();
    Object.entries(config).forEach(([k, v]) => {
      if (v !== undefined && v !== null) {
        params.append(k, String(v));
      }
    });
    return request<any>(`/workflows/report-pipeline?${params.toString()}`, { method: 'POST' });
  },

  // Reports
  getReports: (params?: string) => request<any>(`/reports${params || ''}`),
  getReport: (id: string) => request<any>(`/reports/${id}`),
  getReportContent: (id: string) => request<any>(`/reports/${id}/content`),
  deleteReport: (id: string) => request<any>(`/reports/${id}`, { method: 'DELETE' }),

  // Alerts
  getAlerts: (params?: string) => request<any>(`/alerts${params || ''}`),
  getAlertStats: () => request<any>('/alerts/stats'),
  resolveAlert: (id: string) => request<any>(`/alerts/${id}/resolve`, { method: 'POST' }),

  // Schedules (managed via workflows for now)
};

export function createWebSocket(): WebSocket {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws`;
  return new WebSocket(wsUrl);
}
