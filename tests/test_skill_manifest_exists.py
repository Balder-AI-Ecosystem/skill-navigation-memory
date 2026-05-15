from skill_navigation_memory.main import Skill


def test_skill_manifest_exists() -> None:
    manifest = Skill().manifest()

    assert manifest.name == "skill-navigation-memory"
    assert "memory_knowledge.save_navigation_destination" in manifest.capability_ids()
    assert "memory_knowledge.save_preferred_site" in manifest.capability_ids()
