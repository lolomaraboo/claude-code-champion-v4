#!/usr/bin/env python3
"""
Debug script to test update functionality.
"""
import sys
from pathlib import Path
import tempfile

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ccc.repositories.idea_repo import IdeaRepository
from ccc.services.idea_service import IdeaService
from ccc.events.bus import EventBus


def test_update():
    """Test update functionality."""
    # Create temp database
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"Using database: {db_path}")

    try:
        # Create repository and service
        repo = IdeaRepository(db_path)
        event_bus = EventBus()
        service = IdeaService(repository=repo, event_bus=event_bus)

        # Test 1: Create idea
        print("\n1. Creating idea...")
        idea = service.create_idea(title="Original Title")
        print(f"   Created idea #{idea.id}: {idea.title}")

        # Test 2: Update with title only
        print("\n2. Updating title only...")
        updated = service.update_idea(idea.id, title="Updated Title Only")
        print(f"   Updated: {updated.title}")

        # Test 3: Update with description only
        print("\n3. Updating description only...")
        updated = service.update_idea(idea.id, description="New description")
        print(f"   Updated description: {updated.description}")

        # Test 4: Update with both (this is what fails in the test)
        print("\n4. Creating new idea and updating both title + description...")
        idea2 = service.create_idea(title="Original Title 2")
        print(f"   Created idea #{idea2.id}")

        updated2 = service.update_idea(
            idea2.id,
            title="Updated Title",
            description="New description",
        )
        print(f"   Updated: {updated2.title}, {updated2.description}")

        print("\n✅ All tests passed!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        if db_path.exists():
            db_path.unlink()
            print(f"\nCleaned up: {db_path}")


if __name__ == "__main__":
    test_update()
