"""Unit tests for packforge.schema (FR-CORE-3, FR-CORE-4).

Each rule is pinned by a valid/invalid pair and its stable E2xx code,
exactly as the SDS requires: tests assert codes, not messages.
"""

from __future__ import annotations

import pytest

from packforge.schema import (
    DESCRIPTION_MAX,
    NAME_MAX,
    validate_frontmatter,
)


def valid_fm(**overrides):
    fm = {"name": "demo-a", "description": "A demo skill for tests."}
    fm.update(overrides)
    return fm


@pytest.mark.unit
class TestValidFrontmatter:
    def test_minimal_valid(self):
        assert validate_frontmatter(valid_fm(), dir_name="demo-a") == []

    def test_all_portable_fields_valid(self):
        fm = valid_fm(
            license="MIT",
            compatibility="Requires Python 3.",
            metadata={"version": "1.0.0", "pack": "mini"},
        )
        fm["allowed-tools"] = "Bash Read"
        assert validate_frontmatter(fm, dir_name="demo-a") == []

    def test_non_strict_allows_unknown_keys(self):
        fm = valid_fm(extra_key="anything")
        assert validate_frontmatter(fm, strict=False) == []

    def test_hyphenated_name_valid(self):
        assert (
            validate_frontmatter(
                valid_fm(name="ai-act-inventory"), dir_name="ai-act-inventory"
            )
            == []
        )

    def test_name_with_digits_valid(self):
        assert (
            validate_frontmatter(valid_fm(name="tier-2-check"), dir_name="tier-2-check")
            == []
        )


@pytest.mark.unit
class TestRequiredFields:
    def test_missing_name_is_e201(self):
        fm = valid_fm()
        del fm["name"]
        codes = [f.code for f in validate_frontmatter(fm)]
        assert "E201" in codes

    def test_missing_description_is_e201(self):
        fm = valid_fm()
        del fm["description"]
        codes = [f.code for f in validate_frontmatter(fm)]
        assert "E201" in codes

    def test_null_description_is_e201(self):
        codes = [f.code for f in validate_frontmatter(valid_fm(description=None))]
        assert "E201" in codes


@pytest.mark.unit
class TestNameRules:
    def test_too_long_is_e202(self):
        long_name = "a" * (NAME_MAX + 1)
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name=long_name), dir_name=long_name)
        ]
        assert "E202" in codes

    def test_underscore_is_e203(self):
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name="demo_a"), dir_name="demo_a")
        ]
        assert "E203" in codes

    def test_uppercase_is_e203(self):
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name="Demo-A"), dir_name="Demo-A")
        ]
        assert "E203" in codes

    def test_consecutive_hyphens_is_e203(self):
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name="demo--a"), dir_name="demo--a")
        ]
        assert "E203" in codes

    def test_leading_hyphen_is_e203(self):
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name="-demo"), dir_name="-demo")
        ]
        assert "E203" in codes

    def test_trailing_hyphen_is_e203(self):
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name="demo-"), dir_name="demo-")
        ]
        assert "E203" in codes

    def test_directory_mismatch_is_e204(self):
        codes = [
            f.code
            for f in validate_frontmatter(valid_fm(name="demo-a"), dir_name="other-dir")
        ]
        assert "E204" in codes


@pytest.mark.unit
class TestDescriptionRules:
    def test_empty_description_is_e205(self):
        codes = [f.code for f in validate_frontmatter(valid_fm(description=""))]
        assert "E205" in codes

    def test_oversized_description_is_e205(self):
        codes = [
            f.code
            for f in validate_frontmatter(
                valid_fm(description="x" * (DESCRIPTION_MAX + 1))
            )
        ]
        assert "E205" in codes

    def test_exact_limit_passes(self):
        assert validate_frontmatter(valid_fm(description="x" * DESCRIPTION_MAX)) == []


@pytest.mark.unit
class TestOptionalFieldRules:
    def test_oversized_compatibility_is_e206(self):
        codes = [
            f.code for f in validate_frontmatter(valid_fm(compatibility="x" * 501))
        ]
        assert "E206" in codes

    def test_non_string_compatibility_is_e209(self):
        codes = [f.code for f in validate_frontmatter(valid_fm(compatibility=42))]
        assert "E209" in codes

    def test_non_string_license_is_e209(self):
        codes = [f.code for f in validate_frontmatter(valid_fm(license=7))]
        assert "E209" in codes

    def test_non_string_allowed_tools_is_e209(self):
        codes = [
            f.code
            for f in validate_frontmatter(
                valid_fm(**{"allowed-tools": ["Bash", "Read"]})
            )
        ]
        assert "E209" in codes

    def test_non_string_metadata_value_is_e207(self):
        codes = [
            f.code for f in validate_frontmatter(valid_fm(metadata={"version": 3}))
        ]
        assert "E207" in codes

    def test_non_mapping_metadata_is_e207(self):
        codes = [f.code for f in validate_frontmatter(valid_fm(metadata="not-a-map"))]
        assert "E207" in codes


@pytest.mark.unit
class TestStrictMode:
    def test_unknown_key_is_e208_strict_only(self):
        fm = valid_fm(when_to_use="never")
        strict_codes = [f.code for f in validate_frontmatter(fm, strict=True)]
        non_strict_codes = [f.code for f in validate_frontmatter(fm, strict=False)]
        assert "E208" in strict_codes
        assert "E208" not in non_strict_codes

    def test_all_violations_collected_at_once(self):
        """FR-CORE-4: one run reports every problem, not only the first."""
        fm = {"name": "Bad_A", "extra": 1}
        codes = [
            f.code for f in validate_frontmatter(fm, dir_name="mismatch", strict=True)
        ]
        for expected in ("E201", "E203", "E204", "E208"):
            assert expected in codes, f"expected {expected} in {codes}"
