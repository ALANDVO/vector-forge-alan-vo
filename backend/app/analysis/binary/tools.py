from __future__ import annotations

import asyncio
import hashlib
import logging
import tempfile
from typing import Dict, Any, Optional
from pathlib import Path

from app.analysis.binary.ghidra_provider import GhidraProvider, GhidraAnalysisError
from app.analysis.binary.session import BinarySession

logger = logging.getLogger(__name__)


async def handle_binary_overview(arguments: dict) -> dict:
    """MCP tool: binary_overview - Provide an overview of a binary target.

    Args:
        arguments: dict with keys:
            - target_path: path to the binary file

    Returns:
        dict with analysis overview or error message.
    """
    target_path = arguments.get("target_path")
    if not target_path:
        return {
            "error": "Missing required argument: target_path",
        }

    provider = GhidraProvider()
    if "ghidra_path" in arguments:
        provider.ghidra_path = Path(arguments["ghidra_path"])

    try:
        path = Path(target_path)
        if not path.exists():
            return {"error": f"Target not found: {target_path}"}
        content = path.read_bytes()
        target_hash = hashlib.sha256(content).hexdigest()

        result = {
            "target_path": target_path,
            "target_hash": target_hash,
            "file_size": len(content),
            "exists": True,
        }
        return result
    except Exception as e:
        logger.error("binary_overview_error", error=str(e), target_path=target_path)
        return {"error": f"Binary overview failed: {str(e)}"}


async def handle_binary_session_create(arguments: dict) -> dict:
    """MCP tool: binary_session - Create a new binary analysis session.

    Args:
        arguments: dict with keys:
            - session_id: unique session identifier
            - target_path: path to the binary file
            - ghidra_path: optional path to Ghidra installation

    Returns:
        dict with session information.
    """
    session_id = arguments.get("session_id")
    target_path = arguments.get("target_path")

    if not session_id:
        return {"error": "Missing required argument: session_id"}
    if not target_path:
        return {"error": "Missing required argument: target_path"}

    provider = GhidraProvider()
    if "ghidra_path" in arguments:
        provider.ghidra_path = Path(arguments["ghidra_path"])

    session = BinarySession(
        session_id=session_id,
        target_path=target_path,
        target_hash="",
    )

    return session.to_dict()


async def handle_binary_session_launch(
    arguments: dict, provider: GhidraProvider | None = None
) -> dict:
    """MCP tool: launch a binary analysis session with Ghidra.

    Args:
        arguments: dict with keys:
            - session_id: existing session identifier
            - target_path: path to the binary file
            - content: optional binary content (if providing directly)
            - ghidra_path: optional path to Ghidra installation

    Returns:
        dict with session result or launch status.
    """
    session_id = arguments.get("session_id")
    target_path = arguments.get("target_path")
    content = arguments.get("content")

    if not session_id:
        return {"error": "Missing required argument: session_id"}
    if not target_path:
        return {"error": "Missing required argument: target_path"}

    provider = provider or GhidraProvider()
    if "ghidra_path" in arguments:
        provider.ghidra_path = Path(arguments["ghidra_path"])

    session = BinarySession(
        session_id=session_id,
        target_path=target_path,
        target_hash="",
    )

    try:
        # Read content if provided, otherwise read from file
        if content is not None:
            if isinstance(content, str):
                binary_content = content.encode()
            else:
                binary_content = content
        else:
            path = Path(target_path)
            if not path.exists():
                return {"error": f"Target not found: {target_path}"}
            binary_content = path.read_bytes()

        # Compute hash and set session hash
        target_hash = hashlib.sha256(binary_content).hexdigest()
        session.target_hash = target_hash

        # Launch Ghidra analysis
        result = await provider.analyze(
            content=binary_content,
            target_path=Path(target_path),
            session_id=session_id,
        )

        # Update session status
        if "error" in result:
            await session.mark_failed(result["error"])
        else:
            await session.save_evidence(result)

        return session.to_dict()
    except Exception as e:
        logger.error("binary_session_launch_error", error=str(e), session_id=session_id)
        try:
            await session.mark_failed(str(e))
        except Exception:
            pass
        return {"error": f"Binary session launch failed: {str(e)}"}
