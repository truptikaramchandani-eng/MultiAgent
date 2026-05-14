from __future__ import annotations
import logging
from core.planner import build_execution_plan
from core.registry import build_agent_registry
from shared_tools import llm_client

logger = logging.getLogger(__name__)

class PipelineExecutor:
    def __init__(self) -> None:
        self.plan = build_execution_plan()
        self.registry = build_agent_registry()

    def execute(self, requirement_text: str, metadata: dict, stage_callback=None) -> dict:
        outputs: dict = {}
        for stage in self.plan:
            agent = self.registry[stage]
            logger.info("Stage started: %s", stage)
            if callable(stage_callback):
                stage_callback(f"Running {stage.replace('_', ' ').title()} Agent...")
            
            # Using default provider (Ollama / Qwen 2.5) for all stages
            if stage == "requirement":
                outputs["requirement"] = agent.run(requirement_text)
            elif stage == "scope":
                outputs["scope"] = agent.run(outputs["requirement"])
            elif stage == "solution":
                outputs["solution"] = agent.run(outputs["scope"], metadata)
            
            logger.info("Stage completed: %s", stage)
        return outputs
