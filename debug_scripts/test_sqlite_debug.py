#!/usr/bin/env python3
"""
Test SQLite directly to isolate the issue.
"""
import sqlite3
import tempfile
from pathlib import Path


def test_sqlite_fts5():
    """Test if FTS5 + FK + WAL causes issues."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"Database: {db_path}")

    try:
        # Test 1: Basic setup
        print("\n=== Test 1: Basic Table + FTS5 ===")
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")

        # Create main table
        conn.execute("""
            CREATE TABLE ideas (
                id INTEGER PRIMARY KEY,
                title TEXT,
                description TEXT
            )
        """)

        # Create FTS5 virtual table
        conn.execute("""
            CREATE VIRTUAL TABLE ideas_fts USING fts5(
                title,
                description,
                content='ideas',
                content_rowid='id'
            )
        """)

        # Create triggers
        conn.execute("""
            CREATE TRIGGER ideas_fts_insert
            AFTER INSERT ON ideas BEGIN
                INSERT INTO ideas_fts(rowid, title, description)
                VALUES (new.id, new.title, new.description);
            END
        """)

        conn.execute("""
            CREATE TRIGGER ideas_fts_update
            AFTER UPDATE ON ideas BEGIN
                UPDATE ideas_fts
                SET title = new.title,
                    description = new.description
                WHERE rowid = new.id;
            END
        """)

        conn.commit()
        print("✅ Schema created")

        # Test 2: Insert
        print("\n=== Test 2: Insert ===")
        conn.execute("INSERT INTO ideas (title, description) VALUES (?, ?)", ("Title 1", "Desc 1"))
        conn.commit()
        print("✅ Insert successful")

        # Verify FTS5 was populated
        cursor = conn.execute("SELECT * FROM ideas_fts")
        print(f"   FTS5 rows: {len(cursor.fetchall())}")

        # Test 3: Update (this is where it might fail)
        print("\n=== Test 3: Update ===")
        conn.execute("UPDATE ideas SET title = ? WHERE id = 1", ("Updated Title",))
        conn.commit()
        print("✅ Update successful")

        # Test 4: Update with new connection (per-connection FK pragma)
        print("\n=== Test 4: Update with new connection ===")
        conn.close()

        conn2 = sqlite3.connect(db_path)
        conn2.execute("PRAGMA foreign_keys=ON")  # Per-connection!
        conn2.execute("UPDATE ideas SET title = ? WHERE id = 1", ("Another Update",))
        conn2.commit()
        print("✅ Update with new connection successful")

        conn2.close()
        print("\n✅ All tests passed!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if db_path.exists():
            db_path.unlink()


if __name__ == "__main__":
    test_sqlite_fts5()
