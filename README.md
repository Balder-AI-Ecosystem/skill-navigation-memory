# skill-navigation-memory

Standalone navigation memory skill repo for destination and preferred-site persistence.

## Responsibility

This repo owns the write-side navigation memory boundary. Core should route these writes here through the shared skill contract.

Capabilities declared in `skill.yaml`:

- `memory_knowledge.save_navigation_destination`
- `memory_knowledge.save_preferred_site`

## Contract

- Mode: `local_plugin`
- Entrypoint: `src.skill_navigation_memory.main:Skill`
- Healthcheck: `src.skill_navigation_memory.main:healthcheck`
- Core API compatibility: `>=1.0,<2.0`

## Permissions

- `external_actions: false`
- `internet_access: false`
- `file_write: true`
- `read_memory: true`
- `write_memory: true`

## Integration rule

Core integration must stay at the skill boundary defined by `skill.yaml`. Core should not write navigation-memory state by reaching into this repo's storage helpers directly.
## Verification

- Recommended command: `python -m pytest -q`
- Current minimum coverage: manifest and contract smoke tests inside `tests/`

## Implementation status

This repo is still a transitional bridge around the current navigation-memory flow, but the boundary is now explicit and should remain the only supported integration path.

Current dependency note: the runtime path still resolves the core repo location, so implementation independence is not complete yet.
