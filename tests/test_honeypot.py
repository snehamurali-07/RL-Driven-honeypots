"""Unit tests for Virtual File System (VFS) and ResponseManager."""

import os
import tempfile
import pytest

from honeypot.services.vfs import VirtualFileSystem
from honeypot.services.response_manager import ResponseManager
from rl.actions import DeceptionAction


def test_vfs_basic_operations():
    vfs = VirtualFileSystem()
    assert vfs.exists("/etc/passwd")
    assert vfs.exists("/root")
    assert vfs.is_directory("/etc")

    # Write and read
    vfs.write_file("/tmp/test.txt", "cyber intelligence test\n")
    assert vfs.read_file("/tmp/test.txt") == "cyber intelligence test\n"

    # Decoy injection
    decoy = vfs.inject_decoy("aws_credentials", target_dir="/root")
    assert vfs.exists(decoy["path"])
    content = vfs.read_file(decoy["path"])
    assert "aws_access_key_id" in content


def test_response_manager_dispatch():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        json_path = os.path.join(tmpdir, "test.json")

        vfs = VirtualFileSystem()
        resp_mgr = ResponseManager(vfs=vfs, db_path=db_path, json_log_path=json_path)

        out, delay, meta = resp_mgr.execute_command("whoami", session_id="test-sess", rl_action=0)
        assert "root" in out

        # Elevation mock action
        out_sudo, _, meta_sudo = resp_mgr.execute_command(
            "sudo -l", session_id="test-sess", rl_action=DeceptionAction.ELEVATION_MOCK
        )
        assert "NOPASSWD" in out_sudo or "root" in out_sudo

        # Database verification
        assert os.path.exists(db_path)
        assert os.path.exists(json_path)
