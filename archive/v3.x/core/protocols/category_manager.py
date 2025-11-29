#!/usr/bin/env python3
"""
Category Manager - Dynamic Project Category System

Manages unlimited custom project categories with protocol integration.

Features:
- Dynamic category loading from YAML
- Base categories (immutable) + custom categories (user-defined)
- Per-category protocol overrides
- Auto-classification rule engine
- Runtime category CRUD operations
- Validation and conflict detection
- Pydantic schema validation (P0-2)

Architecture:
- base_categories: 4 immutable system categories (core_module, productivity_tool, integration, user_project)
- custom_categories: User-defined categories stored in custom_categories.yaml
- Protocol overrides: Each category can customize protocol behaviors

Author: ClaudeCodeChampion Team
Date: 2025-11-19
"""

import os
import re
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from copy import deepcopy
import logging

from pydantic import BaseModel, Field, validator, ValidationError

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class CategoryDefinition:
    """
    Complete definition of a project category.

    A category defines:
    - Where projects are created (location template)
    - What's required (tests, docs, CLI, etc.)
    - How to auto-classify (keywords, patterns)
    - How to validate (naming, files, etc.)
    - How to setup (initialization steps)
    - Protocol customization (per-protocol overrides)
    """

    # Identity
    id: str                          # "core_module", "my-ml-app"
    name: str                        # "Core Module", "My ML App"
    description: str                 # Human-readable description

    # Location
    location_template: str           # "ClaudeCodeChampion/{name}/"

    # Requirements
    requirements: Dict[str, Any] = field(default_factory=dict)
    # Example: {"tests_coverage_min": 80, "documentation": true, "cli_interface": "optional"}

    # Auto-classification
    auto_classification: Dict[str, Any] = field(default_factory=dict)
    # Example: {
    #   "keywords": {"name": ["manager", "bridge"], "description": ["core", "api"]},
    #   "patterns": [{"regex": ".*_manager$", "confidence": 0.8}]
    # }

    # Validation
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    # Example: {"min_name_length": 3, "required_files": ["README.md", "tests/"]}

    # Auto-setup
    auto_setup_steps: List[str] = field(default_factory=list)
    # Example: ["Create tests/ directory", "Initialize with 80% coverage target"]

    # Protocol overrides (NEW!)
    protocol_overrides: Dict[str, Any] = field(default_factory=dict)
    # Example: {
    #   "verification": {"strictness": "CRITICAL", "critical_files": [...]},
    #   "documentation": {"changelog_mandatory": true}
    # }

    # Metadata
    icon: str = "📦"                 # Emoji icon for display
    is_system: bool = True           # True for base categories, False for custom
    examples: List[str] = field(default_factory=list)  # Example project names

    # Timestamps (for custom categories)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (for YAML serialization)"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CategoryDefinition':
        """Create from dictionary (from YAML)"""
        return cls(**data)

    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate category definition.

        Returns:
            (is_valid, errors)
        """
        errors = []

        # ID validation
        if not self.id:
            errors.append("Category ID is required")
        elif not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', self.id):
            errors.append(f"Invalid category ID: '{self.id}' (must be kebab-case)")

        # Name validation
        if not self.name:
            errors.append("Category name is required")

        # Location template validation
        if not self.location_template:
            errors.append("Location template is required")
        elif '{name}' not in self.location_template:
            errors.append("Location template must contain '{name}' placeholder")

        # Auto-classification validation
        if self.auto_classification:
            if 'keywords' not in self.auto_classification:
                errors.append("auto_classification must contain 'keywords' field")

        return (len(errors) == 0, errors)

    @property
    def type(self) -> str:
        """
        Backward compatibility property for old 'type' field.

        DEPRECATED: Use 'id' instead of 'type'.
        This property will be removed in a future version.

        Returns:
            Category ID (same as self.id)
        """
        import warnings
        warnings.warn(
            "CategoryDefinition.type is deprecated. Use CategoryDefinition.id instead.",
            DeprecationWarning,
            stacklevel=2
        )
        return self.id


@dataclass
class ValidationResult:
    """Result of category validation or operation"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


# =============================================================================
# Pydantic Schema for YAML Validation (P0-2: Brutal Critic Fix)
# =============================================================================

