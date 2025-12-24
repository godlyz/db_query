/** Chat panel component for conversational query interface. */

import React, { useState, useEffect, useRef } from 'react';
import { Input, Button, message, Spin, Typography } from 'antd';
import { SendOutlined, LoadingOutlined, DeleteOutlined } from '@ant-design/icons';
import { apiClient, exportCSV, exportJSON } from '../services/api';
import { ChatMessage } from './ChatMessage';
import {
  generateMessageId,
  detectUserIntent,
  saveChatToLocalStorage,
  loadChatFromLocalStorage,
  clearChatFromLocalStorage,
} from '../utils/intent-detector';
import type {
  ChatMessage as ChatMessageType,
  PendingExport,
  ChatQueryResult,
} from '../types/chat';

const { TextArea } = Input;
const { Text } = Typography;

interface ChatPanelProps {
  databaseName: string;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({ databaseName }) => {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [pendingExport, setPendingExport] = useState<PendingExport | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load chat history on mount
  useEffect(() => {
    const loaded = loadChatFromLocalStorage();
    if (loaded.length > 0) {
      // Filter out expired export prompts (no pendingExport after refresh)
      const filtered = loaded.filter((msg) => msg.type !== 'system_export_prompt');
      setMessages(filtered);
    }
  }, []);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Save messages to localStorage when they change
  useEffect(() => {
    if (messages.length > 0) {
      saveChatToLocalStorage(messages);
    }
  }, [messages]);

  /**
   * Handle user input send
   */
  const handleSend = async () => {
    if (!input.trim() || !databaseName) {
      message.warning('Please select a database and enter a query');
      return;
    }

    const userText = input.trim();
    setInput('');

    // Add user message
    const userMsg: ChatMessageType = {
      id: generateMessageId(),
      type: 'user_query',
      content: userText,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);

    // Detect intent
    const intent = detectUserIntent(userText, !!pendingExport);

    if (intent === 'new_query' || !pendingExport) {
      await handleNewQuery(userText);
    } else if (intent === 'confirm_export_csv') {
      await handleExportConfirmation('csv');
    } else if (intent === 'confirm_export_json') {
      await handleExportConfirmation('json');
    }
  };

  /**
   * Handle new query (not export confirmation)
   */
  const handleNewQuery = async (prompt: string) => {
    if (!databaseName) {
      message.error('No database selected');
      return;
    }

    setLoading(true);

    try {
      // Step 1: Generate SQL from natural language
      const sqlResponse = await apiClient.post<{ sql: string; explanation: string }>(
        `/api/v1/dbs/${databaseName}/query/natural`,
        { prompt }
      );

      const sql = sqlResponse.data.sql;

      // Step 2: Execute the query
      const queryResponse = await apiClient.post<ChatQueryResult>(
        `/api/v1/dbs/${databaseName}/query`,
        { sql }
      );

      const result = queryResponse.data;

      // Step 3: Add result message
      const resultMsg: ChatMessageType = {
        id: generateMessageId(),
        type: 'system_result',
        content: `查询到 ${result.rowCount} 条数据，耗时 ${result.executionTimeMs}ms`,
        timestamp: new Date(),
        queryResult: result,
      };
      setMessages((prev) => [...prev, resultMsg]);

      // Step 4: Add export prompt (only if there's data)
      if (result.rowCount > 0) {
        const exportPromptMsg: ChatMessageType = {
          id: generateMessageId(),
          type: 'system_export_prompt',
          content: '需要将这些数据导出为 CSV 或 JSON 文件吗？',
          timestamp: new Date(),
          exportPrompt: {
            pendingId: resultMsg.id,
            rowCount: result.rowCount,
          },
        };
        setMessages((prev) => [...prev, exportPromptMsg]);

        // Set pending export
        setPendingExport({
          id: exportPromptMsg.id,
          queryResult: result,
        });
      }
    } catch (error: any) {
      const errorText = error.response?.data?.detail || error.message || '查询失败';
      const errorChatMsg: ChatMessageType = {
        id: generateMessageId(),
        type: 'system_error',
        content: errorText,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorChatMsg]);
    } finally {
      setLoading(false);
    }
  };

