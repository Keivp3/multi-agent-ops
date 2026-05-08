"""Data Agent - connects to data sources and extracts raw data."""

import io
import csv
from typing import Any, Optional

import pandas as pd
import httpx

from app.agents.base import BaseAgent
from app.models.task import Task, TaskResult, TaskStatus


class DataAgent(BaseAgent):
    """Agent responsible for data extraction from various sources."""

    def _get_role(self) -> str:
        return "data_agent"

    def _get_description(self) -> str:
        return "Connects to databases, APIs, and CSV files to extract and preprocess raw data"

    def _get_tool_names(self) -> list[str]:
        return ["sql_executor", "api_client", "csv_parser"]

    async def _execute(self, task: Task) -> TaskResult:
        input_data = task.input_data
        source_type = input_data.get("source_type", "csv")

        self.memory.add_short_term("execution_start", {
            "task_id": task.id,
            "source_type": source_type,
        })

        try:
            if source_type == "csv":
                data = await self._extract_csv(input_data)
            elif source_type == "api":
                data = await self._extract_api(input_data)
            elif source_type == "sql":
                data = await self._extract_sql(input_data)
            elif source_type == "sample":
                data = self._generate_sample_data(input_data)
            else:
                return TaskResult(
                    status=TaskStatus.FAILED,
                    error=f"Unsupported source type: {source_type}",
                )

            summary = f"Extracted {len(data)} rows from {source_type} source"
            self.memory.add_short_term("execution_complete", {
                "row_count": len(data),
                "source_type": source_type,
            })

            need_review = input_data.get("need_review", False)
            return TaskResult(
                status=TaskStatus.COMPLETED,
                data=data,
                summary=summary,
                need_review=need_review,
            )

        except Exception as e:
            error_msg = f"Data extraction failed: {str(e)}"
            self.memory.add_short_term("execution_failed", {"error": error_msg})
            return TaskResult(
                status=TaskStatus.FAILED,
                error=error_msg,
            )

    async def _extract_csv(self, config: dict) -> list[dict]:
        """Extract data from a CSV file or URL."""
        file_path = config.get("file_path", "")
        url = config.get("url", "")

        if url:
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                response.raise_for_status()
                content = response.text
                df = pd.read_csv(io.StringIO(content))
        elif file_path:
            df = pd.read_csv(file_path)
        else:
            raise ValueError("Either file_path or url must be provided for CSV source")

        return self._apply_transformations(df, config).to_dict(orient="records")

    async def _extract_api(self, config: dict) -> list[dict]:
        """Extract data from a REST API."""
        url = config.get("url", "")
        method = config.get("method", "GET").upper()
        headers = config.get("headers", {})
        params = config.get("params", {})
        json_body = config.get("json_body", None)
        data_path = config.get("data_path", None)  # JSON path to extract, e.g., "data.items"

        async with httpx.AsyncClient() as client:
            if method == "GET":
                response = await client.get(url, headers=headers, params=params)
            elif method == "POST":
                response = await client.post(url, headers=headers, json=json_body)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            data = response.json()

        # Navigate JSON path if specified
        if data_path:
            for key in data_path.split("."):
                if isinstance(data, dict):
                    data = data.get(key, data)
                elif isinstance(data, list):
                    if key.isdigit():
                        data = data[int(key)]
                    else:
                        break

        if isinstance(data, dict):
            data = [data]
        elif not isinstance(data, list):
            data = [{"value": data}]

        return data

    async def _extract_sql(self, config: dict) -> list[dict]:
        """Extract data via SQL query - placeholder for DB integration."""
        query = config.get("query", "")
        connection_string = config.get("connection_string", "")

        if not query:
            raise ValueError("SQL query is required")

        # In a real implementation, this would connect to a database.
        # For now, return sample data as a placeholder.
        import hashlib
        seed = hashlib.md5(query.encode()).hexdigest()
        n_rows = config.get("sample_rows", 10)

        return self._generate_sample_rows(n_rows, seed)

    def _generate_sample_data(self, config: dict) -> list[dict]:
        """Generate sample data for testing purposes."""
        n_rows = config.get("sample_rows", 20)
        columns = config.get("columns", ["date", "revenue", "users", "orders"])

        return self._generate_sample_rows(n_rows, "sample")

    def _generate_sample_rows(self, n_rows: int, seed: str) -> list[dict]:
        """Generate sample data rows."""
        import random
        from datetime import datetime, timedelta

        rng = random.Random(seed)
        rows = []
        base_date = datetime(2024, 1, 1)

        for i in range(n_rows):
            date = base_date + timedelta(days=i)
            rows.append({
                "date": date.strftime("%Y-%m-%d"),
                "revenue": round(rng.uniform(10000, 50000), 2),
                "cost": round(rng.uniform(5000, 30000), 2),
                "users": rng.randint(500, 5000),
                "orders": rng.randint(50, 500),
                "conversion_rate": round(rng.uniform(0.05, 0.15), 4),
            })

        return rows

    def _apply_transformations(self, df: pd.DataFrame, config: dict) -> pd.DataFrame:
        """Apply preprocessing transformations to the data."""
        # Drop specified columns
        drop_cols = config.get("drop_columns", [])
        if drop_cols:
            df = df.drop(columns=[c for c in drop_cols if c in df.columns])

        # Rename columns
        rename_map = config.get("rename_columns", {})
        if rename_map:
            df = df.rename(columns=rename_map)

        # Handle missing values
        fill_na = config.get("fill_na", {})
        for col, value in fill_na.items():
            if col in df.columns:
                df[col] = df[col].fillna(value)

        return df
