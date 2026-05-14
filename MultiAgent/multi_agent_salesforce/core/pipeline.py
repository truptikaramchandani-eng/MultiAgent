from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from core.executor import PipelineExecutor
from shared_tools.document_parser import parse_requirement_text
from shared_tools.metadata_helper import compact_metadata_for_llm, summarize_metadata
from shared_tools.salesforce_tool import fetch_metadata

LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=str(LOG_DIR / "pipeline.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


class MultiAgentPipeline:
    def __init__(self, sf_mode: str = "mock") -> None:
        self.sf_mode = sf_mode
        self.executor = PipelineExecutor()

    def run(
        self,
        username: str,
        password: str,
        security_token: str | None = None,
        raw_text: str | None = None,
        file_path: str | None = None,
        stage_callback=None,
    ) -> dict:
        logger.info("Pipeline run started")
        requirement_text = parse_requirement_text(raw_text=raw_text, file_path=file_path)
        metadata = fetch_metadata(
            username,
            password,
            security_token=security_token,
            mode=self.sf_mode,
        )
        compact_metadata = compact_metadata_for_llm(metadata)
        outputs = self.executor.execute(requirement_text, compact_metadata, stage_callback=stage_callback)
        result = {
            "run_at": datetime.now(timezone.utc).isoformat(),
            "metadata_summary": summarize_metadata(metadata),
            "requirement_analysis": outputs["requirement"],
            "scope_understanding": outputs["scope"],
            "solution_design": outputs["solution"],
        }
        logger.info("Pipeline run completed successfully")
        return result
