# ARCHITECTURE CLEANUP PLAN

**Date:** 2025-11-13
**Issue:** Structures .claude/ et .mem0/ créées au mauvais niveau (windsurf-project/ au lieu de ClaudeCodeChampion/)
**Impact:** Confusion, doublons, risque d'utiliser mauvaises config

---

## 🔍 Problème Identifié

Lors de la création des agents (session-manager, brutal-critic) et du projet RecupVersionAnterieure, certains dossiers ont été créés au niveau `windsurf-project/` au lieu de `windsurf-project/ClaudeCodeChampion/`.

### Structure Actuelle (Problématique)

```
/Users/marabook_m1/Documents/APP_HOME/
├── .claude/                                    (V1 - APP_HOME)
├── CascadeProjects/
│   └── windsurf-project/                       ← Working directory actuel
│       ├── .git/                               (Git repo principal)
│       │
│       ├── .claude/                            ← ❌ PROBLÈME
│       │   └── settings.local.json             (49 lignes - VERSION ANCIENNE)
│       │
│       ├── .mem0/                              ← ❌ PROBLÈME
│       │   ├── projects.json                   ({} - VIDE!)
│       │   └── projects/
│       │       ├── ClaudeCodeChampion/         (vide)
│       │       └── RecupVersionAnterieure/     (vide)
│       │
│       ├── recup_version_anterieure/           ← ❌ PROBLÈME (vide)
│       │
│       └── ClaudeCodeChampion/                 ← ✅ BON ENDROIT
│           ├── .claude/                        ← ✅ BONNE CONFIG
│           │   ├── agents/
│           │   │   ├── session-manager.md      ✓
│           │   │   └── brutal-critic.md        ✓
│           │   ├── hooks/
│           │   │   ├── SessionStart.sh         ✓
│           │   │   └── SessionEnd.sh           ✓
│           │   └── settings.local.json         (58 lignes - VERSION ACTUELLE)
│           │
│           ├── .mem0/                          ← ✅ BONNES MÉMOIRES
│           │   ├── active_project              ✓
│           │   ├── projects.json               (1.2KB - 6 projets)
│           │   └── projects/
│           │       ├── ClaudeCodeChampion/     ✓
│           │       ├── TestProject/            ✓
│           │       ├── organisator/            ✓
│           │       ├── memory_guard/           ✓
│           │       ├── notification_system/    ✓
│           │       └── RecupVersionAnterieure/ ✓
│           │
│           ├── recup_version_anterieure/       ← ✅ BONS DOCS
│           │   ├── INVENTORY.md                ✓ (10.6KB)
│           │   ├── ARCHITECTURE_COMPARISON.md  ✓ (25KB)
│           │   ├── DATA_EXTRACTION.md          ✓ (17.5KB)
│           │   └── INTEGRATION_PLAN.md         ✓ (14KB)
│           │
│           └── mem0_bridge.py, etc.            ✓
│
└── V1/                                         (Version 1 archivée)

~/.mem0/                                        ← ⚠️  ANCIEN (non utilisé)
├── projects.json                               ({} - vide)
└── projects/
    └── marabook_m1/                            (ancienne installation?)
```

---

## ✅ Vérification Effectuée

### 1. Comparaison settings.local.json

| Localisation | Lignes | Contenu | Statut |
|--------------|--------|---------|--------|
| `windsurf-project/.claude/` | 49 lignes | VERSION ANCIENNE | ❌ Obsolète |
| `ClaudeCodeChampion/.claude/` | 58 lignes | VERSION ACTUELLE | ✅ À garder |

**Différences:**
- ClaudeCodeChampion version contient +9 autorisations Bash supplémentaires
- Autorisations ajoutées au fil des sessions (ssh, chmod, git restore, etc.)
- **Conclusion:** Garder ClaudeCodeChampion, supprimer windsurf-project

### 2. Comparaison projects.json

| Localisation | Contenu | Statut |
|--------------|---------|--------|
| `windsurf-project/.mem0/` | `{}` (vide) | ❌ Inutile |
| `ClaudeCodeChampion/.mem0/` | 6 projets complets | ✅ À garder |

**Conclusion:** windsurf-project/.mem0/ ne contient AUCUNE donnée réelle

### 3. Comparaison recup_version_anterieure/

| Localisation | Fichiers | Statut |
|--------------|----------|--------|
| `windsurf-project/` | 0 fichiers (dossier vide) | ❌ Inutile |
| `ClaudeCodeChampion/` | 4 documents .md (67KB total) | ✅ À garder |

**Conclusion:** windsurf-project/recup_version_anterieure/ est complètement vide

### 4. Vérification ~/.mem0

| Type | Contenu | Statut |
|------|---------|--------|
| Dossier réel (pas symlink) | projects.json vide, projects/marabook_m1/ | ⚠️ Ancien (non utilisé) |

**Conclusion:** ~/.mem0 semble être une ancienne installation, non liée à ClaudeCodeChampion

---

## 📋 Plan de Nettoyage (SAFE)

### Étape 1: Sauvegarder (par sécurité)

```bash
# Créer backup timestamped
cd /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project

mkdir -p .cleanup_backup_2025-11-13

# Backup .claude/
cp -r .claude/ .cleanup_backup_2025-11-13/claude_backup/

# Backup .mem0/
cp -r .mem0/ .cleanup_backup_2025-11-13/mem0_backup/

# Backup recup_version_anterieure/
cp -r recup_version_anterieure/ .cleanup_backup_2025-11-13/recup_backup/

echo "✅ Backup créé dans .cleanup_backup_2025-11-13/"
```

### Étape 2: Supprimer en toute sécurité

