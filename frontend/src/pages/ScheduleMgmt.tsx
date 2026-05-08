import React, { useState } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Modal, Form, Input, InputNumber, Select, message, Empty } from 'antd';
import { PlusOutlined, PauseCircleOutlined, PlayCircleOutlined, DeleteOutlined } from '@ant-design/icons';
import { api } from '../services/api';

const { Title } = Typography;

const ScheduleMgmt: React.FC = () => {
  const [schedules] = useState<any[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  const handleCreate = async (values: any) => {
    try {
      const result = await api.createReportPipeline({
        name: values.name,
        source_type: values.source_type || 'sample',
        sample_rows: values.sample_rows || 30,
        report_format: values.report_format || 'markdown',
        schedule_cron: values.cron_expression,
      });
      message.success(`Scheduled pipeline created: ${result.workflow_id}`);
      setModalOpen(false);
      form.resetFields();
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const columns = [
    { title: 'Name', dataIndex: 'name', key: 'name' },
    { title: 'Type', dataIndex: 'type', key: 'type', render: (t: string) => <Tag>{t}</Tag> },
    { title: 'Expression', dataIndex: 'expression', key: 'expression' },
    { title: 'Created', dataIndex: 'created_at', key: 'created_at', render: (v: string) => v ? new Date(v).toLocaleString() : 'N/A' },
    {
      title: 'Actions', key: 'actions',
      render: () => (
        <Space>
          <Button size="small" icon={<PauseCircleOutlined />}>Pause</Button>
          <Button size="small" icon={<DeleteOutlined />} danger>Delete</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>Schedule Management</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>Create Schedule</Button>
      </div>

      <Card>
        <Table
          dataSource={schedules}
          columns={columns}
          rowKey="id"
          pagination={false}
          locale={{ emptyText: <Empty description="No schedules configured. Create a schedule to automate report generation." /> }}
        />
      </Card>

      <Modal title="Create Schedule" open={modalOpen} onCancel={() => setModalOpen(false)} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={handleCreate} initialValues={{ source_type: 'sample', sample_rows: 30, report_format: 'markdown' }}>
          <Form.Item name="name" label="Task Name" rules={[{ required: true }]}>
            <Input placeholder="e.g., Daily Sales Report" />
          </Form.Item>
          <Form.Item name="cron_expression" label="Cron Expression" rules={[{ required: true }]}>
            <Input placeholder="e.g., 0 9 * * * (every day at 9 AM)" />
          </Form.Item>
          <Form.Item name="source_type" label="Data Source">
            <Select options={[{ label: 'Sample Data', value: 'sample' }, { label: 'CSV', value: 'csv' }]} />
          </Form.Item>
          <Form.Item name="sample_rows" label="Sample Rows">
            <InputNumber min={5} max={1000} />
          </Form.Item>
          <Form.Item name="report_format" label="Report Format">
            <Select options={[{ label: 'Markdown', value: 'markdown' }, { label: 'HTML', value: 'html' }, { label: 'JSON', value: 'json' }]} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default ScheduleMgmt;
