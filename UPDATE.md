# UPDATE PLAN — skill-navigation-memory

> Audit date: 2026-04-21 | Grade: **B** | Priority: Medium

---

## Vấn đề tìm thấy

### 1. Schemas chưa khai báo properties (CRITICAL)
Cả 2 capabilities dùng schema rỗng.

Fields thực tế từ implementation:
- `memory_knowledge.save_navigation_destination`: `title`, `target`, `aliases`, `type`, `open_strategy`
- `memory_knowledge.save_preferred_site`: `site_key`, `target`, `label`

### 2. Output schema chưa khai báo
`_serialize_navigation_destination()` trong impl trả về structure rõ ràng nhưng không được schema hóa.

### 3. Test coverage tối thiểu
Chỉ manifest check. Không test save logic, duplicate handling, alias resolution.

### 4. Dependencies không khai báo
Dependency vào `NavigationMemoryModule` từ core không được document.

---

## Fix cần làm

### Fix 1 — Cập nhật schemas trong skill.yaml

```yaml
# memory_knowledge.save_navigation_destination
input_schema:
  type: object
  required: [title, target]
  properties:
    title:
      type: string
      description: "Human-readable name for the destination (e.g. 'Gmail', 'My Calendar')"
      minLength: 1
    target:
      type: string
      description: "URL or app deep-link (e.g. 'https://mail.google.com')"
    aliases:
      type: array
      items: {type: string}
      default: []
      description: "Alternative names JARVIS can use to refer to this destination"
    type:
      type: string
      enum: [url, app, shortcut, custom]
      default: url
    open_strategy:
      type: string
      enum: [browser, system_open, custom]
      default: browser
  additionalProperties: false

output_schema:
  type: object
  required: [status]
  properties:
    status:
      type: string
      enum: [ok, error, duplicate]
    saved_id:
      type: ["string", "null"]
    title:
      type: string
    target:
      type: string
    detail:
      type: ["string", "null"]

# memory_knowledge.save_preferred_site
input_schema:
  type: object
  required: [site_key, target]
  properties:
    site_key:
      type: string
      description: "Short keyword to trigger this site (e.g. 'email', 'github')"
      minLength: 1
    target:
      type: string
      description: "URL to navigate to"
    label:
      type: ["string", "null"]
      description: "Optional display label"
  additionalProperties: false

output_schema:
  type: object
  required: [status]
  properties:
    status:
      type: string
      enum: [ok, error, duplicate]
    site_key:
      type: string
    target:
      type: string
    detail:
      type: ["string", "null"]
```

### Fix 2 — Thêm functional tests

```python
# tests/test_execute.py
from unittest.mock import MagicMock, patch

def make_req(capability_id, **params):
    req = MagicMock()
    req.capability_id = capability_id
    req.parameters = params
    return req

def test_save_navigation_destination_ok():
    from src.skill_navigation_memory.main import Skill
    skill = Skill()
    with patch.object(skill, '_nav_module') as mock_nav:
        mock_nav.save_destination.return_value = {"status": "ok", "saved_id": "abc123"}
        result = skill.execute(make_req(
            "memory_knowledge.save_navigation_destination",
            title="Gmail",
            target="https://mail.google.com",
            aliases=["mail", "email"],
            type="url",
            open_strategy="browser"
        ))
    assert result["status"] == "ok"

def test_save_destination_missing_required_raises():
    from src.skill_navigation_memory.main import Skill
    import pytest
    skill = Skill()
    with pytest.raises((ValueError, KeyError, Exception)):
        skill.execute(make_req(
            "memory_knowledge.save_navigation_destination"
            # missing title and target
        ))

def test_save_preferred_site_ok():
    from src.skill_navigation_memory.main import Skill
    skill = Skill()
    with patch.object(skill, '_nav_module') as mock_nav:
        mock_nav.save_site.return_value = {"status": "ok"}
        result = skill.execute(make_req(
            "memory_knowledge.save_preferred_site",
            site_key="github",
            target="https://github.com",
            label="GitHub"
        ))
    assert result["status"] == "ok"
```

### Fix 3 — Document dependency

```toml
[project]
# Depends on NavigationMemoryModule from core ecosystem.
# Core must be importable from sys.path (injected by loader).
dependencies = []  # runtime: ecosystem.intelligence.navigation (injected)
```

---

## Không cần làm
- Navigation + preferred site pattern đang hoạt động
- `write_memory: true`, `file_write: true` permissions đúng cho use case
- Không cần capability mới
