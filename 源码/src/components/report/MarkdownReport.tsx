import React from 'react';
import { Typography } from 'antd';
import ReactMarkdown from 'react-markdown';

const { Text } = Typography;

interface MarkdownReportProps {
  content: string;
}

const MarkdownReport: React.FC<MarkdownReportProps> = ({ content }) => {
  return (
    <div style={{
      padding: 24,
      background: '#fff',
      borderRadius: 8,
      lineHeight: 1.8,
      fontSize: 14,
    }}>
      <ReactMarkdown
        components={{
          h1: ({ children }) => <h1 style={{ borderBottom: '1px solid #f0f0f0', paddingBottom: 8 }}>{children}</h1>,
          h2: ({ children }) => <h2 style={{ borderBottom: '1px solid #f0f0f0', paddingBottom: 8, marginTop: 24 }}>{children}</h2>,
          table: ({ children }) => (
            <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 16 }}>
              {children}
            </table>
          ),
          th: ({ children }) => (
            <th style={{ padding: '8px 12px', background: '#fafafa', border: '1px solid #f0f0f0', textAlign: 'left' }}>
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td style={{ padding: '8px 12px', border: '1px solid #f0f0f0' }}>{children}</td>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
};

export default MarkdownReport;
