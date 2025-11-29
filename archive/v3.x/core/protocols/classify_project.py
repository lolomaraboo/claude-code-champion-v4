#!/usr/bin/env python3
"""
Protocol 1: Project Classification (Extended)

Interactive CLI for classifying projects with unlimited custom categories.

Features:
- Unlimited project categories (base + custom)
- Dynamic category loading from YAML
- Per-category protocol overrides
- Validation against naming conventions
- Integration with mem0 for persistent classification
- Auto-setup capabilities

Architecture:
- Uses CategoryManager for dynamic category management
- Supports on-the-fly category creation
- Rule-based auto-classification engine

Author: ClaudeCodeChampion Team
Date: 2025-11-13
Updated: 2025-11-19 (Unlimited Categories Support)
"""

import sys
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.config_loader import load_protocol_config
from core.protocols.project_index import ProjectIndex
from core.protocols.category_manager import CategoryManager, CategoryDefinition
from mem0_bridge import Mem0Bridge

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes
# =============================================================================
# Note: ProjectType enum has been removed. Categories are now dynamic strings.


@dataclass
class ValidationResult:
    """Result of project classification validation"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    recommendations: List[str]


@dataclass
class ClassificationResult:
    """Result of project classification"""
    name: str
    category_id: str  # Changed from 'type: ProjectType' to 'category_id: str'
    category: CategoryDefinition  # Full category definition
    location: str
    requirements: Dict[str, Any]
    validation: ValidationResult
    auto_setup_steps: List[str]


# =============================================================================
# Project Classifier
# =============================================================================

class ProjectClassifier:
    """
    Interactive project classifier for Protocol 1 (Extended).

    Classifies projects into unlimited categories (base + custom).

    New in v2:
    - Dynamic category loading via CategoryManager
    - Support for custom categories
    - On-the-fly category creation
    - Per-category protocol overrides
    """

    def __init__(self, config_path: str = None):
        """
        Initialize classifier.

        Args:
            config_path: Path to classification.yaml (None for auto-detect)
        """
        # Load protocol config (for validation rules, etc.)
        if config_path:
            from core.protocols.config_loader import load_yaml
            self.config = load_yaml(config_path)
        else:
            self.config = load_protocol_config("classification")

        # Initialize category manager (NEW!)
        self.category_manager = CategoryManager()

        # Initialize dependencies
        self.mem0 = Mem0Bridge()
        self.index = ProjectIndex()


    def classify_interactive(self, name: str, answers: Dict[str, Any] = None) -> ClassificationResult:
        """
        Interactively classify a project.

        Args:
            name: Project name
            answers: Pre-filled answers (for testing/automation)

        Returns:
            ClassificationResult with classification details

        Example:
            >>> classifier = ProjectClassifier()
            >>> result = classifier.classify_interactive("my-new-app")
            >>> print(result.category_id)
            "user_project"
        """
        print(f"\n🎯 Classify: {name}\n")

        # Step 1: Validate name
        name_validation = self._validate_name(name)
        if not name_validation.is_valid:
            print("❌ Invalid project name:")
            for error in name_validation.errors:
                print(f"   • {error}")
            raise ValueError(f"Invalid project name: {name}")

        # Show warnings if any
        for warning in name_validation.warnings:
            print(f"⚠️  {warning}")

        # Step 2: Ask category (was: Ask project type)
        category_id = self._ask_category(answers)
        category = self.category_manager.get_category(category_id)

        # Step 3: Determine location
        location = self._determine_location(name, category, answers)

        # Step 4: Get requirements
        requirements = category.requirements

        # Step 5: Validate classification
        validation = self.validate_classification(name, category_id)

        # Step 6: Get auto-setup steps
        auto_setup_steps = category.auto_setup_steps

        # Create result
        result = ClassificationResult(
            name=name,
            category_id=category_id,
            category=category,
            location=location,
            requirements=requirements,
            validation=validation,
            auto_setup_steps=auto_setup_steps
        )

        # Display result
        self._display_result(result)

        # Store in mem0
        self._store_classification(result)

        return result


    def validate_classification(self, name: str, category_id: str) -> ValidationResult:
        """
        Check if classification makes sense.

        Validates:
        - Name doesn't duplicate existing systems
        - Category matches existing similar systems
        - Requirements can be met

        Args:
            name: Project name
            category_id: Category ID (e.g., "core_module")

        Returns:
            ValidationResult with errors, warnings, recommendations
        """
        errors = []
        warnings = []
        recommendations = []

        # Check for duplicates in PROJECT-INDEX
        similar = self.index.search(name, limit=3)

        if similar:
            for result in similar:
                if result.similarity_score > 90:
                    errors.append(
                        f"Very similar system exists: {result.system.name} "
                        f"({result.similarity_score:.1f}% match)"
                    )
                elif result.similarity_score > 70:
                    warnings.append(
                        f"Similar system exists: {result.system.name} "
                        f"({result.similarity_score:.1f}% match)"
                    )
                    recommendations.append(
                        f"Consider extending {result.system.name} instead of creating new"
                    )

        # Check if name follows convention
        config = self.config['validation_rules']

        # Naming convention
        if config['naming_convention'] == 'kebab-case':
            if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', name):
                warnings.append(
                    "Name doesn't follow kebab-case convention (lowercase-with-dashes)"
                )

        # Check requirements can be met
        category = self.category_manager.get_category(category_id)
        if category:
            requirements = category.requirements

            for req, value in requirements.items():
                if value is True:
                    recommendations.append(f"Required: {req.replace('_', ' ')}")
                elif value == 'recommended':
                    recommendations.append(f"Recommended: {req.replace('_', ' ')}")

        is_valid = len(errors) == 0

        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            recommendations=recommendations
        )


    def classify_from_description(self, name: str, description: str) -> str:
        """
        Automatically classify based on description using rule engine.

        Now uses CategoryManager's auto-classification engine instead of
        hardcoded rules. Each category defines its own keywords and patterns.

        Args:
            name: Project name
            description: Project description

        Returns:
            Suggested category_id (str)

        Example:
            >>> classifier.classify_from_description(
            ...     "auth-service",
            ...     "REST API for user authentication and authorization"
            ... )
            "user_project"
        """
        # Delegate to CategoryManager's rule engine
        return self.category_manager.classify_from_description(name, description)


    # =========================================================================
    # Private Helper Methods
    # =========================================================================

    def _validate_name(self, name: str) -> ValidationResult:
        """Validate project name against rules"""
        errors = []
        warnings = []
        recommendations = []

        config = self.config['validation_rules']

        # Check length
        if len(name) < config['min_name_length']:
            errors.append(f"Name too short (min: {config['min_name_length']} characters)")

        if len(name) > config['max_name_length']:
            errors.append(f"Name too long (max: {config['max_name_length']} characters)")

        # Check forbidden names
        if name.lower() in config['forbidden_names']:
            errors.append(f"Forbidden name: '{name}' is too generic")

        # Check naming convention
        if config['naming_convention'] == 'kebab-case':
            if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', name):
                warnings.append(
                    "Name should use kebab-case (lowercase-with-dashes)"
                )
                recommendations.append(
                    f"Suggested: {self._to_kebab_case(name)}"
                )

        is_valid = len(errors) == 0

        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            recommendations=recommendations
        )


    def _ask_category(self, answers: Dict[str, Any] = None) -> str:
        """Ask user for project category (dynamically loaded)"""
        if answers and 'category_id' in answers:
            return answers['category_id']
        # Legacy support for 'type'
        if answers and 'type' in answers:
            return answers['type']

        # Get all categories dynamically
        categories = self.category_manager.list_categories()

        # Display options
        print("What type of project?\n")
        for i, category in enumerate(categories, 1):
            system_marker = "🔒" if category.is_system else "✏️"
            print(f"{i}. {category.icon} {category.name} {system_marker}")
            print(f"   {category.description}")

        # Option to create new category
        print(f"{len(categories) + 1}. ➕ Create new category")

        while True:
            try:
                choice = input(f"\nChoice (1-{len(categories) + 1}): ").strip()
                idx = int(choice) - 1

                if 0 <= idx < len(categories):
                    return categories[idx].id
                elif idx == len(categories):
                    # Create new category interactively
                    new_category = self._create_category_interactive()
                    if new_category:
                        return new_category.id
                    else:
                        # User cancelled, show menu again
                        continue
                else:
                    print(f"❌ Invalid choice. Please enter 1-{len(categories) + 1}.")
            except (ValueError, KeyboardInterrupt):
                print("\n❌ Classification cancelled.")
                sys.exit(1)


    def _determine_location(self, name: str, category: CategoryDefinition, answers: Dict[str, Any] = None) -> str:
        """Determine project location based on category"""
        if answers and 'location' in answers:
            return answers['location']

        # Use location template from category
        location_template = category.location_template

        # For user_project category, ask if internal or external
        if category.id == "user_project":
            prompts = self.config.get('interactive_prompts', {}).get('location_selection', {})

            # If we're in a non-interactive context (testing), default to internal
            if not sys.stdin or not sys.stdin.isatty():
                return location_template.replace('{name}', name)

            print(f"\nLocation inside ClaudeCodeChampion?")
            print(f"1. Yes ({location_template.replace('{name}', name)})")
            print(f"2. No - External directory")

            choice = input("\nChoice (1-2): ").strip()

            if choice == "1":
                return location_template.replace('{name}', name)
            else:
                external_path = input("Enter external directory path: ").strip()
                return f"{external_path}/{name}/"

        # For other categories, use template directly
        return location_template.replace('{name}', name)


    # Note: _get_requirements and _get_auto_setup_steps removed.
    # Now we use category.requirements and category.auto_setup_steps directly.


    def _display_result(self, result: ClassificationResult):
        """Display classification result"""
        print(f"\n✅ Classified as: {result.category.icon} {result.category.name}")
        if not result.category.is_system:
            print(f"   ✏️  Custom category")
        print(f"📁 Location: {result.location}")

        if result.requirements:
            print(f"\n📝 Requirements:")
            for req, value in result.requirements.items():
                icon = "✓" if value is True else "〜" if value == "recommended" else "○"
                print(f"   {icon} {req.replace('_', ' ').title()}: {value}")

        if result.validation.warnings:
            print(f"\n⚠️  Warnings:")
            for warning in result.validation.warnings:
                print(f"   • {warning}")

        if result.validation.recommendations:
            print(f"\n💡 Recommendations:")
            for rec in result.validation.recommendations:
                print(f"   • {rec}")

        if result.auto_setup_steps:
            print(f"\n🚀 Auto-setup steps:")
            for step in result.auto_setup_steps:
                print(f"   • {step}")


    def _store_classification(self, result: ClassificationResult):
        """Store classification in mem0"""
        memory_content = (
            f"Project classified: {result.name} as {result.category.name} ({result.category_id}). "
            f"Location: {result.location}. "
            f"Requirements: {', '.join(result.requirements.keys()) if result.requirements else 'none'}"
        )

        # Convert tags dict to list of "key:value" strings
        tags_list = [
            "type:classification",
            f"project_name:{result.name}",
            f"category_id:{result.category_id}",
            "protocol:P1"
        ]

        # Add custom category marker if applicable
        if not result.category.is_system:
            tags_list.append("custom_category:true")

        self.mem0.add_memory(
            memory_content,
            tags=tags_list
        )

        logger.info(f"Stored classification for {result.name} in mem0")


    def _create_category_interactive(self) -> Optional[CategoryDefinition]:
        """
        Interactive wizard to create a new custom category.

        Returns:
            CategoryDefinition if created successfully, None if cancelled
        """
        print("\n" + "="*60)
        print("➕ CREATE NEW CATEGORY")
        print("="*60 + "\n")

        try:
            # Step 1: Category ID
            while True:
                category_id = input("Category ID (kebab-case, e.g., 'ml-project'): ").strip()

                if not category_id:
                    print("❌ Category ID cannot be empty")
                    continue

                # Convert to kebab-case
                category_id = self._to_kebab_case(category_id)

                # Check if already exists
                if self.category_manager.category_exists(category_id):
                    print(f"❌ Category '{category_id}' already exists")
                    continue

                break

            # Step 2: Display Name
            name = input(f"Display Name (e.g., 'ML Project'): ").strip()
            if not name:
                name = category_id.replace('-', ' ').title()

            # Step 3: Description
            description = input("Description: ").strip()
            if not description:
                description = f"Custom category: {name}"

            # Step 4: Icon (emoji)
            icon = input("Icon (emoji, default 📦): ").strip()
            if not icon:
                icon = "📦"

            # Step 5: Location template
            print(f"\nLocation template (use {{name}} placeholder)")
            print(f"Examples:")
            print(f"  - ClaudeCodeChampion/{{name}}/")
            print(f"  - ClaudeCodeChampion/ml-projects/{{name}}/")
            print(f"  - projects/{{name}}/")

            location_template = input(f"Location template: ").strip()
            if not location_template:
                location_template = f"ClaudeCodeChampion/projects/{category_id}/{{name}}/"

            # Ensure {name} placeholder exists
            if '{name}' not in location_template:
                print("⚠️  Adding {{name}} placeholder to template")
                location_template += "/{name}/"

            # Step 6: Based on existing category (optional)
            print(f"\nBase this category on an existing one? (for requirements/validation)")
            base_categories = self.category_manager.list_categories(include_custom=False)

            print("0. None (start from scratch)")
            for i, cat in enumerate(base_categories, 1):
                print(f"{i}. {cat.icon} {cat.name}")

            base_choice = input("\nChoice (0-4, default 0): ").strip()

            base_category = None
            if base_choice and base_choice != "0":
                try:
                    idx = int(base_choice) - 1
                    if 0 <= idx < len(base_categories):
                        base_category = base_categories[idx]
                except ValueError:
                    pass

            # Build category definition
            if base_category:
                # Copy requirements and validation from base
                requirements = base_category.requirements.copy()
                validation_rules = base_category.validation_rules.copy()
                auto_setup_steps = base_category.auto_setup_steps.copy()
                print(f"   ✓ Inherited from {base_category.icon} {base_category.name}")
            else:
                requirements = {}
                validation_rules = {}
                auto_setup_steps = []

            # Create CategoryDefinition
            category = CategoryDefinition(
                id=category_id,
                name=name,
                description=description,
                location_template=location_template,
                requirements=requirements,
                auto_classification={
                    "keywords": {"name": [], "description": []},
                    "patterns": []
                },
                validation_rules=validation_rules,
                auto_setup_steps=auto_setup_steps,
                protocol_overrides={},
                icon=icon,
                is_system=False,
                examples=[]
            )

            # Validate
            is_valid, errors = category.validate()
            if not is_valid:
                print("\n❌ Validation failed:")
                for error in errors:
                    print(f"   • {error}")
                return None

            # Preview
            print("\n" + "="*60)
            print("📋 PREVIEW")
            print("="*60)
            print(f"ID: {category.id}")
            print(f"Name: {category.icon} {category.name}")
            print(f"Description: {category.description}")
            print(f"Location: {category.location_template}")
            if base_category:
                print(f"Based on: {base_category.icon} {base_category.name}")

            # Confirm
            confirm = input("\n✅ Create this category? (y/N): ").strip().lower()

            if confirm != 'y':
                print("❌ Cancelled")
                return None

            # Add to CategoryManager
            result = self.category_manager.add_category(category)

            if result.is_valid:
                print(f"\n✅ Category '{category.id}' created successfully!")
                print(f"   Saved to: custom_categories.yaml")
                return category
            else:
                print("\n❌ Failed to create category:")
                for error in result.errors:
                    print(f"   • {error}")
                return None

        except KeyboardInterrupt:
            print("\n\n❌ Category creation cancelled")
            return None


    @staticmethod
    def _to_kebab_case(name: str) -> str:
        """Convert string to kebab-case"""
        # Replace spaces and underscores with hyphens
        name = re.sub(r'[\s_]+', '-', name)

        # Insert hyphen before capitals
        name = re.sub(r'([a-z])([A-Z])', r'\1-\2', name)

        # Convert to lowercase
        name = name.lower()

        # Remove consecutive hyphens
        name = re.sub(r'-+', '-', name)

        # Remove leading/trailing hyphens
        name = name.strip('-')

        return name


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python classify_project.py <project-name>")
        print("\nExample:")
        print("  python classify_project.py my-new-app")
        sys.exit(1)

    name = sys.argv[1]

    classifier = ProjectClassifier()

    try:
        result = classifier.classify_interactive(name)

        print("\n" + "="*60)
        print("Classification Complete!")
        print("="*60)

        print(f"\nTo proceed with setup:")
        print(f"  ccc setup-project {name}")

    except ValueError as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n❌ Classification cancelled.")
        sys.exit(1)
