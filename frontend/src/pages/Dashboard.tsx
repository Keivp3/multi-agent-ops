import React, { useEffect, useState } from 'react';
import { Row, Col, Card, Statistic, Table, Tag, Space, Typography } from 'antd';
import {
  CheckCircleOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  SyncOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { api } from '../services/api';

const { Title } = Typography;

const Dashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getDashboard().then(setData).catch(console.error).finally(() => setLoading(false));
  }, []);

  if (loading) return <div>Loading...</div>;
  if (!data) return <div>Failed to load dashboard data</div>;

  const taskStats = data.task_statuses || {};
  const agents = data.agents || [];

  const pieChartOption = {
    title: { text: 'Task Distribution', left: 'center' },
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      data: Object.entries(taskStats).map(([k, v]) => ({
        name: k,
        value: v,
      })),
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.5)' } },
    }],
  };

  const barChartOption = {
    title: { text: 'Agent Task Completion', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: agents.map((a: any) => a.name) },
    yAxis: { type: 'value' },
    series: [
      { name: 'Completed', type: 'bar', data: agents.map((a: any) => a.completed_tasks || 0), itemStyle: { color: '#52c41a' } },
      { name: 'Failed', type: 'bar', data: agents.map((a: any) => a.failed_tasks || 0), itemStyle: { color: '#ff4d4f' } },
    ],
  };

  const statusColumns = [
    { title: 'Status', dataIndex: 'status', key: 'status', render: (s: string) => <Tag>{s}</Tag> },
    { title: 'Count', dataIndex: 'count', key: 'count' },
  ];

  const statusData = Object.entries(taskStats).map(([k, v]) => ({ key: k, status: k, count: v }));

  return (
    <div>
      <Title level={4}>Dashboard</Title>

      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card><Statistic title="Total Tasks" value={data.total_tasks || 0} prefix={<FileTextOutlined />} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="Active Workflows" value={data.active_workflows || 0} prefix={<SyncOutlined spin />} valueStyle={{ color: '#1890ff' }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="Completed" value={taskStats['completed'] || 0} prefix={<CheckCircleOutlined />} valueStyle={{ color: '#52c41a' }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="Failed" value={taskStats['failed'] || 0} prefix={<CloseCircleOutlined />} valueStyle={{ color: '#ff4d4f' }} /></Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card>
            <ReactECharts option={pieChartOption} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col span={12}>
          <Card>
            <ReactECharts option={barChartOption} style={{ height: 300 }} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={8}>
          <Card title="Task Status Breakdown">
            <Table dataSource={statusData} columns={statusColumns} pagination={false} size="small" />
          </Card>
        </Col>
        <Col span={16}>
          <Card title="Agent Status">
            <Row gutter={[8, 8]}>
              {agents.map((agent: any) => (
                <Col span={8} key={agent.role}>
                  <Card size="small">
                    <Statistic
                      title={agent.name}
                      value={`${agent.completed_tasks || 0} / ${(agent.completed_tasks || 0) + (agent.failed_tasks || 0)}`}
                      suffix="tasks"
                    />
                    <Tag color={agent.status === 'idle' ? 'green' : agent.status === 'busy' ? 'blue' : 'red'}>
                      {agent.status}
                    </Tag>
                  </Card>
                </Col>
              ))}
            </Row>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;
