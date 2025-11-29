# INVENTORY - Version 1 System

**Date:** 2025-11-13
**V1 Path:** `/Users/marabook_m1/Documents/APP_HOME/V1`
**Purpose:** Complete inventory of V1 components for recovery and integration

---

## 📋 Table des Matières

1. [Vue d'Ensemble](#vue-densemble)
2. [Claude Code Extensions (.claude/)](#claude-code-extensions)
3. [Core System (core/)](#core-system)
4. [Projects (projects/)](#projects)
5. [Documentation](#documentation)
6. [Métriques](#métriques)

---

## 🌍 Vue d'Ensemble

### Structure Racine

```
V1/
├── .claude/              # Extensions et configuration Claude Code
├── core/                 # Système central (scripts, outils, MCP servers)
├── projects/             # 9 sous-projets
├── docs/                 # Documentation
├── sessions/             # Sessions enregistrées
├── temp/                 # Fichiers temporaires
├── node_modules/         # Dépendances Node.js
├── CLAUDE.md            # Documentation principale (24 KB)
├── README.md            # Guide utilisateur (21 KB)
├── TODO.md              # Liste des tâches (26 KB)
├── PROJECT-INDEX.md     # Index des projets (16 KB)
├── QUICKSTART.md        # Guide rapide (3.9 KB)
├── CHANGELOG.md         # Historique (17 KB)
├── package.json         # Configuration NPM
└── .windsurfrules       # Règles Windsurf (16 KB)
```

**Total estimé:** ~150-200 fichiers significatifs

---

## 🔧 Claude Code Extensions

### Chemin: `.claude/`

**Taille:** ~23 dossiers, configuration riche

### 1. Agents (`.claude/agents/`)

| Agent | Fichier | Description estimée |
|-------|---------|---------------------|
| Gemini Researcher | `gemini-researcher.md` | Recherche avec Gemini AI |
| Brutal Critic | `brutal-critic.md` | Critique code/architecture |
| Setup Assistant | `setup-assistant.md` | Assistant configuration |
| Session Manager | `session-manager.md` | Gestion sessions |
| Systems Checker | `systems-checker.md` | Vérification système |
| Perplexity Researcher | `perplexity-researcher.md` | Recherche avec Perplexity |

**État:** ✅ 6 agents documentés

### 2. Hooks (`.claude/hooks/`)

| Hook | Fichier | Description |
|------|---------|-------------|
| Pre-Session Start | `pre-session-start.sh` | Hook avant démarrage session |
| Pre-Session Close | `pre-session-close.sh` | Hook avant fermeture session |
| Install Git Hooks | `install-git-hooks.sh` | Installation hooks Git |

**État:** ✅ 3 hooks de session

### 3. Metrics (`.claude/metrics/`)

| Fichier | Description |
|---------|-------------|
| `agent-usage.json` | Métriques d'usage agents |
| `README.md` | Documentation métriques |
| `INTEGRATION-EXAMPLES.md` | Exemples d'intégration |

**État:** ✅ Système de métriques complet

### 4. Output Styles (`.claude/output-styles/`)

| Style | Fichier |
|-------|---------|
| Research Mode | `research-mode.md` |
| Project Manager | `project-manager.md` |
| General Assistant | `general-assistant.md` |

**État:** ✅ 3 styles de sortie

### 5. Configuration

| Fichier | Description |
|---------|-------------|
| `settings.json` | Configuration globale |
| `settings.local.json` | Configuration locale |
| `config/notification_states.json` | États de notifications |

**État:** ✅ Configuration complète

### 6. Autres Composants

- **projects/**: Gestion de projets Claude Code
- **todos/**: Système de gestion de TODOs (36 fichiers!)
- **session-env/**: Variables d'environnement de session
- **shell-snapshots/**: Snapshots de shell (10+ fichiers)
- **file-history/**: Historique des fichiers
- **debug/**: Outils de debug
- **history.jsonl**: Historique complet (150 KB)

---

## ⚙️ Core System

### Chemin: `core/`

### 1. Scripts (core/bin/)

| Script | Type | Description estimée |
|--------|------|---------------------|
| `weekly-productivity-report.sh` | Bash | Rapport productivité hebdomadaire |
| `classify-project.sh` | Bash | Classification de projets |
| `inspect-perplexity.js` | Node.js | Inspection Perplexity API |
| `sync-context.sh` | Bash | Synchronisation contexte |
| `setup-new-project.sh` | Bash | Setup nouveau projet |
| `comet.sh` | Bash | Système COMET principal |
| `comet-setup.js` | Node.js | Configuration COMET |
| `comet-setup-auto.js` | Node.js | Configuration automatique |
| `test-comet-automation.js` | Node.js | Tests automation COMET |
| `comet-ai.js` | Node.js | Intelligence COMET |
| `setup-github-projects.sh` | Bash | Setup projets GitHub |
| `log-agent-usage.sh` | Bash | Log usage agents |
| `perplexity.sh` | Bash | Interface Perplexity |

**Total:** ~16 scripts
**État:** ⚠️ À tester individuellement

### 2. MCP Servers (core/mcp-servers/)

| Server | Chemin | Type |
|--------|--------|------|
| Notion MCP | `notion/server.py` | Python |

**État:** ✅ Serveur Notion MCP (similaire au nôtre?)

### 3. Configuration (core/config/)

- Configuration centrale du système
- **État:** 📦 À inventorier

### 4. Documentation (core/docs/)

| Document |
|----------|
| `installed-software-inventory.md` |
| `templates-guide.md` |

**État:** ✅ 2 docs de référence

### 5. Tests (core/tests/)

- `run-tests.sh` - Script de tests
- `README.md` - Documentation tests

**État:** ✅ Framework de tests présent

---

## 📦 Projects

### Chemin: `projects/`

**Total:** 9 sous-projets

### 1. claude-code-agents

**Contenu:**
- `agents/` - Définitions d'agents
- `hooks/` - Hooks personnalisés
- `output-styles/` - Styles de sortie
- `README.md`, `CLAUDE.md`
- `SESSION_CONTEXT.md`
- `sync.sh` - Script de synchronisation

**État:** ✅ Projet d'agents complet
**Priorité:** 🔥 HAUTE - similaire à notre architecture

### 2. claude-code-monitor

**Contenu:**
- `src/` - Code source Python
- `doc/` - Documentation
- `pyproject.toml` - Configuration Python moderne
- `install-ccm.sh` - Script d'installation
- `venv/` - Environnement virtuel
- Documentation complète: CHANGELOG, CONTRIBUTING, DEVELOPMENT, TROUBLESHOOTING, VERSION_MANAGEMENT, INSTALL-STUDIO

**État:** ✅ Package Python complet et professionnel
**Priorité:** 🔥 TRÈS HAUTE - outil de monitoring

### 3. claude-code-notion-mcp

**Description:** Intégration Notion MCP
**État:** ✅ Projet MCP Notion
**Priorité:** 🔥 HAUTE - on a déjà un système Notion, comparaison nécessaire

### 4. todo-manager

**Contenu:**
- `bin/` - Scripts binaires
- `todo/` - Gestion TODOs
- `load-todos.sh` - Chargement TODOs
- `sync-session.sh` - Sync session
- `sync-to-todowrite.sh` - Sync vers TodoWrite
- `README.md`, `CLAUDE.md`

**État:** ✅ Système de gestion de TODOs
**Priorité:** 🔶 MOYENNE - on a TodoWrite

### 5. n8n-agents

**Description:** Agents n8n
**État:** 📦 À explorer
**Priorité:** 🔶 MOYENNE

### 6. n8n-deployment

**Description:** Déploiement n8n
**État:** 📦 À explorer
**Priorité:** 🔷 BASSE - spécifique infrastructure

### 7. vps-infrastructure

**Description:** Infrastructure VPS
**État:** 📦 À explorer
**Priorité:** 🔷 BASSE - infrastructure

### 8. ssh-setup

**Description:** Configuration SSH
**État:** 📦 À explorer
**Priorité:** 🔷 BASSE - setup

### 9. zoul

**Description:** Projet inconnu
**État:** ❓ À explorer
**Priorité:** ❓ INCONNUE

### Projets Backup

- `claude-code-agents.backup`
- `claude-code-monitor.backup`

**État:** 📦 Sauvegardes à ignorer (probablement)

---

## 📚 Documentation

### Documentation Racine

| Fichier | Taille | Description |
|---------|--------|-------------|
| `CLAUDE.md` | 24 KB | Documentation principale pour Claude |
| `README.md` | 21 KB | Guide utilisateur général |
| `TODO.md` | 26 KB | Liste complète des tâches |
| `PROJECT-INDEX.md` | 16 KB | Index de tous les projets |
| `QUICKSTART.md` | 3.9 KB | Guide de démarrage rapide |
| `CHANGELOG.md` | 17 KB | Historique des modifications |

**État:** ✅ Documentation très complète
**Priorité:** 🔥 HAUTE - référence importante

### Documentation Claude Code

| Fichier | Localisation |
|---------|--------------|
| `README.md` | `.claude/README.md` |
| `QUICK-START.md` | `.claude/QUICK-START.md` |
| `SYNC-GUIDE.md` | `.claude/SYNC-GUIDE.md` |

**État:** ✅ Guides spécifiques Claude Code

---

## 📊 Métriques

### Fichiers de Session

| Type | Localisation | Quantité |
|------|--------------|----------|
| Sessions | `sessions/` | Multiple |
| Temp sessions | `temp/` | Multiple |
| Claude sessions | `.claude/sessions/` | 1+ |
| Shell snapshots | `.claude/shell-snapshots/` | 10+ |

### Configuration

- `package.json` + `package-lock.json` - Dépendances Node.js
- `.windsurfrules` - Configuration Windsurf (16 KB)
- `.gitignore`, `.gitmodules` - Configuration Git

---

## 🎯 Résumé Priorités

### 🔥 PRIORITÉ TRÈS HAUTE

1. **claude-code-monitor** - Outil de monitoring Python complet
2. **claude-code-agents** - Système d'agents (architecture similaire)
3. **Documentation racine** - CLAUDE.md, README.md, TODO.md, PROJECT-INDEX.md

### 🔥 PRIORITÉ HAUTE

4. **claude-code-notion-mcp** - Comparer avec notre intégration
5. **Agents (.claude/agents/)** - 6 agents spécialisés
6. **Hooks (.claude/hooks/)** - Hooks de session
7. **Core scripts (core/bin/)** - Outils COMET, Perplexity, etc.

### 🔶 PRIORITÉ MOYENNE

8. **todo-manager** - Comparer avec TodoWrite
9. **Metrics system** - Système de métriques
10. **Output styles** - Styles de sortie
11. **MCP Server Notion** - core/mcp-servers/notion/

### 🔷 PRIORITÉ BASSE

12. **n8n-agents, n8n-deployment**
13. **vps-infrastructure, ssh-setup**
14. **Configuration files** - Settings divers
15. **zoul** - Projet inconnu

### ❌ À IGNORER

- `node_modules/`
- `temp/` (la plupart)
- Fichiers `.DS_Store`
- Backups (`.backup` folders)

---

## 📝 Notes pour Phase 2

**Questions à résoudre en Phase 2:**

1. **claude-code-monitor** vs nos outils actuels ?
2. **Agents V1** vs notre architecture ?
3. **COMET system** - C'est quoi exactement ? Utile ?
4. **Notion MCP V1** vs **Notion Integration V2** - Différences ?
5. **todo-manager** vs **TodoWrite** - Fusionner ?
6. **Hooks** - Lesquels sont encore pertinents ?
7. **Perplexity/Gemini integrations** - Garder ?

**Actions recommandées:**

- Lire `CLAUDE.md` et `PROJECT-INDEX.md` pour contexte global
- Explorer `claude-code-monitor/` en détail (pyproject.toml, src/)
- Comparer les agents V1 avec memory_guard/organisator
- Tester les scripts core/bin/ individuellement

---

**Dernière mise à jour:** 2025-11-13
**Créé par:** RecupVersionAnterieure Project
**Statut:** Phase 1 Complete - Inventaire terminé
