"""
LangGraph state shared across all agents in the pipeline.
"""
from __future__ import annotations

from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

from app.core.ingestion import ProjectManifest
from app.core.models import Finding
from app.scanners.static import StaticFinding


class PipelineState(BaseModel):
    # Input
    scan_id: str
    manifest: Optional[ProjectManifest] = None
    static_findings: list[StaticFinding] = Field(default_factory=list)

    # Intermediate outputs (each agent appends / replaces)
    attack_surface: str = ""          # Recon Agent output
    taint_findings: list[dict] = Field(default_factory=list)   # Taint Agent output (dicts before validation)
    chain_findings: list[dict] = Field(default_factory=list)   # Chain Agent output
    verified_findings: list[Finding] = Field(default_factory=list)  # Verify Agent output
    final_findings: list[Finding] = Field(default_factory=list)     # Report Agent output

    # Progress
    current_step: str = ""
    log_line: str = ""

    # Error
    error: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True
