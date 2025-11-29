#!/usr/bin/env python3
"""
Test repository initialization order.
"""
import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ccc.repositories.idea_repo import IdeaRepository


def test_with_wal():
    """Test with WAL mode enabled."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"\n=== Test WITH WAL ===")
    print(f"Database: {db_path}")

    try:
        repo = IdeaRepository(db_path, enable_wal=True, enable_fk=True)
        print("✅ Repository created")

        # Try to create and update
        from ccc.models.idea import Idea
        idea = Idea(title="Test", description="Desc")
        idea_id = repo.create(idea)
        print(f"✅ Created idea #{idea_id}")

        # Get and update
        idea = repo.get(idea_id)
        idea.title = "Updated"
        success = repo.update(idea)
        print(f"✅ Updated: {success}")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if db_path.exists():
            db_path.unlink()
            # Clean WAL files
            Path(str(db_path) + "-wal").unlink(missing_ok=True)
            Path(str(db_path) + "-shm").unlink(missing_ok=True)


def test_without_wal():
    """Test without WAL mode."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"\n=== Test WITHOUT WAL ===")
    print(f"Database: {db_path}")

    try:
        repo = IdeaRepository(db_path, enable_wal=False, enable_fk=True)
        print("✅ Repository created")

        # Try to create and update
        from ccc.models.idea import Idea
        idea = Idea(title="Test", description="Desc")
        idea_id = repo.create(idea)
        print(f"✅ Created idea #{idea_id}")

        # Get and update
        idea = repo.get(idea_id)
        idea.title = "Updated"
        success = repo.update(idea)
        print(f"✅ Updated: {success}")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if db_path.exists():
            db_path.unlink()


if __name__ == "__main__":
    test_with_wal()
    test_without_wal()
