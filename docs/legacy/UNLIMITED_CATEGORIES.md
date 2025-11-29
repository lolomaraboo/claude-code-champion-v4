# Unlimited Categories System

**Status:** ✅ Implemented (Phase 1-4 Complete)
**Date:** 2025-11-19
**Version:** v3.0

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Key Concepts](#key-concepts)
- [User Guide](#user-guide)
- [Developer Guide](#developer-guide)
- [Examples](#examples)
- [Migration](#migration)
- [FAQ](#faq)

---

## Overview

The **Unlimited Categories System** transforms ClaudeCodeChampion's project classification from 4 fixed types to an **unlimited, user-extensible category system** with protocol integration.

### Before vs After

**Before (Legacy):**
```python
# Fixed 4 types hardcoded in enum
class ProjectType(Enum):
    CORE_MODULE = "core_module"
    PRODUCTIVITY_TOOL = "productivity_tool"
    INTEGRATION = "integration"
    USER_PROJECT = "user_project"
```

**After (Unlimited):**
```yaml
# Base categories (system-defined)
base_categories:
  core-module: ...
  productivity-tool: ...
  integration: ...
  user-project: ...

# Custom categories (user-defined)
custom_categories:
  ml-project: ...
  data-pipeline: ...
  microservice: ...
  # ... UNLIMITED!
```

### Key Benefits

- ✅ **Unlimited Categories**: Create as many categories as you need
- ✅ **Protocol Integration**: Each category can customize verification, documentation, etc.
- ✅ **Auto-Classification**: Smart category detection based on keywords and patterns
- ✅ **Backward Compatible**: Existing code works without changes
- ✅ **Type-Safe**: Full validation and error checking
- ✅ **CLI Support**: Complete command-line interface

---

## Architecture

### Three-Level System

```
┌─────────────────────────────────────────────────────────────┐
│                      CategoryManager                        │
│  - Loads base_categories (4 system categories)              │
│  - Loads custom_categories (unlimited user categories)      │
│  - Provides CRUD operations                                 │
│  - Auto-classification engine                               │
└─────────────────────────────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    ProtocolResolver                         │
│  - Merges: Global → Category → Project                      │
│  - Intelligent merge strategies (append, max, and, override)│
│  - Validation (prevents weakening global requirements)      │
│  - Caching for performance                                  │
└─────────────────────────────────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    ProjectClassifier                        │
│  - Interactive classification wizard                        │
│  - Category creation on-the-fly                             │
│  - Integration with setup_project.py                        │
└─────────────────────────────────────────────────────────────┘
```

### File Structure

```
.protocols/
├── global/
│   ├── classification.yaml       # Base categories (4 system)
│   ├── custom_categories.yaml    # Custom categories (unlimited)
│   ├── verification.yaml          # Global verification protocol
│   ├── documentation.yaml         # Global documentation protocol
│   └── ...
└── projects/
    └── my-app/
        └── protocols.yaml         # Per-project overrides
```

---

## Key Concepts

### 1. CategoryDefinition

Complete specification of a project category:

```python
@dataclass
class CategoryDefinition:
    # Identity
    id: str                          # "ml-project"
    name: str                        # "Machine Learning Project"
    description: str

    # Location
    location_template: str           # "ml-projects/{name}/"

    # Requirements
    requirements: Dict[str, Any]     # {"tests": True, "docker": "optional"}

    # Auto-classification
    auto_classification: Dict[str, Any]
    # {
    #   "keywords": {"name": ["ml", "ai"], "description": [...]},
    #   "patterns": [{"regex": ".*-ml$", "confidence": 0.8}]
    # }

    # Validation
    validation_rules: Dict[str, Any]

    # Setup
    auto_setup_steps: List[str]

    # Protocol overrides (KEY FEATURE!)
    protocol_overrides: Dict[str, Any]
    # {
    #   "verification": {"critical_files": [...], "tests_coverage_min": 90},
    #   "documentation": {...}
    # }

    # Metadata
    icon: str = "📦"
    is_system: bool = True
    examples: List[str]
```

### 2. Protocol Resolution

**Three-level merge:**

```
Global Protocol (verification.yaml)
    ↓
+ Category Override (from CategoryDefinition.protocol_overrides)
    ↓
+ Per-Project Override (.protocols/projects/my-app/protocols.yaml)
    ↓
= Final Merged Configuration
```

**Merge Strategies:**

| Field Type | Strategy | Example |
|------------|----------|---------|
| Lists | **Append** | `critical_files: global + category + project` |
| Numbers | **Max** | `tests_coverage_min: max(80, 90) = 90` |
| Booleans | **AND** | `enabled: true AND true = true` |
| Strings | **Override** | `changelog_format: "markdown"` (project wins) |
| Dicts | **Recursive Merge** | `auto_backup_config: {...}` (deep merge) |

### 3. Validation (Anti-Weakening)

Category overrides **cannot weaken** global requirements:

```yaml
# ❌ INVALID: Reduces coverage
protocol_overrides:
  verification:
    tests_coverage_min: 50  # Global is 80 - BLOCKED!

# ✅ VALID: Increases coverage
protocol_overrides:
  verification:
    tests_coverage_min: 90  # Higher than global 80 - OK!

# ❌ INVALID: Disables protection
protocol_overrides:
  verification:
    enabled: false  # Global is true - BLOCKED!

# ✅ VALID: Adds critical files
protocol_overrides:
  verification:
    critical_files:
      - pattern: "models/*.pkl"
        risk_level: "HIGH"
```

---

## User Guide

### Creating a Custom Category

#### Method 1: Interactive Wizard (Recommended)

```bash
# Start project setup - wizard will prompt if needed
./ccc setup-project my-ml-app

# Or explicitly add a category
./ccc category add

# Follow the prompts:
# 1. Category ID (kebab-case): ml-project
# 2. Display Name: Machine Learning Project
# 3. Description: ML/AI project with models and datasets
# 4. Icon (emoji): 🤖
# 5. Location template: ml-projects/{name}/
# 6. Base category (optional): user-project
```

#### Method 2: CLI Command

```bash
./ccc category add ml-project \
  --name "Machine Learning Project" \
  --description "ML/AI project with models and datasets" \
  --icon "🤖" \
  --location "ml-projects/{name}/" \
  --based-on user-project
```

#### Method 3: Direct YAML Edit

Edit `.protocols/global/custom_categories.yaml`:

```yaml
custom_categories:
  ml-project:
    name: "Machine Learning Project"
    description: "ML/AI project with models and datasets"
    icon: "🤖"
    location: "ml-projects/{name}/"

    requires:
      tests: true
      documentation: recommended
      docker: optional

    auto_classification:
      keywords:
        name: ["ml", "ai", "model", "neural"]
        description: ["machine learning", "deep learning", "dataset"]
      patterns:
        - regex: ".*-ml$"
          confidence: 0.8

    validation_rules:
      min_name_length: 3

    auto_setup_steps:
      - "Create models/ directory"
      - "Create datasets/ directory"
      - "Initialize with ML template"

    protocol_overrides:
      verification:
        critical_files:
          - pattern: "models/*.pkl"
            risk_level: "HIGH"
            description: "Trained models"
        tests_coverage_min: 90

      documentation:
        required_sections:
          - "Model Architecture"
          - "Training Data"
          - "Performance Metrics"

    examples:
      - "sentiment-analyzer"
      - "image-classifier"
```

### Managing Categories

```bash
# List all categories
./ccc category list

# List only custom categories
./ccc category list --custom-only

# Show category details
./ccc category show ml-project

# Delete custom category
./ccc category delete ml-project

# Delete with confirmation
./ccc category delete ml-project --yes
```

### Using Categories in Projects

```bash
# Setup new project with category
./ccc setup-project my-ml-app

# Category will be auto-detected or prompted
# Final result:
# - Project created at ml-projects/my-ml-app/
# - Verification protocol uses ml-project overrides
# - Documentation protocol uses ml-project templates
```

---

## Developer Guide

### Using CategoryManager

```python
from core.protocols.category_manager import CategoryManager, CategoryDefinition

# Initialize
manager = CategoryManager()

# List categories
categories = manager.list_categories()
for cat in categories:
    print(f"{cat.icon} {cat.name} ({'System' if cat.is_system else 'Custom'})")

# Get specific category
category = manager.get_category("ml-project")
print(category.location_template)  # "ml-projects/{name}/"

# Add category
new_category = CategoryDefinition(
    id="data-pipeline",
    name="Data Pipeline",
    description="ETL/ELT data processing pipeline",
    icon="🔄",
    location_template="pipelines/{name}/",
    requirements={"tests": True},
    auto_classification={"keywords": {"name": ["etl", "pipeline"]}},
    validation_rules={},
    auto_setup_steps=["Create src/", "Create data/"],
    protocol_overrides={},
    examples=["user-data-pipeline"],
    is_system=False
)

result = manager.add_category(new_category)
if result.is_valid:
    print("✅ Category added")
else:
    print(f"❌ Errors: {result.errors}")

# Auto-classify
category_id = manager.classify_from_description(
    name="sentiment-ml-app",
    description="Machine learning app for sentiment analysis"
)
# Returns: "ml-project" (high confidence match)
```

### Using ProtocolResolver

```python
from core.protocols.protocol_resolver import ProtocolResolver

# Initialize
resolver = ProtocolResolver()

# Resolve protocol for category
config = resolver.resolve(
    protocol_name="verification",
    category_id="ml-project",
    project_name=None  # Optional per-project overrides
)

# Result includes:
# - Global verification rules
# - + ml-project category overrides (critical_files, coverage)
# - Validated (no weakening)

print(config["tests_coverage_min"])  # 90 (from ml-project)
print(len(config["critical_files"]))  # Global + ml-project

# With per-project overrides
config = resolver.resolve(
    protocol_name="verification",
    category_id="ml-project",
    project_name="my-ml-app"  # Loads .protocols/projects/my-ml-app/protocols.yaml
)

# Cache for performance
config1 = resolver.resolve("verification", "ml-project")  # Slow (first call)
config2 = resolver.resolve("verification", "ml-project")  # Fast (cached)

# Clear cache if needed
resolver.clear_cache()
```

### Using config_loader with Categories

```python
from core.protocols.config_loader import load_protocol_config

# Load with category (uses ProtocolResolver)
config = load_protocol_config(
    "verification",
    project_name=None,
    category_id="ml-project"  # NEW!
)

# Load without category (original behavior - backward compatible)
config = load_protocol_config(
    "verification",
    project_name="my-app",
    category_id=None
)
```

---

## Examples

### Example 1: Microservice Category

**Use Case:** You have many microservices with stricter testing requirements.

```yaml
# .protocols/global/custom_categories.yaml
custom_categories:
  microservice:
    name: "Microservice"
    description: "Backend microservice with API"
    icon: "🔧"
    location: "services/{name}/"

    requires:
      tests: true
      documentation: true
      docker: true
      api_specs: true

    auto_classification:
      keywords:
        name: ["service", "api", "backend"]
        description: ["microservice", "api", "rest", "grpc"]
      patterns:
        - regex: ".*-service$"
          confidence: 0.9

    validation_rules:
      min_name_length: 3
      required_files: ["Dockerfile", "README.md"]

    auto_setup_steps:
      - "Create src/ directory"
      - "Create tests/ directory"
      - "Create Dockerfile"
      - "Initialize API specs"

    protocol_overrides:
      verification:
        tests_coverage_min: 95  # Stricter than global 80
        critical_files:
          - pattern: "src/api/*.py"
            risk_level: "CRITICAL"
          - pattern: "Dockerfile"
            risk_level: "HIGH"

      documentation:
        required_sections:
          - "API Endpoints"
          - "Environment Variables"
          - "Deployment"

    examples:
      - "auth-service"
      - "payment-service"
```

**Usage:**

```bash
./ccc setup-project user-service

# Auto-detected as microservice
# Creates: services/user-service/
# Verification: 95% coverage required
# Documentation: API Endpoints section required
```

### Example 2: Data Pipeline Category

```yaml
custom_categories:
  data-pipeline:
    name: "Data Pipeline"
    description: "ETL/ELT data processing pipeline"
    icon: "🔄"
    location: "pipelines/{name}/"

    protocol_overrides:
      verification:
        critical_files:
          - pattern: "pipeline/*.py"
            risk_level: "HIGH"
          - pattern: "config/*.yaml"
            risk_level: "MEDIUM"

        # Data pipelines need special validation
        custom_checklist:
          - "Test with sample data"
          - "Verify idempotency"
          - "Check error handling"
          - "Validate output schema"
```

### Example 3: Frontend Component Library

```yaml
custom_categories:
  component-library:
    name: "Component Library"
    description: "Reusable UI components"
    icon: "🎨"
    location: "components/{name}/"

    requires:
      tests: true
      documentation: true
      storybook: recommended

    protocol_overrides:
      verification:
        critical_files:
          - pattern: "src/**/*.tsx"
            risk_level: "HIGH"
          - pattern: "stories/**/*.stories.tsx"
            risk_level: "MEDIUM"

        tests_coverage_min: 85

      documentation:
        required_sections:
          - "Component API"
          - "Props"
          - "Examples"
          - "Accessibility"
```

---

## Migration

### From Legacy System (ProjectType Enum)

**Good News:** Migration is **automatic**! The new system is 100% backward compatible.

**What Changed:**

```python
# Before
class ClassificationResult:
    type: ProjectType  # Enum

# After
class ClassificationResult:
    category_id: str  # "core-module", "ml-project", etc.
    category: CategoryDefinition  # Full category object
```

**Database Schema:** No changes needed! The `type` field already stored strings.

**Your Code:** Continues to work without changes. If you used `ProjectType.CORE_MODULE`, it now maps to `"core-module"`.

### Gradual Adoption

1. **Phase 1:** Continue using base categories (no action needed)
2. **Phase 2:** Add custom categories when needed
3. **Phase 3:** Customize protocol overrides for categories
4. **Phase 4:** Remove hardcoded type checks (if any)

**Example Refactoring:**

```python
# Before (still works, but discouraged)
if classification.type == ProjectType.CORE_MODULE:
    do_something()

# After (recommended)
if classification.category_id == "core-module":
    do_something()

# Best (use category properties)
if classification.category.requires.get("tests"):
    run_tests()
```

---

## FAQ

### Q: How many categories can I create?

**A:** Unlimited! There's no hard limit. The system is designed to scale.

### Q: Can I modify base categories?

**A:** No. Base categories (core-module, productivity-tool, integration, user-project) are system-defined and immutable. However, you can:
- Create new categories based on them (`--based-on core-module`)
- Override their protocols for specific projects

### Q: What happens if I delete a category that's in use?

**A:** The CLI will warn you. Deletion only affects future projects. Existing projects keep their category reference.

### Q: Can categories have nested hierarchies?

**A:** Not directly, but you can:
- Use `--based-on` to inherit from another category
- Use naming conventions (e.g., `ml-vision`, `ml-nlp`, `ml-rl`)

### Q: How does auto-classification scoring work?

**A:** Scoring algorithm:
1. **Keyword matching**: Each keyword match adds points
2. **Pattern matching**: Regex matches add confidence-weighted points
3. **Highest score wins**: Category with most points is selected

### Q: Can I override category protocol settings per-project?

**A:** Yes! The three-level merge allows:
```
Global → Category → Per-Project
```

Create `.protocols/projects/my-app/protocols.yaml` to override.

### Q: What's the performance impact?

**A:** Minimal. The system uses:
- YAML caching (reloads only on file change)
- Protocol resolution caching (2-3x speedup)
- Lazy loading where possible

### Q: Can I export/import categories?

**A:** Yes! Categories are stored in YAML:
```bash
# Export
cp .protocols/global/custom_categories.yaml ~/my-categories-backup.yaml

# Import (copy to another CCC instance)
cp ~/my-categories-backup.yaml /path/to/ccc/.protocols/global/custom_categories.yaml
```

### Q: How do I test my custom category?

**A:** Two approaches:

1. **Dry run:**
   ```bash
   ./ccc setup-project test-app --dry-run
   ```

2. **Create test project:**
   ```bash
   ./ccc setup-project test-ml-app
   # Check location, protocols, etc.
   # Delete if satisfied
   ```

---

## Technical Details

### Category ID Rules

- **Format:** kebab-case (lowercase with hyphens)
- **Regex:** `^[a-z][a-z0-9-]*$`
- **Examples:**
  - ✅ `ml-project`
  - ✅ `data-pipeline`
  - ✅ `frontend-lib`
  - ❌ `ML_Project` (use hyphens, not underscores)
  - ❌ `ml project` (no spaces)
  - ❌ `123-project` (must start with letter)

### Location Template Variables

- `{name}`: Project name
- `{category_id}`: Category ID
- `{date}`: Current date (YYYY-MM-DD)

Example:
```yaml
location: "projects/{category_id}/{date}/{name}/"
# → projects/ml-project/2025-11-19/my-app/
```

### Protocol Override Best Practices

1. **Only override what you need** (don't copy entire protocol)
2. **Use append for lists** (merge rules handle it)
3. **Always increase thresholds** (never weaken)
4. **Document your overrides** (add comments in YAML)

**Good:**
```yaml
protocol_overrides:
  verification:
    critical_files:  # Append to global list
      - pattern: "models/*.pkl"
        risk_level: "HIGH"
```

**Bad:**
```yaml
protocol_overrides:
  verification:
    # Don't copy entire verification protocol here!
    enabled: true  # Already in global
    tests_coverage_min: 80  # Already in global
    critical_files: [...]  # This REPLACES global (bad!)
```

---

## Architecture Decisions

### Why YAML for Categories?

- ✅ Human-readable and editable
- ✅ Supports comments
- ✅ Easy to version control
- ✅ Standard for configuration
- ❌ Not as fast as JSON (mitigated by caching)

### Why Three-Level Merge?

Provides optimal flexibility:

- **Global:** Organization-wide standards
- **Category:** Category-specific requirements
- **Per-Project:** Project exceptions

### Why Validation (Anti-Weakening)?

Prevents:
- Accidental reduction of test coverage
- Disabling critical protections
- Security vulnerabilities

Allows:
- Strengthening requirements
- Adding checks
- Customization within bounds

---

## Changelog

### v3.0 (2025-11-19)

**Added:**
- ✅ Unlimited categories system
- ✅ CategoryManager with CRUD operations
- ✅ ProtocolResolver with three-level merge
- ✅ Interactive category creation wizard
- ✅ CLI commands: `ccc category list/show/add/delete`
- ✅ Protocol overrides per category
- ✅ Auto-classification engine
- ✅ Validation system (anti-weakening)
- ✅ Complete test suite (29 CategoryManager tests)

**Changed:**
- 🔄 `ProjectType` enum → `category_id: str`
- 🔄 Hardcoded location logic → Location templates
- 🔄 Fixed 4 types → Unlimited categories

**Deprecated:**
- ⚠️ `ProjectType` enum (still works, but use `category_id`)

**Backward Compatibility:**
- ✅ 100% compatible with existing projects
- ✅ Database schema unchanged
- ✅ All existing code works without changes

---

## Contributing

### Adding New Features

1. **Update CategoryDefinition** if needed
2. **Update merge rules** in `config_loader._get_merge_rules()`
3. **Add validation** in `ProtocolResolver._validate_no_weakening()`
4. **Write tests** in `tests/test_protocols/`
5. **Update this documentation**

### Reporting Issues

Found a bug or have a suggestion? Open an issue with:
- Category configuration (YAML)
- Expected behavior
- Actual behavior
- Error messages (if any)

---

## Resources

- **Implementation:** `core/protocols/category_manager.py`
- **Protocol Resolution:** `core/protocols/protocol_resolver.py`
- **Configuration:** `.protocols/global/classification.yaml`
- **Tests:** `tests/test_protocols/test_category_manager.py`
- **CLI:** Search for `@cli.group()` → `def category():` in `ccc`

---

## License

Part of ClaudeCodeChampion (CCC) v3.0

---

**Questions?** Check the [FAQ](#faq) or explore the [Examples](#examples).

**Ready to create your first custom category?** → [User Guide](#user-guide)
