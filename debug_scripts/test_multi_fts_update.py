#!/usr/bin/env python3
import sqlite3
import tempfile
from pathlib import Path

with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
    db_path = Path(f.name)

try:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    
    # Exact schema from our repo
    conn.execute("""
        CREATE TABLE ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT DEFAULT 'inbox'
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
    
    # INSERT
    conn.execute("INSERT INTO ideas (title, description) VALUES (?, ?)", ("Title", "Desc"))
    conn.commit()
    print("✅ Insert")
    conn.close()
    
    # UPDATE (new connection like our repo)
    conn2 = sqlite3.connect(db_path)
    conn2.execute("PRAGMA foreign_keys=ON")
    
    print("\nTest 1: Update single FTS field (status)")
    conn2.execute("UPDATE ideas SET status = ? WHERE id = 1", ("done",))
    conn2.commit()
    print("✅ Single non-FTS field")
    
    print("\nTest 2: Update single FTS field (title)")
    conn2.execute("UPDATE ideas SET title = ? WHERE id = 1", ("New Title",))
    conn2.commit()
    print("✅ Single FTS field")
    
    print("\nTest 3: Update BOTH FTS fields (title + description)")
    conn2.execute("UPDATE ideas SET title = ?, description = ? WHERE id = 1", ("Final", "New Desc"))
    conn2.commit()
    print("✅ Both FTS fields")
    
    conn2.close()
    print("\n✅ All tests passed!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    db_path.unlink(missing_ok=True)
    Path(str(db_path) + "-wal").unlink(missing_ok=True)
    Path(str(db_path) + "-shm").unlink(missing_ok=True)
