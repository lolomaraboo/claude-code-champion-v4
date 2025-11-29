#!/usr/bin/env python3
"""
Demo script for CCC v4.0 - New Architecture

Shows the clean, simple architecture in action.
NO singletons. NO god objects. Just clean code.
"""

import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ccc import ServiceContainer, Config
from ccc.paths import Paths


def print_header(text: str):
    """Print formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def main():
    print_header("CCC v4.0 - NEW ARCHITECTURE DEMO")

    # ============================================================
    # 1. Initialize Container (NO SINGLETONS!)
    # ============================================================
    print_header("1. Dependency Injection Container")

    # Use temporary database for demo
    import tempfile

    temp_db = Path(tempfile.mkdtemp()) / "demo.db"
    print(f"Using temp database: {temp_db}")

    # Load config (or use defaults)
    config = Config()
    config.database.path = temp_db
    print(f"Config loaded: {config.project_id} v{config.version}")

    # Create container - wires all dependencies
    container = ServiceContainer(config)
    print("✅ ServiceContainer initialized")
    print(f"   - Event bus: {'enabled' if container.event_bus else 'disabled'}")
    print(f"   - Repositories: idea")
    print(f"   - Services: idea")

    # ============================================================
    # 2. Health Check
    # ============================================================
    print_header("2. Health Check")

    health = container.health_check()
    print(f"Status: {health['status']}")
    print(f"Database: {health['repositories']['idea']['status']}")
    print(f"Events emitted: {health['event_bus']['event_count']}")

    # ============================================================
    # 3. Create Ideas (Business Logic in Service)
    # ============================================================
    print_header("3. Creating Ideas")

    idea_service = container.idea_service

    # Create ideas
    idea1 = idea_service.create_idea(
        title="Refactor codebase",
        description="Clean up the old mess",
        priority="high",
    )
    print(f"✅ Created: #{idea1.id} - {idea1.title}")

    idea2 = idea_service.create_idea(
        title="Write documentation",
        description="Document the new architecture",
        status="todo",
        priority="medium",
    )
    print(f"✅ Created: #{idea2.id} - {idea2.title}")

    idea3 = idea_service.create_idea(
        title="Add unit tests",
        description="Test coverage for all services",
        priority="high",
    )
    print(f"✅ Created: #{idea3.id} - {idea3.title}")

    # ============================================================
    # 4. List and Filter Ideas
    # ============================================================
    print_header("4. Listing & Filtering")

    all_ideas = idea_service.list_ideas()
    print(f"Total ideas: {len(all_ideas)}")

    high_priority = idea_service.list_ideas(priority="high")
    print(f"High priority: {len(high_priority)}")
    for idea in high_priority:
        print(f"   - {idea}")

    # ============================================================
    # 5. Search Ideas (FTS5)
    # ============================================================
    print_header("5. Full-Text Search")

    results = idea_service.search_ideas("documentation")
    print(f"Search 'documentation': {len(results)} results")
    for idea in results:
        print(f"   - {idea}")

    # ============================================================
    # 6. Update Ideas
    # ============================================================
    print_header("6. Updating Ideas")

    updated = idea_service.change_status(idea1.id, "in-progress")
    print(f"✅ Changed status: {idea1.title} → {updated.status}")

    voted = idea_service.vote_idea(idea3.id)
    print(f"✅ Voted: {idea3.title} (votes: {voted.votes})")

    # ============================================================
    # 7. Comments
    # ============================================================
    print_header("7. Comments")

    comment1 = idea_service.add_comment(
        idea_id=idea1.id,
        content="Started working on this, looks good!",
    )
    print(f"✅ Added comment to idea #{idea1.id}")

    comment2 = idea_service.add_comment(
        idea_id=idea1.id,
        content="Found some issues in the old code",
    )
    print(f"✅ Added another comment")

    comments = idea_service.get_comments(idea1.id)
    print(f"\nComments for '{idea1.title}':")
    for c in comments:
        print(f"   - {c.content}")

    # ============================================================
    # 8. Statistics
    # ============================================================
    print_header("8. Statistics")

    stats = idea_service.get_stats()
    print(f"Total ideas: {stats.total}")
    print(f"By status: {stats.by_status}")
    print(f"By priority: {stats.by_priority}")
    print(f"Completion rate: {stats.completion_rate:.1f}%")

    # ============================================================
    # 9. Event Bus
    # ============================================================
    print_header("9. Event Bus Activity")

    if container.event_bus:
        print(f"Total events emitted: {container.event_bus.event_count}")
        print(f"Event types registered: {container.event_bus.get_event_types()}")
        print(f"Total handlers: {container.event_bus.get_handler_count()}")
    else:
        print("Event bus disabled")

    # ============================================================
    # 10. Architecture Highlights
    # ============================================================
    print_header("10. Architecture Highlights")

    print("✅ NO singletons - all dependencies injected")
    print("✅ NO god objects - clean separation of concerns")
    print("✅ Repository pattern - data access isolated")
    print("✅ Service layer - business logic separated")
    print("✅ Event bus - decoupled communication")
    print("✅ Dependency injection - testable code")
    print("✅ Type hints - better IDE support")
    print("✅ Clean code - readable and maintainable")

    # ============================================================
    # Cleanup
    # ============================================================
    print_header("Cleanup")

    container.shutdown()
    print("✅ Container shut down gracefully")

    # Cleanup temp database
    if temp_db.exists():
        temp_db.unlink()
        # Try to remove temp dir, ignore if not empty
        try:
            temp_db.parent.rmdir()
        except OSError:
            pass  # Directory not empty, that's ok
        print(f"✅ Cleaned up temp database")

    print_header("DEMO COMPLETE")
    print("\n✨ Welcome to CCC v4.0 - Clean, Simple, Maintainable ✨\n")


if __name__ == "__main__":
    main()
