/** Chat system type definitions for conversational query interface. */

// Message types for the chat system
export type ChatMessageType =
  | 'user_query'              // User's natural language query
  | 'system_result'           // System result with query data
  | 'system_export_prompt'    // Export confirmation prompt
  | 'system_export_success'   // Export success message
  | 'system_error';           // Error message

// Query result data structure (aligned with existing QueryResult)
export interface ChatQueryResult {
  columns: Array<{ name: string; dataType: string }>;
  rows: Array<Record<string, any>>;
  rowCount: number;
  executionTimeMs: number;
  sql: string;
}

// Export prompt data
export interface ExportPromptData {
  pendingId: string;    // Associated result message ID
  rowCount: number;
}

// Single chat message
export interface ChatMessage {
  id: string;
  type: ChatMessageType;
  content: string;
  timestamp: Date;
  queryResult?: ChatQueryResult;
  exportPrompt?: ExportPromptData;
}

// Pending export state
export interface PendingExport {
  id: string;                    // Export prompt message ID
  queryResult: ChatQueryResult;
}

// Chat state (for potential future Context API use)
export interface ChatState {
  messages: ChatMessage[];
  pendingExport: PendingExport | null;
}

// localStorage storage format
export interface ChatStorage {
  messages: ChatMessage[];
  lastUpdated: string;
}
