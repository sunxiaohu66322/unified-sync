#!/usr/bin/env python3
"""Phoenix installation doctor.

Verify -> Auto-Fix -> Restart -> Re-Verify 的前半段：
- 检查 Phoenix 文件、插件、皮肤、配置
- 自动修复可恢复问题
- 可选运行时自检

默认面向安装器使用；也可单独运行：
  python3 doctor.py --fix
  python3 doctor.py --verify
  python3 doctor.py --json
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_SKIN_TEXT = '''name: phoenix
description: "不死鸟 Phoenix — 浴火不灭，迭代永生"
branding:
  agent_name: "Hermes × Phoenix"
  welcome: "🔥 Hermes × Phoenix — 浴火不灭，迭代永生"
  goodbye: "🔥 不死鸟浴火，下次重生再见！"
  response_label: " 🔥 Phoenix "
'''


@dataclass
class DoctorIssue:
    kind: str
    detail: str
    repairable: bool = True


@dataclass
class DoctorFix:
    kind: str
    detail: str


@dataclass
class DoctorReport:
    healthy: bool
    issues: List[DoctorIssue] = field(default_factory=list)
    fixes: List[DoctorFix] = field(default_factory=list)
    recheck_issues: List[DoctorIssue] = field(default_factory=list)
    runtime_ok: Optional[bool] = None
    runtime_error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "healthy": self.healthy,
            "issues": [issue.__dict__ for issue in self.issues],
            "fixes": [fix.__dict__ for fix in self.fixes],
            "recheck_issues": [issue.__dict__ for issue in self.recheck_issues],
            "runtime_ok": self.runtime_ok,
            "runtime_error": self.runtime_error,
        }


class PhoenixDoctor:
    def __init__(
        self,
        hermes_home: Optional[Path] = None,
        phoenix_home: Optional[Path] = None,
        hermes_agent_dir: Optional[Path] = None,
        verify_runtime: bool = True,
    ):
        self.hermes_home = Path(hermes_home or Path.home() / ".hermes")
        self.phoenix_home = Path(phoenix_home or self.hermes_home / "phoenix")
        self.hermes_agent_dir = Path(hermes_agent_dir or self._detect_hermes_agent_dir())
        self.bundled_plugin_dir = self.hermes_agent_dir / "plugins" / "phoenix_full"
        self.skin_dir = self.hermes_home / "skins"
        self.env_file = self.hermes_home / ".env"
        self.config_file = self.hermes_home / "config.yaml"
        self.verify_runtime = verify_runtime
        self.source_root = Path(__file__).resolve().parent

    def _detect_hermes_agent_dir(self) -> str:
        candidates = [
            os.environ.get("HERMES_AGENT_DIR", ""),
            str(self.hermes_home / "hermes-agent"),
            str(Path.home() / ".hermes" / "hermes-agent"),
            "/mnt/projects/hermes-agent",
            str(Path.home() / "projects" / "hermes-agent"),
            str(Path.home() / "Desktop" / "hermes-agent"),
        ]
        for candidate in candidates:
            if candidate and Path(candidate).exists():
                return candidate
        return str(self.hermes_home / "hermes-agent")

    def _read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def _write_text(self, path: Path, text: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def _load_yaml(self) -> Optional[Any]:
        try:
            import yaml  # type: ignore
        except Exception:
            return None
        if not self.config_file.exists() or not self.config_file.read_text(encoding="utf-8").strip():
            return {}
        data = yaml.safe_load(self.config_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}

    def _save_yaml(self, data: Dict[str, Any]):
        try:
            import yaml  # type: ignore
        except Exception:
            return False
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        return True

    def _load_phoenix_config(self) -> Dict[str, Any]:
        cfg = self.phoenix_home / "config.json"
        if not cfg.exists():
            return {}
        try:
            data = json.loads(cfg.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_phoenix_config(self, data: Dict[str, Any]) -> bool:
        cfg = self.phoenix_home / "config.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return True

    def _check_phoenix_open_config(self, issues: List[DoctorIssue]):
        """V5.1 权威配置检查：phoenix/config.json → phoenix_open.model_tiers/providers。"""
        data = self._load_phoenix_config()
        if not data:
            issues.append(DoctorIssue("invalid_phoenix_config", "config.json missing or invalid JSON", repairable=False))
            return
        open_cfg = data.get("phoenix_open")
        if not isinstance(open_cfg, dict):
            issues.append(DoctorIssue("missing_phoenix_open", "config.json: phoenix_open"))
            return
        tiers = open_cfg.get("model_tiers")
        providers = open_cfg.get("providers")
        if not isinstance(tiers, dict):
            issues.append(DoctorIssue("missing_model_tiers", "phoenix_open.model_tiers"))
            tiers = {}
        if not isinstance(providers, dict):
            issues.append(DoctorIssue("missing_providers", "phoenix_open.providers"))
            providers = {}

        required_tiers = ["daily", "medium", "deep", "god", "super_god"]
        for tier_name in required_tiers:
            tier = tiers.get(tier_name)
            if not isinstance(tier, dict):
                issues.append(DoctorIssue("missing_model_tier", tier_name))
                continue
            if not tier.get("model"):
                issues.append(DoctorIssue("tier_missing_model", tier_name))
            if not tier.get("provider"):
                issues.append(DoctorIssue("tier_missing_provider", tier_name))
            fallback = tier.get("fallback")
            if not isinstance(fallback, dict) or not fallback.get("model") or not fallback.get("provider"):
                issues.append(DoctorIssue("tier_missing_fallback", tier_name))
            if tier_name in ("daily", "medium") and tier.get("requires_approval") is True:
                issues.append(DoctorIssue("low_tier_requires_approval", tier_name, repairable=False))
            if tier_name in ("deep", "god", "super_god") and tier.get("requires_approval") is not True:
                issues.append(DoctorIssue("high_tier_without_approval", tier_name))

        for provider_name, provider_cfg in providers.items():
            if not isinstance(provider_cfg, dict):
                issues.append(DoctorIssue("invalid_provider_config", provider_name))
                continue
            if not provider_cfg.get("base_url"):
                issues.append(DoctorIssue("provider_missing_base_url", provider_name))
            if not provider_cfg.get("is_local") and not provider_cfg.get("api_key_env") and not provider_cfg.get("api_key"):
                issues.append(DoctorIssue("provider_missing_key_env", provider_name))

        # 调 ProviderResolver 做防串 Key 绑定审计；不打印真实 Key。
        try:
            provider_root = self.phoenix_home
            if str(provider_root) not in sys.path:
                sys.path.insert(0, str(provider_root))
            from core.provider_resolver import ProviderResolver  # type: ignore
            resolver_issues = ProviderResolver(data).validate_all()
            for item in resolver_issues:
                issues.append(DoctorIssue("provider_resolver", item, repairable=False))
        except Exception as exc:
            issues.append(DoctorIssue("provider_resolver_exception", str(exc), repairable=False))


    def _upsert_yaml(self, dotted_key: str, value: Any):
        data = self._load_yaml()
        if data is None:
            return False
        cur = data
        parts = dotted_key.split(".")
        for part in parts[:-1]:
            if not isinstance(cur.get(part), dict):
                cur[part] = {}
            cur = cur[part]
        cur[parts[-1]] = value
        return self._save_yaml(data)

    def _check_file_exists(self, rel: str, issues: List[DoctorIssue]):
        path = self.phoenix_home / rel
        if not path.exists():
            issues.append(DoctorIssue("missing_file", rel))

    def _check_feature_registry(self, issues: List[DoctorIssue]):
        registry = self.phoenix_home / "feature_registry.json"
        if not registry.exists():
            issues.append(DoctorIssue("missing_feature_registry", str(registry)))
            return
        try:
            data = json.loads(registry.read_text(encoding="utf-8"))
        except Exception:
            issues.append(DoctorIssue("invalid_feature_registry", str(registry)))
            return
        meta = data.get("_meta") if isinstance(data, dict) else None
        categories = data.get("categories") if isinstance(data, dict) else None
        if not isinstance(meta, dict) or not isinstance(categories, dict) or not categories:
            issues.append(DoctorIssue("empty_feature_registry", str(registry)))

    def _check_bundle_sync(self, issues: List[DoctorIssue]):
        src = self.phoenix_home / "plugins" / "phoenix_full"
        if not src.exists():
            issues.append(DoctorIssue("missing_source_plugin", "plugins/phoenix_full"))
            return
        src_init = src / "__init__.py"
        src_yaml = src / "plugin.yaml"
        dst_init = self.bundled_plugin_dir / "__init__.py"
        dst_yaml = self.bundled_plugin_dir / "plugin.yaml"
        if not dst_init.exists() or not dst_yaml.exists():
            issues.append(DoctorIssue("bundled_plugin_missing", str(self.bundled_plugin_dir)))
            return
        if self._read_text(src_init) != self._read_text(dst_init):
            issues.append(DoctorIssue("bundled_plugin_drift", "__init__.py"))
        if self._read_text(src_yaml) != self._read_text(dst_yaml):
            issues.append(DoctorIssue("bundled_plugin_drift", "plugin.yaml"))

    def _check_skin(self, issues: List[DoctorIssue]):
        skin = self.skin_dir / "phoenix.yaml"
        if not skin.exists():
            issues.append(DoctorIssue("missing_skin", str(skin)))
            return
        text = self._read_text(skin)
        if "Phoenix" not in text or "phoenix" not in text.lower():
            issues.append(DoctorIssue("invalid_skin", str(skin)))
        import re
        if re.search(r"\b[Vv]\d+(?:\.\d+)+", text):
            issues.append(DoctorIssue("fixed_version_skin", str(skin)))

    def _check_config(self, issues: List[DoctorIssue]):
        data = self._load_yaml()
        if data is None:
            issues.append(DoctorIssue("yaml_dependency_missing", "PyYAML not available", repairable=False))
            return
        if not self.config_file.exists():
            issues.append(DoctorIssue("missing_config", str(self.config_file)))
        expected = {
            "display.skin": "phoenix",
            "memory.memory_enabled": True,
            "memory.user_profile_enabled": True,
            "checkpoints.enabled": True,
            "compression.enabled": True,
            "privacy.redact_pii": True,
        }
        for key, expected_value in expected.items():
            cur = data
            for part in key.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    issues.append(DoctorIssue("missing_config_key", key))
                    break
                cur = cur[part]
            else:
                if cur != expected_value:
                    issues.append(DoctorIssue("config_mismatch", f"{key}={cur!r}"))
        plugins = (((data or {}).get("plugins") or {}).get("enabled"))
        if not isinstance(plugins, list) or "phoenix-full" not in plugins:
            issues.append(DoctorIssue("missing_plugin_enable", "plugins.enabled"))
        self._check_phoenix_open_config(issues)

    def _get_nested(self, data: Dict[str, Any], dotted_key: str) -> Any:
        cur: Any = data
        for part in dotted_key.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur

    def _check_fallback_config(self, data: Dict[str, Any], issues: List[DoctorIssue]):
        """Deprecated in V5.1. 权威配置已迁移到 config.json: phoenix_open。"""
        return


    def _check_runtime(self, report: DoctorReport):
        if not self.verify_runtime:
            report.runtime_ok = None
            return
        try:
            pkg_parent = self.phoenix_home.parent
            if str(pkg_parent) not in sys.path:
                sys.path.insert(0, str(pkg_parent))
            from phoenix import Phoenix  # type: ignore
            phoenix = Phoenix()
            health = phoenix.health_check()
            maintenance = health.get("maintenance", {}) if isinstance(health, dict) else {}
            report.runtime_ok = bool(health)
            if not maintenance.get("healthy", True):
                report.recheck_issues.append(DoctorIssue("runtime_health", json.dumps(maintenance, ensure_ascii=False)))
        except Exception as exc:  # pragma: no cover - surfaced in report
            report.runtime_ok = False
            report.runtime_error = str(exc)
            report.recheck_issues.append(DoctorIssue("runtime_exception", str(exc), repairable=False))

    def verify(self) -> DoctorReport:
        issues: List[DoctorIssue] = []
        for rel in [
            "phoenix.py",
            "__init__.py",
            "cli.py",
            "doctor.py",
            "config.json",
            "integration/hermes_bridge.py",
            "integration/cli_command.py",
            "self_heal/unified_maintenance.py",
            "plugins/phoenix_full/__init__.py",
            "plugins/phoenix_full/plugin.yaml",
        ]:
            self._check_file_exists(rel, issues)
        self._check_feature_registry(issues)
        self._check_bundle_sync(issues)
        ledger_dir = self.phoenix_home / "data"
        try:
            ledger_dir.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            issues.append(DoctorIssue("ledger_dir_unwritable", str(exc), repairable=False))
        self._check_skin(issues)
        self._check_config(issues)
        report = DoctorReport(healthy=not issues, issues=issues)
        self._check_runtime(report)
        if report.runtime_ok is False:
            report.healthy = False
        return report

    def _copy_plugin(self) -> Optional[DoctorFix]:
        src = self.phoenix_home / "plugins" / "phoenix_full"
        if not src.exists():
            return None
        self.bundled_plugin_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "__init__.py", self.bundled_plugin_dir / "__init__.py")
        shutil.copy2(src / "plugin.yaml", self.bundled_plugin_dir / "plugin.yaml")
        return DoctorFix("sync_plugin", str(self.bundled_plugin_dir))

    def _repair_skin(self) -> Optional[DoctorFix]:
        skin = self.skin_dir / "phoenix.yaml"
        source_skin = self.phoenix_home / "_package_skins" / "phoenix.yaml"
        self.skin_dir.mkdir(parents=True, exist_ok=True)
        if source_skin.exists():
            shutil.copy2(source_skin, skin)
        else:
            self._write_text(skin, DEFAULT_SKIN_TEXT)
        return DoctorFix("install_skin", str(skin))

    def _repair_feature_registry(self) -> Optional[DoctorFix]:
        source = self.source_root / "feature_registry.json"
        target = self.phoenix_home / "feature_registry.json"
        if source.exists():
            shutil.copy2(source, target)
            return DoctorFix("install_feature_registry", str(target))
        return None

    def _repair_config(self) -> List[DoctorFix]:
        """修复 Hermes config.yaml 里的通用启用项；V5.1 模型权威源不在这里。"""
        fixes: List[DoctorFix] = []
        if not self.config_file.exists():
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            self.config_file.write_text("{}\n", encoding="utf-8")
            fixes.append(DoctorFix("create_config", str(self.config_file)))
        targets = [
            ("display.skin", "phoenix"),
            ("display.resume_display", "full"),
            ("display.tui_auto_resume_recent", True),
            ("display.streaming", True),
            ("compression.enabled", True),
            ("compression.threshold", 0.5),
            ("compression.target_ratio", 0.2),
            ("checkpoints.enabled", True),
            ("checkpoints.max_snapshots", 50),
            ("memory.memory_enabled", True),
            ("memory.user_profile_enabled", True),
            ("privacy.redact_pii", True),
        ]
        for key, value in targets:
            if self._upsert_yaml(key, value):
                fixes.append(DoctorFix("set_config", key))
        data = self._load_yaml() or {}
        plugins = (((data.get("plugins") or {}).get("enabled")) if isinstance(data, dict) else None)
        if not isinstance(plugins, list):
            self._upsert_yaml("plugins.enabled", ["phoenix-full", "disk-cleanup"])
            fixes.append(DoctorFix("set_config", "plugins.enabled"))
        elif "phoenix-full" not in plugins:
            plugins = list(plugins)
            plugins.append("phoenix-full")
            self._upsert_yaml("plugins.enabled", plugins)
            fixes.append(DoctorFix("set_config", "plugins.enabled"))
        return fixes


    def auto_fix(self, issues: List[DoctorIssue]) -> List[DoctorFix]:
        fixes: List[DoctorFix] = []
        issue_kinds = {issue.kind for issue in issues}
        if issue_kinds.intersection({"bundled_plugin_missing", "bundled_plugin_drift"}):
            fix = self._copy_plugin()
            if fix:
                fixes.append(fix)
        if issue_kinds.intersection({"missing_skin", "invalid_skin", "fixed_version_skin"}):
            fixes.append(self._repair_skin())
        if issue_kinds.intersection({"missing_feature_registry", "invalid_feature_registry", "empty_feature_registry"}):
            fix = self._repair_feature_registry()
            if fix:
                fixes.append(fix)
        if issue_kinds.intersection({"missing_config", "missing_config_key", "config_mismatch", "missing_plugin_enable"}):
            fixes.extend(self._repair_config())
        return fixes

    def run(self, apply_fixes: bool = True) -> DoctorReport:
        report = self.verify()
        if apply_fixes and report.issues:
            report.fixes = self.auto_fix(report.issues)
            recheck = self.verify()
            report.recheck_issues = recheck.issues
            report.runtime_ok = recheck.runtime_ok
            report.runtime_error = recheck.runtime_error
            report.healthy = not recheck.issues and (recheck.runtime_ok is not False)
        return report


def _print_report(report: DoctorReport):
    print("🩺 Phoenix Doctor 报告")
    print(f"  健康: {report.healthy}")
    print(f"  问题: {len(report.issues)}")
    for issue in report.issues:
        flag = "可修复" if issue.repairable else "跳过"
        print(f"  - [{flag}] {issue.kind}: {issue.detail}")
    if report.fixes:
        print(f"  修复: {len(report.fixes)}")
        for fix in report.fixes:
            print(f"  - {fix.kind}: {fix.detail}")
    if report.recheck_issues:
        print(f"  复检问题: {len(report.recheck_issues)}")
        for issue in report.recheck_issues:
            print(f"  - {issue.kind}: {issue.detail}")
    if report.runtime_ok is not None:
        print(f"  运行时检查: {report.runtime_ok}")
    if report.runtime_error:
        print(f"  运行时错误: {report.runtime_error}")
    print("")
    print("SUMMARY", "PASS" if report.healthy else "FAIL")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Phoenix installation doctor")
    parser.add_argument("--fix", action="store_true", help="auto-fix repairable issues")
    parser.add_argument("--verify", action="store_true", help="verify only, no fixes")
    parser.add_argument("--json", action="store_true", help="print JSON report")
    parser.add_argument("--no-runtime", action="store_true", help="skip runtime import/health check")
    parser.add_argument("--home", type=str, default=None, help="override Hermes home")
    parser.add_argument("--phoenix-home", type=str, default=None, help="override Phoenix home")
    args = parser.parse_args(argv)

    apply_fixes = args.fix or not args.verify
    doctor = PhoenixDoctor(
        hermes_home=Path(args.home) if args.home else None,
        phoenix_home=Path(args.phoenix_home) if args.phoenix_home else None,
        verify_runtime=not args.no_runtime,
    )
    report = doctor.run(apply_fixes=apply_fixes)
    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        _print_report(report)
    return 0 if report.healthy else 1


if __name__ == "__main__":
    raise SystemExit(main())
