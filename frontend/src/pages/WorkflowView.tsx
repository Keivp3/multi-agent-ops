import React, { useEffect, useState, useCallback } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Modal, Form, Input, Select, InputNumber, message } from 'antd';
import { PlayCircleOutlined, PlusOutlined } from '@ant-design/icons';
import { api } from '../services/api';

const { Title } = Typography;

const WorkflowView: React.FC = () => {
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [pipelineModalOpen, setPipelineModalOpen] = useState(false);
  const [selectedWorkflow, setSelectedWorkflow] = useState<any>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [form] = Form.useForm();
  const [pipelineForm] = Form.useForm();

  const loadWorkflows = useCallback(() => {
    setLoading(true);
    api.getWorkflows().then((data) => setWorkflows(data.workflows || [])).catch(console.error).finally(() => setLoading(false));
  }, []);

  useEffect(loadWorkflows, [loadWorkflows]);

  const handleCreate = async (values: any) => {
    try {
      const result = await api.createWorkflow(values.name, values.description);
      message.success('Workflow created');
      setCreateModalOpen(false);
      form.resetFields();
      loadWorkflows();
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const handleExecute = async (id: string) => {
    try {
      const result = await api.executeWorkflow(id);
      message.success(`Workflow execution: ${result.status}`);
      loadWorkflows();
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const handlePipeline = async (values: any) => {
    try {
      const result = await api.createReportPipeline({
        name: values.name,
        source_type: values.source_type,
        sample_rows: values.sample_rows,
        report_format: values.report_format,
        need_review: values.need_review || false,
      });
      message.success('Report pipeline executed');
      setPipelineModalOpen(false);
      pipelineForm.resetFields();
      loadWorkflows();
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const showDetail = async (id: string) => {
    try {
      const data = await api.getWorkflowStatus(id);
      setSelectedWorkflow(data);
      setDetailVisible(true);
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const columns = [
    { title: 'Name', dataIndex: 'name', key: 'name' },
    { title: 'Status', dataIndex: 'status', key: 'status', render: (s: string) => <Tag color={s === 'completed' ? 'green' : s === 'running' ? 'blue' : s === 'failed' ? 'red' : 'default'}>{s}</Tag> },
    { title: 'Nodes', dataIndex: 'node_count', key: 'node_count' },
    { title: 'Created', dataIndex: 'created_at', key: 'created_at', render: (v: string) => new Date(v).toLocaleString() },
    {
      title: 'Actions', key: 'actions',
      render: (_: any, record: any) => (
        <Space>
          <Button size="small" onClick={() => showDetail(record.id)}>Detail</Button>
          <Button size="small" type="primary" icon={<PlayCircleOutlined />} onClick={() => handleExecute(record.id)}>Run</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>Workflow View</Title>
        <Space>
          <Button icon={<PlusOutlined />} onClick={() => setCreateModalOpen(true)}>Create Workflow</Button>
          <Button type="primary" icon={<PlayCircleOutlined />} onClick={() => setPipelineModalOpen(true)}>Run Report Pipeline</Button>
        </Space>
      </div>

      <Card>
        <Table dataSource={workflows} columns={columns} rowKey="id" loading={loading} pagination={false} />
      </Card>

      {/* Create Workflow Modal */}
      <Modal title="Create Workflow" open={createModalOpen} onCancel={() => setCreateModalOpen(false)} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="description" label="Description">
            <Input.TextArea rows={3} />
          </Form.Item>
        </Form>
      </Modal>

      {/* Report Pipeline Modal */}
      <Modal title="Run Report Pipeline" open={pipelineModalOpen} onCancel={() => setPipelineModalOpen(false)} onOk={() => pipelineForm.submit()} width={500}>
        <Form form={pipelineForm} layout="vertical" onFinish={handlePipeline} initialValues={{ source_type: 'sample', sample_rows: 30, report_format: 'markdown', name: 'Daily Report' }}>
          <Form.Item name="name" label="Report Name" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="source_type" label="Data Source" rules={[{ required: true }]}>
            <Select options={[
              { label: 'Sample Data', value: 'sample' },
              { label: 'CSV File', value: 'csv' },
              { label: 'API', value: 'api' },
              { label: 'SQL', value: 'sql' },
            ]} />
          </Form.Item>
          <Form.Item name="sample_rows" label="Sample Rows">
            <InputNumber min={5} max={1000} />
          </Form.Item>
          <Form.Item name="report_format" label="Report Format">
            <Select options={[
              { label: 'Markdown', value: 'markdown' },
              { label: 'HTML', value: 'html' },
              { label: 'JSON', value: 'json' },
            ]} />
          </Form.Item>
          <Form.Item name="need_review" label="Need Human Review" valuePropName="checked">
            <Select options={[{ label: 'No', value: false }, { label: 'Yes', value: true }]} />
          </Form.Item>
        </Form>
      </Modal>

      {/* Workflow Detail Modal */}
      <Modal title="Workflow Detail" open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={700}>
        {selectedWorkflow && (
          <div>
            <p><strong>Status:</strong> <Tag>{selectedWorkflow.status}</Tag></p>
            <p><strong>Started:</strong> {selectedWorkflow.started_at ? new Date(selectedWorkflow.started_at).toLocaleString() : 'N/A'}</p>
            <p><strong>Completed:</strong> {selectedWorkflow.completed_at ? new Date(selectedWorkflow.completed_at).toLocaleString() : 'N/A'}</p>
            <Title level={5}>Node Statuses</Title>
            {Object.entries(selectedWorkflow.node_statuses || {}).map(([nodeId, status]: [string, any]) => (
              <Card key={nodeId} size="small" style={{ marginBottom: 8 }}>
                <p><strong>Node:</strong> {nodeId}</p>
                <p><strong>Status:</strong> <Tag color={status.status === 'completed' ? 'green' : status.status === 'running' ? 'blue' : status.status === 'failed' ? 'red' : 'default'}>{status.status}</Tag></p>
                {status.error && <p><strong>Error:</strong> {status.error}</p>}
              </Card>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default WorkflowView;
