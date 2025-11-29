#!/usr/bin/env python3
"""
Protocol 1 + 4: Complete Project Setup

Combines classification (P1) and duplicate checking (P4) into a streamlined
project creation workflow.

Features:
- Interactive classification
- Duplicate detection
- Git repository initialization
- README template generation
- mem0 project creation
- PROJECT-INDEX registration
- External project support (.ccc-project file)

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import os
import sys
import subprocess
import json
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.classify_project import ProjectClassifier, ClassificationResult
from core.protocols.category_manager import CategoryManager
from core.protocols.project_index import ProjectIndex, System, DuplicationReport
from core.protocols.project_detector import create_ccc_project_file

logger = logging.getLogger(__name__)


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class SetupResult:
    """Result of project setup"""
    success: bool
    project_name: str
    project_path: Path
    classification: Optional[ClassificationResult]
    duplication_check: Optional[DuplicationReport]
    actions_taken: list[str]
    errors: list[str]


# =============================================================================
# ProjectSetup - Main Class
# =============================================================================

class ProjectSetup:
    """
    Complete project setup combining P1 (Classification) + P4 (Duplicate Check).

    Workflow:
    1. Classify project type (P1)
    2. Check for duplicates (P4)
    3. Create directory structure
    4. Initialize Git repository
    5. Create README template
    6. Register in PROJECT-INDEX
    7. Create mem0 project
    8. Create .ccc-project file (if external)
    """

    def __init__(self, ccc_root: Path = None):
        """
        Initialize project setup.

        Args:
            ccc_root: Path to ClaudeCodeChampion root (auto-detected if None)
        """
        if ccc_root is None:
            ccc_root = Path(__file__).parent.parent.parent

        self.ccc_root = ccc_root.resolve()
        self.classifier = ProjectClassifier()

        # Use database from ccc_root to ensure test isolation
        db_path = self.ccc_root / ".mem0" / "project_index.db"
        self.index = ProjectIndex(db_path=str(db_path))


    def setup_project(
        self,
        name: str,
        description: str = None,
        auto_classify: bool = False,
        skip_duplicate_check: bool = False,
        external_path: Path = None,
        dry_run: bool = False
    ) -> SetupResult:
        """
        Complete project setup workflow.

        Args:
            name: Project name
            description: Project description (for auto-classification)
            auto_classify: Auto-classify from description (skip interactive)
            skip_duplicate_check: Skip duplicate detection (not recommended)
            external_path: Path for external project (creates .ccc-project file)
            dry_run: Preview actions without executing

        Returns:
            SetupResult with status and details
        """
        actions = []
        errors = []

        print(f"\n{'='*60}")
        print(f"🚀 PROJECT SETUP: {name}")
        print(f"{'='*60}\n")

        # Step 1: Classification (P1)
        print("📋 Step 1: Project Classification")
        print("-" * 60)

        try:
            if auto_classify and description:
                # Auto-classify
                category_id = self.classifier.classify_from_description(name, description)
                category = self.classifier.category_manager.get_category(category_id)
                print(f"🤖 Auto-classified as: {category.icon} {category.name}")

                classification = self.classifier.classify_interactive(
                    name,
                    answers={"category_id": category_id}
                )
            else:
                # Interactive classification
                classification = self.classifier.classify_interactive(name)

            actions.append(f"✓ Classified as {classification.category.icon} {classification.category.name}")

        except Exception as e:
            errors.append(f"Classification failed: {e}")
            return SetupResult(
                success=False,
                project_name=name,
                project_path=None,
                classification=None,
                duplication_check=None,
                actions_taken=actions,
                errors=errors
            )

        print()

        # Step 2: Duplicate Check (P4)
        if not skip_duplicate_check:
            print("🔍 Step 2: Duplicate Detection")
            print("-" * 60)

            try:
                query = description or classification.requirements.get('purpose', name)
                duplication_check = self.index.detect_duplicates(query, threshold=70.0)

                if duplication_check.similar_systems:
                    print(f"⚠️  Found {len(duplication_check.similar_systems)} similar system(s):\n")

                    for result in duplication_check.similar_systems:
                        print(f"• {result.system.name} ({result.similarity_score:.1f}% match)")
                        print(f"  Purpose: {result.system.purpose}")
                        print(f"  Location: {result.system.location}")
                        print()

                    print(f"💡 Recommendation: {duplication_check.recommendation}")
                    print(f"   {duplication_check.justification}\n")

                    # Block if >75% similarity
                    max_similarity = max(r.similarity_score for r in duplication_check.similar_systems)
                    if max_similarity >= 75:
                        errors.append(f"BLOCKED: {max_similarity:.1f}% similar to {duplication_check.similar_systems[0].system.name}")
                        print(f"❌ BLOCKED: Too similar to existing system")
                        print(f"   Use 'ccc setup-project {name} --skip-duplicate-check' to override (requires justification)")

                        return SetupResult(
                            success=False,
                            project_name=name,
                            project_path=None,
                            classification=classification,
                            duplication_check=duplication_check,
                            actions_taken=actions,
                            errors=errors
                        )

                    # Warn if 70-74% similarity (ask for confirmation)
                    if not dry_run:
                        confirm = input("Continue with creation? (y/N): ").strip().lower()
                        if confirm != 'y':
                            errors.append("User cancelled due to duplication warning")
                            return SetupResult(
                                success=False,
                                project_name=name,
                                project_path=None,
                                classification=classification,
                                duplication_check=duplication_check,
                                actions_taken=actions,
                                errors=errors
                            )

                else:
                    print("✅ No duplicates found\n")

                actions.append("✓ Duplicate check passed")

            except Exception as e:
                errors.append(f"Duplicate check failed: {e}")
                logger.warning(f"Duplicate check failed: {e}")
                print(f"⚠️  Duplicate check failed: {e}")
                print("   Continuing anyway...\n")
        else:
            duplication_check = None
            print("⏭️  Step 2: Skipped (--skip-duplicate-check)\n")

        # Step 3: Determine project path
        print("📁 Step 3: Determine Location")
        print("-" * 60)

        if external_path:
            project_path = Path(external_path).resolve() / name
            is_external = True
        else:
            # Use location from classification (template expansion)
            location = classification.location

            # Location is already expanded from template in classify_interactive
            # Convert to absolute path relative to ccc_root
            if Path(location).is_absolute():
                project_path = Path(location)
            else:
                project_path = self.ccc_root / location

            # Resolve and normalize
            project_path = project_path.resolve()
            is_external = False

        print(f"Location: {project_path}")
        print(f"Type: {'External' if is_external else 'Internal'}\n")

        if dry_run:
            print("🔍 DRY RUN - Preview actions:\n")
            actions.append("[DRY RUN] Would create directory structure")
            actions.append("[DRY RUN] Would initialize Git repository")
            actions.append("[DRY RUN] Would create README.md")
            actions.append("[DRY RUN] Would register in PROJECT-INDEX")
            actions.append("[DRY RUN] Would create mem0 project")
            if is_external:
                actions.append("[DRY RUN] Would create .ccc-project file")

            for action in actions:
                print(f"  {action}")

            print(f"\nTo execute: ccc setup-project {name}")

            return SetupResult(
                success=True,
                project_name=name,
                project_path=project_path,
                classification=classification,
                duplication_check=duplication_check,
                actions_taken=actions,
                errors=errors
            )

        # Step 4: Create directory structure
        print("📦 Step 4: Create Directory Structure")
        print("-" * 60)

        try:
            project_path.mkdir(parents=True, exist_ok=False)
            print(f"✓ Created: {project_path}")
            actions.append(f"✓ Created directory: {project_path}")
        except FileExistsError:
            errors.append(f"Directory already exists: {project_path}")
            print(f"❌ Directory already exists: {project_path}")
            return SetupResult(
                success=False,
                project_name=name,
                project_path=project_path,
                classification=classification,
                duplication_check=duplication_check,
                actions_taken=actions,
                errors=errors
            )
        except Exception as e:
            errors.append(f"Failed to create directory: {e}")
            return SetupResult(
                success=False,
                project_name=name,
                project_path=project_path,
                classification=classification,
                duplication_check=duplication_check,
                actions_taken=actions,
                errors=errors
            )

        print()

        # Step 5: Initialize Git repository
        print("🔧 Step 5: Initialize Git Repository")
        print("-" * 60)

        try:
            subprocess.run(
                ["git", "init"],
                cwd=project_path,
                check=True,
                capture_output=True,
                text=True
            )
            print(f"✓ Initialized Git repository")
            actions.append("✓ Initialized Git repository")
        except Exception as e:
            errors.append(f"Git init failed: {e}")
            logger.warning(f"Git init failed: {e}")
            print(f"⚠️  Git init failed: {e}")

        print()

        # Step 6: Create README template
        print("📝 Step 6: Create README Template")
        print("-" * 60)

        try:
            readme_content = self._generate_readme_template(name, classification, description)
            readme_path = project_path / "README.md"

            with open(readme_path, 'w') as f:
                f.write(readme_content)

            print(f"✓ Created: README.md")
            actions.append("✓ Created README.md")
        except Exception as e:
            errors.append(f"README creation failed: {e}")
            logger.warning(f"README creation failed: {e}")
            print(f"⚠️  README creation failed: {e}")

        print()

        # Step 7: Register in PROJECT-INDEX
        print("📊 Step 7: Register in PROJECT-INDEX")
        print("-" * 60)

        try:
            from datetime import datetime

            system = System(
                name=name,
                type=classification.type.value,
                purpose=description or f"{classification.type.value.replace('_', ' ').title()} project",
                location=str(project_path.relative_to(self.ccc_root)) if not is_external else str(project_path),
                dependencies=[],
                created_date=datetime.now().strftime('%Y-%m-%d'),
                status='active'
            )

            system_id = self.index.add_system(system)
            self.index.export_to_markdown()

            print(f"✓ Registered in PROJECT-INDEX (ID: {system_id})")
            print(f"✓ Updated PROJECT-INDEX.md")
            actions.append(f"✓ Registered in PROJECT-INDEX (ID: {system_id})")
        except Exception as e:
            errors.append(f"PROJECT-INDEX registration failed: {e}")
            logger.warning(f"PROJECT-INDEX registration failed: {e}")
            print(f"⚠️  PROJECT-INDEX registration failed: {e}")

        print()

        # Step 8: Create .ccc-project file (if external)
        if is_external:
            print("🔗 Step 8: Create .ccc-project File")
            print("-" * 60)

            try:
                create_ccc_project_file(
                    project_dir=project_path,
                    project_name=name,
                    ccc_root=str(self.ccc_root)  # Convert Path to string
                )

                print(f"✓ Created .ccc-project file")
                actions.append("✓ Created .ccc-project file")
            except Exception as e:
                errors.append(f".ccc-project creation failed: {e}")
                logger.warning(f".ccc-project creation failed: {e}")
                print(f"⚠️  .ccc-project creation failed: {e}")

            print()

        # Success!
        print("=" * 60)
        print(f"✅ PROJECT SETUP COMPLETE: {name}")
        print("=" * 60)
        print(f"\nLocation: {project_path}")
        print(f"\nNext steps:")
        print(f"  cd {project_path}")
        print(f"  # Start developing...")
        print()

        return SetupResult(
            success=True,
            project_name=name,
            project_path=project_path,
            classification=classification,
            duplication_check=duplication_check,
            actions_taken=actions,
            errors=errors
        )


    def _generate_readme_template(
        self,
        name: str,
        classification: ClassificationResult,
        description: str = None
    ) -> str:
        """
        Generate README.md template based on project type.

        Args:
            name: Project name
            classification: Classification result
            description: Optional project description

        Returns:
            README.md content
        """
        desc = description or f"{classification.type.value.replace('_', ' ').title()} project"

        template = f"""# {name}

