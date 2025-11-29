#!/usr/bin/env python3
import sys
from pathlib import Path
import tempfile
import os

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ccc.repositories.idea_repo import IdeaRepository
from ccc.models.idea import Idea


# Test 1: NamedTemporaryFile (like unit test)
print("=== Test 1: NamedTemporaryFile ===")
with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
    db_path1 = Path(f.name)

try:
    repo1 = IdeaRepository(db_path1)
    idea1 = Idea(title="Test")
    id1 = repo1.create(idea1)
    print(f"Created: {id1}")
    
    idea1b = Idea(id=id1, title="Updated")
    repo1.update(idea1b)
    print("✅ NamedTemporaryFile works")
except Exception as e:
    print(f"❌ NamedTemporaryFile failed: {e}")
finally:
    db_path1.unlink(missing_ok=True)
    Path(str(db_path1) + "-wal").unlink(missing_ok=True)
    Path(str(db_path1) + "-shm").unlink(missing_ok=True)

# Test 2: mkdtemp + regular path
print("\n=== Test 2: mkdtemp ===")
tmpdir = Path(tempfile.mkdtemp())
db_path2 = tmpdir / "test.db"

try:
    repo2 = IdeaRepository(db_path2)
    idea2 = Idea(title="Test")
    id2 = repo2.create(idea2)
    print(f"Created: {id2}")
    
    idea2b = Idea(id=id2, title="Updated")
    repo2.update(idea2b)
    print("✅ mkdtemp works")
except Exception as e:
    print(f"❌ mkdtemp failed: {e}")
finally:
    import shutil
    shutil.rmtree(tmpdir, ignore_errors=True)
