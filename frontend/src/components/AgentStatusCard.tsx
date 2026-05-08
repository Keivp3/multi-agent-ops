import React from 'react';
import { Card, Tag, Progress, Space, Typography } from 'antd';
import {
  CheckCircleOutlined,
  CloseCircleOutlined,
  SyncOutlined,
  MinusCircleOutlined,
} from '@ant-design/icons';

const { Text } = Typography;

interface AgentStatusCardProps {
  name: string;
  role: string;
  status: string;
  completedTasks: number;
  failedTasks: number;
  activeTasks: number;
  load: number;
  tools: string[];
}

const statusConfig: Record<string, { color: string; icon: React.ReactNode }> = {
  idle: { color: 'green', icon: <CheckCircleOutlined /> },
  busy: { color: 'blue', icon: <SyncOutlined spin /> },
  error: { color: 'red', icon: <CloseCircleOutlined /> },
  offline: { color: 'default', icon: <MinusCircleOutlined /> },
};

const AgentStatusCard: React.FC<AgentStatusCardProps> = ({
  name, role, status, completedTasks, failedTasks, activeTasks, load, tools,
}) => {
  const config = statusConfig[status] || statusConfig.offline;
  const total = completedTasks + failedTasks;
  const successRate = total > 0 ? Math.round((completedTasks / total) * 100) : 100;

  return (
    <Card
      size="small"
      title={
        <Space>
          {config.icon}
          <Text strong>{name}</Text>
          <Tag color={config.color}>{status.toUpperCase()}</Tag>
        </Space>
      }
    >
      <Space direction="vertical" style={{ width: '100%' }} size={4}>
        <Text type="secondary">Role: {role}</Text>
        <Text type="secondary">Active Tasks: {activeTasks} / Load: {load}</Text>
        <Space>
          <Text type="success">✓ {completedTasks}</Text>
          <Text type="danger">✗ {failedTasks}</Text>
        </Space>
        <Progress percent={successRate} size="small" status={successRate === 100 ? 'success' : 'active'} />
        <Space size={4} wrap>
          {tools.map((t) => <Tag key={t}>{t}</Tag>)}
        </Space>
      </Space>
    </Card>
  );
};

export default AgentStatusCard;
