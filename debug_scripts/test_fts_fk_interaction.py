#!/usr/bin/env python3
import sqlite3
import tempfile
from pathlib import Path

def test_with_fk():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    
    try:
        print("=== Test WITH FK on update connection ===")
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""CREATE TABLE ideas (id INTEGER PRIMARY KEY, title TEXT)""")
        conn.execute("""CREATE VIRTUAL TABLE ideas_fts USING fts5(title, content='ideas', content_rowid='id')""")
        conn.execute("""
            CREATE TRIGGER ideas_fts_insert AFTER INSERT ON ideas BEGIN
                INSERT INTO ideas_fts(rowid, title) VALUES (new.id, new.title);
            END
        """)
        conn.execute("""
            CREATE TRIGGER ideas_fts_update AFTER UPDATE ON ideas BEGIN
                UPDATE ideas_fts SET title = new.title WHERE rowid = new.id;
            END
        """)
        conn.execute("INSERT INTO ideas (title) VALUES ('Test')")
        conn.commit()
        conn.close()
        
        # NEW connection WITH FK pragma
        conn2 = sqlite3.connect(db_path)
        conn2.execute("PRAGMA foreign_keys=ON")  # <-- THIS!
        conn2.execute("UPDATE ideas SET title = 'Updated' WHERE id = 1")
        conn2.commit()
        conn2.close()
        print("✅ Passed")
        return True
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False
    finally:
        db_path.unlink(missing_ok=True)
        Path(str(db_path) + "-wal").unlink(missing_ok=True)
        Path(str(db_path) + "-shm").unlink(missing_ok=True)


def test_without_fk():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    
    try:
        print("\n=== Test WITHOUT FK on update connection ===")
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""CREATE TABLE ideas (id INTEGER PRIMARY KEY, title TEXT)""")
        conn.execute("""CREATE VIRTUAL TABLE ideas_fts USING fts5(title, content='ideas', content_rowid='id')""")
        conn.execute("""
            CREATE TRIGGER ideas_fts_insert AFTER INSERT ON ideas BEGIN
                INSERT INTO ideas_fts(rowid, title) VALUES (new.id, new.title);
            END
        """)
        conn.execute("""
            CREATE TRIGGER ideas_fts_update AFTER UPDATE ON ideas BEGIN
                UPDATE ideas_fts SET title = new.title WHERE rowid = new.id;
            END
        """)
        conn.execute("INSERT INTO ideas (title) VALUES ('Test')")
        conn.commit()
        conn.close()
        
        # NEW connection WITHOUT FK pragma
        conn2 = sqlite3.connect(db_path)
        # NO PRAGMA foreign_keys here!
        conn2.execute("UPDATE ideas SET title = 'Updated' WHERE id = 1")
        conn2.commit()
        conn2.close()
        print("✅ Passed")
        return True
    except Exception as e:
        print(f"❌ Failed: {e}")
        return False
    finally:
        db_path.unlink(missing_ok=True)
        Path(str(db_path) + "-wal").unlink(missing_ok=True)
        Path(str(db_path) + "-shm").unlink(missing_ok=True)


test_with_fk()
test_without_fk()
