"""Persistent Human Sign-Off & Governance Audit Log (data/quote_audit_log.csv).

Stores Tier-1/audit metadata only — NEVER writes confidential Tier 2/3 buy costs,
discount percentages, or raw GP% figures into the CSV audit trail.
"""

from __future__ import annotations

import csv
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import PROJECT_ROOT
from app.models.schemas import DraftQuoteResponse, HumanSignoffRequest, QuoteRequest

logger = logging.getLogger(__name__)

AUDIT_FIELDNAMES: tuple[str, ...] = (
    "timestamp_utc",
    "quote_id",
    "event_type",
    "customer_name",
    "project_name",
    "routing_department",
    "data_tier",
    "sizing_authority",
    "required_gp_floor_pct",
    "release_blocked",
    "gm_gates_triggered",
    "physics_alerts_count",
    "verification_status",
    "ver_score",
    "human_signoff_status",
    "signed_off_by",
    "signoff_notes",
)


class AuditLogService:
    """Append-only CSV audit trail for SI-OS quote runs and GM sign-off decisions."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.log_path = log_path or (PROJECT_ROOT / "data" / "quote_audit_log.csv")

    def _append_row(self, row: dict[str, Any]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.log_path.exists() or self.log_path.stat().st_size == 0
        try:
            with self.log_path.open("a", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(AUDIT_FIELDNAMES))
                if write_header:
                    writer.writeheader()
                writer.writerow({k: row.get(k, "") for k in AUDIT_FIELDNAMES})
        except OSError as exc:
            logger.error("Failed writing audit log at %s: %s", self.log_path, exc)

    def log_quote_run(
        self,
        request: QuoteRequest,
        response: DraftQuoteResponse,
    ) -> None:
        """Record an automated SI-OS quote evaluation event."""
        gov = response.governance_report
        ver = response.verification_scorecard
        signoff_status = (
            "PENDING_GM_APPROVAL"
            if (gov and gov.gm_approval_triggers)
            else ("PENDING_CONTEXT" if (gov and gov.release_blocked) else "AUTO_CLEARED")
        )
        row = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "quote_id": response.quote_id,
            "event_type": "QUOTE_EVALUATED",
            "customer_name": request.customer_name,
            "project_name": request.project_name,
            "routing_department": gov.routing_department if gov else "Indoor Sales",
            "data_tier": gov.data_tier if gov else "Tier_2_Internal_Operational",
            "sizing_authority": gov.sizing_authority if gov else "GA_Engineering_Sizing",
            "required_gp_floor_pct": gov.required_gp_floor_pct if gov else 25.0,
            "release_blocked": bool(gov.release_blocked) if gov else False,
            "gm_gates_triggered": ";".join(g.gate_id for g in gov.gm_approval_triggers) if gov else "",
            "physics_alerts_count": len(gov.physics_alerts) if gov else 0,
            "verification_status": ver.overall_status if ver else "N/A",
            "ver_score": f"{ver.passed_count}/{ver.total_count}" if ver else "N/A",
            "human_signoff_status": signoff_status,
            "signed_off_by": "",
            "signoff_notes": "",
        }
        self._append_row(row)

    def record_human_signoff(self, signoff: HumanSignoffRequest) -> dict[str, Any]:
        """Append a GM / Project Lead sign-off decision event."""
        row = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "quote_id": signoff.quote_id,
            "event_type": "HUMAN_SIGNOFF",
            "customer_name": "",
            "project_name": "",
            "routing_department": "",
            "data_tier": "",
            "sizing_authority": "",
            "required_gp_floor_pct": "",
            "release_blocked": signoff.decision not in ("APPROVED", "APPROVED_WITH_CONDITIONS"),
            "gm_gates_triggered": "",
            "physics_alerts_count": "",
            "verification_status": "",
            "ver_score": "",
            "human_signoff_status": signoff.decision,
            "signed_off_by": signoff.signed_off_by,
            "signoff_notes": signoff.notes,
        }
        self._append_row(row)
        logger.info("Recorded human sign-off for %s: %s by %s", signoff.quote_id, signoff.decision, signoff.signed_off_by)
        return row

    def list_recent(self, limit: int = 25) -> list[dict[str, str]]:
        """Read the most recent audit log rows (newest first)."""
        if not self.log_path.exists():
            return []
        try:
            with self.log_path.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            return list(reversed(rows[-max(limit, 1) :]))
        except OSError as exc:
            logger.error("Failed reading audit log %s: %s", self.log_path, exc)
            return []
