from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path


STAGE_ID = "0954L_ART_RENDER_BLOCK_PREVIEW_BRIDGE_APPLY_CONTRACT_OR_GATE"
STAGE_TYPE = "art_render_block_preview_bridge_apply_contract_or_gate_only"
PASS_STATUS = "ART_RENDER_BLOCK_PREVIEW_BRIDGE_APPLY_CONTRACT_OR_GATE_PASS"
NEXT_STAGE = "0954M_ART_RENDER_BLOCK_PREVIEW_BRIDGE_READONLY_APPLY_CONTRACT"
PY_OK = "ALL_0954L_ART_RENDER_BLOCK_PREVIEW_BRIDGE_APPLY_CONTRACT_OR_GATE_CHECKS_OK"
PACKAGE_MANIFEST = "docs/audit_packages/art_render_block_preview_bridge_apply_contract_or_gate_0954L_manifest.json"
ZIP_PATH = "docs/audit_packages/art_render_block_preview_bridge_apply_contract_or_gate_0954L.zip"

REQUIRED_FILES = [
    "docs/foundation/art_render_block_preview_bridge_apply_contract_or_gate_0954L.md",
    "docs/foundation/art_render_block_preview_bridge_apply_contract_or_gate_0954L.json",
    "docs/audit/art_render_block_preview_bridge_apply_contract_or_gate_0954L_report.md",
    "docs/audit/art_render_block_preview_bridge_apply_contract_or_gate_0954L_result.json",
    "docs/audit/art_render_block_preview_bridge_apply_contract_or_gate_0954L_checklist.json",
    "scripts/validate_art_render_block_preview_bridge_apply_contract_or_gate_0954L.py",
    PACKAGE_MANIFEST,
]

SOURCE_FILES = [
    "docs/foundation/art_render_block_preview_bridge_scope_contract_0954K.json",
    "docs/audit/art_render_block_preview_bridge_scope_contract_0954K_report.md",
    "docs/audit_packages/art_render_block_preview_bridge_scope_contract_0954K_manifest.json",
    "docs/audit/legacy_card_updates_to_art_render_block_inactive_seal_0954J_result.json",
    "docs/audit/legacy_card_updates_to_art_render_block_inactive_seal_0954J_report.md",
    "docs/audit_packages/legacy_card_updates_to_art_render_block_inactive_seal_0954J_manifest.json",
    "compatibility/card_updates/legacy_card_updates_art_render_block_inactive_apply_0954H.json",
    "docs/audit/legacy_card_updates_to_art_render_block_inactive_smoke_0954I_result.json",
    "platform_core/render_blocks/render_block_type_schema_0954C.json",
    "subject_packs/art/topic_contexts/qinglv_china_color_topic_context_0954E.json",
    "docs/contracts/workbench_runtime_preview_bridge_069E.schema.json",
    "docs/frontend_experience/workbench_runtime_preview_bridge_069E_report.md",
    "docs/frontend_experience/workbench_preview_viewmodel_contract_071A.md",
    "docs/frontend_experience/workbench_preview_viewmodel_builder_071B.md",
]

MUST_BE_FALSE = [
    "direct_apply_allowed",
    "apply_allowed_next",
    "apply_performed",
    "preview_bridge_apply_connected",
    "runtime_import_allowed",
    "active_render_allowed",
    "provider_called",
    "memory_read",
    "memory_write",
    "feishu_writeback",
    "formal_scoring",
    "formal_export",
    "server_deploy",
    "frontend_modified",
    "index_html_modified",
    "existing_frontend_runtime_modified",
    "component_grid_behavior_changed",
    "backend_modified",
    "endpoint_created",
    "runtime_executed",
    "adapter_executed",
    "server_executed",
    "active_render_plan_created",
    "inactive_actions_made_executable",
    "real_preview_bridge_apply_connected",
]

RUNTIME_FILES_TO_SCAN = [
    "frontend/workbench/index.html",
    "frontend/workbench/workbench_dynamic_cards_v1.js",
    "frontend/workbench/workbench_agent_runtime_client_v1.js",
    "frontend/workbench/workbench_runtime_preview_bridge_069E.js",
    "frontend/workbench/workbench_preview_viewmodel_adapter_070G.js",
    "backend/xiaobei_ai/workbench_preview_viewmodel_builder_071B.py",
    "backend/xiaobei_ai/workbench_preview_viewmodel_routes_071C.py",
]

FORBIDDEN_RUNTIME_REFS = [
    "art_render_block_preview_bridge_apply_contract_or_gate_0954L",
    "validate_art_render_block_preview_bridge_apply_contract_or_gate_0954L",
]