  /**
   * Handle export confirmation
   */
  const handleExportConfirmation = async (format: 'csv' | 'json') => {
    if (!pendingExport || !databaseName) {
      message.error('No data to export');
      return;
    }

    setLoading(true);

    try {
      if (format === 'csv') {
        await exportCSV(databaseName, pendingExport.queryResult);
      } else {
        await exportJSON(databaseName, pendingExport.queryResult);
      }

      // Add success message
      const successMsg: ChatMessageType = {
        id: generateMessageId(),
        type: 'system_export_success',
        content: `已导出 ${pendingExport.queryResult.rowCount} 条数据到 ${format.toUpperCase()} 格式`,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, successMsg]);

      // Clear pending export
      setPendingExport(null);
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || error.message || '导出失败';
      const errorChatMsg: ChatMessageType = {
        id: generateMessageId(),
        type: 'system_error',
        content: errorMsg,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorChatMsg]);
    } finally {
      setLoading(false);
    }
  };

  /**
   * Handle keyboard shortcuts
   */
  const handleKeyDown = (e: React.KeyboardEvent) => {
    // Send on Cmd/Ctrl + Enter
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      e.preventDefault();
      handleSend();
    }
    // Clear on Esc
    if (e.key === 'Escape') {
      setInput('');
    }
  };

  /**
   * Clear chat history
   */
  const handleClearHistory = () => {
    setMessages([]);
    setPendingExport(null);
    clearChatFromLocalStorage();
    message.success('Chat history cleared');
  };

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: '#FFFFFF',
      }}
    >
      {/* Messages Area */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '16px',
          background: '#F4EFEA',
        }}
      >
        {messages.length === 0 ? (
          <div
            style={{
              textAlign: 'center',
              padding: '40px 20px',
              color: '#A1A1A1',
            }}
          >
            <p style={{ fontSize: 16, marginBottom: 8 }}>
              💬 开始对话
            </p>
            <p style={{ fontSize: 13 }}>
              输入查询，例如："查一下价格大于50的书"
            </p>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <ChatMessage
                key={msg.id}
                message={msg}
                // Pass export handlers to ExportPromptMessage
                onExportCSV={
                  msg.type === 'system_export_prompt' && pendingExport
                    ? () => handleExportConfirmation('csv')
                    : undefined
                }
                onExportJSON={
                  msg.type === 'system_export_prompt' && pendingExport
                    ? () => handleExportConfirmation('json')
                    : undefined
                }
              />
            ))}
            {loading && (
              <div style={{ textAlign: 'center', padding: '16px' }}>
                <Spin size="small" />
              </div>
            )}
          </>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div
        style={{
          padding: '12px 16px',
          borderTop: '2px solid #000000',
          background: '#FFFFFF',
        }}
      >
        <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
          <Text
            type="secondary"
            style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.04em' }}
          >
            Press Cmd+Enter to send • Esc to clear
          </Text>
          <div style={{ flex: 1 }} />
          <Button
            size="small"
            icon={<DeleteOutlined />}
            onClick={handleClearHistory}
            style={{ fontSize: 11, fontWeight: 700 }}
          >
            Clear
          </Button>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <TextArea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="输入查询或确认导出... (Cmd+Enter 发送)"
            rows={2}
            disabled={loading}
            autoSize={{ minRows: 2, maxRows: 6 }}
            style={{
              fontSize: 14,
              borderWidth: 2,
              borderRadius: 2,
            }}
          />
          <Button
            type="primary"
            icon={loading ? <LoadingOutlined /> : <SendOutlined />}
            onClick={handleSend}
            loading={loading}
            disabled={!input.trim()}
            size="large"
            style={{
              height: 'auto',
              alignSelf: 'flex-end',
              fontWeight: 700,
            }}
          >
            发送
          </Button>
        </div>
      </div>
    </div>
  );
};
