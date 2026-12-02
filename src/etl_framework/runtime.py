"""Execution runtime context manager with automatic timing and DB audit logging."""

from __future__ import annotations

import logging
from datetime import datetime
from types import TracebackType

from .database import WarehouseClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


class PipelineRun:
    """
    Context manager that wraps any ETL pipeline to provide:
    - Structured start/end logging
    - Row count & data quality metric capture
    - Guaranteed audit persistence to `etl_execution_logs` (SUCCESS or FAILED)
    """

    def __init__(self, pipeline_code: str, warehouse: WarehouseClient) -> None:
        self.pipeline_code = pipeline_code
        self.warehouse = warehouse
        self.logger = logging.getLogger(f"pipeline.{pipeline_code}")
        self.started_at: datetime = datetime.now()
        self.rows_processed: int = 0
        self.quality_issues: int = 0

    def __enter__(self) -> "PipelineRun":
        self.started_at = datetime.now()
        self.logger.info("Starting pipeline %s", self.pipeline_code)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        finished_at = datetime.now()
        status = "SUCCESS" if exc_type is None else "FAILED"
        error_msg = f"{exc_type.__name__}: {exc_val}" if exc_type is not None else None

        self.warehouse.record_execution(
            pipeline_code=self.pipeline_code,
            status=status,
            rows_processed=self.rows_processed,
            quality_issues=self.quality_issues,
            started_at=self.started_at,
            finished_at=finished_at,
            error_message=error_msg,
        )

        elapsed = (finished_at - self.started_at).total_seconds()
        if status == "SUCCESS":
            self.logger.info(
                "Finished %s | status=%s | rows=%d | quality_issues=%d | duration=%.2fs",
                self.pipeline_code,
                status,
                self.rows_processed,
                self.quality_issues,
                elapsed,
            )
        else:
            self.logger.error(
                "Failed %s | duration=%.2fs | error=%s",
                self.pipeline_code,
                elapsed,
                error_msg,
            )
        return False
