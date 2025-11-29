# ClaudeCodeChampion V3 - Architecture Orchestrée

**Vision:** Transformer CCC d'un projet monolithique en une plateforme modulaire orchestrée où chaque outil est autonome mais communique via un orchestrator central.

**Date:** 2025-11-14
**Status:** Design Document
**Inspiré par:** Architecture hybride d'idea-capture (Session planning)

---

## Table des Matières

1. [Vision & Principes](#vision--principes)
2. [Architecture Globale](#architecture-globale)
3. [Orchestrator Central](#orchestrator-central)
4. [Projets Modulaires](#projets-modulaires)
5. [CLI Wrapper Unifié](#cli-wrapper-unifié)
6. [Communication Inter-Modules](#communication-inter-modules)
7. [Structure des Répertoires](#structure-des-répertoires)
8. [Plan d'Implémentation](#plan-dimplémentation)
9. [Migration CCC v2 → v3](#migration-ccc-v2--v3)

---

## Vision & Principes

### Le Problème (CCC v2)

**CCC v2 actuel:**
```
ClaudeCodeChampion/
├── core/               # Modules couplés
│   ├── mem0_bridge.py  # 4,000 lignes
│   ├── cache_manager.py
│   ├── project_manager.py
│   └── protocols/      # Ajouté Phase 1
├── organisator/        # Tool isolé
├── projects/
│   └── idea-capture/   # Architecture hybride (Session récente)
└── ccc                 # CLI monolithique
```

**Problèmes:**
- ❌ Couplage fort entre modules core
- ❌ Pas de séparation claire des responsabilités
- ❌ Difficile d'ajouter de nouveaux outils
- ❌ Pas de coordination centralisée
- ❌ Chaque module réinvente les mêmes patterns

### La Solution (CCC v3)

**Architecture orchestrée avec modules autonomes:**

```
ClaudeCodeChampion/
├── orchestrator/          # 🎯 NOUVEAU - Coordinateur central
│   ├── core.py           # Orchestrator principal
│   ├── module_loader.py  # Dynamic module loading
│   ├── event_router.py   # Route events between modules
│   └── registry.py       # Module registry & discovery
│
├── projects/             # Modules autonomes (architecture hybride)
│   ├── idea-capture/     # ✅ Déjà implémenté (architecture hybride)
│   ├── memory-core/      # 🔄 Refactor de mem0_bridge
│   ├── cache-manager/    # 🔄 Refactor de cache_manager
│   ├── project-manager/  # 🔄 Refactor de project_manager
│   ├── protocol-engine/  # 🔄 Refactor de core/protocols
│   └── organisator/      # ✅ Déjà autonome
│
└── ccc                   # CLI wrapper orchestré (point d'entrée unique)
```

### Principes Architecturaux

**1. Hybrid Architecture (inspiré d'idea-capture)**
- Chaque module fonctionne **standalone** (Python CLI)
- Chaque module s'intègre via **orchestrator** (communication)
- Graceful degradation: si orchestrator down, modules fonctionnent quand même

**2. Separation of Concerns**
- Un module = une responsabilité claire
- Pas de dépendances directes entre modules
- Communication via orchestrator uniquement

**3. Event-Driven Communication**
- Event Bus central (déjà existant: `core/event_bus.py`)
- Modules émettent events, orchestrator route
- Observabilité complète (P6)

**4. CLI Wrapper Unifié**
- `./ccc` = point d'entrée unique
- Route vers le module approprié
- Expérience utilisateur cohérente

**5. Dynamic Module Loading**
- Modules enregistrés dans registry
- Chargement à la demande (lazy loading)
- Hot-reload sans redémarrage

---

## Architecture Globale

### Vue d'Ensemble

```
┌─────────────────────────────────────────────────────────────┐
│                          USER                                │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────────┐
│                    ./ccc (CLI Wrapper)                        │
│  Commands: memory, cache, projects, protocols, ideas, etc.   │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR                               │
│  ┌─────────────┬──────────────┬──────────────┬─────────────┐ │
│  │ ModuleLoader│ EventRouter  │ Registry     │ HealthCheck │ │
│  └─────────────┴──────────────┴──────────────┴─────────────┘ │
└───────────────────────────────────────────────────────────────┘
                            │
            ┌───────────────┼───────────────┐
            ▼               ▼               ▼
┌──────────────────┐ ┌──────────────┐ ┌──────────────┐
│  memory-core     │ │ idea-capture │ │ organisator  │
│  (mem0_bridge)   │ │ (complete)   │ │ (complete)   │
└──────────────────┘ └──────────────┘ └──────────────┘
            ▼               ▼               ▼
┌──────────────────┐ ┌──────────────┐ ┌──────────────┐
│ cache-manager    │ │project-manager│ │protocol-engine│
└──────────────────┘ └──────────────┘ └──────────────┘
            │               │               │
            └───────────────┴───────────────┘
                            ▼
            ┌───────────────────────────────┐
            │     Event Bus (SQLite)        │
            │  Cross-module communication   │
            └───────────────────────────────┘
```

### Flux de Données

**Exemple: `./ccc ideas add "New idea"`**

```
1. USER → ./ccc ideas add "New idea"
           │
2. CLI Wrapper analyse la commande
   - Command: "ideas"
   - Subcommand: "add"
   - Args: "New idea"
           │
3. CLI → Orchestrator.route("ideas", "add", args)
           │
4. Orchestrator vérifie Registry
   - Module "ideas" → projects/idea-capture/
   - Status: Active
   - Health: OK
           │
5. Orchestrator → ModuleLoader.load("ideas")
   - Import module if not loaded
   - Return module instance
           │
6. Orchestrator → Module.execute("add", args)
   - idea-capture/cli.py add "New idea"
           │
7. idea-capture émet events:
   - "idea.created" → Event Bus
           │
8. Orchestrator.EventRouter route events:
   - protocol-engine écoute "idea.created"
   - P1: Auto-classification triggered
   - P4: Duplicate detection triggered
           │
9. Results → CLI Wrapper → USER
   - "✅ Idea #1 created (type=feature, complexity=small)"
   - "⚠️  2 similar ideas found"
```

---

## Orchestrator Central

### Responsabilités

L'**Orchestrator** est le cerveau de CCC v3:

1. **Module Management**
   - Discover modules in `projects/`
   - Load/unload dynamically
   - Track module health & status

2. **Event Routing**
   - Receive events from Event Bus
   - Route to interested modules
   - Handle event failures gracefully

3. **CLI Routing**
   - Parse `./ccc` commands
   - Route to appropriate module
   - Handle cross-module commands

4. **Configuration Management**
   - Load global config (`.protocols/global/`)
   - Merge with per-module config
   - Hot-reload on changes

5. **Health Monitoring**
   - Periodic health checks on modules
   - Restart crashed modules
   - Notify user of issues

### Architecture de l'Orchestrator

```python
# orchestrator/core.py

class Orchestrator:
    """Central coordinator for all CCC modules"""

    def __init__(self):
        self.registry = ModuleRegistry()
        self.loader = ModuleLoader()
        self.event_router = EventRouter()
        self.health_monitor = HealthMonitor()

    def discover_modules(self):
        """Scan projects/ for modules with .ccc-module"""
        for path in Path("projects").iterdir():
            if (path / ".ccc-module").exists():
                self.registry.register(path)

    def route_command(self, module: str, command: str, args: dict):
        """Route CLI command to module"""
        # 1. Check if module exists
        if not self.registry.has(module):
            raise ModuleNotFoundError(f"Module '{module}' not found")

        # 2. Check module health
        if not self.health_monitor.is_healthy(module):
            self.health_monitor.restart(module)

        # 3. Load module
        mod = self.loader.load(module)

        # 4. Execute command
        result = mod.execute(command, args)

        # 5. Handle events
        self.event_router.process_events()

        return result

    def subscribe_to_events(self):
        """Listen to Event Bus and route events"""
        from core.event_bus import EventBus
        bus = EventBus()

        while True:
            events = bus.poll(timeout=1.0)
            for event in events:
                self.event_router.route(event)
```

### Module Registry

```python
# orchestrator/registry.py

class ModuleRegistry:
    """Registry of all available modules"""

    def __init__(self):
        self.modules = {}
        self.load_registry()

    def register(self, path: Path):
        """Register a module from .ccc-module manifest"""
        manifest = self._load_manifest(path)

        module = Module(
            name=manifest['name'],
            path=path,
            cli_entry=manifest['cli'],
            events_emit=manifest.get('events_emit', []),
            events_listen=manifest.get('events_listen', []),
            dependencies=manifest.get('dependencies', []),
            status='registered'
        )

        self.modules[module.name] = module
        self.save_registry()

    def get(self, name: str) -> Module:
        """Get module by name"""
        return self.modules.get(name)

    def list_modules(self) -> List[Module]:
        """List all registered modules"""
        return list(self.modules.values())
```

### Module Manifest (`.ccc-module`)

Chaque module a un fichier `.ccc-module` (YAML) qui déclare ses capacités:

```yaml
# projects/idea-capture/.ccc-module

name: ideas
version: 1.0.0
description: "Rapid idea capture with AI classification"

cli:
  entry: "cli.py"
  commands:
    - add
    - list
    - show
    - update
    - delete
    - search
    - comment
    - vote
    - stats
    - analyze
    - trends
    - export
    - board
    - detail
    - adjust-threshold

events:
  emit:
    - idea.created
    - idea.updated
    - idea.deleted
    - idea.voted
    - idea.commented
  listen:
    - project.indexed  # P4: Use PROJECT-INDEX for duplicate detection

dependencies:
  python: ">=3.9"
  packages:
    - click>=8.0
    - rich>=10.0
  modules:
    - protocol-engine  # Optional: P1/P4/P6 integration

config:
  database: "../../.mem0/ideas.db"
  config_file: "config.yaml"

health:
  check_command: "stats"
  check_interval: 300  # 5 minutes
  restart_on_failure: true
```

---

## Projets Modulaires

### Architecture Hybride (Standard)

Chaque projet suit l'architecture hybride d'**idea-capture**:

```
projects/my-module/
├── .ccc-module          # Manifest (YAML)
├── __init__.py         # Python package
├── cli.py              # Standalone CLI (Click)
├── manager.py          # Core logic
├── models.py           # Data models
├── config.yaml         # Configuration
├── requirements.txt    # Dependencies
├── README.md           # Documentation
└── tests/              # Tests
    ├── test_*.py
    └── fixtures/
```

**Principes:**
1. **Standalone:** `python3 cli.py` fonctionne sans CCC
2. **Intégré:** `./ccc module-name` utilise l'orchestrator
3. **Events:** Émet events pour observabilité
4. **Config:** config.yaml pour settings
5. **Tests:** pytest pour validation

### Modules à Créer (Refactoring)

#### 1. memory-core (refactor mem0_bridge.py)

```
projects/memory-core/
├── .ccc-module
├── cli.py              # Standalone: python3 cli.py add/search/export
├── bridge.py           # Mem0 bridge logic (refactored)
├── cache_integration.py # Optional cache integration
├── config.yaml
└── tests/

Events emit:
- memory.added
- memory.updated
- memory.deleted
- memory.searched

Commands:
- ./ccc memory add "..." -t tags -c context
- ./ccc memory search "..."
- ./ccc memory export
- ./ccc memory stats
```

#### 2. cache-manager (refactor cache_manager.py)

```
projects/cache-manager/
├── .ccc-module
├── cli.py              # Standalone: python3 cli.py stats/clear
├── manager.py          # Cache logic (refactored)
├── config.yaml
└── tests/

Events emit:
- cache.hit
- cache.miss
- cache.invalidated
- cache.cleared

Events listen:
- memory.added → invalidate related caches
- memory.updated → invalidate related caches

Commands:
- ./ccc cache stats
- ./ccc cache clear [--type search|tags|all]
- ./ccc cache config
```

#### 3. project-manager (refactor project_manager.py)

```
projects/project-manager/
├── .ccc-module
├── cli.py              # Standalone CLI
├── manager.py          # Project management logic
├── config.yaml
└── tests/

Events emit:
- project.created
- project.switched
- project.archived

Commands:
- ./ccc projects list
- ./ccc projects create <name>
- ./ccc projects switch <name>
- ./ccc projects info
```

#### 4. protocol-engine (refactor core/protocols/)

```
projects/protocol-engine/
├── .ccc-module
├── cli.py              # Standalone CLI
├── p1_classifier.py    # Classification
├── p3_verification.py  # Verification
├── p4_anti_dup.py      # Anti-duplication
├── p5_documentation.py # Documentation
├── p6_adaptive.py      # Adaptive protocols
├── config.yaml
└── tests/

Events emit:
- protocol.p1.classified
- protocol.p4.duplicate_found
- protocol.p6.pattern_detected

Events listen:
- idea.created → P1 classify, P4 check duplicates
- *.* → P6 analyze patterns

Commands:
- ./ccc protocols status
- ./ccc protocols classify <file>
- ./ccc protocols check-duplicates <text>
- ./ccc protocols analyze
```

### Modules Existants (Déjà OK)

#### 1. idea-capture (✅ Complete)

Déjà implémenté avec architecture hybride parfaite. Aucun changement nécessaire, juste ajouter `.ccc-module`.

#### 2. organisator (✅ Complete)

Déjà autonome avec MCP integration. Ajouter `.ccc-module` et CLI wrapper.

---

## CLI Wrapper Unifié

### Architecture du CLI

```python
# ccc (main CLI)

import click
from orchestrator.core import Orchestrator

orchestrator = Orchestrator()
orchestrator.discover_modules()

@click.group()
def cli():
    """ClaudeCodeChampion - Orchestrated Productivity Platform"""
    pass

# Dynamic command registration from modules
for module in orchestrator.registry.list_modules():
    @cli.group(name=module.name)
    def module_group():
        f"""Commands for {module.name}"""
        pass

    # Register module commands
    for cmd in module.cli_commands:
        @module_group.command(name=cmd)
        def command(*args, **kwargs):
            return orchestrator.route_command(
                module.name, cmd, {'args': args, 'kwargs': kwargs}
            )

if __name__ == '__main__':
    cli()
```

### Commandes Dynamiques

Le CLI est généré dynamiquement depuis les modules:

```bash
$ ./ccc --help
Commands:
  cache       Cache management commands
  ideas       Idea capture and management
  memory      Memory operations (mem0)
  organize    Code organization (organisator)
  projects    Project management
  protocols   Protocol engine commands

$ ./ccc ideas --help
Commands:
  add               Add new idea
  analyze           Analyze patterns (P6)
  board             Show Kanban board
  delete            Delete idea
  export            Export to markdown
  list              List ideas
  search            Full-text search
  show              Show idea details
  stats             Statistics dashboard
  update            Update idea
  vote              Vote on idea

$ ./ccc protocols --help
Commands:
  analyze           Analyze workflow patterns (P6)
  check-duplicates  Check for duplicates (P4)
  classify          Classify content (P1)
  status            Show protocol status
  verify            Pre-modification verification (P3)
```

### Backward Compatibility

Garder les anciennes commandes pour rétro-compatibilité:

```bash
# V2 (old)
./ccc memory add "..." -t tags

# V3 (new, same command!)
./ccc memory add "..." -t tags

# V3 (direct, standalone)
python3 projects/memory-core/cli.py add "..." -t tags
```

---

## Communication Inter-Modules

### Event Bus Central

Utiliser `core/event_bus.py` existant (déjà implémenté):

```python
# core/event_bus.py (déjà existe)

class EventBus:
    """SQLite-based event bus for cross-module communication"""

    def emit(self, event_type: str, data: dict, source: str):
        """Emit event to bus"""
        # Insert into events table

    def poll(self, timeout: float = 1.0) -> List[Event]:
        """Poll for new events"""
        # Query unprocessed events

    def subscribe(self, event_pattern: str, handler: Callable):
        """Subscribe to event pattern"""
        # Register handler
```

### Event Routing

```python
# orchestrator/event_router.py

class EventRouter:
    """Routes events from Event Bus to interested modules"""

    def __init__(self, registry: ModuleRegistry):
        self.registry = registry
        self.subscriptions = {}
        self._build_subscriptions()

    def _build_subscriptions(self):
        """Build subscription map from module manifests"""
        for module in self.registry.list_modules():
            for event_pattern in module.events_listen:
                if event_pattern not in self.subscriptions:
                    self.subscriptions[event_pattern] = []
                self.subscriptions[event_pattern].append(module)

    def route(self, event: Event):
        """Route event to interested modules"""
        for pattern, modules in self.subscriptions.items():
            if self._matches(event.type, pattern):
                for module in modules:
                    self._dispatch(module, event)

    def _matches(self, event_type: str, pattern: str) -> bool:
        """Check if event type matches pattern (supports wildcards)"""
        # idea.created matches "idea.*" and "*"
        import fnmatch
        return fnmatch.fnmatch(event_type, pattern)

    def _dispatch(self, module: Module, event: Event):
        """Dispatch event to module"""
        try:
            mod = ModuleLoader().load(module.name)
            if hasattr(mod, 'handle_event'):
                mod.handle_event(event)
        except Exception as e:
            logger.error(f"Error dispatching event to {module.name}: {e}")
```

### Exemple de Communication

**Scénario:** User adds idea → P1 classifies → P4 checks duplicates

```python
# 1. User executes command
./ccc ideas add "Add dark mode to UI" -p high

# 2. idea-capture emits event
from core.event_bus import EventBus
bus = EventBus()
bus.emit(
    event_type="idea.created",
    data={"id": 1, "title": "Add dark mode to UI", "priority": "high"},
    source="ideas"
)

# 3. Orchestrator.EventRouter routes event
# - protocol-engine listens to "idea.created"
# - Dispatches to protocol-engine

# 4. protocol-engine handles event
def handle_event(event: Event):
    if event.type == "idea.created":
        # P1: Classify
        classification = p1_classifier.classify(event.data['title'])

        # P4: Check duplicates
        duplicates = p4_anti_dup.check_duplicates(event.data['title'])

        # Emit results
        bus.emit("protocol.p1.classified", classification, "protocols")
        if duplicates:
            bus.emit("protocol.p4.duplicate_found", duplicates, "protocols")

# 5. idea-capture listens to classification results
# Updates idea with auto-classification
```

---

## Structure des Répertoires

### CCC v3 Complete Structure

```
ClaudeCodeChampion/
│
├── orchestrator/              # 🎯 NOUVEAU - Coordinateur central
│   ├── __init__.py
│   ├── core.py               # Main Orchestrator class
│   ├── module_loader.py      # Dynamic module loading
│   ├── event_router.py       # Event routing logic
│   ├── registry.py           # Module registry
│   ├── health_monitor.py     # Health checks & auto-restart
│   ├── config_manager.py     # Global config management
│   └── tests/
│       ├── test_orchestrator.py
│       ├── test_registry.py
│       └── test_event_router.py
│
├── projects/                  # Modules autonomes (architecture hybride)
│   │
│   ├── idea-capture/         # ✅ Déjà complet (architecture hybride)
│   │   ├── .ccc-module       # 🆕 Manifest à ajouter
│   │   ├── cli.py
│   │   ├── manager.py
│   │   └── ...
│   │
│   ├── memory-core/          # 🔄 Refactor mem0_bridge.py
│   │   ├── .ccc-module
│   │   ├── cli.py
│   │   ├── bridge.py         # Refactored mem0_bridge logic
│   │   ├── config.yaml
│   │   └── tests/
│   │
│   ├── cache-manager/        # 🔄 Refactor cache_manager.py
│   │   ├── .ccc-module
│   │   ├── cli.py
│   │   ├── manager.py
│   │   ├── config.yaml
│   │   └── tests/
│   │
│   ├── project-manager/      # 🔄 Refactor project_manager.py
│   │   ├── .ccc-module
│   │   ├── cli.py
│   │   ├── manager.py
│   │   ├── config.yaml
│   │   └── tests/
│   │
│   ├── protocol-engine/      # 🔄 Refactor core/protocols/
│   │   ├── .ccc-module
│   │   ├── cli.py
│   │   ├── p1_classifier.py
│   │   ├── p3_verification.py
│   │   ├── p4_anti_dup.py
│   │   ├── p5_documentation.py
│   │   ├── p6_adaptive.py
│   │   ├── config.yaml
│   │   └── tests/
│   │
│   └── organisator/          # ✅ Déjà autonome
│       ├── .ccc-module       # 🆕 Manifest à ajouter
│       └── ...
│
├── core/                      # 🔄 Réduit - Services partagés uniquement
│   ├── event_bus.py          # ✅ Déjà existe (SQLite event bus)
│   ├── config.py             # Global config utilities
│   ├── logger.py             # Shared logging
│   └── utils.py              # Shared utilities
│
├── .protocols/                # Configuration des protocoles
│   ├── global/               # Config CCC-wide
│   │   ├── p1_classification.yaml
│   │   ├── p4_anti_duplication.yaml
│   │   └── ...
│   └── projects/             # Per-project overrides (optional)
│       └── my-project/
│           └── protocols.yaml
│
├── .mem0/                     # Stockage SQLite
│   ├── ideas.db              # idea-capture database
│   ├── project_index.db      # PROJECT-INDEX
│   ├── events.db             # Event Bus
│   └── cache.db              # Cache
│
├── .claude/                   # Claude Code integration
│   ├── hooks/                # Git-style hooks
│   └── agents/               # Intelligent agents
│
├── ccc                        # 🔄 CLI wrapper orchestré (refactored)
├── docs/                      # Documentation
│   ├── CCC_V3_ARCHITECTURE.md  # Ce fichier!
│   └── ...
│
└── tests/                     # Tests globaux
    ├── integration/          # Cross-module tests
    └── orchestrator/         # Orchestrator tests
```

### Comparaison v2 vs v3

| Aspect | CCC v2 (Actuel) | CCC v3 (Orchestré) |
|--------|-----------------|---------------------|
| **Architecture** | Monolithique | Modulaire orchestrée |
| **Modules** | `core/` couplé | `projects/` autonomes |
| **Communication** | Import direct | Event Bus + Orchestrator |
| **CLI** | Monolithique `ccc` | Dynamic wrapper |
| **Ajout module** | Modifier `core/` | Créer `projects/module/` |
| **Tests** | Couplés | Isolés par module |
| **Déploiement** | Tout ou rien | Module par module |
| **Maintenance** | Difficile (couplage) | Facile (isolation) |

---

## Plan d'Implémentation

### Phase 0: Préparation (1 semaine)

**Objectif:** Setup infrastructure orchestrator

**Tâches:**
1. Créer `orchestrator/` package
2. Implémenter `ModuleRegistry` et manifests `.ccc-module`
3. Implémenter `ModuleLoader` (dynamic import)
4. Tests unitaires orchestrator

**Livrables:**
- `orchestrator/registry.py` (200 lignes)
- `orchestrator/module_loader.py` (150 lignes)
- `.ccc-module` spec documentation
- Tests (pytest)

**Validation:**
- Peut charger idea-capture dynamiquement
- Registry persiste modules
- Tests 100% pass

---

### Phase 1: Event Router (1 semaine)

**Objectif:** Routing automatique des events

**Tâches:**
1. Implémenter `EventRouter`
2. Intégrer avec `Event Bus` existant
3. Pattern matching pour events (wildcards)
4. Tests event routing

**Livrables:**
- `orchestrator/event_router.py` (250 lignes)
- Tests integration avec Event Bus
- Documentation event patterns

**Validation:**
- Events routés correctement
- Wildcard patterns fonctionnent
- Graceful degradation si module down

---

### Phase 2: CLI Wrapper Dynamique (1 semaine)

**Objectif:** `./ccc` génère commandes dynamiquement

**Tâches:**
1. Refactor `ccc` pour utiliser orchestrator
2. Dynamic command generation depuis manifests
3. Backward compatibility avec v2 commands
4. Tests CLI integration

**Livrables:**
- `ccc` refactored (300 lignes)
- Backward compatibility layer
- Tests CLI

**Validation:**
- `./ccc ideas add` fonctionne via orchestrator
- Anciennes commandes v2 fonctionnent encore
- Help dynamique généré correctement

---

### Phase 3: Refactor memory-core (2 semaines)

**Objectif:** `mem0_bridge.py` → `projects/memory-core/`

**Tâches:**
1. Créer structure `projects/memory-core/`
2. Extraire logic de `mem0_bridge.py` → `bridge.py`
3. Créer standalone CLI (`cli.py`)
4. Ajouter `.ccc-module` manifest
5. Event emission (memory.added, etc.)
6. Tests complets

**Livrables:**
- `projects/memory-core/` (1,500 lignes)
- Standalone CLI fonctionnel
- Tests (pytest, 100% coverage)

**Validation:**
- `python3 projects/memory-core/cli.py add "..."` fonctionne standalone
- `./ccc memory add "..."` fonctionne via orchestrator
- Events émis correctement

---

### Phase 4: Refactor cache-manager (1 semaine)

**Objectif:** `cache_manager.py` → `projects/cache-manager/`

**Tâches:**
1. Extraire logic → module autonome
2. CLI standalone
3. Event listeners (memory.added → invalidate)
4. Tests

**Livrables:**
- `projects/cache-manager/` (800 lignes)
- Integration avec orchestrator events

**Validation:**
- Standalone + orchestré fonctionnent
- Cache invalidation automatique via events

---

### Phase 5: Refactor project-manager (1 semaine)

**Objectif:** `project_manager.py` → `projects/project-manager/`

**Tâches:**
1. Extraire logic → module autonome
2. CLI standalone
3. Events (project.created, etc.)
4. Tests

**Livrables:**
- `projects/project-manager/` (1,000 lignes)

---

### Phase 6: Refactor protocol-engine (2 semaines)

**Objectif:** `core/protocols/` → `projects/protocol-engine/`

**Tâches:**
1. Extraire tous les protocoles (P1-P6)
2. CLI standalone pour chaque protocole
3. Event listeners pour déclencher protocoles
4. Tests complets

**Livrables:**
- `projects/protocol-engine/` (2,000 lignes)
- P1-P6 intégrés avec events

---

### Phase 7: Health Monitor (1 semaine)

**Objectif:** Surveillance et auto-restart modules

**Tâches:**
1. Implémenter `HealthMonitor`
2. Periodic checks
3. Auto-restart sur failure
4. Notifications user

**Livrables:**
- `orchestrator/health_monitor.py` (300 lignes)

---

### Phase 8: Documentation & Polish (1 semaine)

**Objectif:** Docs complètes et polissage

**Tâches:**
1. Documentation complète chaque module
2. Migration guide v2 → v3
3. Tutorials
4. Video demos

**Livrables:**
- `docs/migration_guide.md`
- `docs/tutorials/`
- README updates

---

### Timeline Total

| Phase | Durée | Livrables |
|-------|-------|-----------|
| **Phase 0:** Orchestrator infrastructure | 1 semaine | Registry, ModuleLoader |
| **Phase 1:** Event Router | 1 semaine | Event routing |
| **Phase 2:** CLI dynamique | 1 semaine | CLI wrapper |
| **Phase 3:** memory-core | 2 semaines | Module autonome |
| **Phase 4:** cache-manager | 1 semaine | Module autonome |
| **Phase 5:** project-manager | 1 semaine | Module autonome |
| **Phase 6:** protocol-engine | 2 semaines | Module autonome |
| **Phase 7:** Health Monitor | 1 semaine | Monitoring |
| **Phase 8:** Docs & Polish | 1 semaine | Documentation |

**Total:** 11 semaines (~3 mois)

---

## Migration CCC v2 → v3

### Stratégie de Migration

**Approche:** Migration incrémentale avec backward compatibility

**Principe:** V2 et V3 coexistent pendant transition

```
ClaudeCodeChampion/
├── core/              # V2 - Garde temporairement
│   ├── mem0_bridge.py     # V2 (deprecated)
│   └── cache_manager.py   # V2 (deprecated)
│
├── projects/          # V3 - Nouveaux modules
│   ├── memory-core/       # V3 (nouveau)
│   └── cache-manager/     # V3 (nouveau)
│
└── ccc                # Wrapper intelligent
                       # Détecte si module V3 disponible
                       # Sinon fallback sur V2
```

### Étapes de Migration

#### 1. Activation Graduelle

```bash
# User peut choisir V2 ou V3
export CCC_VERSION=v2  # Force V2 (default)
export CCC_VERSION=v3  # Enable V3 orchestrator

./ccc memory add "..."
# V2: Appelle core/mem0_bridge.py directement
# V3: Passe par orchestrator → projects/memory-core/
```

#### 2. Migration Module par Module

```bash
# Migrer un module à la fois
./ccc migrate module memory-core
# 1. Backup V2 code
# 2. Active V3 module
# 3. Migrate data if needed
# 4. Test V3 module
# 5. Rollback available si problème
```

#### 3. Tests de Compatibilité

```bash
# Tests V2/V3 side-by-side
pytest tests/compatibility/
# - Test same command V2 vs V3
# - Verify same output
# - Performance comparison
```

#### 4. Migration Complète

```bash
# Quand tous modules migrés
./ccc migrate complete
# 1. Archive V2 code (core/v2_backup/)
# 2. Set V3 as default
# 3. Remove V2 imports
# 4. Update documentation
```

### Backward Compatibility

**Garantie:** Commandes V2 fonctionnent en V3

```bash
# V2 command (2024)
./ccc memory add "My memory" -t tag1,tag2

# V3 (2025) - SAME command, different implementation
./ccc memory add "My memory" -t tag1,tag2
# Internally: orchestrator → projects/memory-core/cli.py
```

---

## Avantages CCC v3

### Pour les Développeurs

**1. Isolation & Testabilité**
- Chaque module testé indépendamment
- Pas de side effects entre modules
- Mocking facile (Event Bus)

**2. Développement Parallèle**
- Équipes peuvent travailler sur modules séparés
- Pas de merge conflicts dans `core/`
- CI/CD par module

**3. Debugging Simplifié**
- Erreurs isolées par module
- Logs structurés par module
- Stack traces plus claires

### Pour les Utilisateurs

**1. Stabilité**
- Bug dans un module n'affecte pas les autres
- Graceful degradation automatique
- Rollback facile si problème

**2. Performance**
- Lazy loading (charge seulement modules utilisés)
- Pas de bloat (pas besoin de tout charger)
- Cache optimization par module

**3. Personnalisation**
- Désactiver modules non utilisés
- Custom modules facilement ajoutés
- Per-module configuration

### Pour le Projet

**1. Maintenabilité**
- Code organisé clairement
- Responsabilités bien définies
- Refactoring localisé

**2. Évolutivité**
- Facile d'ajouter nouveaux modules
- Pattern clair pour extensions
- Plugin architecture possible

**3. Documentation**
- Docs par module (plus clair)
- Examples standalone par module
- Tutorials modulaires

---

## Exemples d'Usage

### Exemple 1: Workflow Complet

```bash
# 1. User capture une idée
./ccc ideas add "Implement OAuth login" -p high -d "Add Google/GitHub OAuth"

# Orchestrator workflow:
# → idea-capture creates idea #42
# → Event: idea.created emitted
# → protocol-engine receives event
#   → P1: Classifies (type=feature, complexity=medium)
#   → P4: Checks duplicates (found 1 similar)
# → idea-capture receives P1 results
#   → Updates idea #42 with classification
# → User sees output:
✅ Idea #42 created
🏷️  Auto-classified: type=feature, complexity=medium
⚠️  1 similar idea found: #38 "Add social login"
```

### Exemple 2: Cross-Module Communication

```bash
# User updates memory
./ccc memory add "OAuth requires HTTPS in production" -t security,oauth

# Orchestrator workflow:
# → memory-core adds memory #123
# → Event: memory.added emitted
# → cache-manager receives event
#   → Invalidates caches related to "oauth"
# → idea-capture receives event
#   → Searches ideas tagged "oauth"
#   → Links idea #42 to memory #123
# → User sees:
✅ Memory #123 added
🔗 Linked to idea #42 (OAuth login)
```

### Exemple 3: Module Health Check

```bash
# Automatic health monitoring
./ccc status

Orchestrator Status:
✅ Orchestrator: Running
✅ Event Bus: Connected

Module Health:
✅ ideas         - Healthy (last check: 2s ago)
✅ memory-core   - Healthy (last check: 5s ago)
✅ cache-manager - Healthy (last check: 3s ago)
⚠️  protocols    - Degraded (P6 analyzer slow)
❌ organisator   - Down (restarting...)

# Auto-restart triggered for organisator
```

---

## Risques & Mitigation

### Risques Identifiés

**1. Complexité Accrue**
- **Risque:** Orchestrator ajoute couche de complexité
- **Mitigation:**
  - Documentation exhaustive
  - Logging détaillé pour debugging
  - Fallback sur mode standalone si orchestrator fail

**2. Performance Overhead**
- **Risque:** Event routing ajoute latence
- **Mitigation:**
  - Event Bus SQLite optimisé (indexes)
  - Async event processing
  - Benchmarks réguliers

**3. Migration Complexe**
- **Risque:** Migration v2→v3 difficile pour users
- **Mitigation:**
  - Backward compatibility garantie
  - Migration automatisée (`./ccc migrate`)
  - Rollback facile si problème

**4. Breaking Changes**
- **Risque:** API changes cassent workflows existants
- **Mitigation:**
  - V2 API preserved dans V3
  - Deprecation warnings (pas suppression brutale)
  - Migration guide détaillé

---

## Success Criteria

### Critères de Succès Phase 0-2

- [ ] Orchestrator peut charger modules dynamiquement
- [ ] Events routés correctement entre modules
- [ ] CLI génère commandes dynamiquement
- [ ] Tests 100% pass
- [ ] Documentation complète

### Critères de Succès Phase 3-6

- [ ] Tous modules refactored (memory, cache, projects, protocols)
- [ ] Chaque module fonctionne standalone
- [ ] Chaque module s'intègre via orchestrator
- [ ] Backward compatibility V2 commands
- [ ] Tests integration 100% pass

### Critères de Succès Phase 7-8

- [ ] Health monitoring fonctionne
- [ ] Auto-restart sur module failure
- [ ] Documentation complète (migration guide, tutorials)
- [ ] Performance benchmarks (pas de régression)
- [ ] User acceptance testing

---

## Conclusion

**CCC v3 = Transformation architecturale majeure**

**De:** Monolithe couplé
**À:** Plateforme modulaire orchestrée

**Bénéfices:**
- 🎯 Orchestrator central coordonne tout
- 🧩 Modules autonomes (hybrid architecture)
- 🔌 Event-driven communication
- 🛠️ CLI unifié et dynamique
- 🚀 Extensibilité maximale
- 📈 Maintenabilité long-terme

**Inspiration:** Architecture hybride d'**idea-capture** (standalone + intégré)

**Timeline:** 11 semaines (3 mois)

**Next Step:** Phase 0 - Implémenter Orchestrator infrastructure

---

**Document créé:** 2025-11-14
**Auteur:** Claude (inspiré par discussion planning idea-capture)
**Status:** Design Document (Prêt pour implémentation)
**Version:** 1.0.0