FORBIDDEN_ZIP_PATTERNS = [
    re.compile(r"(^|/)\.env($|[./_-])", re.IGNORECASE),
    re.compile(r"token", re.IGNORECASE),
    re.compile(r"secret", re.IGNORECASE),
    re.compile(r"student[_-]?private", re.IGNORECASE),
    re.compile(r"真实学生数据"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=None)
    return parser.parse_args()


def get_root() -> Path:
    args = parse_args()
    if args.root:
        return Path(args.root).resolve()
    return Path(__file__).resolve().parents[1]


ROOT = get_root()


def read_json(relative_path: str) -> dict:
    with (ROOT / relative_path).open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise AssertionError(f"{relative_path} must contain a JSON object")
    return value


def normalize_newlines(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def bytes_match_manifest(path: Path, expected_sha: str, expected_size: int) -> bool:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() == expected_sha and len(data) == expected_size:
        return True
    return hashlib.sha256(normalize_newlines(data)).hexdigest() == expected_sha


def assert_files_exist() -> None:
    for relative_path in [*REQUIRED_FILES, *SOURCE_FILES]:
        if not (ROOT / relative_path).is_file():
            raise AssertionError(f"missing file: {relative_path}")
    if not (ROOT / ZIP_PATH).is_file():
        raise AssertionError(f"missing zip: {ZIP_PATH}")


def assert_contract_payload(payload: dict, label: str) -> None:
    if payload.get("stage_id") != STAGE_ID:
        raise AssertionError(f"{label} stage_id mismatch")
    if payload.get("stage_type") != STAGE_TYPE:
        raise AssertionError(f"{label} stage_type mismatch")
    if payload.get("previous_stage") != "0954K_ART_RENDER_BLOCK_PREVIEW_BRIDGE_SCOPE_CONTRACT":
        raise AssertionError(f"{label} previous_stage mismatch")
    if payload.get("previous_status") != "ART_RENDER_BLOCK_PREVIEW_BRIDGE_SCOPE_CONTRACT_PASS":
        raise AssertionError(f"{label} previous_status mismatch")
    for key in MUST_BE_FALSE:
        if payload.get(key) is not False:
            raise AssertionError(f"{label} {key} must be false")
    if payload.get("apply_allowed_next_requires_user_confirmation") is not True:
        raise AssertionError(f"{label} apply_allowed_next_requires_user_confirmation must be true")
    if payload.get("next_stage_requires_explicit_decision") is not True:
        raise AssertionError(f"{label} next_stage_requires_explicit_decision must be true")
    if payload.get("final_status") != PASS_STATUS:
        raise AssertionError(f"{label} final_status mismatch")
    if payload.get("recommended_next_stage") != NEXT_STAGE:
        raise AssertionError(f"{label} recommended_next_stage mismatch")


def assert_contract_and_result() -> None:
    contract = read_json("docs/foundation/art_render_block_preview_bridge_apply_contract_or_gate_0954L.json")
    result = read_json("docs/audit/art_render_block_preview_bridge_apply_contract_or_gate_0954L_result.json")
    assert_contract_payload(contract, "contract")
    assert_contract_payload(result, "result")
    if contract.get("mode") != "contract_or_gate_only_no_apply":
        raise AssertionError("contract mode mismatch")
    if contract.get("decision_type") != "apply_contract_or_gate":
        raise AssertionError("decision_type mismatch")
    if result.get("apply_contract_or_gate_created") is not True:
        raise AssertionError("result apply_contract_or_gate_created must be true")
    if result.get("scope_contract_verified") is not True:
        raise AssertionError("result scope_contract_verified must be true")
    if result.get("seal_chain_reference_verified") is not True:
        raise AssertionError("result seal_chain_reference_verified must be true")
    refs = set(contract.get("read_only_reference_sources") or [])
    for source in SOURCE_FILES:
        if source not in refs:
            raise AssertionError(f"readonly reference missing: {source}")
    if contract.get("allowed_next_stage") != NEXT_STAGE:
        raise AssertionError("allowed_next_stage mismatch")


def assert_source_chain() -> None:
    k = read_json("docs/foundation/art_render_block_preview_bridge_scope_contract_0954K.json")
    j = read_json("docs/audit/legacy_card_updates_to_art_render_block_inactive_seal_0954J_result.json")
    i = read_json("docs/audit/legacy_card_updates_to_art_render_block_inactive_smoke_0954I_result.json")
    asset = read_json("compatibility/card_updates/legacy_card_updates_art_render_block_inactive_apply_0954H.json")
    if k.get("final_status") != "ART_RENDER_BLOCK_PREVIEW_BRIDGE_SCOPE_CONTRACT_PASS":
        raise AssertionError("0954K final_status mismatch")
    if k.get("next_stage_requires_explicit_decision") is not True:
        raise AssertionError("0954K next_stage_requires_explicit_decision mismatch")
    if j.get("final_status") != "LEGACY_CARD_UPDATES_ART_RENDER_BLOCK_INACTIVE_SEALED":
        raise AssertionError("0954J final_status mismatch")
    if i.get("final_status") != "LEGACY_CARD_UPDATES_ART_RENDER_BLOCK_INACTIVE_SMOKE_PASS":
        raise AssertionError("0954I final_status mismatch")
    if len(asset.get("legacy_card_blocks", [])) != 12:
        raise AssertionError("0954H legacy card count mismatch")
    if asset.get("compatibility_runtime_imported") is not False or asset.get("component_grid_behavior_changed") is not False:
        raise AssertionError("0954H boundary mismatch")


def assert_static_preview_refs() -> None:
    schema = read_json("docs/contracts/workbench_runtime_preview_bridge_069E.schema.json")
    if schema.get("title") != "069E Workbench Runtime Preview Bridge":
        raise AssertionError("069E schema title mismatch")
    for relative_path, phrase in [
        ("docs/frontend_experience/workbench_runtime_preview_bridge_069E_report.md", "runtime_attached"),
        ("docs/frontend_experience/workbench_preview_viewmodel_contract_071A.md", "Workbench Preview ViewModel"),
        ("docs/frontend_experience/workbench_preview_viewmodel_builder_071B.md", "纯函数"),
    ]:
        if phrase not in (ROOT / relative_path).read_text(encoding="utf-8"):
            raise AssertionError(f"{relative_path} missing {phrase}")


def run_static_checks() -> None:
    subprocess.run([sys.executable, "-m", "py_compile", str(ROOT / "scripts/validate_art_render_block_preview_bridge_apply_contract_or_gate_0954L.py")], check=True, cwd=ROOT)


def assert_runtime_not_imported() -> None:
    for relative_path in RUNTIME_FILES_TO_SCAN:
        path = ROOT / relative_path
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for ref in FORBIDDEN_RUNTIME_REFS:
            if ref in text:
                raise AssertionError(f"runtime file references 0954L gate: {relative_path} -> {ref}")


def assert_report() -> None:
    report = (ROOT / "docs/audit/art_render_block_preview_bridge_apply_contract_or_gate_0954L_report.md").read_text(encoding="utf-8")
    for phrase in [
        "apply_allowed_next=false",
        "apply_allowed_next_requires_user_confirmation=true",
        "apply_performed=false",
        "preview_bridge_apply_connected=false",
        "next_stage_requires_explicit_decision=true",
        PY_OK,
    ]:
        if phrase not in report:
            raise AssertionError(f"report missing phrase: {phrase}")


def assert_zip_path_safe(name: str) -> None:
    if "\\" in name:
        raise AssertionError(f"zip path must use forward slashes: {name}")
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        raise AssertionError(f"zip path must be relative: {name}")
    parts = name.split("/")
    if ".." in parts or any(part == "" for part in parts):
        raise AssertionError(f"zip path must not contain empty or parent segments: {name}")
    for pattern in FORBIDDEN_ZIP_PATTERNS:
        if pattern.search(name):
            raise AssertionError(f"zip contains forbidden path pattern: {name}")


def assert_zip_manifest(expected_files: list[str]) -> None:
    manifest = read_json(PACKAGE_MANIFEST)
    if manifest.get("stage_id") != STAGE_ID:
        raise AssertionError("package manifest stage_id mismatch")
    if manifest.get("package_type") != "github_review_audit_package":
        raise AssertionError("package_type mismatch")
    files = manifest.get("files")
    if not isinstance(files, list):
        raise AssertionError("manifest files must be list")
    manifest_paths = {item.get("path") for item in files}
    expected_paths = set(expected_files)
    if manifest_paths != expected_paths:
        raise AssertionError(f"manifest paths mismatch: {sorted(manifest_paths ^ expected_paths)}")
    entries = {}
    for item in files:
        path = item.get("path")
        assert_zip_path_safe(path)
        entries[path] = item
        if path == PACKAGE_MANIFEST and item.get("sha256") == "SELF_REFERENTIAL_MANIFEST":
            continue
        if not bytes_match_manifest(ROOT / path, item.get("sha256"), item.get("size_bytes")):
            raise AssertionError(f"manifest sha256 mismatch: {path}")
    with zipfile.ZipFile(ROOT / ZIP_PATH, "r") as archive:
        names = set(archive.namelist())
        for name in names:
            assert_zip_path_safe(name)
        if names != manifest_paths:
            raise AssertionError(f"zip/manifest path mismatch: {sorted(names ^ manifest_paths)}")
        for name in names:
            entry = entries[name]
            data = archive.read(name)
            if name == PACKAGE_MANIFEST and entry.get("sha256") == "SELF_REFERENTIAL_MANIFEST":
                continue
            if entry.get("sha256") != hashlib.sha256(data).hexdigest():
                raise AssertionError(f"zip sha256 mismatch: {name}")
            if entry.get("size_bytes") != len(data):
                raise AssertionError(f"zip size mismatch: {name}")
    if manifest.get("zip_self_entry_count") != len(expected_paths):
        raise AssertionError("zip_self_entry_count mismatch")


def main() -> int:
    try:
        assert_files_exist()
        assert_contract_and_result()
        assert_source_chain()
        assert_static_preview_refs()
        run_static_checks()
        assert_runtime_not_imported()
        assert_report()
        assert_zip_manifest([*REQUIRED_FILES, *SOURCE_FILES])
    except Exception as exc:
        print(f"0954L_VALIDATION_FAILED: {exc}", file=sys.stderr)
        return 1
    print(PY_OK)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
