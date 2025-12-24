/** Axios API client instance. */

import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
apiClient.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    // Handle common errors
    if (error.response) {
      const message =
        error.response.data?.detail || error.response.data?.error || "An error occurred";
      console.error("API Error:", message);
    }
    return Promise.reject(error);
  }
);

// Export API methods
export const exportCSV = async (databaseName: string, queryResult: any) => {
  const exportData = {
    columns: queryResult.columns.map((col: any) => ({
      name: col.name,
      dataType: col.dataType,
    })),
    rows: queryResult.rows,
    rowCount: queryResult.rowCount,
    executionTimeMs: queryResult.executionTimeMs,
    sql: queryResult.sql,
  };

  try {
    const response = await apiClient.post(
      `/api/v1/dbs/${databaseName}/query/export/csv`,
      exportData,
      {
        responseType: 'blob',
      }
    );

    // Create download link
    const blob = new Blob([response.data], {
      type: 'text/csv;charset=utf-8;'
    });
    const link = document.createElement('a');

    // Try to get filename from backend response header
    const contentDisposition = response.headers['content-disposition'];
    let filename = `${databaseName}_query.csv`;

    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename="([^"]+)"/);
      if (filenameMatch) {
        filename = filenameMatch[1];
      }
    }

    // Fallback: generate filename with timestamp in frontend
    if (!filename.includes('_query_')) {
      const now = new Date();
      const yyyy = now.getFullYear();
      const MM = String(now.getMonth() + 1).padStart(2, '0');
      const dd = String(now.getDate()).padStart(2, '0');
      const HH = String(now.getHours()).padStart(2, '0');
      const mm = String(now.getMinutes()).padStart(2, '0');
      const ss = String(now.getSeconds()).padStart(2, '0');
      const timestamp = `${yyyy}${MM}${dd}_${HH}${mm}${ss}`;
      filename = `${databaseName}_query_${timestamp}.csv`;
    }

    link.href = window.URL.createObjectURL(blob);
    link.download = filename;
    link.click();
    window.URL.revokeObjectURL(link.href);
  } catch (error) {
    console.error('CSV export failed:', error);
    throw error;
  }
};

export const exportJSON = async (databaseName: string, queryResult: any) => {
  const exportData = {
    columns: queryResult.columns.map((col: any) => ({
      name: col.name,
      dataType: col.dataType,
    })),
    rows: queryResult.rows,
    rowCount: queryResult.rowCount,
    executionTimeMs: queryResult.executionTimeMs,
    sql: queryResult.sql,
  };

  try {
    const response = await apiClient.post(
      `/api/v1/dbs/${databaseName}/query/export/json`,
      exportData,
      {
        responseType: 'blob',
      }
    );

    // Create download link
    const blob = new Blob([response.data], {
      type: 'application/json;charset=utf-8;'
    });
    const link = document.createElement('a');

    // Try to get filename from backend response header
    const contentDisposition = response.headers['content-disposition'];
    let filename = `${databaseName}_query.json`;

    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename="([^"]+)"/);
      if (filenameMatch) {
        filename = filenameMatch[1];
      }
    }

    // Fallback: generate filename with timestamp in frontend
    if (!filename.includes('_query_')) {
      const now = new Date();
      const yyyy = now.getFullYear();
      const MM = String(now.getMonth() + 1).padStart(2, '0');
      const dd = String(now.getDate()).padStart(2, '0');
      const HH = String(now.getHours()).padStart(2, '0');
      const mm = String(now.getMinutes()).padStart(2, '0');
      const ss = String(now.getSeconds()).padStart(2, '0');
      const timestamp = `${yyyy}${MM}${dd}_${HH}${mm}${ss}`;
      filename = `${databaseName}_query_${timestamp}.json`;
    }

    link.href = window.URL.createObjectURL(blob);
    link.download = filename;
    link.click();
    window.URL.revokeObjectURL(link.href);
  } catch (error) {
    console.error('JSON export failed:', error);
    throw error;
  }
};
