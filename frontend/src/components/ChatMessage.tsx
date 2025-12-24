/** Chat message component for rendering different message types. */

import React from 'react';
import type { ChatMessage as ChatMessageType } from '../types/chat';
import { Typography, Space, Button, Alert } from 'antd';
import { CheckCircleOutlined } from '@ant-design/icons';
import { QueryResultCard } from './QueryResultCard';

const { Text } = Typography;

interface ChatMessageProps {
  message: ChatMessageType;
  onExportCSV?: () => void;
  onExportJSON?: () => void;
}

// User message component
const UserMessage: React.FC<{ content: string }> = ({ content }) => (
  <div
    style={{
      display: 'flex',
      justifyContent: 'flex-end',
      marginBottom: 16,
    }}
  >
    <div
      style={{
        maxWidth: '70%',
        padding: '12px 16px',
        background: '#1890FF',
        color: '#FFFFFF',
        borderRadius: 8,
        borderBottomRightRadius: 2,
      }}
    >
      <Text style={{ color: '#FFFFFF', fontSize: 14, whiteSpace: 'pre-wrap' }}>
        {content}
      </Text>
    </div>
  </div>
);

// System result message component
const ResultMessage: React.FC<{
  content: string;
  queryResult?: ChatMessageType['queryResult'];
}> = ({ content, queryResult }) => (
  <div style={{ marginBottom: 16 }}>
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        marginBottom: 8,
      }}
    >
      <Text strong style={{ fontSize: 13, color: '#52c41a' }}>
        ✓
      </Text>
      <Text style={{ marginLeft: 8, fontSize: 13 }}>{content}</Text>
    </div>
    {queryResult && <QueryResultCard result={queryResult} />}
  </div>
);

// Export prompt message component
const ExportPromptMessageInternal: React.FC<{
  content: string;
  onExportCSV?: () => void;
  onExportJSON?: () => void;
}> = ({ content, onExportCSV, onExportJSON }) => (
  <div style={{ marginBottom: 16 }}>
    <div
      style={{
        padding: '12px 16px',
        background: '#F0F5FF',
        border: '1px solid #ADC6FF',
        borderRadius: 4,
      }}
    >
      <Space direction="vertical" size={8} style={{ width: '100%' }}>
        <Text style={{ fontSize: 13 }}>{content}</Text>
        {onExportCSV && onExportJSON && (
          <Space>
            <Button size="small" onClick={onExportCSV} type="primary">
              CSV
            </Button>
            <Button size="small" onClick={onExportJSON}>
              JSON
            </Button>
          </Space>
        )}
      </Space>
    </div>
  </div>
);

// Export success message component
const SuccessMessage: React.FC<{ content: string }> = ({ content }) => (
  <div style={{ marginBottom: 16 }}>
    <div
      style={{
        padding: '12px 16px',
        background: '#F6FFED',
        border: '1px solid #B7EB8F',
        borderRadius: 4,
        display: 'flex',
        alignItems: 'center',
      }}
    >
      <CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />
      <Text style={{ fontSize: 13, color: '#52c41a' }}>{content}</Text>
    </div>
  </div>
);

// Error message component
const ErrorMessage: React.FC<{ content: string }> = ({ content }) => (
  <div style={{ marginBottom: 16 }}>
    <Alert
      message="Error"
      description={content}
      type="error"
      showIcon
      style={{ borderWidth: 2 }}
    />
  </div>
);

export const ChatMessage: React.FC<ChatMessageProps> = ({ message, onExportCSV, onExportJSON }) => {
  const renderMessage = () => {
    switch (message.type) {
      case 'user_query':
        return <UserMessage content={message.content} />;

      case 'system_result':
        return <ResultMessage content={message.content} queryResult={message.queryResult} />;

      case 'system_export_prompt':
        return (
          <ExportPromptMessageInternal
            content={message.content}
            onExportCSV={onExportCSV}
            onExportJSON={onExportJSON}
          />
        );

      case 'system_export_success':
        return <SuccessMessage content={message.content} />;

      case 'system_error':
        return <ErrorMessage content={message.content} />;

      default:
        return null;
    }
  };

  return (
    <div className={`chat-message chat-message-${message.type}`}>
      {renderMessage()}
    </div>
  );
};
