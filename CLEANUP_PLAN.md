# Plan de Nettoyage - CCC v4.0

**Date:** 2025-11-23
**Problème:** 90 items dans le dossier racine (devrait être ~25)
**Objectif:** Structure propre avec seulement le nécessaire

---

## 📊 État Actuel vs Désiré

### Actuellement (90 items)
```
ClaudeCodeChampion/
├── core/                    # ❌ Legacy v3.x
├── organisator/             # ❌ Legacy v3.x
├── orchestrator/            # ❌ Legacy v3.x
├── memory_guard/            # ❌ Legacy v3.x
├── notification_system/     # ❌ Legacy v3.x
├── vps_api/                 # ❌ Legacy v3.x
├── projects/                # ❌ Legacy v3.x
├── scripts/                 # ❌ Legacy v3.x
├── docs/                    # ⚠️ 18 fichiers dedans
├── htmlcov/                 # ❌ Build artifact
├── session-summaries/       # ⚠️ À garder mais archiver
├── recup_version_anterieure/# ❌ Backup inutile
├── src/                     # ✅ V4.0 - GARDER
├── tests/                   # ✅ V4.0 - GARDER
├── debug_scripts/           # ✅ Investigation - GARDER
├── benchmarks/              # ✅ Utile - GARDER
├── migrations/              # ⚠️ Vide pour l'instant
├── 43 fichiers .md          # ❌ Trop éparpillés
├── 15 fichiers .py          # ❌ Scripts legacy
├── config.yaml              # ✅ GARDER
├── pyproject.toml           # ✅ GARDER
├── ccc (executable)         # ⚠️ À clarifier
└── ...
```

### Structure Cible (~25 items)
```
ClaudeCodeChampion/
├── src/                     # Code v4.0
├── tests/                   # Tests v4.0
├── docs/                    # Documentation consolidée
│   ├── architecture/
│   ├── phases/             # PHASE1,2,3,4 reports
│   └── guides/
├── archive/                 # Code v3.x archivé
│   ├── core/
│   ├── organisator/
│   ├── orchestrator/
│   └── ... (tout le legacy)
├── debug_scripts/           # Scripts investigation
├── benchmarks/              # Performance tests
├── .github/                 # CI/CD (futur)
├── config.yaml              # Config
├── pyproject.toml           # Package setup
├── README.md                # Doc principale
├── CHANGELOG.md             # Historique
├── LICENSE                  # License (si besoin)
└── .gitignore               # Git config
```

---

## 🎯 Actions de Nettoyage

### Phase 1: Archiver Legacy v3.x
```bash
mkdir -p archive/v3.x
mv core/ archive/v3.x/
mv organisator/ archive/v3.x/
mv orchestrator/ archive/v3.x/
mv memory_guard/ archive/v3.x/
mv notification_system/ archive/v3.x/
mv vps_api/ archive/v3.x/
mv projects/ archive/v3.x/
mv scripts/ archive/v3.x/
mv recup_version_anterieure/ archive/v3.x/

# Scripts Python legacy
mv *.py archive/v3.x/scripts/ 2>/dev/null || true
# SAUF: demo_v4.py (garder)
```

### Phase 2: Consolider Documentation
```bash
mkdir -p docs/{architecture,phases,guides,session-summaries}

# Reports de phases
mv PHASE*.md docs/phases/
mv REBUILD*.md docs/phases/
mv ARCHITECTURE*.md docs/architecture/
mv BRUTAL_CRITIC*.md docs/phases/

# Guides
mv *GUIDE*.md docs/guides/
mv MCP*.md docs/guides/
mv AUTO-TAGGING*.md docs/guides/

# Session summaries
mv session-summaries/* docs/session-summaries/
rmdir session-summaries/

# Garder à la racine (important):
# - README.md (doc principale)
# - CHANGELOG.md (historique)
# - CLEANUP_PLAN.md (ce fichier)
```

### Phase 3: Nettoyer Build Artifacts
```bash
# Coverage HTML (regénérable)
rm -rf htmlcov/

# Caches Python
rm -rf __pycache__/
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -delete

# Temp files
rm -rf .pytest_cache/
```

### Phase 4: Organiser Config
```bash
# Tout est déjà bien placé:
# - pyproject.toml (racine) ✅
# - config.yaml (racine) ✅
# - .gitignore (racine) ✅
```

### Phase 5: Clarifier Executable
```bash
# Le fichier 'ccc' à la racine:
# Option A: Le laisser pour dev rapide
# Option B: Le supprimer (utiliser python3 src/ccc/cli/main.py)
# Option C: Le déplacer dans scripts/ ou bin/

# DÉCISION: Garder à la racine pour instant
# C'est pratique pour ./ccc <command>
```

---

## 📁 Structure Finale Attendue

```
ClaudeCodeChampion/          # ~20-25 items
├── src/                     # Code v4.0 (3,914 lignes)
├── tests/                   # Tests (unit + integration)
├── docs/                    # Toute la doc consolidée
├── archive/                 # Legacy v3.x complet
├── debug_scripts/           # Scripts investigation
├── benchmarks/              # Performance
├── ccc                      # Executable
├── config.yaml              # Config
├── pyproject.toml           # Package
├── README.md                # Doc principale
├── CHANGELOG.md             # Historique
├── CLEANUP_PLAN.md          # Ce fichier
└── .gitignore               # Git

Total: ~12-15 items (vs 90 actuellement)
```

---

## 📊 Impact

### Avant Nettoyage
- 90 items racine (chaos)
- 43 markdown éparpillés
- Legacy + v4.0 mélangés
- Difficile de s'y retrouver

### Après Nettoyage
- ~15 items racine (clair)
- Docs dans docs/
- Legacy dans archive/
- Structure évidente

---

## ⚠️ Précautions

1. **NE PAS supprimer**, seulement déplacer
2. **Archiver** le legacy, ne pas jeter
3. **Tester** après le nettoyage
4. **Git commit** avant/après

---

## 🚀 Exécution

### Option A: Automatique
```bash
./cleanup_root.sh  # Script à créer
```

### Option B: Manuel
```bash
# Suivre les phases une par une
# Vérifier à chaque étape
```

### Option C: Demander confirmation
```bash
# L'utilisateur valide chaque phase
```

---

## ✅ Validation Post-Nettoyage

Vérifier:
- [ ] Tests passent toujours (pytest)
- [ ] CLI fonctionne (./ccc ou python3 src/ccc/cli/main.py)
- [ ] Documentation accessible
- [ ] Legacy archivé mais accessible
- [ ] Racine propre (~15 items)

---

## 💡 Recommandation

**Faire le nettoyage MAINTENANT** car:
1. Le v4.0 est complet et testé
2. Le legacy n'est plus utilisé
3. Structure propre = meilleure maintenabilité
4. Facilite onboarding nouveaux devs

**Mais avec prudence:**
- Archiver, ne pas supprimer
- Tester après chaque phase
- Git commit entre les phases

---

🔥 **Clean Root = Clean Mind** 🔥
