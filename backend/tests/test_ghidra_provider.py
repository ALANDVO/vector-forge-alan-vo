"""Tests for the Ghidra provider - focused on verifying the binary analysis launch fix."""

import pytest
from pathlib import Path

from app.analysis.binary.ghidra_provider import GhidraProvider, GhidraAnalysisError


class TestGhidraProviderCodeFix:
    """Verify the code fix: _launch_ghidra uses temp file path, not original target_path."""

    def test_code_uses_tmp_path_in_cmd(self):
        """Verify that the ghidra_provider.py source uses tmp_path in the cmd array."""
        import app.analysis.binary.ghidra_provider as ghidra_module
        
        source = ghidra_module.__file__
        with open(source, 'r') as f:
            content = f.read()
        
        # The fix should use Path(tmp_path) in the cmd, not target_path
        # Check that str(Path(tmp_path)) appears in the _launch_ghidra method
        assert 'str(Path(tmp_path))' in content, \
            "Fix not applied: str(Path(tmp_path)) not found in source"
        
        # Check that str(target_path) is NOT in the cmd array within _launch_ghidra
        # (we check it's not used as the target in the java command)
        # Find the cmd array construction line
        lines = content.split('\n')
        in_launch_ghidra = False
        cmd_uses_target_path = False
        cmd_uses_tmp_path = False
        
        for line in lines:
            if '_launch_ghidra' in line:
                in_launch_ghidra = True
            if in_launch_ghidra and 'str(target_path),' in line:
                cmd_uses_target_path = True
            if in_launch_ghidra and 'str(Path(tmp_path)),' in line:
                cmd_uses_tmp_path = True
        
        # The fix should NOT use str(target_path) in the cmd, and SHOULD use str(Path(tmp_path))
        assert not cmd_uses_target_path, \
            "Bug still present: str(target_path) found in cmd within _launch_ghidra"
        assert cmd_uses_tmp_path, \
            "Fix not applied: str(Path(tmp_path)) not found in cmd within _launch_ghidra"

    def test_code_uses_tmp_path_in_logger(self):
        """Verify that the logger also uses tmp_path."""
        import app.analysis.binary.ghidra_provider as ghidra_module
        
        source = ghidra_module.__file__
        with open(source, 'r') as f:
            content = f.read()
        
        # The logger should reference tmp_path, not target_path
        assert 'target=str(Path(tmp_path))' in content, \
            "Logger not updated: target=str(Path(tmp_path)) not found in source"


class TestComputeTargetHash:
    """Test target hash computation."""

    def test_sha256_hash(self):
        """Compute SHA-256 hash of binary content."""
        data = b"test binary content"
        from app.analysis.binary.snapshot_cache import compute_target_hash
        h = compute_target_hash(data)
        assert len(h) == 64
        assert isinstance(h, str)

    def test_different_data_different_hash(self):
        """Different data produces different hash."""
        from app.analysis.binary.snapshot_cache import compute_target_hash
        h1 = compute_target_hash(b"data1")
        h2 = compute_target_hash(b"data2")
        assert h1 != h2

    def test_empty_data(self):
        """Empty data produces a valid hash."""
        from app.analysis.binary.snapshot_cache import compute_target_hash
        h = compute_target_hash(b"")
        assert len(h) == 64