class CategorySchema(BaseModel):
    """
    Pydantic schema for validating CategoryDefinition from YAML.

    Prevents silent failures from typos and invalid values.
    """
    id: str = Field(..., pattern=r"^[a-z][a-z0-9_-]*$", description="Category ID (snake_case or kebab-case)")
    name: str = Field(..., min_length=1, description="Display name")
    description: str = Field(default="", description="Category description")
    icon: str = Field(default="📦", description="Emoji icon")
    location_template: str = Field(..., description="Location template with {name}")

    requirements: Dict[str, Any] = Field(default_factory=dict)
    auto_classification: Dict[str, Any] = Field(default_factory=dict)
    validation_rules: Dict[str, Any] = Field(default_factory=dict)
    auto_setup_steps: List[str] = Field(default_factory=list)
    protocol_overrides: Dict[str, Any] = Field(default_factory=dict)

    is_system: bool = Field(default=False)
    examples: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @validator('id')
    def validate_id_format(cls, v):
        """Validate ID is snake_case or kebab-case (lowercase with underscores/hyphens)"""
        if not re.match(r'^[a-z][a-z0-9_-]*$', v):
            raise ValueError(f"Invalid category ID: '{v}' (must be lowercase with underscores/hyphens)")
        return v

    @validator('location_template')
    def validate_location_template(cls, v):
        """Validate location template and prevent path traversal"""
        # Allow templates without {name} for special cases (e.g., ClaudeCodeChampion/)
        # Just check for path traversal protection (P0-3)
        if '..' in v:
            raise ValueError(f"Location template cannot use path traversal (..): {v}")

        if v.startswith('/') and not v.startswith('/{'):
            raise ValueError(f"Location template cannot be absolute path: {v}")

        return v

    @validator('requirements')
    def validate_requirements(cls, v):
        """Validate requirement values - allow various types for flexibility"""
        # Keep validation lenient to allow for different requirement formats
        # Just ensure it's a dict
        if not isinstance(v, dict):
            raise ValueError("Requirements must be a dictionary")
        return v

    class Config:
        extra = 'forbid'  # Reject unknown fields (catches typos like "nane" instead of "name")


# =============================================================================
# Category Manager
# =============================================================================

