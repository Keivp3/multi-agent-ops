import React from 'react';
import { Card, Form, Input, InputNumber, Select, Button, Typography, message, Divider, Space } from 'antd';

const { Title } = Typography;

const Settings: React.FC = () => {
  const [llmForm] = Form.useForm();
  const [notifyForm] = Form.useForm();

  const handleSaveLLM = (values: any) => {
    // In production, save to backend config
    console.log('LLM Config:', values);
    message.success('LLM configuration saved');
  };

  const handleSaveNotify = (values: any) => {
    console.log('Notification Config:', values);
    message.success('Notification configuration saved');
  };

  return (
    <div>
      <Title level={4}>Settings</Title>

      <Card title="LLM Configuration" style={{ marginBottom: 16 }}>
        <Form
          form={llmForm}
          layout="vertical"
          onFinish={handleSaveLLM}
          initialValues={{
            provider: 'ollama',
            ollama_url: 'http://localhost:11434',
            ollama_model: 'qwen2.5:7b',
            temperature: 0.7,
            max_tokens: 4096,
          }}
          style={{ maxWidth: 600 }}
        >
          <Form.Item name="provider" label="LLM Provider">
            <Select options={[
              { label: 'Ollama (Local)', value: 'ollama' },
              { label: 'OpenAI Compatible', value: 'openai' },
            ]} />
          </Form.Item>
          <Form.Item name="ollama_url" label="Ollama Base URL">
            <Input placeholder="http://localhost:11434" />
          </Form.Item>
          <Form.Item name="ollama_model" label="Model">
            <Input placeholder="qwen2.5:7b" />
          </Form.Item>
          <Form.Item name="temperature" label="Temperature">
            <InputNumber min={0} max={2} step={0.1} />
          </Form.Item>
          <Form.Item name="max_tokens" label="Max Tokens">
            <InputNumber min={256} max={32768} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit">Save LLM Config</Button>
          </Form.Item>
        </Form>
      </Card>

      <Card title="Notification Settings">
        <Form
          form={notifyForm}
          layout="vertical"
          onFinish={handleSaveNotify}
          initialValues={{ alert_channels: ['log'] }}
          style={{ maxWidth: 600 }}
        >
          <Form.Item name="alert_channels" label="Alert Channels">
            <Select mode="multiple" options={[
              { label: 'Log', value: 'log' },
              { label: 'WeCom', value: 'wecom' },
              { label: 'DingTalk', value: 'dingtalk' },
              { label: 'Email', value: 'email' },
            ]} />
          </Form.Item>
          <Form.Item name="wecom_webhook" label="WeCom Webhook URL">
            <Input placeholder="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=..." />
          </Form.Item>
          <Form.Item name="dingtalk_webhook" label="DingTalk Webhook URL">
            <Input placeholder="https://oapi.dingtalk.com/robot/send?access_token=..." />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit">Save Notification Config</Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default Settings;
