import React from 'react';
import { Layout, Menu } from 'antd';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  ApiOutlined,
  PlusCircleOutlined,
  UnorderedListOutlined,
} from '@ant-design/icons';

const { Sider } = Layout;

const menuItems = [
  { key: '/tasks/new', icon: <PlusCircleOutlined />, label: '新建评测任务' },
  { key: '/tasks', icon: <UnorderedListOutlined />, label: '任务列表' },
  { key: '/agent-configs', icon: <ApiOutlined />, label: '被测 Agent 配置' },
];

const Sidebar: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const getSelectedKey = () => {
    const path = location.pathname;
    if (path === '/tasks/new') return '/tasks/new';
    if (path === '/agent-configs') return '/agent-configs';
    if (path === '/tasks') return '/tasks';
    return '/tasks';
  };

  return (
    <Sider
      width={220}
      style={{
        background: '#fff',
        borderRight: '1px solid #f0f0f0',
        height: 'calc(100vh - 56px)',
        position: 'sticky',
        top: 56,
        overflow: 'auto',
      }}
    >
      <Menu
        mode="inline"
        selectedKeys={[getSelectedKey()]}
        items={menuItems}
        onClick={({ key }) => navigate(key)}
        style={{ border: 'none', padding: '8px 0' }}
      />
    </Sider>
  );
};

export default Sidebar;
