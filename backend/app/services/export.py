"""Export service for server-side CSV and JSON export functionality."""

import csv
import json
import io
from typing import List, Dict, Any, AsyncGenerator
from fastapi import HTTPException, status
from app.models.schemas import QueryResult


class ExportService:
    """Service for handling server-side export operations."""

    @staticmethod
    async def export_csv(query_result: QueryResult) -> AsyncGenerator[bytes, None]:
        """
        Generate CSV export from query result data.

        Args:
            query_result: Query result with columns and rows

        Yields:
            CSV data as bytes for streaming
        """
        try:
            # Create CSV writer with string buffer
            output = io.StringIO()
            writer = csv.writer(output)

            # Write headers - handle both dict and object formats
            headers = []
            for col in query_result.columns:
                if isinstance(col, dict):
                    headers.append(col.get("name", ""))
                else:
                    headers.append(getattr(col, "name", ""))
            writer.writerow(headers)

            # Yield headers first
            yield output.getvalue().encode('utf-8')
            output.seek(0)
            output.truncate(0)

            # Process rows in chunks for memory efficiency
            for row in query_result.rows:
                # Convert row values to CSV format
                csv_row = []
                for header in headers:
                    value = row.get(header, "")
                    # Handle null/undefined values
                    if value is None:
                        csv_row.append("")
                    else:
                        # Convert to string and escape if needed
                        str_value = str(value)
                        # Check if value needs quoting (contains comma, quote, newline)
                        if any(char in str_value for char in [',', '"', '\n', '\r']):
                            str_value = f'"{str_value.replace('"', '""')}"'
                        csv_row.append(str_value)

                writer.writerow(csv_row)

                # Yield chunk if buffer gets large
                if output.tell() > 8192:  # 8KB chunks
                    yield output.getvalue().encode('utf-8')
                    output.seek(0)
                    output.truncate(0)

            # Yield remaining data
            if output.tell() > 0:
                yield output.getvalue().encode('utf-8')

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"CSV export failed: {str(e)}",
            )

    @staticmethod
    async def export_json(query_result: QueryResult) -> AsyncGenerator[bytes, None]:
        """
        Generate JSON export from query result data.

        Args:
            query_result: Query result with columns and rows

        Yields:
            JSON data as bytes for streaming
        """
        try:
            # Start JSON array
            yield b'['

            # Get column names - handle both dict and object formats
            column_names = []
            for col in query_result.columns:
                if isinstance(col, dict):
                    column_names.append(col.get("name", ""))
                else:
                    column_names.append(getattr(col, "name", ""))

            # Process rows with proper JSON formatting
            for i, row in enumerate(query_result.rows):
                # Convert row to JSON object
                json_row = {}
                for col_name in column_names:
                    value = row.get(col_name)
                    # Handle null/undefined values
                    json_row[col_name] = value if value is not None else None

                # Convert to JSON string
                json_str = json.dumps(json_row, ensure_ascii=False)

                # Add comma if not last row
                if i < len(query_result.rows) - 1:
                    json_str += ","

                yield json_str.encode('utf-8')

            # End JSON array
            yield b']'

        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"JSON export failed: {str(e)}",
            )

    @staticmethod
    def validate_export_data(query_result: QueryResult) -> None:
        """
        Validate query result data for export.

        Args:
            query_result: Query result to validate

        Raises:
            HTTPException: If data is invalid for export
        """
        if not query_result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No query result data provided for export",
            )

        if not query_result.columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query result has no columns to export",
            )

        # Note: Empty data sets should be allowed for export
        # if not query_result.rows:
        #     raise HTTPException(
        #         status_code=status.HTTP_400_BAD_REQUEST,
        #         detail="Query result has no rows to export",
        #     )

        # Validate row structure
        for i, row in enumerate(query_result.rows):
            if not isinstance(row, dict):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Row {i} is not a valid dictionary",
                )

            # Get column names - handle both dict and object formats
            column_names = []
            for col in query_result.columns:
                if isinstance(col, dict):
                    column_names.append(col.get("name", ""))
                else:
                    column_names.append(getattr(col, "name", ""))

            # Check that all columns exist in row (even if null)
            for col_name in column_names:
                if col_name not in row:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Column '{col_name}' not found in row {i}",
                    )


# Export service instance
export_service = ExportService()