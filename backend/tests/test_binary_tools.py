"""Tests for the binary analysis tools - Round 2 implementation."""

import asyncio
from pathlib import Path

from app.analysis.binary.tools import (
    handle_binary_overview,
    handle_binary_session_create,
    handle_binary_session_launch,
)


class TestBinaryTools:
    """Test the binary analysis tool implementations."""

    def test_handle_binary_overview_missing_target(self):
        """Overview requires target_path argument."""
        result = asyncio.run(handle_binary_overview({}))
        assert "error" in result
        assert "Missing required argument: target_path" in result["error"]

    def test_handle_binary_overview_missing_target_path(self):
        """Overview requires target_path argument."""
        result = asyncio.run(handle_binary_overview({"target_path": None}))  # type: ignore
        assert "error" in result

    async def test_handle_binary_overview_with_valid_path(self, tmp_path):
        """Overview works with a valid binary path."""
        # Create a small test binary file
        test_file = tmp_path / "test_binary.bin"
        test_file.write_bytes(b"\x7fELF\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x03\x00")

        result = await handle_binary_overview({"target_path": str(test_file)})
        assert "error" not in result
        assert result["exists"] is True
        assert "target_hash" in result
        assert result["file_size"] > 0

    async def test_handle_binary_session_create_missing_session_id(self):
        """Session create requires session_id."""
        result = await handle_binary_session_create({"target_path": "/tmp/test"})
        assert "error" in result
        assert "Missing required argument: session_id" in result["error"]

    async def test_handle_binary_session_create_missing_target_path(self):
        """Session create requires target_path."""
        result = await handle_binary_session_create({"session_id": "test-session"})
        assert "error" in result
        assert "Missing required argument: target_path" in result["error"]

    async def test_handle_binary_session_create_success(self):
        """Session create succeeds with both required args."""
        result = await handle_binary_session_create({
            "session_id": "test-session-123",
            "target_path": "/tmp/test.bin",
        })
        # BinarySession.to_dict always includes 'error' key (may be None)
        assert result.get("error") is None
        assert result["session_id"] == "test-session-123"
        assert result["target_path"] == "/tmp/test.bin"
        assert result["status"] == "initialized"
        assert result["has_evidence"] is False

    async def test_handle_binary_session_launch_not_implemented(self):
        """Session launch returns error (stub not fully implemented)."""
        result = await handle_binary_session_launch({
            "session_id": "test-session-123",
            "target_path": "/tmp/test.bin",
        })
        # The stub returns an error indicating not yet implemented
        assert "error" in result
