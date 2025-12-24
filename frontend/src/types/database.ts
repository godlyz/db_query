/** Database connection types. */

export type DatabaseType = "postgresql" | "mysql";

export interface DatabaseConnection {
  name: string;
  url: string;
  db_type: DatabaseType;
  description?: string | null;
  createdAt: string;
  updatedAt: string;
  lastConnectedAt?: string | null;
  status: "active" | "inactive" | "error";
}

export interface DatabaseConnectionInput {
  url: string;
  db_type: DatabaseType;
  description?: string | null;
}
