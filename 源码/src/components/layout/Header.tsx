import React from 'react';
import { Layout, Space, Badge, Typography } from 'antd';
import {
  BellOutlined,
  QuestionCircleOutlined,
  BookOutlined,
} from '@ant-design/icons';

const { Header: AntHeader } = Layout;
const { Text } = Typography;

const Header: React.FC = () => {
  return (
    <AntHeader
      style={{
        background: '#fff',
        padding: '0 24px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid #f0f0f0',
        height: 56,
        position: 'sticky',
        top: 0,
        zIndex: 100,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <div
          style={{
            width: 32,
            height: 32,
            borderRadius: 8,
            background: 'linear-gradient(135deg, #1677ff, #0958d9)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontWeight: 700,
            fontSize: 14,
          }}
        >
          评
        </div>
        <Text strong style={{ fontSize: 16 }}>复杂指令多轮外呼对话评测系统</Text>
      </div>

      <Space size={20}>
        <Space style={{ cursor: 'pointer', color: '#595959' }}>
          <QuestionCircleOutlined />
          <span>帮助</span>
        </Space>
        <Space style={{ cursor: 'pointer', color: '#595959' }}>
          <BookOutlined />
          <span>文档</span>
        </Space>
        <Badge count={3} size="small">
          <BellOutlined style={{ fontSize: 18, cursor: 'pointer', color: '#595959' }} />
        </Badge>
        <Text type="secondary">本地评测工作台</Text>
      </Space>
    </AntHeader>
  );
};

export default Header;
