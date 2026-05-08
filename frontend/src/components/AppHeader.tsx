import React, { useEffect, useState } from 'react';
import { Layout, Tag, Badge, Space } from 'antd';
import { api, createWebSocket } from '../services/api';

const { Header } = Layout;

const AppHeader: React.FC = () => {
  const [status, setStatus] = useState('connecting');
  const [taskCount, setTaskCount] = useState(0);

  useEffect(() => {
    // Check health on mount
    api.healthCheck().then((data) => {
      setStatus(data.status === 'healthy' ? 'connected' : 'error');
    }).catch(() => setStatus('error'));

    // Listen for WebSocket updates
    const ws = createWebSocket();
    ws.onopen = () => setStatus('connected');
    ws.onclose = () => setStatus('connecting');
    ws.onerror = () => setStatus('error');
    ws.onmessage = (event) => {
      try {
        const { event: evt, data } = JSON.parse(event.data);
        if (evt === 'task_started' || evt === 'task_completed') {
          setTaskCount((c) => evt === 'task_started' ? c + 1 : Math.max(0, c - 1));
        }
      } catch {}
    };

    return () => ws.close();
  }, []);

  const statusColor = status === 'connected' ? 'green' : status === 'connecting' ? 'orange' : 'red';
  const statusText = status === 'connected' ? 'Connected' : status === 'connecting' ? 'Connecting' : 'Error';

  return (
    <Header style={{
      background: '#fff',
      padding: '0 24px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'flex-end',
      borderBottom: '1px solid #f0f0f0',
      height: 64,
    }}>
      <Space size="middle">
        <Badge count={taskCount} overflowCount={999} showZero>
          <Tag>Active Tasks</Tag>
        </Badge>
        <Tag color={statusColor}>{statusText}</Tag>
      </Space>
    </Header>
  );
};

export default AppHeader;
