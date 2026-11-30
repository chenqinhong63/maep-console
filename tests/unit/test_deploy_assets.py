"""P8 deploy assets smoke checks (no Docker required)."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_compose_yaml_parses_and_has_core_services() -> None:
    path = ROOT / "docker" / "docker-compose.yml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["name"] == "maep"
    services = data["services"]
    assert set(services) >= {"postgres", "api", "web"}
    assert services["postgres"]["image"].startswith("postgres:16")
    assert services["api"]["build"]["dockerfile"] == "docker/Dockerfile.api"
    assert services["web"]["build"]["dockerfile"] == "docker/Dockerfile.web"


def test_dockerfiles_and_scripts_exist() -> None:
    required = [
        "docker/Dockerfile.api",
        "docker/Dockerfile.web",
        "docker/entrypoint-api.sh",
        "scripts/backup-postgres.sh",
        "scripts/restore-postgres.sh",
        "scripts/deploy-linux.sh",
        "scripts/deploy-windows.ps1",
        "docs/deployment.md",
        "docs/production-checklist.md",
        "backups/.gitkeep",
    ]
    for rel in required:
        assert (ROOT / rel).is_file(), f"missing {rel}"


def test_entrypoint_and_backup_scripts_are_shell() -> None:
    for rel in (
        "docker/entrypoint-api.sh",
        "scripts/backup-postgres.sh",
        "scripts/restore-postgres.sh",
        "scripts/deploy-linux.sh",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert text.startswith("#!")
        assert "set -" in text


def test_next_standalone_output_enabled() -> None:
    cfg = (ROOT / "frontend" / "next.config.ts").read_text(encoding="utf-8")
    assert 'output: "standalone"' in cfg or "output: 'standalone'" in cfg
