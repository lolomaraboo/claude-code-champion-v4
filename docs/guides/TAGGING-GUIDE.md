# 🏷️ Memory Tagging Guide

Guide complet pour utiliser le système de tagging avec les mémoires nouvelles ET existantes.

---

## 📋 Table des Matières

1. [Vue d'ensemble](#vue-densemble)
2. [Nouvelles mémoires](#nouvelles-mémoires)
3. [Mémoires existantes](#mémoires-existantes)
4. [Recherche et gestion](#recherche-et-gestion)
5. [Exemples pratiques](#exemples-pratiques)
6. [Bonnes pratiques](#bonnes-pratiques)

---

## Vue d'ensemble

Le système de tagging de ClaudeCodeChampion permet d'organiser vos mémoires avec des tags flexibles. **Les tags fonctionnent pour les nouvelles ET les anciennes mémoires !**

### Caractéristiques

✅ **Tags pour nouvelles mémoires** - Ajoutez des tags lors de la création
✅ **Tags pour anciennes mémoires** - Ajoutez des tags rétroactivement
✅ **Merge ou Replace** - Fusionnez avec les tags existants ou remplacez-les
✅ **Normalisation automatique** - Tags en minuscules, espaces nettoyés
✅ **Recherche AND/OR** - Recherche flexible avec logique booléenne
✅ **Statistiques** - Comptez l'usage de chaque tag

---

## Nouvelles Mémoires

### Ajouter une mémoire avec tags

```bash
# Tag unique
python3 mem0_bridge.py add -c "Fixed authentication bug" --tags bug

# Tags multiples
python3 mem0_bridge.py add -c "Critical security fix" --tags urgent,security,bug

# Tags avec espaces (automatiquement nettoyés)
python3 mem0_bridge.py add -c "API refactor" --tags "  API  , BREAKING  , v2  "
# Résultat: tags = ['api', 'breaking', 'v2']
```

### Avec les shell functions

```bash
# Si vous avez des alias configurés
ccca "Implemented feature X" --tags feature,v2
```

---

## Mémoires Existantes

### 🎯 Méthode 1 : Ajouter des tags (Merge)

Ajoute de nouveaux tags **sans supprimer** les tags existants :

```bash
# Ajouter un tag
python3 mem0_bridge.py add-tags --id <memory_id> --tags urgent

# Ajouter plusieurs tags
python3 mem0_bridge.py add-tags --id abc123 --tags urgent,security,bug

# Exemple complet
python3 mem0_bridge.py add-tags --id 550e8400-e29b-41d4-a716-446655440000 --tags urgent,wip
```

**Résultat** :
```
✅ Added 2 tags to memory
   Memory ID: 550e8400-e29b-41d4-a716-446655440000
   Tags added: urgent, wip
   Final tags: bug, urgent, wip  ← 'bug' était déjà là
```

### 🔄 Méthode 2 : Remplacer les tags

Remplace **tous** les tags existants par de nouveaux :

```bash
# Remplacer tous les tags
python3 mem0_bridge.py add-tags --id abc123 --tags done,archived --replace

# Avant: tags = ['urgent', 'wip', 'bug']
# Après:  tags = ['done', 'archived']
```

### ✏️ Méthode 3 : Update avec tags

Utilisez la commande `update` pour modifier le contenu ET/OU les tags :

```bash
# Mettre à jour le contenu ET ajouter des tags
python3 mem0_bridge.py update --id abc123 -c "New content" --tags v2,updated

# Mettre à jour UNIQUEMENT les tags (sans changer le contenu)
python3 mem0_bridge.py update --id abc123 --tags completed,done

# Mettre à jour le contenu sans toucher aux tags
python3 mem0_bridge.py update --id abc123 -c "Updated content"
```

---

## Recherche et Gestion

### Lister toutes les mémoires

```bash
# Voir toutes les mémoires avec leurs IDs
python3 mem0_bridge.py list -l 100

# Output inclut les IDs que vous pouvez utiliser
```

### Lister tous les tags

```bash
# Voir tous les tags avec statistiques
python3 mem0_bridge.py tags list

# Output:
# 🏷️  Tags for project 'MyProject'
#    Total: 8 tags in 45 memories
# ============================================================
#
# urgent               ( 12) ████████████████████████
# bug                  (  8) ████████████████
# feature              (  6) ████████████
# wip                  (  5) ██████████
# security             (  4) ████████
```

### Rechercher par tags

```bash
# Recherche simple
python3 mem0_bridge.py tags search --tags urgent

# Recherche AND (toutes les tags)
python3 mem0_bridge.py tags search --tags bug,urgent --match-all

# Recherche OR (au moins un tag)
python3 mem0_bridge.py tags search --tags bug,feature --match-any

# Limiter les résultats
python3 mem0_bridge.py tags search --tags urgent -l 5
```

---

## Exemples Pratiques

### Scénario 1 : Tagger toutes les vieilles décisions

```bash
# 1. Lister les mémoires pour trouver les IDs
python3 mem0_bridge.py list --json > memories.json

# 2. Pour chaque ancienne décision, ajouter le tag "legacy"
python3 mem0_bridge.py add-tags --id <id1> --tags legacy,old
python3 mem0_bridge.py add-tags --id <id2> --tags legacy,old
# ... répéter pour chaque ID
```

### Scénario 2 : Gérer les priorités

```bash
# Marquer une tâche comme urgente
python3 mem0_bridge.py add-tags --id task-123 --tags urgent,high-priority

# Une fois terminée, changer le statut
python3 mem0_bridge.py add-tags --id task-123 --tags done --replace

# Ou utiliser update pour garder certains tags
python3 mem0_bridge.py update --id task-123 --tags done,urgent
```

### Scénario 3 : Organiser par phase de projet

```bash
# Phase MVP
python3 mem0_bridge.py add -c "User auth implemented" --tags mvp,auth,done

# Phase V2
python3 mem0_bridge.py add -c "Advanced features" --tags v2,feature,wip

# Retrouver toutes les tâches MVP
python3 mem0_bridge.py tags search --tags mvp
```

### Scénario 4 : Tracking de bugs

```bash
# Nouveau bug découvert
python3 mem0_bridge.py add -c "Login fails on mobile" --tags bug,urgent,mobile

# Bug assigné
python3 mem0_bridge.py add-tags --id bug-456 --tags assigned,wip

# Bug résolu
python3 mem0_bridge.py add-tags --id bug-456 --tags fixed,tested --replace

# Voir tous les bugs ouverts
python3 mem0_bridge.py tags search --tags bug,wip --match-all
```

---

## Bonnes Pratiques

### 📏 Conventions de Nommage

```bash
# ✅ BON
--tags bug,urgent,auth

# ❌ ÉVITER
--tags "BUG!", "URGENT!!!", "Authentication Module"
```

### 🏷️ Catégories de Tags Recommandées

**Par Priorité**
```bash
urgent, high-priority, low-priority, backlog
```

**Par Statut**
```bash
todo, wip, in-progress, done, blocked, testing, deployed
```

**Par Domaine**
```bash
auth, api, ui, database, testing, docs, security
```

**Par Type**
```bash
bug, feature, refactor, hotfix, enhancement, performance
```

**Par Phase**
```bash
mvp, v1, v2, beta, production, deprecated, legacy
```

### 🎯 Stratégies d'Organisation

#### 1. **Time-Boxing avec Tags**

```bash
# Sprint actuel
python3 mem0_bridge.py add-tags --id task1 --tags sprint-42,wip

# Backlog
python3 mem0_bridge.py add-tags --id task2 --tags backlog,future
```

#### 2. **Équipes et Responsabilités**

```bash
# Par équipe
python3 mem0_bridge.py add-tags --id task3 --tags team-backend,urgent

# Par personne (si pertinent)
python3 mem0_bridge.py add-tags --id task4 --tags needs-review,@john
```

#### 3. **Documentation et Traçabilité**

```bash
# Lier aux issues/tickets
python3 mem0_bridge.py add -c "Fixed login bug" --tags bug,issue-1234,fixed

# Tracer les décisions
python3 mem0_bridge.py add -c "Using PostgreSQL" --tags decision,database,v1
```

### 🔍 Workflow de Recherche Efficace

```bash
# 1. Vue d'ensemble
python3 mem0_bridge.py tags list

# 2. Recherche large (OR)
python3 mem0_bridge.py tags search --tags bug,issue --match-any

# 3. Recherche précise (AND)
python3 mem0_bridge.py tags search --tags urgent,bug,security --match-all

# 4. Export pour analyse
python3 mem0_bridge.py tags list --json > tag-stats.json
python3 mem0_bridge.py tags search --tags urgent --json > urgent-tasks.json
```

---

## ⚡ Commandes Rapides

```bash
# Ajouter nouvelle mémoire avec tags
python3 mem0_bridge.py add -c "Content" --tags tag1,tag2

# Ajouter tags à mémoire existante (merge)
python3 mem0_bridge.py add-tags --id <memory_id> --tags newtag

# Remplacer tags existants
python3 mem0_bridge.py add-tags --id <memory_id> --tags newtag --replace

# Mettre à jour contenu ET tags
python3 mem0_bridge.py update --id <memory_id> -c "New content" --tags tag1

# Mettre à jour UNIQUEMENT tags
python3 mem0_bridge.py update --id <memory_id> --tags tag1,tag2

# Lister tous les tags
python3 mem0_bridge.py tags list

# Rechercher par tags (AND)
python3 mem0_bridge.py tags search --tags tag1,tag2 --match-all

# Rechercher par tags (OR)
python3 mem0_bridge.py tags search --tags tag1,tag2 --match-any
```

---

## 🧪 Tests

Le système de tagging est entièrement testé :

- ✅ **12 tests** pour nouvelles mémoires avec tags
- ✅ **7 tests** pour ajout de tags aux mémoires existantes
- ✅ **109 tests** au total
- ✅ **72% coverage**

```bash
# Tester le tagging
pytest tests/test_tagging_system.py -v
pytest tests/test_tagging_existing_memories.py -v

# Tous les tests
./test_all.sh
```

---

## 📚 Ressources

- **README.md** - Documentation principale avec section tagging
- **mem0_bridge.py** - Fonctions `add_tags_to_memory()`, `search_by_tags()`, `list_all_tags()`
- **tests/** - Exemples d'utilisation dans les tests

---

**Version**: 2.4
**Dernière mise à jour**: 2025-11-11
**Statut**: ✅ Production Ready

**Note** : Le système de tagging fonctionne avec TOUTES les mémoires, nouvelles comme anciennes ! 🎉
