from __future__ import annotations

from typing import Any


class SelfImprover:
    def analyze(self, completed_tasks: list[dict[str, Any]]) -> dict[str, Any]:
        if not completed_tasks:
            return {
                "success_rate": 0.0,
                "average_roi": 0.0,
                "priority_adjustments": ["Gather more data before reprioritizing."],
            }

        successful = [task for task in completed_tasks if task.get("status") == "completed"]
        roi_values = [
            (task.get("revenue_generated", 0.0) - task.get("cost_incurred", 0.0))
            / max(task.get("cost_incurred", 1.0), 1.0)
            for task in successful
        ]
        projected_roi_values = [
            (task.get("projected_revenue", 0.0) - task.get("cost_incurred", 0.0))
            / max(task.get("cost_incurred", 1.0), 1.0)
            for task in successful
        ]
        average_roi = sum(roi_values) / len(roi_values) if roi_values else 0.0
        projected_average_roi = (
            sum(projected_roi_values) / len(projected_roi_values) if projected_roi_values else 0.0
        )
        return {
            "success_rate": len(successful) / len(completed_tasks),
            "average_roi": round(average_roi, 2),
            "projected_average_roi": round(projected_average_roi, 2),
            "priority_adjustments": [
                "Increase priority for high-ROI content experiments.",
                "Reduce effort on low-confidence low-payout tasks.",
            ],
        }
