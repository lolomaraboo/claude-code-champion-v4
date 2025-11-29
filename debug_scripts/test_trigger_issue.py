#!/usr/bin/env python3
"""
Test if FTS5 triggers cause corruption.
"""
import sqlite3
import tempfile
from pathlib import Path


def test_with_triggers():
    """Test with FTS5 triggers."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    print(f"Database: {db_path}\n")

    try:
        conn = sqlite3.connect(db_path)
        
        # Enable FK and WAL like our repo does
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        
        # Create schema (minimal version of our tables)
        conn.execute("""
            CREATE TABLE ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        conn.execute("""
            CREATE VIRTUAL TABLE ideas_fts USING fts5(
                title,
                description,
                content='ideas',
                content_rowid='id'
            )
        """)
        
        # Create INSERT trigger
        conn.execute("""
            CREATE TRIGGER ideas_fts_insert
            AFTER INSERT ON ideas BEGIN
                INSERT INTO ideas_fts(rowid, title, description)
                VALUES (new.id, new.title, new.description);
            END
        """)
        
        # Create UPDATE trigger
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
        print("✅ Schema with triggers created\n")
        
        # Insert (this triggers ideas_fts_insert)
        print("1. Insert with trigger")
        conn.execute("""
            INSERT INTO ideas (title, description, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, ("Original", "Desc", "2025-01-01", "2025-01-01"))
        conn.commit()
        print("   ✅ Insert successful\n")
        
        # Check FTS5 was populated
        cursor = conn.execute("SELECT * FROM ideas_fts")
        rows = cursor.fetchall()
        print(f"   FTS5 has {len(rows)} rows\n")
        
        # Close and reopen connection (like our repo does with context managers)
        conn.close()
        
        print("2. New connection for update")
        conn2 = sqlite3.connect(db_path)
        conn2.execute("PRAGMA foreign_keys=ON")  # Per-connection
        
        # Update (this triggers ideas_fts_update)
        print("   Updating...")
        conn2.execute("""
            UPDATE ideas
            SET title = ?, updated_at = ?
            WHERE id = 1
        """, ("Updated", "2025-01-02"))
        conn2.commit()
        print("   ✅ Update successful\n")
        
        conn2.close()
        print("✅ All operations successful!")
        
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
    test_with_triggers()
