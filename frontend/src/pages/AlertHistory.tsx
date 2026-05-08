import React, { useEffect, useState, useCallback } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Row, Col, Statistic, message, Empty } from 'antd';
import { CheckCircleOutlined, ExclamationCircleOutlined } from '@ant-design/icons';
import { api } from '../services/api';

const { Title } = Typography;

const AlertHistory: React.FC = () => {
  const [alerts, setAlerts] = useState<any[]>([]);
  const [stats, setStats] = useState<any>({});
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(() => {
    setLoading(true);
    Promise.all([
      api.getAlerts(),
      api.getAlertStats(),
    ]).then(([alertsData, statsData]) => {
      setAlerts(alertsData.alerts || []);
      setStats(statsData);
    }).catch(console.error).finally(() => setLoading(false));
  }, []);

  useEffect(loadData, [loadData]);

  const handleResolve = async (id: string) => {
    try {
      await api.resolveAlert(id);
      message.success('Alert resolved');
      loadData();
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const columns = [
    { title: 'Type', dataIndex: 'type', key: 'type', render: (t: string) => <Tag>{t}</Tag> },
    { title: 'Severity', dataIndex: 'severity', key: 'severity', render: (s: string) => <Tag color={s === 'high' ? 'red' : s === 'medium' ? 'orange' : 'green'}>{s}</Tag> },
    { title: 'Message', dataIndex: 'message', key: 'message', ellipsis: true },
    { title: 'Time', dataIndex: 'created_at', key: 'created_at', render: (v: string) => v ? new Date(v).toLocaleString() : 'N/A' },
    { title: 'Resolved', dataIndex: 'resolved', key: 'resolved', render: (r: boolean) => r ? <Tag color="green">Resolved</Tag> : <Tag color="red">Active</Tag> },
    {
      title: 'Actions', key: 'actions',
      render: (_: any, record: any) => (
        !record.resolved ? (
          <Button size="small" type="primary" icon={<CheckCircleOutlined />} onClick={() => handleResolve(record.id)}>Resolve</Button>
        ) : null
      ),
    },
  ];

  return (
    <div>
      <Title level={4}>Alert History</Title>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card><Statistic title="Total Alerts" value={stats.total || 0} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="Unresolved" value={stats.unresolved || 0} valueStyle={{ color: '#ff4d4f' }} prefix={<ExclamationCircleOutlined />} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="High Severity" value={(stats.by_severity || {}).high || 0} valueStyle={{ color: '#ff4d4f' }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="Medium Severity" value={(stats.by_severity || {}).medium || 0} valueStyle={{ color: '#faad14' }} /></Card>
        </Col>
      </Row>

      <Card>
        <Table
          dataSource={alerts}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: <Empty description="No alerts recorded" /> }}
        />
      </Card>
    </div>
  );
};

export default AlertHistory;
