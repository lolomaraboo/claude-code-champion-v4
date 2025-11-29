"""
Event Handlers for idea-capture module.

Handles events from Event Bus routed by EventRouter (CCC v3 Phase 3).
Implements handlers for:
- project.indexed: Auto-link ideas to newly indexed projects
- protocol.updated: Adjust idea classification based on protocol updates
- context.compacted: Create idea checkpoints during context compaction

Architecture:
- Each handler is a function that takes an event dict
- Handlers use IdeaManager for database operations
- Handlers emit events back to Event Bus for observability
- Graceful error handling with logging
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from manager import IdeaManager
from models import Idea

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('idea-capture.event_handlers')


class IdeaEventHandler:
    """Handles events for idea-capture module."""

    def __init__(self, manager: Optional[IdeaManager] = None):
        """
        Initialize event handler.

        Args:
            manager: IdeaManager instance. If None, creates new one.
        """
        self.manager = manager or IdeaManager()

    def handle_event(self, event_type: str, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Route event to appropriate handler.

        Args:
            event_type: Type of event (e.g., 'project.indexed')
            event_data: Event payload as dict

        Returns:
            Result dict with success status and metadata
        """
        logger.info(f"Handling event: {event_type}")

        try:
            # Route to appropriate handler
            if event_type == 'project.indexed':
                return self._handle_project_indexed(event_data)
            elif event_type == 'protocol.updated':
                return self._handle_protocol_updated(event_data)
            elif event_type == 'context.compacted':
                return self._handle_context_compacted(event_data)
            else:
                logger.warning(f"Unknown event type: {event_type}")
                return {
                    'success': False,
                    'error': f"Unknown event type: {event_type}"
                }

        except Exception as e:
            logger.error(f"Error handling event {event_type}: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def _handle_project_indexed(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle project.indexed event.

        When a new project is indexed in PROJECT-INDEX, search for related
        ideas and auto-link them to the project.

        Event data expected:
        {
            'project_name': str,
            'description': str,
            'keywords': List[str],
            'indexed_at': str
        }

        Returns:
            {
                'success': bool,
                'linked_ideas': List[int],  # IDs of linked ideas
                'count': int
            }
        """
        logger.info(f"Processing project.indexed: {event_data.get('project_name')}")

        project_name = event_data.get('project_name', '')
        description = event_data.get('description', '')
        keywords = event_data.get('keywords', [])

        if not project_name:
            return {'success': False, 'error': 'Missing project_name'}

        # Search for ideas related to this project
        # Strategy: Search by project name, description keywords, and tags
        linked_ideas = []

        # 1. Search by project name in title/description
        search_results = self.manager.search_ideas(project_name, limit=50)
        for idea in search_results:
            # Check if not already linked
            current_project = self.manager.get_idea(idea.id).project
            if not current_project or current_project == '':
                # Link idea to project
                self.manager.update_idea(
                    idea_id=idea.id,
                    project=project_name
                )
                linked_ideas.append(idea.id)
                logger.info(f"Linked idea #{idea.id} to project '{project_name}'")

        # 2. Search by keywords in tags
        for keyword in keywords:
            if not keyword:
                continue
            keyword_results = self.manager.search_ideas(keyword, limit=20)
            for idea in keyword_results:
                if idea.id not in linked_ideas:
                    current_project = self.manager.get_idea(idea.id).project
                    if not current_project or current_project == '':
                        self.manager.update_idea(
                            idea_id=idea.id,
                            project=project_name
                        )
                        linked_ideas.append(idea.id)
                        logger.info(f"Linked idea #{idea.id} to project '{project_name}' (via keyword '{keyword}')")

        # Emit event for observability
        if self.manager.event_bus:
            self.manager.event_bus.emit(
                event_type='idea.project_linked',
                data={
                    'project_name': project_name,
                    'linked_ideas': linked_ideas,
                    'count': len(linked_ideas),
                    'timestamp': datetime.now().isoformat()
                },
                project='ideas'
            )

        return {
            'success': True,
            'linked_ideas': linked_ideas,
            'count': len(linked_ideas)
        }

    def _handle_protocol_updated(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle protocol.updated event.

        When adaptive protocols (P6) update classification rules or thresholds,
        re-classify existing ideas to maintain consistency.

        Event data expected:
        {
            'protocol': str,  # 'P1', 'P4', 'P6'
            'changes': Dict[str, Any],
            'updated_at': str
        }

        Returns:
            {
                'success': bool,
                'reclassified_ideas': List[int],
                'count': int
            }
        """
        logger.info(f"Processing protocol.updated: {event_data.get('protocol')}")

        protocol = event_data.get('protocol', '')
        changes = event_data.get('changes', {})

        if protocol not in ['P1', 'P4', 'P6']:
            return {'success': False, 'error': f'Invalid protocol: {protocol}'}

        reclassified_ideas = []

        # Handle P1 (Classification) updates
        if protocol == 'P1' and changes.get('classification_rules'):
            # Re-classify recent ideas (last 30 days) to apply new rules
            ideas = self.manager.list_ideas(limit=100)

            for idea in ideas:
                # Skip if already classified with high confidence
                # Only re-classify if type or complexity is None
                if not idea.type or not idea.complexity:
                    if self.manager.classifier:
                        classification = self.manager.classifier.classify(
                            title=idea.title,
                            description=idea.description,
                            context=idea.context or ""
                        )

                        # Update idea with new classification
                        self.manager.update_idea(
                            idea_id=idea.id,
                            type=classification.get('type', idea.type),
                            complexity=classification.get('complexity', idea.complexity)
                        )
                        reclassified_ideas.append(idea.id)
                        logger.info(f"Re-classified idea #{idea.id} with updated P1 rules")

        # Handle P4 (Duplicate Detection) threshold updates
        elif protocol == 'P4' and 'threshold' in changes:
            new_threshold = changes['threshold']
            # Update config
            self.manager.config['duplicate_detection']['threshold'] = new_threshold
            logger.info(f"Updated P4 duplicate threshold to {new_threshold}")
            # Note: Threshold change doesn't require re-processing existing ideas

        # Handle P6 (Adaptive) updates
        elif protocol == 'P6':
            # P6 updates are typically metric-based, no immediate action needed
            logger.info(f"P6 protocol updated: {changes}")

        # Emit event for observability
        if self.manager.event_bus:
            self.manager.event_bus.emit(
                event_type='idea.protocol_applied',
                data={
                    'protocol': protocol,
                    'reclassified_ideas': reclassified_ideas,
                    'count': len(reclassified_ideas),
                    'timestamp': datetime.now().isoformat()
                },
                project='ideas'
            )

        return {
            'success': True,
            'reclassified_ideas': reclassified_ideas,
            'count': len(reclassified_ideas)
        }

    def _handle_context_compacted(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle context.compacted event.

        When context manager compacts context (e.g., before session end),
        create a checkpoint of current ideas for recovery and audit trail.

        Event data expected:
        {
            'compaction_id': str,
            'reason': str,  # 'session_end', 'manual', 'automatic'
            'timestamp': str
        }

        Returns:
            {
                'success': bool,
                'checkpoint_file': str,
                'idea_count': int
            }
        """
        logger.info(f"Processing context.compacted: {event_data.get('reason')}")

        compaction_id = event_data.get('compaction_id', datetime.now().strftime('%Y%m%d_%H%M%S'))
        reason = event_data.get('reason', 'automatic')

        # Create checkpoint backup
        checkpoint_file = f"ideas_checkpoint_{compaction_id}.md"
        checkpoint_path = Path(self.manager.db_path).parent / "checkpoints" / checkpoint_file
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

        # Export all ideas to markdown
        from exporter import get_exporter
        exporter = get_exporter()
        ideas = self.manager.list_ideas(limit=1000)

        # Create temporary file for export
        import tempfile
        temp_export = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.md')
        temp_export_path = temp_export.name
        temp_export.close()

        # Export to temporary file
        exporter.export_kanban(output_path=temp_export_path, include_archived=True)

        # Read exported content
        with open(temp_export_path, 'r', encoding='utf-8') as f:
            markdown_content = f.read()

        # Clean up temp file
        Path(temp_export_path).unlink()

        # Write checkpoint file
        with open(checkpoint_path, 'w', encoding='utf-8') as f:
            f.write(f"# Ideas Checkpoint\n\n")
            f.write(f"**Created:** {datetime.now().isoformat()}\n")
            f.write(f"**Reason:** {reason}\n")
            f.write(f"**Compaction ID:** {compaction_id}\n")
            f.write(f"**Total Ideas:** {len(ideas)}\n\n")
            f.write("---\n\n")
            f.write(markdown_content)

        logger.info(f"Created checkpoint: {checkpoint_path} ({len(ideas)} ideas)")

        # Emit event for observability
        if self.manager.event_bus:
            self.manager.event_bus.emit(
                event_type='idea.checkpoint_created',
                data={
                    'checkpoint_file': str(checkpoint_path),
                    'idea_count': len(ideas),
                    'compaction_id': compaction_id,
                    'timestamp': datetime.now().isoformat()
                },
                project='ideas'
            )

        return {
            'success': True,
            'checkpoint_file': str(checkpoint_path),
            'idea_count': len(ideas)
        }


def handle_event_cli(event_type: str, event_json: str) -> int:
    """
    CLI entry point for handling events.

    Called by EventRouter via subprocess:
        ./ccc ideas handle-event <event_type> <event_json>

    Args:
        event_type: Type of event (e.g., 'project.indexed')
        event_json: JSON string with full event object from Event Bus

    Returns:
        Exit code (0 = success, 1 = error)
    """
    try:
        # Parse full event object
        full_event = json.loads(event_json)

        # Extract event data (which is stored as JSON string in Event Bus)
        if 'data' in full_event:
            if isinstance(full_event['data'], str):
                event_data = json.loads(full_event['data'])
            else:
                event_data = full_event['data']
        else:
            event_data = full_event

        # Create handler and process event
        handler = IdeaEventHandler()
        result = handler.handle_event(event_type, event_data)

        # Print result as JSON for EventRouter to capture
        print(json.dumps(result))

        return 0 if result.get('success', False) else 1

    except Exception as e:
        logger.error(f"Error in handle_event_cli: {e}", exc_info=True)
        print(json.dumps({
            'success': False,
            'error': str(e)
        }))
        return 1


if __name__ == '__main__':
    """
    Direct testing of event handlers.

    Usage:
        python3 event_handlers.py project.indexed '{"project_name": "TestProject"}'
    """
    import sys

    if len(sys.argv) < 3:
        print("Usage: python3 event_handlers.py <event_type> <event_json>")
        sys.exit(1)

    event_type = sys.argv[1]
    event_json = sys.argv[2]

    exit_code = handle_event_cli(event_type, event_json)
    sys.exit(exit_code)
