/** Intent detection utility for chat system. */

import type { ChatMessage, ChatStorage } from '../types/chat';

export type IntentType =
  | 'confirm_export_csv'
  | 'confirm_export_json'
  | 'new_query'
  | 'unknown';

/**
 * Detect user intent from input text.
 * This is a simple keyword-based approach that works well for export confirmations.
 *
 * @param input - User's input text
 * @param hasPendingExport - Whether there's a pending export confirmation
 * @returns Detected intent type
 */
export function detectUserIntent(
  input: string,
  hasPendingExport: boolean
): IntentType {
  const normalized = input.toLowerCase().trim();

  // Export confirmation keywords (Chinese and English)
  const csvConfirm = [
    'csv',
    '是',
    'yes',
    '要',
    '好的',
    'ok',
    '确认',
    '导出csv',
    '导出',
    '来',
    '吧',
    '那就',
  ];
  const jsonConfirm = ['json', '导出json'];

  // Only check for export confirmation if there's a pending export
  if (hasPendingExport) {
    if (csvConfirm.some((k) => normalized.includes(k))) {
      return 'confirm_export_csv';
    }
    if (jsonConfirm.some((k) => normalized.includes(k))) {
      return 'confirm_export_json';
    }
  }

  // Everything else is treated as a new query
  return 'new_query';
}

/**
 * Generate a unique ID for chat messages.
 */
export function generateMessageId(): string {
  return `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Format timestamp for display.
 */
export function formatTimestamp(date: Date): string {
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);

  if (diffMins < 1) {
    return '刚刚';
  } else if (diffMins < 60) {
    return `${diffMins}分钟前`;
  } else if (diffMins < 1440) {
    const hours = Math.floor(diffMins / 60);
    return `${hours}小时前`;
  } else {
    return date.toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
    });
  }
}

/**
 * Save chat messages to localStorage.
 */
export function saveChatToLocalStorage(messages: ChatMessage[]): void {
  try {
    const storage: ChatStorage = {
      messages,
      lastUpdated: new Date().toISOString(),
    };
    localStorage.setItem('chat_history', JSON.stringify(storage));
  } catch (error) {
    console.error('Failed to save chat history:', error);
  }
}

/**
 * Load chat messages from localStorage.
 */
export function loadChatFromLocalStorage(): ChatMessage[] {
  try {
    const stored = localStorage.getItem('chat_history');
    if (!stored) return [];

    const storage: ChatStorage = JSON.parse(stored);

    // Convert timestamp strings back to Date objects
    return storage.messages.map((msg) => ({
      ...msg,
      timestamp: new Date(msg.timestamp),
    }));
  } catch (error) {
    console.error('Failed to load chat history:', error);
    return [];
  }
}

/**
 * Clear chat history from localStorage.
 */
export function clearChatFromLocalStorage(): void {
  try {
    localStorage.removeItem('chat_history');
  } catch (error) {
    console.error('Failed to clear chat history:', error);
  }
}
