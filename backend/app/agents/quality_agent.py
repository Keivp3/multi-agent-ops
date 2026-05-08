"""Quality Agent - validates data quality and report accuracy."""

from typing import Any, Optional

import pandas as pd
import numpy as np

from app.agents.base import BaseAgent
from app.models.task import Task, TaskResult, TaskStatus


class QualityAgent(BaseAgent):
    """Agent responsible for data quality validation."""

    def _get_role(self) -> str:
        return "quality_agent"

    def _get_description(self) -> str:
        return "Validates data quality: null checks, outlier detection, format validation, and accuracy"

    def _get_tool_names(self) -> list[str]:
        return ["quality_rules_engine", "validation_scripts"]

    def _requires_llm(self) -> bool:
        return True

    async def _execute(self, task: Task) -> TaskResult:
        input_data = task.input_data
        data = input_data.get("data", [])
        rules = input_data.get("rules", None)
        check_type = input_data.get("check_type", "full")

        if not data:
            return TaskResult(
                status=TaskStatus.FAILED,
                error="No data provided for quality check",
            )

        df = pd.DataFrame(data)

        try:
            results = {}
            overall_score = 100.0
            issues = []

            if check_type in ("null", "full"):
                null_result = self._check_null_values(df)
                results["null_check"] = null_result
                overall_score -= null_result["score_deduction"]
                issues.extend(null_result["issues"])

            if check_type in ("outlier", "full"):
                outlier_result = self._check_outliers(df)
                results["outlier_check"] = outlier_result
                overall_score -= outlier_result["score_deduction"]
                issues.extend(outlier_result["issues"])

            if check_type in ("format", "full"):
                format_result = self._check_formats(df, rules or {})
                results["format_check"] = format_result
                overall_score -= format_result["score_deduction"]
                issues.extend(format_result["issues"])

            if check_type in ("consistency", "full"):
                consistency_result = self._check_consistency(df)
                results["consistency_check"] = consistency_result
                overall_score -= consistency_result["score_deduction"]
                issues.extend(consistency_result["issues"])

            overall_score = max(0.0, round(overall_score, 2))

            # Generate quality report
            quality_summary = (
                f"Data quality score: {overall_score}/100. "
                f"Found {len(issues)} issues: "
                f"{sum(1 for i in issues if i['severity'] == 'high')} high, "
                f"{sum(1 for i in issues if i['severity'] == 'medium')} medium, "
                f"{sum(1 for i in issues if i['severity'] == 'low')} low severity."
            )

            # LLM-based quality assessment
            assessment = ""
            if self.llm and issues:
                try:
                    assessment = await self._generate_assessment(quality_summary, issues)
                except Exception as e:
                    assessment = f"(Quality assessment unavailable: {e})"

            need_review = overall_score < 60.0 or input_data.get("need_review", False)
            return TaskResult(
                status=TaskStatus.COMPLETED,
                data={
                    "quality_score": overall_score,
                    "checks": results,
                    "issues": issues,
                    "summary": quality_summary,
                    "assessment": assessment,
                    "passed": overall_score >= 70.0,
                },
                summary=quality_summary,
                need_review=need_review,
            )

        except Exception as e:
            return TaskResult(
                status=TaskStatus.FAILED,
                error=f"Quality check failed: {str(e)}",
            )

    def _check_null_values(self, df: pd.DataFrame) -> dict:
        """Check for null/missing values in the data."""
        issues = []
        deduction = 0.0
        total_cells = df.size

        for col in df.columns:
            null_count = int(df[col].isna().sum())
            if null_count > 0:
                null_pct = (null_count / len(df)) * 100
                severity = "high" if null_pct > 20 else ("medium" if null_pct > 10 else "low")
                deduction += null_pct * 0.5
                issues.append({
                    "type": "null_value",
                    "column": col,
                    "count": null_count,
                    "percentage": round(null_pct, 2),
                    "severity": severity,
                })

        return {
            "score_deduction": min(deduction, 30),
            "issues": issues,
            "total_null": sum(i["count"] for i in issues),
            "null_rate": round(sum(i["count"] for i in issues) / max(total_cells, 1) * 100, 2),
        }

    def _check_outliers(self, df: pd.DataFrame) -> dict:
        """Check for outliers using IQR method."""
        issues = []
        deduction = 0.0
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            values = df[col].dropna().values
            if len(values) < 4:
                continue

            q1 = np.percentile(values, 25)
            q3 = np.percentile(values, 75)
            iqr = q3 - q1

            if iqr == 0:
                continue

            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

            outliers = values[(values < lower) | (values > upper)]
            if len(outliers) > 0:
                outlier_pct = (len(outliers) / len(values)) * 100
                severity = "high" if outlier_pct > 10 else ("medium" if outlier_pct > 5 else "low")
                deduction += outlier_pct * 0.3
                issues.append({
                    "type": "outlier",
                    "column": col,
                    "count": int(len(outliers)),
                    "percentage": round(outlier_pct, 2),
                    "severity": severity,
                    "bounds": {"lower": round(float(lower), 4), "upper": round(float(upper), 4)},
                })

        return {
            "score_deduction": min(deduction, 20),
            "issues": issues,
        }

    def _check_formats(self, df: pd.DataFrame, rules: dict) -> dict:
        """Check data format validity against rules."""
        issues = []
        deduction = 0.0

        date_cols = rules.get("date_columns", [])
        numeric_cols = rules.get("numeric_columns", [])
        required_cols = rules.get("required_columns", [])
        value_ranges = rules.get("value_ranges", {})

        # Check required columns exist
        for col in required_cols:
            if col not in df.columns:
                issues.append({
                    "type": "missing_column",
                    "column": col,
                    "severity": "high",
                })
                deduction += 10

        # Check date columns
        for col in date_cols:
            if col in df.columns:
                invalid_dates = 0
                for val in df[col].dropna():
                    try:
                        pd.to_datetime(val)
                    except (ValueError, TypeError):
                        invalid_dates += 1
                if invalid_dates > 0:
                    issues.append({
                        "type": "invalid_date",
                        "column": col,
                        "count": invalid_dates,
                        "severity": "medium",
                    })
                    deduction += invalid_dates * 0.5

        # Check value ranges
        for col, range_def in value_ranges.items():
            if col in df.columns:
                col_min = range_def.get("min")
                col_max = range_def.get("max")
                if col_min is not None:
                    out_of_range = int((df[col] < col_min).sum())
                    if out_of_range > 0:
                        issues.append({
                            "type": "below_min",
                            "column": col,
                            "count": out_of_range,
                            "severity": "medium",
                        })
                        deduction += out_of_range * 0.5
                if col_max is not None:
                    out_of_range = int((df[col] > col_max).sum())
                    if out_of_range > 0:
                        issues.append({
                            "type": "above_max",
                            "column": col,
                            "count": out_of_range,
                            "severity": "medium",
                        })
                        deduction += out_of_range * 0.5

        return {
            "score_deduction": min(deduction, 20),
            "issues": issues,
        }

    def _check_consistency(self, df: pd.DataFrame) -> dict:
        """Check data consistency (duplicates, type consistency)."""
        issues = []
        deduction = 0.0

        # Check for duplicate rows
        dup_count = int(df.duplicated().sum())
        if dup_count > 0:
            dup_pct = (dup_count / len(df)) * 100
            severity = "high" if dup_pct > 10 else ("medium" if dup_pct > 5 else "low")
            issues.append({
                "type": "duplicate_rows",
                "count": dup_count,
                "percentage": round(dup_pct, 2),
                "severity": severity,
            })
            deduction += dup_pct * 0.3

        # Check for mixed types in columns
        for col in df.columns:
            unique_types = df[col].apply(type).unique()
            if len(unique_types) > 2:
                issues.append({
                    "type": "mixed_types",
                    "column": col,
                    "types": [str(t.__name__) for t in unique_types],
                    "severity": "low",
                })
                deduction += 2

        return {
            "score_deduction": min(deduction, 15),
            "issues": issues,
        }

    async def _generate_assessment(self, summary: str, issues: list[dict]) -> str:
        """Generate an LLM-based quality assessment."""
        prompt = (
            f"Data quality assessment:\n{summary}\n\nIssues:\n{issues}\n\n"
            f"Provide a brief assessment of data quality and recommendations."
        )
        return await self._call_llm(
            prompt,
            system_prompt="You are a data quality engineer. Assess data quality and provide actionable recommendations.",
        )
