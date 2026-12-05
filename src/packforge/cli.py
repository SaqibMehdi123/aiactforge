"""Command line interface (SRS FR-CLI-1..3, FR-LINT-4; SDS chapter 6).

One subcommand per pipeline stage, one flag vocabulary, one output
contract. JSON mode (FR-LINT-5 / FR-CLI-3) emits the same finding and
result objects the library produces, so CI consumes exactly what unit
tests assert against. Exit codes are uniform (SDS table 4):

    0  stage completed with no errors
    1  stage completed with findings or failures
    2  stage could not run (operational error)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

from . import __version__
from .errors import PackforgeError
from .lint import Finding, run_lint
from .loader import load_pack

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_OPERATIONAL = 2

#: Canonical pack location per the repository layout (SDS listing 1).
DEFAULT_PACK_DIR = "pack"

#: Valid build targets (FR-CLI-2).
TARGETS = ("claude", "skills-sh", "clawhub", "cursor", "all")

#: JSON envelope fields printed by every command (SDS listing 8).
TOOL = "packforge"


# ------------------------------------------------------------- output
def _emit_json(payload: Mapping[str, object]) -> None:
    print(json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False))


def _emit_operational(command: str, exc: Exception, *, as_json: bool) -> int:
    """Report an operational error and return exit code 2 (no tracebacks)."""
    if as_json:
        payload = {
            "tool": TOOL,
            "command": command,
            "tool_version": __version__,
            "error": {
                "code": getattr(exc, "code", "E000"),
                "file": getattr(exc, "file", None),
                "detail": str(exc),
            },
        }
        _emit_json(payload)
    else:
        print(
            f"packforge: operational error {getattr(exc, 'code', 'E000')}: {exc}",
            file=sys.stderr,
        )
    return EXIT_OPERATIONAL


def _format_finding(f: Finding) -> str:
    loc = f.file + (f":{f.line}" if f.line is not None else "")
    return f"  {f.code} {f.severity:7s} {loc}  {f.detail}"


# ----------------------------------------------------------- handlers
def cmd_lint(args: argparse.Namespace) -> int:
    """`packforge lint` — one pass, every finding, stable codes (FR-LINT)."""
    command = "lint"
    pack_dir = Path(args.pack_dir)
    try:
        # Deferred knowledge check so one run reports every finding.
        pack = load_pack(pack_dir, strict_knowledge=False)
    except PackforgeError as exc:
        return _emit_operational(command, exc, as_json=args.json)

    findings = run_lint(pack, strict=args.strict)
    errors = [f for f in findings if f.is_error]
    warnings = [f for f in findings if not f.is_error]

    if args.json:
        _emit_json(
            {
                "tool": TOOL,
                "command": command,
                "tool_version": __version__,
                "pack": str(pack_dir),
                "summary": {
                    "skills": len(pack.skills),
                    "knowledge_files": len(pack.knowledge),
                    "errors": len(errors),
                    "warnings": len(warnings),
                    "total": len(findings),
                },
                "findings": [f.to_dict() for f in findings],
            }
        )
    else:
        print(
            f"packforge lint — pack: {pack_dir} "
            f"({len(pack.skills)} skills, "
            f"{len(pack.knowledge)} knowledge files)"
        )
        if findings:
            print(f"findings: {len(errors)} errors, {len(warnings)} warnings")
            for finding in findings:
                print(_format_finding(finding))
        else:
            print("findings: 0 errors, 0 warnings — pack is clean")
    return EXIT_FINDINGS if errors else EXIT_OK


def cmd_test(args: argparse.Namespace) -> int:
    """`packforge test` — run the pack's own suites in the sandbox."""
    from .testing import run_tests

    command = "test"
    pack_dir = Path(args.pack_dir)
    try:
        pack = load_pack(pack_dir)
        report = run_tests(pack, integration=args.integration)
    except PackforgeError as exc:
        return _emit_operational(command, exc, as_json=args.json)

    if args.json:
        payload: dict[str, object] = {
            "tool": TOOL,
            "command": command,
            "tool_version": __version__,
            "pack": str(pack_dir),
        }
        payload.update(report.to_json())
        _emit_json(payload)
    else:
        print(report.to_text())
    return EXIT_OK if report.passed else EXIT_FINDINGS


def cmd_build(args: argparse.Namespace) -> int:
    """`packforge build` — compile the pack to platform targets."""
    from .platforms import build_targets

    command = "build"
    pack_dir = Path(args.pack_dir)
    out_dir = Path(args.out) if args.out else pack_dir.parent / "dist"
    try:
        pack = load_pack(pack_dir)
        result = build_targets(pack, args.target, out_dir)
    except PackforgeError as exc:
        return _emit_operational(command, exc, as_json=args.json)

    if args.json:
        _emit_json(
            {
                "tool": TOOL,
                "command": command,
                "tool_version": __version__,
                "pack": str(pack_dir),
                "target": args.target,
                "summary": {
                    "targets": len(result.results),
                    "files": sum(r.file_count for r in result.results),
                },
                "results": [r.to_json() for r in result.results],
            }
        )
    else:
        print(
            f"packforge build — target: {args.target} "
            f"({len(result.results)} target trees)"
        )
        for r in result.results:
            print(f"  {r.target:10s} {r.root} ({r.file_count} files)")
    return EXIT_OK if result.ok else EXIT_FINDINGS


