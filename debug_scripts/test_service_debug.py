#!/usr/bin/env python3
"""
Test the full service stack like the unit test does.
"""
import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ccc.repositories.idea_repo import IdeaRepository
from ccc.services.idea_service import IdeaService
from ccc.events.bus import EventBus


def test_service_update():
    """Reproduce exact unit test scenario."""
    print("\n=== Reproducing Unit Test Scenario ===")

    # Create fixtures exactly like the unit test
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"Database: {db_path}")

    try:
        # Create fixtures
        idea_repo = IdeaRepository(db_path)
        event_bus = EventBus()
        idea_service = IdeaService(repository=idea_repo, event_bus=event_bus)

        print("✅ Fixtures created")

        # Exact test from test_update_idea
        print("\nStep 1: Create idea")
        idea = idea_service.create_idea(title="Original Title")
        print(f"✅ Created idea #{idea.id}")

        print("\nStep 2: Update idea (this is where it fails)")
        updated = idea_service.update_idea(
            idea.id,
            title="Updated Title",
            description="New description",
        )
        print(f"✅ Updated: {updated.title}")

        assert updated is not None
        assert updated.title == "Updated Title"
        assert updated.description == "New description"

        print("\n✅ All assertions passed!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if db_path.exists():
            db_path.unlink()
            Path(str(db_path) + "-wal").unlink(missing_ok=True)
            Path(str(db_path) + "-shm").unlink(missing_ok=True)

    return True


if __name__ == "__main__":
    success = test_service_update()
    sys.exit(0 if success else 1)