class CategoryManager:
    """
    Manages dynamic project categories.

    Responsibilities:
    - Load base categories from classification.yaml
    - Load custom categories from custom_categories.yaml
    - Provide CRUD operations for custom categories
    - Auto-classification based on rules
    - Category validation and conflict detection
    - Caching for performance

    Usage:
        manager = CategoryManager()

        # List all categories
        categories = manager.list_categories()

        # Get specific category
        category = manager.get_category("core_module")

        # Add custom category
        manager.add_category(custom_category)

        # Auto-classify
        category_id = manager.classify_from_description("my-app", "A web application...")
    """

    def __init__(self, ccc_root: Path = None):
        """
        Initialize CategoryManager.

        Args:
            ccc_root: Path to CCC root (auto-detected if None)
        """
        self.ccc_root = ccc_root or self._find_ccc_root()

        # Paths
        self.classification_yaml = self.ccc_root / ".protocols" / "global" / "classification.yaml"
        self.custom_categories_yaml = self.ccc_root / ".protocols" / "global" / "custom_categories.yaml"

        # Cache
        self._categories_cache: Optional[Dict[str, CategoryDefinition]] = None
        self._cache_timestamp: Optional[float] = None

        # Load categories
        self._reload_categories()


    # =========================================================================
    # Public API - Category Access
    # =========================================================================

    def list_categories(self, include_custom: bool = True, include_system: bool = True) -> List[CategoryDefinition]:
        """
        List all categories.

        Args:
            include_custom: Include custom categories
            include_system: Include system (base) categories

        Returns:
            List of CategoryDefinition objects
        """
        categories = []

        for category in self._categories_cache.values():
            if category.is_system and include_system:
                categories.append(category)
            elif not category.is_system and include_custom:
                categories.append(category)

        return sorted(categories, key=lambda c: c.name)


    def get_category(self, category_id: str) -> Optional[CategoryDefinition]:
        """
        Get category by ID.

        Args:
            category_id: Category ID (e.g., "core_module")

        Returns:
            CategoryDefinition or None if not found
        """
        return self._categories_cache.get(category_id)


    def category_exists(self, category_id: str) -> bool:
        """Check if category exists"""
        return category_id in self._categories_cache


    def get_category_names(self) -> List[str]:
        """Get list of all category IDs"""
        return list(self._categories_cache.keys())


    # =========================================================================
    # Public API - CRUD Operations (Custom Categories Only)
    # =========================================================================

    def add_category(self, category: CategoryDefinition, force: bool = False) -> ValidationResult:
        """
        Add a new custom category.

        Args:
            category: CategoryDefinition to add
            force: Skip validation (use with caution)

        Returns:
            ValidationResult with success/errors

        Raises:
            ValueError: If category already exists or is invalid
        """
        result = ValidationResult(is_valid=True)

        # Validate category
        if not force:
            is_valid, errors = category.validate()
            if not is_valid:
                result.is_valid = False
                result.errors = errors
                return result

        # Check for conflicts
        if self.category_exists(category.id):
            result.is_valid = False
            result.errors.append(f"Category '{category.id}' already exists")
            return result

        # Mark as custom (not system)
        category.is_system = False

        # Add timestamps
        from datetime import datetime
        now = datetime.now().isoformat()
        category.created_at = now
        category.updated_at = now

        # Add to cache
        self._categories_cache[category.id] = category

        # Persist to YAML
        self._save_custom_categories()

        logger.info(f"Added custom category: {category.id}")
        return result


    def update_category(self, category_id: str, updates: Dict[str, Any]) -> ValidationResult:
        """
        Update an existing custom category.

        Args:
            category_id: ID of category to update
            updates: Dict of fields to update

        Returns:
            ValidationResult with success/errors

        Raises:
            ValueError: If category doesn't exist or is system category
        """
        result = ValidationResult(is_valid=True)

        # Check category exists
        if not self.category_exists(category_id):
            result.is_valid = False
            result.errors.append(f"Category '{category_id}' does not exist")
            return result

        category = self.get_category(category_id)

        # Prevent modifying system categories
        if category.is_system:
            result.is_valid = False
            result.errors.append(f"Cannot modify system category '{category_id}'")
            return result

        # Apply updates
        for key, value in updates.items():
            if hasattr(category, key):
                setattr(category, key, value)
            else:
                result.warnings.append(f"Unknown field '{key}' ignored")

        # Update timestamp
        from datetime import datetime
        category.updated_at = datetime.now().isoformat()

        # Re-validate
        is_valid, errors = category.validate()
        if not is_valid:
            result.is_valid = False
            result.errors.extend(errors)
            return result

        # Persist
        self._save_custom_categories()

        logger.info(f"Updated custom category: {category_id}")
        return result


    def delete_category(self, category_id: str, force: bool = False) -> ValidationResult:
        """
        Delete a custom category.

        Args:
            category_id: ID of category to delete
            force: Allow deletion even if projects exist

        Returns:
            ValidationResult with success/errors
        """
        result = ValidationResult(is_valid=True)

        # Check category exists
        if not self.category_exists(category_id):
            result.is_valid = False
            result.errors.append(f"Category '{category_id}' does not exist")
            return result

        category = self.get_category(category_id)

        # Prevent deleting system categories
        if category.is_system:
            result.is_valid = False
            result.errors.append(f"Cannot delete system category '{category_id}'")
            return result

        # Check if projects use this category (TODO: integrate with ProjectIndex)
        # For now, just warn
        if not force:
            result.warnings.append(
                f"Deleting category '{category_id}'. Existing projects will retain this classification."
            )

        # Remove from cache
        del self._categories_cache[category_id]

        # Persist
        self._save_custom_categories()

        logger.info(f"Deleted custom category: {category_id}")
        return result


    # =========================================================================
    # Public API - Auto-Classification
    # =========================================================================

    def classify_from_description(self, name: str, description: str) -> str:
        """
        Automatically classify project based on name and description.

        Uses rule-based scoring system from auto_classification rules.

        Args:
            name: Project name
            description: Project description

        Returns:
            Best matching category ID

        Example:
            >>> manager.classify_from_description("auth-service", "REST API for authentication")
            "user_project"
        """
        scores = {}

        for category_id, category in self._categories_cache.items():
            score = self._calculate_match_score(name, description, category)
            scores[category_id] = score

        # Return category with highest score
        best_match = max(scores.items(), key=lambda x: x[1])

        logger.debug(f"Auto-classification scores: {scores}")
        logger.info(f"Classified '{name}' as '{best_match[0]}' (score: {best_match[1]:.2f})")

        return best_match[0]


    # =========================================================================
    # Private Helper Methods
    # =========================================================================

    def _calculate_match_score(self, name: str, description: str, category: CategoryDefinition) -> float:
        """
        Calculate match score for a category.

        Scoring:
        - Keyword in name: +0.3 per match
        - Keyword in description: +0.2 per match
        - Pattern match: +confidence value (from pattern)

        Args:
            name: Project name
            description: Project description
            category: Category to score against

        Returns:
            Match score (0.0 to ~2.0+)
        """
        score = 0.0
        name_lower = name.lower()
        desc_lower = description.lower()

        rules = category.auto_classification

        if not rules:
            # No rules = neutral score (0.1 for fallback)
            return 0.1

        # Keyword matching
        keywords = rules.get('keywords', {})

        # Name keywords
        for keyword in keywords.get('name', []):
            if keyword.lower() in name_lower:
                score += 0.3

        # Description keywords
        for keyword in keywords.get('description', []):
            if keyword.lower() in desc_lower:
                score += 0.2

        # Pattern matching
        patterns = rules.get('patterns', [])
        for pattern_rule in patterns:
            regex = pattern_rule.get('regex', '')
            confidence = pattern_rule.get('confidence', 0.5)

            if re.match(regex, name, re.IGNORECASE):
                score += confidence

        return score


    def _reload_categories(self):
        """Reload categories from YAML files"""
        categories = {}

        # Load base categories
        base_categories = self._load_base_categories()
        categories.update(base_categories)

        # Load custom categories
        custom_categories = self._load_custom_categories()
        categories.update(custom_categories)

        self._categories_cache = categories
        self._cache_timestamp = os.path.getmtime(self.classification_yaml)

        logger.info(f"Loaded {len(base_categories)} base + {len(custom_categories)} custom categories")


    def _validate_category_data(self, cat_id: str, cat_data: Dict, file_path: str) -> CategoryDefinition:
        """
        Validate and create CategoryDefinition using Pydantic schema.

        Args:
            cat_id: Category ID
            cat_data: Raw category data from YAML
            file_path: Path to YAML file (for error messages)

        Returns:
            Validated CategoryDefinition

        Raises:
            ValueError: If validation fails
        """
        try:
            # Prepare data for Pydantic validation
            validation_data = {
                'id': cat_id,
                'name': cat_data.get('name', cat_id.replace('_', ' ').title()),
                'description': cat_data.get('description', ''),
                'location_template': cat_data.get('location') or cat_data.get('location_template', 'projects/{name}/'),
                'requirements': cat_data.get('requires', {}),
                'auto_classification': cat_data.get('auto_classification', {}),
                'validation_rules': cat_data.get('validation_rules', {}),
                'auto_setup_steps': cat_data.get('auto_setup_steps', []),
                'protocol_overrides': cat_data.get('protocol_overrides', {}),
                'icon': cat_data.get('icon', '📦'),
                'is_system': cat_data.get('is_system', True),
                'examples': cat_data.get('examples', []),
                'created_at': cat_data.get('created_at'),
                'updated_at': cat_data.get('updated_at')
            }

            # Validate with Pydantic
            schema = CategorySchema(**validation_data)

            # Convert to CategoryDefinition
            return CategoryDefinition(**schema.dict())

        except ValidationError as e:
            # Format Pydantic errors nicely
            errors = []
            for error in e.errors():
                field = ' -> '.join(str(x) for x in error['loc'])
                message = error['msg']
                errors.append(f"{field}: {message}")

            raise ValueError(
                f"Invalid category '{cat_id}' in {file_path}:\n" +
                "\n".join(f"  • {err}" for err in errors)
            )

    def _load_base_categories(self) -> Dict[str, CategoryDefinition]:
        """Load base categories from classification.yaml"""
        if not self.classification_yaml.exists():
            raise FileNotFoundError(f"classification.yaml not found: {self.classification_yaml}")

        with open(self.classification_yaml) as f:
            data = yaml.safe_load(f)

        base_cats = data.get('base_categories') or data.get('project_types', {})
        categories = {}

        for cat_id, cat_data in base_cats.items():
            # Validate and build CategoryDefinition (P0-2: Pydantic validation)
            try:
                cat_data['is_system'] = True  # Base categories are system categories
                category = self._validate_category_data(
                    cat_id, cat_data, str(self.classification_yaml)
                )
                categories[cat_id] = category
            except ValueError as e:
                logger.error(f"Failed to load category '{cat_id}': {e}")
                # Skip invalid categories but log error
                continue

        return categories


    def _load_custom_categories(self) -> Dict[str, CategoryDefinition]:
        """Load custom categories from custom_categories.yaml"""
        if not self.custom_categories_yaml.exists():
            # Create empty file
            self.custom_categories_yaml.parent.mkdir(parents=True, exist_ok=True)
            with open(self.custom_categories_yaml, 'w') as f:
                yaml.dump({'custom_categories': {}}, f)
            return {}

        with open(self.custom_categories_yaml) as f:
            data = yaml.safe_load(f)

        custom_cats = data.get('custom_categories', {})
        categories = {}

        for cat_id, cat_data in custom_cats.items():
            # Validate and build CategoryDefinition (P0-2: Pydantic validation)
            try:
                cat_data['is_system'] = False  # Custom categories are not system categories
                category = self._validate_category_data(
                    cat_id, cat_data, str(self.custom_categories_yaml)
                )
                categories[cat_id] = category
            except ValueError as e:
                logger.error(f"Failed to load custom category '{cat_id}': {e}")
                # Skip invalid categories but log error
                continue

        return categories


    def _save_custom_categories(self):
        """Save custom categories to custom_categories.yaml"""
        # Get only custom categories
        custom_cats = {
            cat_id: cat.to_dict()
            for cat_id, cat in self._categories_cache.items()
            if not cat.is_system
        }

        data = {'custom_categories': custom_cats}

        self.custom_categories_yaml.parent.mkdir(parents=True, exist_ok=True)
        with open(self.custom_categories_yaml, 'w') as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

        logger.debug(f"Saved {len(custom_cats)} custom categories")


    @staticmethod
    def _find_ccc_root() -> Path:
        """Find CCC root directory"""
        current = Path.cwd()

        # Check current directory
        markers = ["mem0_bridge.py", ".mem0", "core/protocols"]
        if all((current / m).exists() for m in markers):
            return current

        # Search upward
        for _ in range(5):
            current = current.parent
            if all((current / m).exists() for m in markers):
                return current

        # Try environment variable
        if 'CCC_ROOT' in os.environ:
            env_path = Path(os.environ['CCC_ROOT'])
            if all((env_path / m).exists() for m in markers):
                return env_path

        raise FileNotFoundError("Could not find CCC root directory")


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    print("🏷️  CategoryManager Demo\n")

    manager = CategoryManager()

    # Test 1: List categories
    print("Test 1: List all categories\n")
    categories = manager.list_categories()
    for cat in categories:
        icon = "🔒" if cat.is_system else "✏️"
        print(f"{icon} {cat.icon} {cat.name} ({cat.id})")
        print(f"   {cat.description}")
        print(f"   Location: {cat.location_template}")

    print(f"\n✅ Total: {len(categories)} categories")

    # Test 2: Auto-classification
    print("\n\nTest 2: Auto-classification\n")
    test_cases = [
        ("cache-manager", "Core cache management system with LRU eviction"),
        ("my-web-app", "A personal blog built with Next.js"),
        ("notion-mcp", "Notion MCP server integration for Claude Code"),
        ("cli-tool", "Command-line utility for file processing"),
    ]

    for name, desc in test_cases:
        category_id = manager.classify_from_description(name, desc)
        category = manager.get_category(category_id)
        print(f"📦 '{name}' → {category.icon} {category.name}")
