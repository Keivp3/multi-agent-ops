import React, { useEffect, useState, useCallback } from 'react';
import { Card, Table, Tag, Button, Space, Typography, Modal, message, Empty } from 'antd';
import { EyeOutlined, DeleteOutlined, DownloadOutlined } from '@ant-design/icons';
import { api } from '../services/api';

const { Title } = Typography;

const ReportCenter: React.FC = () => {
  const [reports, setReports] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [previewReport, setPreviewReport] = useState<any>(null);
  const [previewVisible, setPreviewVisible] = useState(false);

  const loadReports = useCallback(() => {
    setLoading(true);
    api.getReports().then((data) => setReports(data.reports || [])).catch(console.error).finally(() => setLoading(false));
  }, []);

  useEffect(loadReports, [loadReports]);

  const handlePreview = async (id: string) => {
    try {
      const data = await api.getReport(id);
      setPreviewReport(data);
      setPreviewVisible(true);
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteReport(id);
      message.success('Report deleted');
      loadReports();
    } catch (e: any) {
      message.error(e.message);
    }
  };

  const columns = [
    { title: 'Title', dataIndex: 'title', key: 'title', ellipsis: true },
    { title: 'Format', dataIndex: 'format', key: 'format', render: (f: string) => <Tag>{f}</Tag> },
    { title: 'Status', dataIndex: 'status', key: 'status', render: (s: string) => <Tag color={s === 'completed' ? 'green' : s === 'generating' ? 'blue' : 'red'}>{s}</Tag> },
    { title: 'Quality', dataIndex: 'quality_score', key: 'quality_score', render: (s: number | null) => s !== null && s !== undefined ? `${s}/100` : 'N/A' },
    { title: 'Created', dataIndex: 'created_at', key: 'created_at', render: (v: string) => new Date(v).toLocaleString() },
    {
      title: 'Actions', key: 'actions',
      render: (_: any, record: any) => (
        <Space>
          <Button size="small" icon={<EyeOutlined />} onClick={() => handlePreview(record.id)}>Preview</Button>
          <Button size="small" icon={<DownloadOutlined />} onClick={() => window.open(`/api/reports/${record.id}/download`)}>Download</Button>
          <Button size="small" danger icon={<DeleteOutlined />} onClick={() => handleDelete(record.id)}>Delete</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={4}>Report Center</Title>
      <Card>
        <Table
          dataSource={reports}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: <Empty description="No reports yet. Run a report pipeline to generate reports." /> }}
        />
      </Card>

      <Modal
        title={previewReport?.title || 'Report Preview'}
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={null}
        width={800}
      >
        {previewReport && (
          <div>
            {previewReport.format === 'html' ? (
              <div dangerouslySetInnerHTML={{ __html: previewReport.content }} />
            ) : (
              <pre style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word', maxHeight: 500, overflow: 'auto', background: '#f5f5f5', padding: 16, borderRadius: 4 }}>
                {previewReport.content}
              </pre>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default ReportCenter;
