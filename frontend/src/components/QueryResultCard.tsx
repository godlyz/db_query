/** Query result card component for displaying table results in chat messages. */

import React from 'react';
import { Table, Typography, Space } from 'antd';
import type { ChatQueryResult } from '../types/chat';

const { Text } = Typography;

interface QueryResultCardProps {
  result: ChatQueryResult;
}

export const QueryResultCard: React.FC<QueryResultCardProps> = ({ result }) => {
  // Build table columns from query result
  const columns = result.columns.map((col) => ({
    title: col.name,
    dataIndex: col.name,
    key: col.name,
    ellipsis: true,
    width: 150,
  }));

  return (
    <div
      style={{
        border: '2px solid #000000',
        borderRadius: 2,
        background: '#FFFFFF',
        overflow: 'hidden',
      }}
    >
      {/* Result Header */}
      <div
        style={{
          padding: '12px 16px',
          background: '#FFDE00',
          borderBottom: '2px solid #000000',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <Space>
          <Text strong style={{ fontSize: 12, textTransform: 'uppercase' }}>
            Query Results
          </Text>
          <Text type="secondary" style={{ fontSize: 11 }}>
            • {result.rowCount} rows • {result.executionTimeMs}ms
          </Text>
        </Space>
      </div>

      {/* Table */}
      <Table
        columns={columns}
        dataSource={result.rows}
        rowKey={(_record, index) => index?.toString() || '0'}
        pagination={{
          pageSize: 10,
          showSizeChanger: false,
          showTotal: (total) => `${total} rows`,
          hideOnSinglePage: true,
          size: 'small',
        }}
        scroll={{ x: 'max-content', y: 400 }}
        size="small"
        bordered
        style={{ margin: 0 }}
      />

      {/* SQL Preview */}
      <div
        style={{
          padding: '8px 16px',
          background: '#F5F5F5',
          borderTop: '1px solid #D9D9D9',
        }}
      >
        <Text
          code
          style={{
            fontSize: 11,
            fontFamily: 'monospace',
            display: 'block',
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-all',
          }}
        >
          {result.sql}
        </Text>
      </div>
    </div>
  );
};
