import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from 'antd';
import AppSidebar from './components/AppSidebar';
import AppHeader from './components/AppHeader';
import Dashboard from './pages/Dashboard';
import AgentMonitor from './pages/AgentMonitor';
import WorkflowView from './pages/WorkflowView';
import ReportCenter from './pages/ReportCenter';
import ScheduleMgmt from './pages/ScheduleMgmt';
import AlertHistory from './pages/AlertHistory';
import Settings from './pages/Settings';

const { Content } = Layout;

const App: React.FC = () => {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <AppSidebar />
      <Layout>
        <AppHeader />
        <Content style={{ margin: 24, padding: 24, background: '#fff', borderRadius: 8 }}>
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/agents" element={<AgentMonitor />} />
            <Route path="/workflows" element={<WorkflowView />} />
            <Route path="/reports" element={<ReportCenter />} />
            <Route path="/schedules" element={<ScheduleMgmt />} />
            <Route path="/alerts" element={<AlertHistory />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
};

export default App;
