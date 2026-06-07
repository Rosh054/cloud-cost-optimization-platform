"""Shared data models."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

Severity = Literal["critical", "high", "medium", "low"]
Confidence = Literal["high", "medium", "low", "manual_review_required"]
SavingsType = Literal["estimated", "manual_review_required"]


@dataclass
class Recommendation:
    """A single cost optimization recommendation."""

    resource_id: str
    service: str
    severity: Severity
    reason: str
    estimated_savings: float | None
    savings_type: SavingsType
    confidence: Confidence
    recommendation_text: str
    generated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScanResult:
    """Output of a full scan."""

    mode: str
    scan_date: str
    cost_data: dict[str, Any]
    metrics_data: dict[str, Any]
    resources_data: dict[str, Any]
    recommendations: list[Recommendation] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "scan_date": self.scan_date,
            "cost_data": self.cost_data,
            "metrics_data": self.metrics_data,
            "resources_data": self.resources_data,
            "recommendations": [r.to_dict() for r in self.recommendations],
        }