def cmd_package(args: argparse.Namespace) -> int:
    """`packforge package` — lint, test, build, seal dist/ (FR-PACK)."""
    from .packaging import package

    command = "package"
    pack_dir = Path(args.pack_dir)
    out_dir = Path(args.out) if args.out else pack_dir.parent / "dist"
    try:
        outcome = package(pack_dir, out_dir, skip_tests=args.skip_tests)
    except PackforgeError as exc:
        return _emit_operational(command, exc, as_json=args.json)

    if outcome.blocked:
        if args.json:
            _emit_json(
                {
                    "tool": TOOL,
                    "command": command,
                    "tool_version": __version__,
                    "pack": str(pack_dir),
                    "summary": {"status": "refused"},
                    "reasons": [r.to_dict() for r in outcome.reasons],
                }
            )
        else:
            print("packforge package: refusing to package (FR-PACK-4)")
            for reason in outcome.reasons:
                print(_format_finding(reason))
        return EXIT_FINDINGS

    if args.json:
        _emit_json(
            {
                "tool": TOOL,
                "command": command,
                "tool_version": __version__,
                "pack": str(pack_dir),
                "summary": outcome.summary,
                "artifacts": outcome.artifacts,
            }
        )
    else:
        print(f"packforge package — dist: {outcome.dist_dir}")
        for artifact in outcome.artifacts:
            digest = str(artifact["sha256"])
            print(f"  {digest[:16]}...  {artifact['file']} ({artifact['bytes']} bytes)")
    return EXIT_OK


def cmd_verify(args: argparse.Namespace) -> int:
    """`packforge verify` — re-run suites, update the model matrix."""
    from .verify import verify_pack

    command = "verify"
    pack_dir = Path(args.pack_dir)
    models = [m.strip() for m in args.models.split(",")] if args.models else []
    try:
        pack = load_pack(pack_dir)
        evidence = verify_pack(pack, models or None)
    except PackforgeError as exc:
        return _emit_operational(command, exc, as_json=args.json)

    if args.json:
        evidence_payload: dict[str, object] = {
            "tool": TOOL,
            "command": command,
            "tool_version": __version__,
            "pack": str(pack_dir),
        }
        evidence_payload.update(evidence.to_json())
        _emit_json(evidence_payload)
    else:
        print(evidence.to_text())
    return EXIT_OK if evidence.passed else EXIT_FINDINGS


def cmd_init(args: argparse.Namespace) -> int:
    """`packforge init` — scaffold a new canonical pack (FR-CLI-1)."""
    from .scaffold import scaffold_pack

    command = "init"
    pack_dir = Path(args.pack_dir)
    try:
        created = scaffold_pack(pack_dir, name=args.name)
    except PackforgeError as exc:
        return _emit_operational(command, exc, as_json=args.json)

    if args.json:
        _emit_json(
            {
                "tool": TOOL,
                "command": command,
                "tool_version": __version__,
                "pack": str(pack_dir),
                "files": [str(p) for p in created],
            }
        )
    else:
        print(f"packforge init — scaffolded {pack_dir}")
        for path in created:
            print(f"  created {path}")
    return EXIT_OK


# ------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--pack-dir",
        default=DEFAULT_PACK_DIR,
        help="canonical pack root (default: ./pack)",
    )
    common.add_argument(
        "--json",
        action="store_true",
        help="machine-readable output (FR-LINT-5, FR-CLI-3)",
    )

    parser = argparse.ArgumentParser(
        prog="packforge",
        description="Build, validate, test, compile and package agent skill packs.",
    )
    parser.add_argument(
        "--version", action="store_true", help="print the packforge version and exit"
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p_lint = sub.add_parser(
        "lint", parents=[common], help="run every check and report findings"
    )
    p_lint.add_argument(
        "--no-strict",
        dest="strict",
        action="store_false",
        help="accept non-portable frontmatter keys",
    )
    p_lint.set_defaults(handler=cmd_lint, command="lint")

    p_test = sub.add_parser(
        "test", parents=[common], help="run the pack's own test suites"
    )
    p_test.add_argument(
        "--integration",
        action="store_true",
        help="also build and re-parse every target (FR-TEST-4)",
    )
    p_test.set_defaults(handler=cmd_test, command="test")

    p_build = sub.add_parser(
        "build", parents=[common], help="compile the pack for platform targets"
    )
    p_build.add_argument(
        "--target",
        choices=TARGETS,
        default="all",
        help="platform target (FR-CLI-2, default: all)",
    )
    p_build.add_argument(
        "--out", default=None, help="output root (default: dist/ next to the pack)"
    )
    p_build.set_defaults(handler=cmd_build, command="build")

    p_package = sub.add_parser(
        "package", parents=[common], help="lint, test, build and seal dist/"
    )
    p_package.add_argument(
        "--out", default=None, help="output root (default: dist/ next to the pack)"
    )
    p_package.add_argument(
        "--skip-tests", action="store_true", help="skip suites (still lints; FR-PACK-4)"
    )
    p_package.set_defaults(handler=cmd_package, command="package")

    p_verify = sub.add_parser(
        "verify", parents=[common], help="re-run suites and update the model matrix"
    )
    p_verify.add_argument(
        "--models", default=None, help="comma-separated model ids for the matrix"
    )
    p_verify.set_defaults(handler=cmd_verify, command="verify")

    p_init = sub.add_parser(
        "init", parents=[common], help="scaffold a new canonical pack"
    )
    p_init.add_argument(
        "--name", default="my-skill-pack", help="pack name written into the manifest"
    )
    p_init.set_defaults(handler=cmd_init, command="init")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.version:
        print(f"packforge {__version__}")
        return EXIT_OK
    if not getattr(args, "handler", None):
        parser.print_help()
        return EXIT_OK

    try:
        handler = cast("Callable[[argparse.Namespace], int]", args.handler)
        return handler(args)
    except OSError as exc:
        return _emit_operational(args.command, exc, as_json=args.json)


if __name__ == "__main__":
    sys.exit(main())
