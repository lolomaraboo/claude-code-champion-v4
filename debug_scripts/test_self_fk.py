#!/usr/bin/env python3
"""
Test if self-referential FK causes issues.
"""
import sqlite3
import tempfile
from pathlib import Path


def test_self_referential_fk():
    """Test with self-referential foreign key."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"Database: {db_path}\n")

    try:
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        
        # Create table WITH self-referential FK (like our ideas table)
        conn.execute("""
            CREATE TABLE ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                duplicate_of INTEGER,
                FOREIGN KEY (duplicate_of) REFERENCES ideas(id)
            )
        """)
        
        conn.execute("""
            CREATE VIRTUAL TABLE ideas_fts USING fts5(
                title,
                content='ideas',
                content_rowid='id'
            )
        """)
        
        conn.execute("""
            CREATE TRIGGER ideas_fts_insert
            AFTER INSERT ON ideas BEGIN
                INSERT INTO ideas_fts(rowid, title)
                VALUES (new.id, new.title);
            END
        """)
        
        conn.execute("""
            CREATE TRIGGER ideas_fts_update
            AFTER UPDATE ON ideas BEGIN
                UPDATE ideas_fts SET title = new.title WHERE rowid = new.id;
            END
        """)
        
        conn.commit()
        print("✅ Schema with self-referential FK created\n")
        
        # Insert
        print("1. Insert")
        conn.execute("INSERT INTO ideas (title, duplicate_of) VALUES (?, ?)", ("Test", None))
        conn.commit()
        print("   ✅ Success\n")
        
        # Close and reopen (like context manager)
        conn.close()
        
        conn2 = sqlite3.connect(db_path)
        conn2.execute("PRAGMA foreign_keys=ON")
        
        # Update
        print("2. Update")
        conn2.execute("UPDATE ideas SET title = ?, duplicate_of = ? WHERE id = 1", ("Updated", None))
        conn2.commit()
        print("   ✅ Success\n")
        
        conn2.close()
        print("✅ Works with self-referential FK!")
        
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
    test_self_referential_fk()
