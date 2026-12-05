"""Unit tests for packforge.loader (FR-CORE-2, FR-CORE-5, FR-CORE-6).

Every error code asserted here is a stable contract of the toolchain
(SDS chapter 8); CI and later modules rely on the codes, not messages.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from packforge.errors import LoaderError
from packforge.loader import (
    load_pack,
    load_skill_dir,
    safe_resolve,
    split_frontmatter,
)


# ------------------------------------------------------------- splitting
class TestSplitFrontmatter:
    def test_basic_split(self):
        fm, body = split_frontmatter(
            "---\nname: demo\n\ndescription: A demo skill.\n---\n\n## Overview\nBody.\n"
        )
        assert fm == {"name": "demo", "description": "A demo skill."}
        assert body == "\n## Overview\nBody.\n"

    def test_body_preserved_verbatim(self):
        raw_body = "\n## Overview\n\nPara one.\n\n- a\n- b\n\nEnds without newline"
        _, body = split_frontmatter("---\nname: demo\ndescription: x\n---\n" + raw_body)
        assert body == raw_body

    def test_crlf_tolerated(self):
        fm, body = split_frontmatter(
            "---\r\nname: demo\r\ndescription: x\r\n---\r\n## Overview\r\n"
        )
        assert fm["name"] == "demo"
        assert "## Overview" in body

    def test_empty_frontmatter_becomes_empty_mapping(self):
        fm, body = split_frontmatter("---\n---\n## Overview\n")
        assert fm == {}
        assert body == "## Overview\n"

    def test_missing_opening_delimiter_is_e102(self):
        with pytest.raises(LoaderError) as excinfo:
            split_frontmatter("name: demo\n---\nbody\n")
        assert excinfo.value.code == "E102"

    def test_unterminated_frontmatter_is_e102(self):
        with pytest.raises(LoaderError) as excinfo:
            split_frontmatter("---\nname: demo\n")
        assert excinfo.value.code == "E102"

    def test_malformed_yaml_is_e101(self):
        with pytest.raises(LoaderError) as excinfo:
            split_frontmatter("---\nname: [unclosed\n---\nbody\n")
        assert excinfo.value.code == "E101"

    def test_non_mapping_yaml_is_e101(self):
        with pytest.raises(LoaderError) as excinfo:
            split_frontmatter("---\n- just\n- a\n- list\n---\nbody\n")
        assert excinfo.value.code == "E101"

    def test_yaml_anchor_aliases_parse_safely(self):
        # safe_load supports aliases; ensure no error and correct data
        fm, _ = split_frontmatter("---\nname: &n demo\ndescription: *n\n---\nbody\n")
        assert fm["description"] == "demo"


# -------------------------------------------------------- path resolution
class TestSafeResolve:
    BASE = Path("/tmp/pack")

    def test_resolves_relative(self):
        resolved = safe_resolve(self.BASE, "knowledge/a.md")
        assert resolved == self.BASE / "knowledge" / "a.md"

    def test_nested_relative(self):
        assert (
            safe_resolve(self.BASE, "knowledge/deep/b.md")
            == self.BASE / "knowledge" / "deep" / "b.md"
        )

    def test_rejects_parent_traversal(self):
        with pytest.raises(LoaderError) as excinfo:
            safe_resolve(self.BASE, "knowledge/../../etc/passwd")
        assert excinfo.value.code == "E106"

    def test_rejects_absolute_path(self):
        with pytest.raises(LoaderError) as excinfo:
            safe_resolve(self.BASE, "/etc/passwd")
        assert excinfo.value.code == "E106"

    def test_rejects_empty_reference(self):
        with pytest.raises(LoaderError):
            safe_resolve(self.BASE, "")


# ------------------------------------------------------------ skill dir
class TestLoadSkillDir:
    def _write(self, tmp: Path, name: str, skill_md: str) -> Path:
        d = tmp / name
        (d / "references").mkdir(parents=True)
        (d / "scripts").mkdir()
        (d / "SKILL.md").write_text(skill_md, encoding="utf-8")
        (d / "references" / "note.md").write_text("note\n", encoding="utf-8")
        (d / "scripts" / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        return d

    def test_loads_skill_with_bundled_files(self, tmp_path):
        d = self._write(
            tmp_path,
            "demo-a",
            "---\nname: demo-a\ndescription: Demo.\n---\n\n## Overview\n",
        )
        skill = load_skill_dir(d)
        assert skill.name == "demo-a"
        assert skill.references[0].name == "note.md"
        assert skill.scripts[0].name == "run.sh"
        assert skill.assets == ()

    def test_missing_skill_md_is_e108(self, tmp_path):
        with pytest.raises(LoaderError) as excinfo:
            load_skill_dir(tmp_path / "empty")
        assert excinfo.value.code == "E108"

    def test_unreadable_yaml_reports_file(self, tmp_path):
        d = self._write(tmp_path, "demo-a", "---\nname: [\n---\nbody\n")
        with pytest.raises(LoaderError) as excinfo:
            load_skill_dir(d)
        assert excinfo.value.code == "E101"
        assert excinfo.value.file == str(d / "SKILL.md")

    def test_ignores_directories_inside_bundled_folders(self, tmp_path):
        d = self._write(
            tmp_path,
            "demo-a",
            "---\nname: demo-a\ndescription: Demo.\n---\n\n## Overview\n",
        )
        (d / "references" / "subdir").mkdir()
        skill = load_skill_dir(d)
        assert all(p.is_file() for p in skill.references)


# ---------------------------------------------------------------- pack
class TestLoadPack:
    def _mini(self, root: Path) -> Path:
        """Materialise a two-skill mini pack on disk."""
        pack = root / "mini"
        (pack / "skills" / "demo-a" / "references").mkdir(parents=True)
        (pack / "skills" / "demo-b" / "scripts").mkdir(parents=True)
        (pack / "knowledge").mkdir(parents=True)
        (pack / "manifest.yaml").write_text(
            "pack: mini\nversion: 0.1.0\nskills:\n"
            "  - name: demo-a\n    knowledge: [knowledge/shared.md]\n"
            "  - name: demo-b\n",
            encoding="utf-8",
        )
        (pack / "skills" / "demo-a" / "SKILL.md").write_text(
            "---\nname: demo-a\ndescription: A.\n---\n\n## Overview\n", encoding="utf-8"
        )
        (pack / "skills" / "demo-a" / "references" / "note.md").write_text(
            "note\n", encoding="utf-8"
        )
        (pack / "skills" / "demo-b" / "SKILL.md").write_text(
            "---\nname: demo-b\ndescription: B.\n---\n\n## Overview\n", encoding="utf-8"
        )
        (pack / "skills" / "demo-b" / "scripts" / "hello.sh").write_text(
            "#!/bin/sh\necho hi\n", encoding="utf-8"
        )
        (pack / "knowledge" / "shared.md").write_text("shared\n", encoding="utf-8")
        return pack

    def test_loads_all_parts(self, tmp_path):
        pack_dir = self._mini(tmp_path)
        pack = load_pack(pack_dir)
        assert pack.skill_names == ("demo-a", "demo-b")
        assert len(pack.knowledge) == 1
        assert pack.manifest["pack"] == "mini"

    def test_missing_manifest_is_e103(self, tmp_path):
        (tmp_path / "skills").mkdir(parents=True)
        with pytest.raises(LoaderError) as excinfo:
            load_pack(tmp_path)
        assert excinfo.value.code == "E103"

    def test_non_mapping_manifest_is_e104(self, tmp_path):
        (tmp_path / "manifest.yaml").write_text(
            "- just\n- a\n- list\n", encoding="utf-8"
        )
        with pytest.raises(LoaderError) as excinfo:
            load_pack(tmp_path)
        assert excinfo.value.code == "E104"

    def test_routed_knowledge_missing_is_e105(self, tmp_path):
        pack_dir = self._mini(tmp_path)
        (pack_dir / "knowledge" / "shared.md").unlink()
        with pytest.raises(LoaderError) as excinfo:
            load_pack(pack_dir)
        assert excinfo.value.code == "E105"

    def test_manifest_traversal_is_e106(self, tmp_path):
        pack_dir = self._mini(tmp_path)
        (pack_dir / "manifest.yaml").write_text(
            "pack: mini\nskills:\n  - name: demo-a\n"
            "    knowledge: ['knowledge/../../outside.md']\n",
            encoding="utf-8",
        )
        with pytest.raises(LoaderError) as excinfo:
            load_pack(pack_dir)
        assert excinfo.value.code == "E106"

    def test_skips_dirs_without_skill_md(self, tmp_path):
        pack_dir = self._mini(tmp_path)
        (pack_dir / "skills" / "not-a-skill").mkdir(parents=True)
        pack = load_pack(pack_dir)
        assert "not-a-skill" not in pack.skill_names
