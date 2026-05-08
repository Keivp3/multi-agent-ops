"""Analysis Agent - performs metric calculations, trend analysis, and anomaly detection."""

from typing import Any, Optional

import pandas as pd
import numpy as np

from app.agents.base import BaseAgent
from app.models.task import Task, TaskResult, TaskStatus


class AnalysisAgent(BaseAgent):
    """Agent responsible for data analysis and metric computation."""

    def _get_role(self) -> str:
        return "analysis_agent"

    def _get_description(self) -> str:
        return "Performs metric calculations, trend analysis, YoY/MoM comparisons, and data aggregation"

    def _get_tool_names(self) -> list[str]:
        return ["data_analysis_toolkit", "statistical_calculator"]

    def _requires_llm(self) -> bool:
        return True

    async def _execute(self, task: Task) -> TaskResult:
        input_data = task.input_data
        raw_data = input_data.get("data", [])
        metrics_config = input_data.get("metrics", [])
        analysis_type = input_data.get("analysis_type", "summary")

        if not raw_data:
            return TaskResult(
                status=TaskStatus.FAILED,
                error="No data provided for analysis",
            )

        df = pd.DataFrame(raw_data)

        try:
            if analysis_type == "summary":
                result = self._compute_summary(df, metrics_config)
            elif analysis_type == "trend":
                result = self._compute_trend(df, metrics_config)
            elif analysis_type == "comparison":
                result = self._compute_comparison(df, metrics_config)
            elif analysis_type == "anomaly":
                result = self._detect_anomalies(df, metrics_config)
            elif analysis_type == "full":
                result = self._full_analysis(df, metrics_config)
            else:
                return TaskResult(
                    status=TaskStatus.FAILED,
                    error=f"Unknown analysis type: {analysis_type}",
                )

            # Generate LLM interpretation if available
            interpretation = ""
            if self.llm:
                try:
                    interpretation = await self._generate_interpretation(result, analysis_type)
                except Exception as e:
                    interpretation = f"(LLM interpretation unavailable: {e})"

            need_review = input_data.get("need_review", False)
            return TaskResult(
                status=TaskStatus.COMPLETED,
                data={
                    "analysis_type": analysis_type,
                    "metrics": result,
                    "interpretation": interpretation,
                    "row_count": len(df),
                    "columns": list(df.columns),
                },
                summary=f"Analysis complete: {analysis_type} with {len(result)} metrics",
                need_review=need_review,
            )

        except Exception as e:
            error_msg = f"Analysis failed: {str(e)}"
            return TaskResult(status=TaskStatus.FAILED, error=error_msg)

    def _compute_summary(self, df: pd.DataFrame,
                         metrics: list[dict]) -> list[dict]:
        """Compute summary statistics for specified metrics."""
        results = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for metric in metrics:
            column = metric.get("column")
            agg_type = metric.get("aggregation", "sum")
            label = metric.get("label", column)

            if column and column in df.columns:
                if agg_type == "sum":
                    value = float(df[column].sum())
                elif agg_type == "avg" or agg_type == "mean":
                    value = float(df[column].mean())
                elif agg_type == "count":
                    value = int(df[column].count())
                elif agg_type == "max":
                    value = float(df[column].max())
                elif agg_type == "min":
                    value = float(df[column].min())
                elif agg_type == "median":
                    value = float(df[column].median())
                elif agg_type == "std":
                    value = float(df[column].std())
                elif agg_type == "var":
                    value = float(df[column].var())
                else:
                    value = float(df[column].sum())

                results.append({
                    "column": column,
                    "label": label or column,
                    "aggregation": agg_type,
                    "value": round(value, 4) if isinstance(value, float) else value,
                })

        # Compute summary for all numeric columns if no specific metrics requested
        if not metrics and len(numeric_cols) > 0:
            for col in numeric_cols[:10]:
                results.append({
                    "column": col,
                    "label": col,
                    "aggregation": "sum",
                    "value": round(float(df[col].sum()), 4),
                })
                results.append({
                    "column": col,
                    "label": f"{col}_avg",
                    "aggregation": "avg",
                    "value": round(float(df[col].mean()), 4),
                })

        return results

    def _compute_trend(self, df: pd.DataFrame, metrics: list[dict]) -> list[dict]:
        """Compute trend analysis with moving averages."""
        results = []
        date_col = self._find_date_column(df)

        if date_col:
            df[date_col] = pd.to_datetime(df[date_col])
            df = df.sort_values(date_col)

        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols[:5]:
            values = df[col].values.astype(float)
            if len(values) < 2:
                continue

            # Linear trend
            x = np.arange(len(values))
            slope, intercept = np.polyfit(x, values, 1)
            trend_line = slope * x + intercept

            # Moving averages
            ma_3 = pd.Series(values).rolling(window=min(3, len(values))).mean().tolist()
            ma_7 = pd.Series(values).rolling(window=min(7, len(values))).mean().tolist()

            # Growth rate
            if values[0] != 0:
                total_growth = ((values[-1] - values[0]) / values[0]) * 100
            else:
                total_growth = 0.0

            results.append({
                "column": col,
                "trend_direction": "up" if slope > 0 else ("down" if slope < 0 else "flat"),
                "slope": round(float(slope), 4),
                "total_growth_pct": round(float(total_growth), 2),
                "min": round(float(np.min(values)), 4),
                "max": round(float(np.max(values)), 4),
                "mean": round(float(np.mean(values)), 4),
                "recent_trend": self._get_recent_trend(values),
            })

        return results

    def _compute_comparison(self, df: pd.DataFrame, metrics: list[dict]) -> list[dict]:
        """Compute period-over-period comparisons."""
        results = []
        date_col = self._find_date_column(df)

        if not date_col:
            return self._compute_summary(df, metrics)

        df[date_col] = pd.to_datetime(df[date_col])
        period = metrics[0].get("period", "monthly") if metrics else "monthly"

        if period == "daily":
            df["period"] = df[date_col].dt.date
        elif period == "weekly":
            df["period"] = df[date_col].dt.isocalendar().week.astype(str)
        elif period == "monthly":
            df["period"] = df[date_col].dt.to_period("M").astype(str)
        elif period == "quarterly":
            df["period"] = df[date_col].dt.to_period("Q").astype(str)

        numeric_cols = df.select_dtypes(include=[np.number]).columns
        grouped = df.groupby("period")[numeric_cols].sum()

        if len(grouped) >= 2:
            for col in numeric_cols[:5]:
                values = grouped[col].values
                current = float(values[-1])
                previous = float(values[-2])

                if previous != 0:
                    change_pct = ((current - previous) / previous) * 100
                else:
                    change_pct = 0.0

                results.append({
                    "column": col,
                    "current_period": str(grouped.index[-1]),
                    "previous_period": str(grouped.index[-2]) if len(grouped) >= 2 else None,
                    "current_value": round(current, 4),
                    "previous_value": round(previous, 4),
                    "change_pct": round(float(change_pct), 2),
                    "direction": "up" if change_pct > 0 else ("down" if change_pct < 0 else "flat"),
                })

        return results

    def _detect_anomalies(self, df: pd.DataFrame, metrics: list[dict]) -> list[dict]:
        """Detect anomalies in the data using statistical methods."""
        results = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        threshold = metrics[0].get("threshold", 2.0) if metrics else 2.0

        for col in numeric_cols[:5]:
            values = df[col].values.astype(float)
            if len(values) < 3:
                continue

            mean = np.mean(values)
            std = np.std(values)

            if std == 0:
                continue

            z_scores = np.abs((values - mean) / std)
            anomaly_indices = np.where(z_scores > threshold)[0]

            for idx in anomaly_indices:
                results.append({
                    "column": col,
                    "row_index": int(idx),
                    "value": round(float(values[idx]), 4),
                    "expected": round(float(mean), 4),
                    "z_score": round(float(z_scores[idx]), 4),
                    "severity": "high" if z_scores[idx] > 3 * threshold else "medium",
                })

        # Sort by z-score descending
        results.sort(key=lambda x: x["z_score"], reverse=True)
        return results

    def _full_analysis(self, df: pd.DataFrame, metrics: list[dict]) -> dict[str, Any]:
        """Run a full analysis pipeline."""
        return {
            "summary": self._compute_summary(df, metrics),
            "trend": self._compute_trend(df, metrics),
            "comparison": self._compute_comparison(df, metrics),
            "anomalies": self._detect_anomalies(df, metrics),
            "data_profile": self._generate_data_profile(df),
        }

    def _generate_data_profile(self, df: pd.DataFrame) -> dict[str, Any]:
        """Generate a data profile."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        profile = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": list(df.columns),
            "numeric_columns": list(numeric_cols),
            "missing_values": {},
        }

        for col in df.columns:
            missing = int(df[col].isna().sum())
            if missing > 0:
                profile["missing_values"][col] = missing

        return profile

    def _find_date_column(self, df: pd.DataFrame) -> Optional[str]:
        """Find the first date-like column."""
        for col in df.columns:
            if col.lower() in ("date", "day", "month", "year", "timestamp", "datetime", "time"):
                return col
        # Try to detect date columns
        for col in df.columns:
            try:
                pd.to_datetime(df[col])
                return col
            except (ValueError, TypeError):
                continue
        return None

    def _get_recent_trend(self, values: np.ndarray) -> str:
        """Describe the recent trend of a value series."""
        if len(values) < 3:
            return "insufficient_data"
        recent = values[-3:]
        if recent[2] > recent[0]:
            return "increasing"
        elif recent[2] < recent[0]:
            return "decreasing"
        return "stable"

    async def _generate_interpretation(self, results: list[dict],
                                        analysis_type: str) -> str:
        """Generate a natural language interpretation of analysis results."""
        prompt = f"Analyze the following {analysis_type} results and provide a brief business interpretation:\n{results}\n\nFocus on key insights."
        return await self._call_llm(
            prompt,
            system_prompt="You are a data analyst. Provide concise, actionable interpretations of data analysis results.",
        )
