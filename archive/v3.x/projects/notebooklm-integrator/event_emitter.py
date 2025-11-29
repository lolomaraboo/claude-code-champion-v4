#!/usr/bin/env python3
"""
Event Emitter for NotebookLM Integrator
Integrates with CCC's Event Bus to emit events
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional


class NotebookLMEventEmitter:
    """Emit events to CCC Event Bus"""

    def __init__(self, ccc_root: Path):
        self.ccc_root = Path(ccc_root)
        self.event_db = self.ccc_root / ".mem0" / "events.db"

    def _emit_event(self, event_type: str, data: Dict, metadata: Optional[Dict] = None) -> bool:
        """Emit an event to the Event Bus"""
        try:
            if not self.event_db.exists():
                return False

            conn = sqlite3.connect(str(self.event_db))
            cursor = conn.cursor()

            # Prepare event data
            event_data = {
                'timestamp': datetime.now().isoformat(),
                'source': 'notebooklm-integrator',
                'event_type': event_type,
                'data': data,
                'metadata': metadata or {}
            }

            # Insert into events table
            cursor.execute("""
                INSERT INTO events (
                    timestamp, source, event_type, data, status
                ) VALUES (?, ?, ?, ?, 'pending')
            """, (
                event_data['timestamp'],
                event_data['source'],
                event_data['event_type'],
                json.dumps({'data': data, 'metadata': metadata})
            ))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            print(f"Warning: Could not emit event: {e}")
            return False

    def emit_imported(self, import_id: str, notes_count: int, source_file: str) -> bool:
        """Emit notebooklm.imported event"""
        return self._emit_event(
            'notebooklm.imported',
            {
                'import_id': import_id,
                'notes_count': notes_count,
                'source_file': source_file
            },
            {
                'category': 'data_import',
                'priority': 'medium'
            }
        )

    def emit_analyzed(self, import_id: str, analysis_results: Dict) -> bool:
        """Emit notebooklm.analyzed event"""
        return self._emit_event(
            'notebooklm.analyzed',
            {
                'import_id': import_id,
                'tool_suggestions_count': len(analysis_results.get('tool_suggestions', [])),
                'idea_suggestions_count': len(analysis_results.get('idea_suggestions', [])),
                'insights_count': len(analysis_results.get('key_insights', [])),
                'topics_count': len(analysis_results.get('topics', []))
            },
            {
                'category': 'analysis',
                'priority': 'high'
            }
        )

    def emit_idea_created(self, import_id: str, idea_ids: List[str]) -> bool:
        """Emit notebooklm.idea_created event"""
        return self._emit_event(
            'notebooklm.idea_created',
            {
                'import_id': import_id,
                'idea_ids': idea_ids,
                'count': len(idea_ids)
            },
            {
                'category': 'idea_generation',
                'priority': 'high',
                'auto_generated': True
            }
        )

    def emit_batch_import(self, import_ids: List[str], total_notes: int) -> bool:
        """Emit notebooklm.batch_imported event for multiple imports"""
        return self._emit_event(
            'notebooklm.batch_imported',
            {
                'import_ids': import_ids,
                'count': len(import_ids),
                'total_notes': total_notes
            },
            {
                'category': 'batch_operation',
                'priority': 'medium'
            }
        )
