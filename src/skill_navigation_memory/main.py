from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any


def _is_core_repo(candidate: Path) -> bool:
    return candidate.is_dir() and (candidate / "pyproject.toml").is_file() and (candidate / "ecosystem").is_dir()


def _candidate_core_repos() -> list[Path]:
    current_file = Path(__file__).resolve()
    repo_root = current_file.parents[2]
    candidates: list[Path] = []

    configured = str(os.getenv("AUTOBOT_CORE_REPO", "")).strip()
    if configured:
        candidates.append(Path(configured).expanduser())

    for anchor in (current_file.parent, Path.cwd().resolve()):
        candidates.extend([anchor, *anchor.parents])

    parent_dir = repo_root.parent
    if parent_dir.exists():
        candidates.extend(path for path in parent_dir.iterdir() if path.is_dir())

    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        resolved = candidate.resolve()
        key = str(resolved).lower()
        if key not in seen:
            seen.add(key)
            unique.append(resolved)
    return unique


def _default_core_repo() -> Path:
    for candidate in _candidate_core_repos():
        if _is_core_repo(candidate):
            return candidate
    raise RuntimeError("Unable to locate the core repo. Set AUTOBOT_CORE_REPO to a valid core repo path.")


def _ensure_core_repo_on_path() -> Path:
    candidate = _default_core_repo()
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))
    return candidate


_CORE_REPO = _ensure_core_repo_on_path()

from ecosystem.contracts import HealthSnapshot, TaskRequest, TaskResult  # noqa: E402
from ecosystem.skills import BaseSkill, SkillCapability, SkillManifest  # noqa: E402

if TYPE_CHECKING:
    from ecosystem.domains.memory import MemoryKnowledgeModule


def _serialize_navigation_destination(destination) -> dict[str, Any]:
    return {
        "id": destination.id,
        "type": destination.type,
        "title": destination.title,
        "aliases": list(destination.aliases),
        "target": destination.target,
        "open_strategy": destination.open_strategy,
        "notes": destination.notes,
        "status": destination.status,
    }


class Skill(BaseSkill):
    def __init__(self, module: "MemoryKnowledgeModule" | None = None) -> None:
        self._module = module

    @property
    def module(self) -> "MemoryKnowledgeModule":
        if self._module is None:
            from ecosystem.domains.memory import MemoryKnowledgeModule

            self._module = MemoryKnowledgeModule()
        return self._module

    def manifest(self) -> SkillManifest:
        return SkillManifest(
            name="skill-navigation-memory",
            version="0.1.0",
            mode="local_plugin",
            entrypoint="src.skill_navigation_memory.main:Skill",
            core_api=">=1.0,<2.0",
            capabilities=[
                SkillCapability(
                    id="memory_knowledge.save_navigation_destination",
                    description="Persist a named navigation destination.",
                    input_schema={"type": "object"},
                    output_schema={"type": "object"},
                    retry_policy="bounded_backoff",
                    observability_events=["memory_knowledge.save_navigation_destination"],
                ),
                SkillCapability(
                    id="memory_knowledge.save_preferred_site",
                    description="Persist a preferred site mapping.",
                    input_schema={"type": "object"},
                    output_schema={"type": "object"},
                    retry_policy="bounded_backoff",
                    observability_events=["memory_knowledge.save_preferred_site"],
                ),
            ],
            permissions={
                "read_memory": True,
                "write_memory": True,
                "internet_access": False,
                "file_write": True,
                "external_actions": False,
            },
            healthcheck={"kind": "python", "target": "src.skill_navigation_memory.main:healthcheck"},
            timeout_ms=60000,
            enabled_by_default=True,
        )

    def healthcheck(self) -> HealthSnapshot:
        return HealthSnapshot(
            status="healthy",
            available=True,
            updated_at=None,
            detail="Navigation memory bridge is available.",
            counters={},
            evidence={"bridge_mode": True},
        )

    def execute(self, request: TaskRequest) -> TaskResult:
        capability = str(request.capability or "").strip()
        params = dict(request.parameters or {})
        navigation_memory = self.module.navigation_memory()
        if capability == "memory_knowledge.save_navigation_destination":
            from ecosystem.domains.memory.navigation import NavigationSaveRequest

            save_request = NavigationSaveRequest(
                title=str(params.get("title") or "").strip(),
                target=str(params.get("target") or request.target or "").strip(),
                aliases=tuple(params.get("aliases") or ()),
                type=str(params.get("type") or "web").strip() or "web",
                open_strategy=str(params.get("open_strategy") or "browser_session").strip() or "browser_session",
            )
            result = self.module.upsert_navigation_destination(navigation_memory, save_request)
            payload = {
                "status": "completed",
                "detail": f"Navigation destination {result.operation}.",
                "navigation_memory": {
                    "operation": result.operation,
                    "destination": _serialize_navigation_destination(result.destination),
                    "path": result.path,
                },
            }
        elif capability == "memory_knowledge.save_preferred_site":
            from ecosystem.domains.memory.navigation import PreferredSiteSaveRequest

            save_request = PreferredSiteSaveRequest(
                site_key=str(params.get("site_key") or "").strip(),
                target=str(params.get("target") or request.target or "").strip(),
                label=str(params.get("label") or "").strip(),
            )
            result = self.module.upsert_preferred_site(navigation_memory, save_request)
            payload = {
                "status": "completed",
                "detail": f"Preferred site {result.operation}.",
                "preferred_site": {
                    "operation": result.operation,
                    "site_key": result.site_key,
                    "target": result.target,
                    "path": result.path,
                },
            }
        else:
            raise ValueError(f"Unsupported capability: {capability}")
        return TaskResult(
            task_id=request.task_id,
            status="completed",
            detail=payload["detail"],
            artifacts={"result": payload},
            evidence={"bridge_mode": True},
            next_actions=[],
            module_name="skill-navigation-memory",
            capability=capability,
        )


def healthcheck() -> dict[str, Any]:
    return Skill().healthcheck().as_dict()
