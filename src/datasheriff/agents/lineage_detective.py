"""
Lineage Detective Agent — DataSheriff
Maps the full blast radius of a data incident by traversing
DataHub's lineage graph using the MCP Server and Agent Context Kit.
"""
import json
import time
from typing import Any, Dict, List

import structlog
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from datasheriff.config import settings
from datasheriff.datahub_client import datahub_client
from datasheriff.models import BlastRadius, DataAsset

logger = structlog.get_logger(__name__)

# ──────────────────────────────────────────────
# Tools (real DataHub integration)
# ──────────────────────────────────────────────

@tool
def get_downstream_lineage(urn: str) -> str:
    """
    Get all downstream assets from the given DataHub URN.
    Returns JSON list of affected assets (datasets, dashboards, charts, ML models).

    Args:
        urn: DataHub URN of the broken asset (e.g. urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD))
    """
    assets = datahub_client.get_lineage(urn, direction="DOWNSTREAM", depth=3)
    return json.dumps([{
        "urn": a.urn,
        "name": a.name,
        "platform": a.platform,
        "type": a.type,
        "owners": a.owners,
    } for a in assets])


@tool
def get_upstream_lineage(urn: str) -> str:
    """
    Get all upstream assets from the given DataHub URN.
    Helps identify the original source of the problem.

    Args:
        urn: DataHub URN of the broken asset
    """
    assets = datahub_client.get_lineage(urn, direction="UPSTREAM", depth=3)
    return json.dumps([{
        "urn": a.urn,
        "name": a.name,
        "platform": a.platform,
        "type": a.type,
        "owners": a.owners,
    } for a in assets])


@tool
def get_asset_details(urn: str) -> str:
    """
    Get detailed metadata for a specific DataHub asset.
    Returns name, platform, type, owners, and tags.

    Args:
        urn: DataHub URN of the asset
    """
    asset = datahub_client.get_asset_info(urn)
    if not asset:
        return json.dumps({"error": f"Asset not found: {urn}"})
    return json.dumps({
        "urn": asset.urn,
        "name": asset.name,
        "platform": asset.platform,
        "type": asset.type,
        "owners": asset.owners,
        "tags": asset.tags,
    })


SYSTEM_PROMPT = """You are the Lineage Detective, a specialized AI agent working within the DataSheriff 
incident response system.

Your mission: Given a broken DataHub asset URN, map the complete BLAST RADIUS of the incident.

## Your Workflow:
1. Call get_asset_details to understand the epicenter asset
2. Call get_upstream_lineage to find where the data came from (helps understand root cause direction)
3. Call get_downstream_lineage to find ALL assets that depend on this broken asset
4. For any downstream dataset that looks important, call get_downstream_lineage again to go deeper (up to 3 hops)
5. Categorize affected assets: datasets, dashboards, charts, ML models/features
6. Identify the owners who need to be notified

## Output Format:
After calling all necessary tools, output a JSON object with this EXACT structure:
{
  "epicenter_urn": "<urn>",
  "epicenter_name": "<name>",
  "epicenter_platform": "<platform>",
  "total_affected_count": <number>,
  "affected_assets": [
    {"urn": "...", "name": "...", "platform": "...", "type": "...", "owners": [...]}
  ],
  "downstream_datasets": <count>,
  "downstream_dashboards": <count>,
  "downstream_ml_models": <count>,
  "downstream_charts": <count>,
  "all_owners_to_notify": ["..."],
  "severity_assessment": "critical|high|medium|low",
  "reasoning": "Brief explanation of blast radius severity"
}

Be thorough — missing downstream impacts means teams will be blindsided.
"""


