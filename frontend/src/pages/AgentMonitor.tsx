import React, { useEffect, useState } from 'react';
import { Row, Col, Typography } from 'antd';
import AgentStatusCard from '../components/AgentStatusCard';
import { api } from '../services/api';

const { Title } = Typography;

const AgentMonitor: React.FC = () => {
  const [agents, setAgents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getAgents().then((data) => setAgents(data.agents || [])).catch(console.error).finally(() => setLoading(false));
  }, []);

  if (loading) return <div>Loading...</div>;

  return (
    <div>
      <Title level={4}>Agent Monitor</Title>
      <Row gutter={[16, 16]}>
        {agents.map((agent: any) => (
          <Col span={8} key={agent.role}>
            <AgentStatusCard
              name={agent.name}
              role={agent.role}
              status={agent.status}
              completedTasks={agent.completed_tasks || 0}
              failedTasks={agent.failed_tasks || 0}
              activeTasks={0}
              load={agent.load || 0}
              tools={agent.tools || []}
            />
          </Col>
        ))}
        {agents.length === 0 && <Col span={24}><div style={{ textAlign: 'center', padding: 48, color: '#999' }}>No agents registered</div></Col>}
      </Row>
    </div>
  );
};

export default AgentMonitor;