```bash
cd /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project

# Supprimer .claude/ (version obsolète)
rm -rf .claude/

# Supprimer .mem0/ (vide)
rm -rf .mem0/

# Supprimer recup_version_anterieure/ (vide)
rm -rf recup_version_anterieure/

echo "✅ Nettoyage terminé"
```

### Étape 3: Vérifier l'intégrité

```bash
# Vérifier que tout est intact dans ClaudeCodeChampion/
cd ClaudeCodeChampion

echo "=== Agents ==="
ls -lh .claude/agents/

echo "=== Hooks ==="
ls -lh .claude/hooks/

echo "=== Projets mem0 ==="
cat .mem0/projects.json | jq -r 'keys[]'

echo "=== Documents RecupVersionAnterieure ==="
ls -lh recup_version_anterieure/

echo "=== Projet actif ==="
cat .mem0/active_project
```

### Étape 4: Mettre à jour working directory (Optionnel)

Si Claude Code utilise `windsurf-project/` comme working directory:

**Option A:** Changer le working directory Claude Code
- Ouvrir `windsurf-project/ClaudeCodeChampion/` dans Claude Code
- Cela devient le nouveau working directory permanent

**Option B:** Garder windsurf-project comme WD
- S'assurer que tous les scripts utilisent chemins absolus vers ClaudeCodeChampion/
- Ex: `/Users/.../windsurf-project/ClaudeCodeChampion/mem0_bridge.py`

**Recommandation:** Option A (ClaudeCodeChampion comme WD)
- Plus propre
- Évite confusion
- Cohérent avec structure multi-projet

---

## 🎯 Résultat Final

Après nettoyage:

```
windsurf-project/
├── .git/                           ← Git repo principal
├── .cleanup_backup_2025-11-13/     ← Backup de sécurité
└── ClaudeCodeChampion/             ← Seul endroit avec .claude/ et .mem0/
    ├── .claude/                    ← UNIQUE .claude/
    │   ├── agents/
    │   ├── hooks/
    │   └── settings.local.json
    ├── .mem0/                      ← UNIQUE .mem0/
    │   ├── active_project
    │   ├── projects.json
    │   └── projects/
    ├── recup_version_anterieure/   ← UNIQUE dossier recup
    │   ├── INVENTORY.md
    │   ├── ARCHITECTURE_COMPARISON.md
    │   ├── DATA_EXTRACTION.md
    │   ├── INTEGRATION_PLAN.md
    │   └── ARCHITECTURE_CLEANUP_PLAN.md (ce fichier)
    └── mem0_bridge.py, etc.
```

**Avantages:**
- ✅ Plus de confusion sur quel .claude/ utiliser
- ✅ Plus de duplication .mem0/
- ✅ Structure claire et propre
- ✅ Tous les fichiers importants conservés
- ✅ Backup de sécurité créé

---

## ⚠️ Note sur ~/.mem0

`~/.mem0` est un ancien dossier (probablement d'une installation précédente). Il n'est PAS utilisé par ClaudeCodeChampion.

**Options:**
1. **Laisser tel quel** - ne cause pas de problème
2. **Supprimer** - si certain qu'inutilisé
3. **Renommer en ~/.mem0.old** - par sécurité

**Recommandation:** Renommer en ~/.mem0.old (sécurité maximale)
```bash
mv ~/.mem0 ~/.mem0.old
```

Le vrai mem0 de ClaudeCodeChampion est dans:
`/Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/.mem0/`

---

## 📝 Checklist d'Exécution

- [ ] **Étape 1:** Créer backup dans `.cleanup_backup_2025-11-13/`
- [ ] **Étape 2:** Supprimer windsurf-project/.claude/
- [ ] **Étape 3:** Supprimer windsurf-project/.mem0/
- [ ] **Étape 4:** Supprimer windsurf-project/recup_version_anterieure/
- [ ] **Étape 5:** Vérifier intégrité ClaudeCodeChampion/
- [ ] **Étape 6:** (Optionnel) Renommer ~/.mem0 en ~/.mem0.old
- [ ] **Étape 7:** (Optionnel) Changer working directory vers ClaudeCodeChampion/
- [ ] **Étape 8:** Tester: `python3 ClaudeCodeChampion/mem0_bridge.py list`
- [ ] **Étape 9:** Tester: `@session-manager --summary` (agent disponible?)
- [ ] **Étape 10:** Supprimer backup si tout OK (optionnel, après quelques jours)

---

## 🚀 Exécution

**Commande unique pour tout nettoyer:**

```bash
#!/bin/bash
cd /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project

# Backup
mkdir -p .cleanup_backup_2025-11-13
cp -r .claude/ .cleanup_backup_2025-11-13/claude_backup/ 2>/dev/null
cp -r .mem0/ .cleanup_backup_2025-11-13/mem0_backup/ 2>/dev/null
cp -r recup_version_anterieure/ .cleanup_backup_2025-11-13/recup_backup/ 2>/dev/null

# Cleanup
rm -rf .claude/ .mem0/ recup_version_anterieure/

# Verify
echo "✅ Nettoyage terminé"
echo ""
echo "Vérification ClaudeCodeChampion/.claude/:"
ls -lh ClaudeCodeChampion/.claude/agents/
echo ""
echo "Vérification ClaudeCodeChampion/.mem0/:"
cat ClaudeCodeChampion/.mem0/active_project
echo ""
echo "Vérification recup_version_anterieure/:"
ls -lh ClaudeCodeChampion/recup_version_anterieure/
```

---

**Status:** Plan vérifié, prêt à exécuter
**Risque:** Très faible (backup créé, seulement doublons/vides supprimés)
**Impact:** Positif (architecture propre et claire)
**Dernière mise à jour:** 2025-11-13
