import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu } from 'antd';
import {
  DashboardOutlined,
  RobotOutlined,
  ApartmentOutlined,
  FileTextOutlined,
  ClockCircleOutlined,
  BellOutlined,
  SettingOutlined,
} from '@ant-design/icons';

const { Sider } = Layout;

const menuItems = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/agents', icon: <RobotOutlined />, label: 'Agent Monitor' },
  { key: '/workflows', icon: <ApartmentOutlined />, label: 'Workflow View' },
  { key: '/reports', icon: <FileTextOutlined />, label: 'Report Center' },
  { key: '/schedules', icon: <ClockCircleOutlined />, label: 'Schedules' },
  { key: '/alerts', icon: <BellOutlined />, label: 'Alert History' },
  { key: '/settings', icon: <SettingOutlined />, label: 'Settings' },
];

const AppSidebar: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <Sider width={220} style={{ background: '#fff' }}>
      <div style={{
        height: 64,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        borderBottom: '1px solid #f0f0f0',
        fontWeight: 'bold',
        fontSize: 16,
      }}>
        Multi-Agent Ops
      </div>
      <Menu
        mode="inline"
        selectedKeys={[location.pathname]}
        items={menuItems}
        onClick={({ key }) => navigate(key)}
        style={{ borderRight: 0, marginTop: 8 }}
      />
    </Sider>
  );
};

export default AppSidebar;
