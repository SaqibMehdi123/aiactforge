# -*- coding: utf-8 -*-
"""Unit tests for the deterministic ZIP writer (FR-PACK-2 via M4)."""
from __future__ import annotations

import os
import stat
import zipfile
from pathlib import Path

from packforge.ziputil import iter_files, write_zip


class TestDeterminism:
    def test_identical_inputs_produce_identical_archives(self, tmp_path):
        for case in ("a", "b"):
            root = tmp_path / case
            (root / "skills" / "x").mkdir(parents=True)
            (root / "skills" / "x" / "SKILL.md").write_text("---\n---\n")
            (root / "skills" / "x" / "r.md").write_text("ref\n")
            write_zip(tmp_path / f"{case}.zip", root)
        assert (tmp_path / "a.zip").read_bytes() == \
            (tmp_path / "b.zip").read_bytes()

    def test_rebuild_after_mtime_change_is_identical(self, tmp_path):
        root = tmp_path / "tree"
        (root / "x.md").parent.mkdir(parents=True, exist_ok=True)
        (root / "x.md").write_text("x\n")
        write_zip(tmp_path / "one.zip", root)
        import time
        time.sleep(0.01)
        (root / "x.md").write_text("x\n")  # content same, mtime moves
        write_zip(tmp_path / "two.zip", root)
        assert (tmp_path / "one.zip").read_bytes() == \
            (tmp_path / "two.zip").read_bytes()

    def test_entries_are_sorted(self, tmp_path):
        root = tmp_path / "tree"
        root.mkdir()
        for name in ("b.md", "a.md", "c.md"):
            (root / name).write_text("x\n")
        write_zip(tmp_path / "s.zip", root)
        with zipfile.ZipFile(tmp_path / "s.zip") as zf:
            assert zf.namelist() == ["a.md", "b.md", "c.md"]


class TestExclusions:
    def test_pycache_and_junk_are_never_shipped(self, tmp_path):
        root = tmp_path / "tree"
        (root / "skills" / "x" / "__pycache__").mkdir(parents=True)
        (root / "skills" / "x" / "SKILL.md").write_text("x\n")
        (root / "skills" / "x" / "__pycache__" / "m.pyc").write_bytes(b"p")
        (root / ".DS_Store").write_bytes(b"j")
        files = iter_files(root)
        names = {p.name for p in files}
        assert names == {"SKILL.md"}


class TestPermissions:
    def test_executable_bits_survive_into_the_archive(self, tmp_path):
        root = tmp_path / "tree"
        root.mkdir()
        script = root / "run.sh"
        script.write_text("#!/bin/sh\nexit 0\n")
        script.chmod(0o755)
        write_zip(tmp_path / "p.zip", root)
        with zipfile.ZipFile(tmp_path / "p.zip") as zf:
            info = zf.getinfo("run.sh")
        mode = info.external_attr >> 16
        assert stat.S_IMODE(mode) & 0o111  # executable for someone
        assert stat.S_IMODE(mode) == 0o755


class TestArcPrefix:
    def test_prefix_puts_skill_folder_at_archive_root(self, tmp_path):
        root = tmp_path / "skill"
        root.mkdir()
        (root / "SKILL.md").write_text("x\n")
        write_zip(tmp_path / "z.zip", root, arc_prefix="skill")
        with zipfile.ZipFile(tmp_path / "z.zip") as zf:
            assert zf.namelist() == ["skill/SKILL.md"]