class LineageDetectiveAgent:
    """
    Lineage Detective Agent.
    
    Uses DataHub's lineage graph (via MCP Server / REST API) to map
    the complete blast radius of a data incident. Traverses up to 3 hops
    downstream to find all affected datasets, dashboards, charts, and ML models.
    """

    def __init__(self, llm_model: str = "gemini-1.5-flash"):
        self.llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.google_api_key,
            temperature=0,
        )
        self.tools = [get_downstream_lineage, get_upstream_lineage, get_asset_details]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        self.tool_map = {t.name: t for t in self.tools}

    def assess(self, urn: str) -> Dict[str, Any]:
        """
        Assess the blast radius for an incident epicenter URN.
        
        Runs the tool-calling agent loop until the LLM produces a final
        JSON blast radius report.
        
        Returns:
            Dict with blast radius data (affected_assets, counts, owners)
        """
        start_time = time.time()
        logger.info("lineage_detective.starting", urn=urn)

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Map the blast radius for this broken DataHub asset: {urn}"),
        ]

        max_iterations = 10
        for iteration in range(max_iterations):
            response = self.llm_with_tools.invoke(messages)
            messages.append(response)

            # If no tool calls, the agent is done — extract the JSON
            if not response.tool_calls:
                content = response.content
                if isinstance(content, list):
                    content = " ".join(
                        block.get("text", "") if isinstance(block, dict) else str(block)
                        for block in content
                    )
                result = self._extract_json(str(content))
                duration_ms = int((time.time() - start_time) * 1000)
                logger.info(
                    "lineage_detective.complete",
                    urn=urn,
                    affected_count=result.get("total_affected_count", 0),
                    duration_ms=duration_ms,
                )
                return result

            # Execute tool calls
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]
                logger.info("lineage_detective.tool_call", tool=tool_name, args=tool_args)

                tool_fn = self.tool_map.get(tool_name)
                if tool_fn:
                    try:
                        tool_result = tool_fn.invoke(tool_args)
                    except Exception as e:
                        tool_result = json.dumps({"error": str(e)})
                else:
                    tool_result = json.dumps({"error": f"Unknown tool: {tool_name}"})

                messages.append(
                    ToolMessage(content=tool_result, tool_call_id=tool_call["id"])
                )

        # Fallback if max iterations reached
        logger.warning("lineage_detective.max_iterations_reached", urn=urn)
        return self._fallback_blast_radius(urn)

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON from the LLM response text."""
        try:
            # Find JSON block in text
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1 and end > start:
                return json.loads(text[start:end])
        except (json.JSONDecodeError, ValueError):
            pass
        return self._fallback_blast_radius("")

    def _fallback_blast_radius(self, urn: str) -> Dict[str, Any]:
        """Return a minimal blast radius if the agent fails."""
        # Still try to get real data from DataHub directly
        try:
            downstream = datahub_client.get_lineage(urn, direction="DOWNSTREAM")
            asset_info = datahub_client.get_asset_info(urn)
            owners = []
            all_owners = []
            for a in downstream:
                all_owners.extend(a.owners)
            return {
                "epicenter_urn": urn,
                "epicenter_name": asset_info.name if asset_info else urn,
                "epicenter_platform": asset_info.platform if asset_info else "unknown",
                "total_affected_count": len(downstream),
                "affected_assets": [
                    {"urn": a.urn, "name": a.name, "platform": a.platform, "type": a.type, "owners": a.owners}
                    for a in downstream
                ],
                "downstream_datasets": len([a for a in downstream if a.type == "dataset"]),
                "downstream_dashboards": len([a for a in downstream if a.type == "dashboard"]),
                "downstream_ml_models": len([a for a in downstream if "ml" in a.type.lower()]),
                "downstream_charts": len([a for a in downstream if a.type == "chart"]),
                "all_owners_to_notify": list(set(all_owners)),
                "severity_assessment": "high" if len(downstream) > 5 else "medium",
                "reasoning": f"Direct DataHub lineage traversal found {len(downstream)} affected assets.",
            }
        except Exception:
            return {
                "epicenter_urn": urn,
                "epicenter_name": urn,
                "epicenter_platform": "unknown",
                "total_affected_count": 0,
                "affected_assets": [],
                "downstream_datasets": 0,
                "downstream_dashboards": 0,
                "downstream_ml_models": 0,
                "downstream_charts": 0,
                "all_owners_to_notify": [],
                "severity_assessment": "medium",
                "reasoning": "Could not connect to DataHub — using demo mode.",
            }
