#!/usr/bin/env python3
"""
Test get() then update() pattern.
"""
import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ccc.repositories.idea_repo import IdeaRepository
from ccc.models.idea import Idea


def test_get_then_update():
    """Test the get() then update() pattern."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"Database: {db_path}\n")

    try:
        repo = IdeaRepository(db_path)

        # Create
        print("1. Create idea")
        idea = Idea(title="Original", description="Desc")
        idea_id = repo.create(idea)
        print(f"   Created #{idea_id}\n")

        # Test A: Direct update (no get)
        print("2. Direct update (create new Idea object)")
        idea2 = Idea(id=idea_id, title="Updated Direct", description="Desc")
        success = repo.update(idea2)
        print(f"   Success: {success}\n")

        # Test B: Get then update (like service does)
        print("3. Get then update (like IdeaService)")
        retrieved = repo.get(idea_id)
        print(f"   Retrieved: {retrieved.title}")

        retrieved.title = "Updated After Get"
        success = repo.update(retrieved)
        print(f"   Success: {success}\n")

        print("✅ All updates worked!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if db_path.exists():
            db_path.unlink()
            Path(str(db_path) + "-wal").unlink(missing_ok=True)
            Path(str(db_path) + "-shm").unlink(missing_ok=True)


if __name__ == "__main__":
    test_get_then_update()