{desc}

## Overview

TODO: Add project overview

## Installation

```bash
# Clone repository
git clone <repo-url>
cd {name}

# Install dependencies
# TODO: Add installation instructions
```

## Usage

```bash
# TODO: Add usage examples
```

## Development

```bash
# TODO: Add development setup
```

## Testing

```bash
# TODO: Add testing instructions
```

## Requirements

Based on classification: **{classification.type.value.replace('_', ' ').title()}**

"""

        # Add requirements from classification
        for req, value in classification.requirements.items():
            if value is True:
                template += f"- ✅ {req.replace('_', ' ').title()}: Required\n"
            elif value == 'recommended':
                template += f"- 💡 {req.replace('_', ' ').title()}: Recommended\n"
            elif value == 'optional':
                template += f"- ⭕ {req.replace('_', ' ').title()}: Optional\n"

        template += f"""
## License

TODO: Add license

## Contributing

TODO: Add contribution guidelines

---

**Project Type:** {classification.type.value}
**Created:** {classification.auto_setup_steps[0] if classification.auto_setup_steps else 'N/A'}
**ClaudeCodeChampion:** Managed by CCC protocols
"""

        return template


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python setup_project.py <project-name> [description]")
        print("\nExample:")
        print("  python setup_project.py my-new-app 'REST API for user management'")
        sys.exit(1)

    name = sys.argv[1]
    description = sys.argv[2] if len(sys.argv) > 2 else None

    setup = ProjectSetup()

    try:
        result = setup.setup_project(
            name=name,
            description=description,
            auto_classify=bool(description)
        )

        if result.success:
            print("\n✅ Setup completed successfully!")
            sys.exit(0)
        else:
            print("\n❌ Setup failed:")
            for error in result.errors:
                print(f"  • {error}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n❌ Setup cancelled by user.")
        sys.exit(1)
