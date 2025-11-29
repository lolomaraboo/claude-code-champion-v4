# ClaudeCodeChampion - Vue d'Ensemble des Projets

**Documentation complète de l'écosystème ClaudeCodeChampion**

Date: 2025-11-13
Version: 3.3.0
Auteur: ClaudeCodeChampion Team

---

## 📋 Table des Matières

1. [Architecture Globale](#architecture-globale)
2. [Projets](#projets)
3. [Architecture des Mémoires](#architecture-des-mémoires)
4. [Fichiers Principaux](#fichiers-principaux)
5. [Documentation](#documentation)
6. [Workflow](#workflow)

---

## 🏗️ Architecture Globale

```
ClaudeCodeChampion/
├── Core System (mem0_bridge, cache, validation)
├── Projects (multi-project isolation)
│   ├── ClaudeCodeChampion (meta/principal)
│   ├── memory_guard (vérification)
│   ├── organisator (analyse code)
│   ├── notification_system (notifications vocales)
│   └── TestProject (tests)
└── Documentation & Tools
```

### Principe de Base

**Multi-Project avec Isolation**

Chaque projet a :
- ✅ Ses propres mémoires (isolées)
- ✅ Son propre dossier dans `.mem0/projects/{project}/`
- ✅ Ses propres tags
- ✅ Ses propres backups

**ClaudeCodeChampion = Meta-Projet**

- Contient les mémoires **résumé** des autres projets
- Documente l'architecture globale
- Stocke les décisions cross-project
- Suit les phases de développement (Phase 1, 2, etc.)

---

## 📦 Projets

### 1. ClaudeCodeChampion (Principal)

**Type:** Meta-projet
**Mémoires:** ~100+ (estimation avec les nouvelles)
**Tags principaux:** `phase-1`, `phase-2`, `architecture`, `milestone`

**Rôle:**
- Mémoires de haut niveau sur l'architecture globale
- Résumés des phases de développement
- Décisions architecturales cross-project
- Intégration Notion (Phase 1)
- Optimisations performance (Phase 2)

**Contenu typique:**
- Phase 1: Notion Integration (3 mémoires)
- Phase 1.5: Interactive Sync (1 mémoire)
- Phase 2: Performance Optimizations (6 mémoires)
- Architecture decisions
- Session summaries

**Tags structure:**
```
.mem0/projects/ClaudeCodeChampion/
├── tags.json (647 lignes)
├── backups/ (12 backups)
├── sync_metadata.json
└── sync_metrics.json
```

---

### 2. memory_guard

**Type:** Projet séparé (système de vérification)
**Mémoires:** 5
**Tags principaux:** `memory-guard`, `phase-1`, `phase-2`, `phase-3`, `phase-4`

**Rôle:**
- Système de vérification d'attribution des mémoires
- Détecte automatiquement le projet correct
- Validation et suggestions

**Architecture (4 Phases):**
- **Phase 1:** WorkContextAnalyzer (git, files, keywords)
- **Phase 2:** RuleEngine + PatternMatcher (YAML rules)
- **Phase 3:** MemoryGuardian (3 modes de vérification)
- **Phase 4:** CLI + ConfigManager + Logger + Hooks

**Fichiers:**
- `memory_guard/` (module Python complet)
- Tests dans `test_memory_guard_phase*.py`
- Version: 0.4.0

**Tags structure:**
```
.mem0/projects/memory_guard/
├── tags.json (vide actuellement)
├── backups/ (1 backup - 42K)
└── config.json
```

---

### 3. organisator

**Type:** Projet séparé (outil d'analyse)
**Mémoires:** ~30
**Tags principaux:** `organisator`, `cli`, `analysis`, `health-score`

**Rôle:**
- Analyse intelligente de structure de code Python
- Calcul de health score (0-100)
- Détection d'issues (circular deps, orphans, etc.)
- Suggestions d'amélioration

**Architecture:**
- CLI avec Rich (beautiful output)
- AST parser pour Python
- Dependency graph (networkx)
- Health score calculator
- MCP integration (Phase 4)

**Composants:**
```
organisator/
├── core/ (analyzer, parsers, graph, metrics, patterns, engine)
├── cli/ (commands.py)
├── mcp_server/ (server.py)
├── automation/ (migration)
├── tests/ (fixtures)
└── docs/ (ARCHITECTURE.md, MCP_INTEGRATION.md)
```

**Version:** 0.4.0
**LOC:** ~3,800 lignes sur 52 fichiers

**Tags structure:**
```
.mem0/projects/organisator/
├── tags.json (238 lignes)
└── backups/ (1 backup - 55K)
```

---

### 4. TestProject

**Type:** Projet de test
**Mémoires:** 0
**Tags principaux:** aucun

**Rôle:**
- Projet pour tester le système multi-project
- Sandbox pour expérimentations

**Tags structure:**
```
.mem0/projects/TestProject/
└── tags.json (vide)
```

---

### 5. notification_system

**Type:** Projet lié (composant de ClaudeCodeChampion)
**Mémoires:** ~5
**Tags principaux:** `notification_system`, `vocal`, `tts`, `init`

**Rôle:**
- Système de notifications vocales pour interactions Claude Code
- Alerte l'utilisateur quand une question est posée
- Support TTS macOS avec voix françaises

**Architecture:**
- Voix par défaut: Thomas (FR)
- Modes: TEST (bip) et PRODUCTION (vocal)
- Configuration flexible (voix, vitesse, activation)
- CLI pour configuration facile

**Fichiers:**
```
notification_system/
├── __init__.py (169 bytes)
├── notifier.py (3.8K) - Classe Notifier principale
├── cli.py (2.9K) - Interface CLI
└── README.md (4.2K) - Documentation complète
```

**Fonctionnalités:**
- Notification vocale avec texte personnalisé
- Changement de voix (9 voix françaises disponibles)
- Réglage vitesse de lecture (mots/minute)
- Activation/désactivation dynamique
- Mode test pour développement

**Version:** 0.1.0
**Créé:** 2025-11-13

**Tags structure:**
```
.mem0/projects/notification_system/
├── tags.json
├── backups/
└── config.json (configuration TTS)
```

---

## 🧠 Architecture des Mémoires

### Principe d'Isolation

**Règle d'Or:**
> Chaque projet stocke SEULEMENT ses propres mémoires techniques.
> ClaudeCodeChampion stocke les résumés et décisions cross-project.

### Exemples

#### ❌ INCORRECT
```
memory_guard project:
- Memory about "Phase 2 performance optimizations"  ← Non! Ça va dans ClaudeCodeChampion
```

#### ✅ CORRECT
```
memory_guard project:
- Memory about "Phase 3 MemoryGuardian implementation"  ← memory_guard specific

ClaudeCodeChampion project:
- Memory about "Phase 2 performance: 264x faster"  ← Global architecture
- Memory about "memory_guard Phase 3 complete"  ← Summary/pointer
```

### Types de Mémoires par Projet

#### ClaudeCodeChampion
- `[decision]` Décisions architecturales globales
- `[context]` État du système global
- `[pattern]` Patterns cross-project
- `[milestone]` Résumés de phases

**Exemples:**
- "Phase 2 Complete - 264.8x Performance Improvement"
- "Notion Integration Architecture"
- "Multi-project Mem0 structure adopted"

#### memory_guard
- `[decision]` Décisions d'architecture du système
- `[context]` Implémentation des phases
- `[pattern]` Patterns de vérification

**Exemples:**
- "Phase 4 CLI + hooks complete"
- "WorkContextAnalyzer implementation"
- "RuleEngine with YAML rules"

#### organisator
- `[decision]` Décisions de design
- `[context]` Implémentation des features
- `[pattern]` Patterns d'analyse

**Exemples:**
- "Health score calculation (0-100)"
- "MCP integration complete"
- "AST parser for Python"

---

## 📁 Fichiers Principaux

### Core System

| Fichier | Taille | Description |
|---------|--------|-------------|
| `mem0_bridge.py` | 109K | Bridge principal vers Mem0 API |
| `cache_manager.py` | 13K | LRU cache (Phase 2) |
| `validate_project.py` | 6.0K | Validation du projet actif |
| `benchmark_performance.py` | 9.1K | Suite de benchmarks |
| `notion_integration.py` | 18K | Intégration Notion (Phase 1) |

### Modules Séparés

| Module | LOC | Description |
|--------|-----|-------------|
| `memory_guard/` | ~2,200 | Système de vérification |
| `organisator/` | ~3,800 | Outil d'analyse de code |

### Hooks & Scripts

| Fichier | Description |
|---------|-------------|
| `.claude/hooks/SessionStart.sh` | Validation au démarrage |
| `.claude/hooks/session-start.sh` | Hook original |
| `.claude/hooks/session-end.sh` | Hook de fin |

---

## 📚 Documentation

### Documentation Générale

| Fichier | Taille | Contenu |
|---------|--------|---------|
| `README.md` | 25K | Documentation principale |
| `CHANGELOG.md` | 26K | Historique détaillé |

### Docs Spécialisées

| Fichier | Taille | Sujet |
|---------|--------|-------|
| `docs/PROJECT_OVERVIEW.md` | (ce fichier) | Vue d'ensemble |
| `docs/PROJECT_VALIDATION.md` | 6.2K | Système de validation |
| `docs/NOTION_INTEGRATION_README.md` | 7.7K | Guide Notion |
| `docs/NOTION_INTEGRATION_SETUP.md` | 12K | Setup Notion |
| `docs/PHASE2_INTERACTIVE_SYNC_PROMPT.md` | 20K | Sync interactif |
| `docs/phase4_cli_hooks.md` | 16K | CLI hooks |

### Docs Organisator

| Fichier | Description |
|---------|-------------|
| `organisator/docs/ARCHITECTURE.md` | Architecture complète |
| `organisator/docs/MCP_INTEGRATION.md` | Intégration MCP |
| `organisator/README.md` | Guide utilisateur |
| `organisator/CHANGELOG.md` | Versions |

---

## 🔄 Workflow

### Démarrage d'une Session

1. **Hook automatique** `.claude/hooks/SessionStart.sh`
   - Vérifie symlink `~/.mem0`
   - Vérifie machine enregistrée
   - **Valide projet actif** (auto-fix)
   - Affiche TODOs

2. **Validation manuelle** (optionnel)
   ```bash
   python3 validate_project.py
   ```

### Création de Mémoires

**Règle:** Toujours vérifier le projet actif avant de créer une mémoire

```bash
# Vérifier le projet actif
cat .mem0/active_project

# Créer une mémoire
python3 mem0_bridge.py add \
  --content "..." \
  --type decision \
  --tags "tag1,tag2" \
  --project ClaudeCodeChampion
```

### Workflow Multi-Project

```
1. Travailler sur organisator:
   → Créer mémoires dans project "organisator"
   → Tags: organisator, phase-X, feature, etc.

2. Documenter dans ClaudeCodeChampion:
   → Créer résumé/pointeur dans "ClaudeCodeChampion"
   → Tags: organisator, milestone, summary
   → Content: "Organisator Phase 4 complete: MCP integration done"
```

---

## 🎯 Résumé des États

### Projet Actif
```
ClaudeCodeChampion ✓
```

### Projets Enregistrés
```
✅ ClaudeCodeChampion (principal) - ~100+ mémoires
✅ memory_guard (système) - 5 mémoires
✅ organisator (outil) - ~30 mémoires
✅ notification_system (composant) - ~5 mémoires
✅ TestProject (test) - 0 mémoires
```

### Validation
```
✅ Hook SessionStart.sh actif
✅ validate_project.py fonctionnel
✅ Auto-correction activée
```

### Documentation
```
✅ README.md complet (25K)
✅ CHANGELOG.md détaillé (26K)
✅ 6 docs spécialisées dans /docs
✅ PROJECT_OVERVIEW.md (ce fichier)
```

---

## 🚀 Démarrer un Nouveau Projet

### Checklist

- [ ] Définir le nom et la description du projet
- [ ] Créer l'entrée dans `.mem0/projects.json`
- [ ] Créer le dossier `.mem0/projects/{nouveau_projet}/`
- [ ] Initialiser `tags.json`, `backups/`
- [ ] Documenter dans ce fichier (PROJECT_OVERVIEW.md)
- [ ] Créer une mémoire résumé dans ClaudeCodeChampion
- [ ] Valider avec `python3 validate_project.py`

### Template Nouveau Projet

Voir section suivante pour le guide détaillé...

---

**Dernière mise à jour:** 2025-11-13
**Maintenu par:** ClaudeCodeChampion Team
