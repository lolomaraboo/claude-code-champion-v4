# 🏗️ Chantier Studio Manager

Système complet de gestion de chantier pour studio d'enregistrement.

## 📋 Vue d'ensemble

**Chantier Studio Manager** est un outil CLI complet pour gérer tous les aspects de la construction d'un studio d'enregistrement professionnel.

### 5 Modules Intégrés

1. **📊 Gestionnaire de Projet & Planning**
   - Gestion des tâches par phases
   - Suivi de progression
   - Gestion des dépendances
   - Assignation des responsabilités

2. **💰 Gestionnaire de Budget**
   - Suivi des coûts estimés vs réels
   - Gestion des paiements
   - Alertes de dépassement
   - Analyse par catégorie

3. **📦 Base de Données Matériaux**
   - Inventaire des matériaux et équipements
   - Gestion des commandes
   - Suivi des livraisons
   - Génération de listes de courses

4. **✅ Checklist de Construction**
   - Items obligatoires et optionnels
   - Système de vérification
   - Checklist pré-configurée pour studio
   - Suivi par phase et catégorie

5. **📝 Journal de Chantier**
   - Documentation quotidienne
   - Gestion de photos
   - Suivi des problèmes et solutions
   - Export en Markdown

### Fonctionnalités

- ✅ Base de données SQLite
- ✅ Interface CLI intuitive avec Rich
- ✅ **Interface Web Flask** (6 pages interactives)
- ✅ **Collaboration temps réel** (WebSocket, détection présence)
- ✅ Export PDF et Excel
- ✅ **Import/Export JSON** (backup, migration, templates)
- ✅ **Graphiques de progression** (6 types de visualisations)
- ✅ Rapports et statistiques
- ✅ Alertes et notifications
- ✅ Recherche et filtrage
- ✅ Sauvegarde et restauration

## 🚀 Installation

### Prérequis

- Python 3.8+
- pip

### Installation des dépendances

```bash
cd projects/chantier-studio-manager
pip install -r requirements.txt
```

## 📖 Utilisation

### Initialisation

```bash
# Initialiser un nouveau projet
python cli.py init

# Créer une checklist par défaut pour studio
# (proposé lors de l'init)
```

### Commandes Générales

```bash
# Afficher le statut global
python cli.py status

# Exporter les données
python cli.py export --format pdf
python cli.py export --format excel
python cli.py export --format all
```

### 📊 Module Planning

```bash
# Ajouter une tâche
python cli.py plan add -p "Isolation acoustique" -t "Installer panneaux muraux" -d "Installation de laine de roche" --priority 1 --days 3 -a "Jean"

# Lister les tâches
python cli.py plan list
python cli.py plan list --phase "Isolation acoustique"
python cli.py plan list --status "IN_PROGRESS"

# Mettre à jour une tâche
python cli.py plan update 1 --status IN_PROGRESS
python cli.py plan update 2 --status COMPLETED

# Afficher la progression
python cli.py plan progress
```

### 💰 Module Budget

```bash
# Ajouter une ligne de budget
python cli.py budget add -c "Matériaux" -d "Laine de roche 100mm" -e 1500.50 -s "IsoFrance"

# Enregistrer un paiement
python cli.py budget pay 1 -a 1500.50 -i "FACT-2024-001"

# Lister les lignes de budget
python cli.py budget list
python cli.py budget list --category "Matériaux"
python cli.py budget list --unpaid

# Résumé du budget
python cli.py budget summary
```

### 📦 Module Matériaux

```bash
# Ajouter un matériau
python cli.py materials add -c "Isolation acoustique" -n "Laine de roche" -q 50 -u "m²" -b "Rockwool" -p 15.50 -s "IsoFrance"

# Commander un matériau
python cli.py materials order 1 -q 50

# Enregistrer une livraison
python cli.py materials receive 1 -q 50

# Lister les matériaux
python cli.py materials list
python cli.py materials list --category "Isolation acoustique"
python cli.py materials list --to-order
python cli.py materials list --pending

# Générer une liste de courses
python cli.py materials shopping-list
```

### ✅ Module Checklist

```bash
# Ajouter un item
python cli.py checklist add -c "ACOUSTIC" -t "Test d'isolation des murs" -p "Isolation acoustique" --mandatory --verify

# Marquer comme complété
python cli.py checklist check 1 --by "Jean"

# Vérifier un item
python cli.py checklist verify 1 --by "Acousticien"

# Lister les items
python cli.py checklist list
python cli.py checklist list --category "ACOUSTIC"
python cli.py checklist list --pending

# Résumé
python cli.py checklist summary
```

### 📝 Module Journal

```bash
# Ajouter une entrée
python cli.py journal add -t "Début isolation murs" -c "Installation de la première couche de laine de roche. Temps ensoleillé." --type PROGRESS -w "Ensoleillé, 20°C"

# Signaler un problème
python cli.py journal add -t "Problème humidité" -c "Détection d'humidité dans le coin nord-est. Inspection nécessaire." --type ISSUE

# Documenter une solution
python cli.py journal add -t "Solution humidité" -c "Traitement anti-humidité appliqué. Séchage en cours." --type SOLUTION

# Lister les entrées
python cli.py journal list
python cli.py journal list --type ISSUE
python cli.py journal list --recent 7
python cli.py journal list --detailed

# Exporter le journal
python cli.py journal export -o mon_journal.md
```

### 💾 Import/Export JSON

#### Export des données

```bash
# Export complet (toutes les données)
python cli.py json-export -o exports/backup.json

# Export sélectif (exclure certaines sections)
python cli.py json-export -o exports/planning_only.json --no-budget --no-materials

# Export sans configuration
python cli.py json-export -o exports/no_config.json --no-config

# Export seulement le budget et les matériaux
python cli.py json-export -o exports/budget_materials.json --no-config --no-tasks --no-checklist --no-journal
```

**Le fichier JSON exporté contient:**
- Configuration du projet
- Toutes les tâches (planning)
- Lignes de budget avec paiements
- Matériaux et commandes
- Items de checklist
- Entrées du journal
- Statistiques d'export
- Version du format

#### Import des données

```bash
# Valider un fichier avant import
python cli.py json-import backup.json --validate-only

# Import en mode 'add' (ajouter aux données existantes)
python cli.py json-import backup.json --mode add

# Import en mode 'replace' (remplacer toutes les données)
python cli.py json-import backup.json --mode replace

# Import en mode 'update' (mettre à jour les enregistrements existants)
python cli.py json-import backup.json --mode update

# Import sans confirmation (pour scripts)
python cli.py json-import backup.json --mode add --force
```

**Modes d'import:**

| Mode | Description | Données existantes |
|------|-------------|--------------------|
| `add` | Ajoute les nouvelles données | Préservées |
| `replace` | Remplace toutes les données | **⚠️ Supprimées** |
| `update` | Met à jour par ID | Modifiées si ID existe |

#### Cas d'usage

**1. Backup quotidien**
```bash
# Créer un backup daté
python cli.py json-export -o "backups/backup_$(date +%Y%m%d).json"
```

**2. Migration vers une nouvelle installation**
```bash
# Sur l'ancienne machine
python cli.py json-export -o export_complet.json

# Sur la nouvelle machine
python cli.py init
python cli.py json-import export_complet.json --mode replace --force
```

**3. Partage de templates**
```bash
# Exporter seulement la checklist
python cli.py json-export -o checklist_template.json \
  --no-config --no-tasks --no-budget --no-materials --no-journal

# Importer dans un nouveau projet
python cli.py json-import checklist_template.json --mode add
```

**4. Restauration après erreur**
```bash
# Sauvegarder avant opération risquée
python cli.py json-export -o backup_avant_modif.json

# ... modifications ...

# Restaurer si problème
python cli.py json-import backup_avant_modif.json --mode replace
```

#### Format JSON

Exemple de structure exportée:

```json
{
  "export_date": "2025-11-23T20:00:00.179912",
  "version": "1.0",
  "project_config": {
    "id": 1,
    "project_name": "Mon Studio",
    "total_budget": 50000.0,
    "status": "IN_PROGRESS"
  },
  "tasks": [
    {
      "id": 1,
      "phase": "Isolation acoustique",
      "title": "Installer laine de roche",
      "priority": 1,
      "status": "COMPLETED"
    }
  ],
  "budget_items": [...],
  "materials": [...],
  "checklist_items": [...],
  "journal_entries": [...],
  "statistics": {
    "total_tasks": 12,
    "total_budget_items": 8,
    "total_materials": 15
  }
}
```

## 📊 Structure de la Base de Données

Le projet utilise SQLite avec SQLAlchemy. Les principales tables :

- `project_config` - Configuration du projet
- `tasks` - Tâches du planning
- `budget_items` - Lignes de budget
- `materials` - Matériaux et équipements
- `checklist_items` - Items de la checklist
- `journal_entries` - Entrées du journal

## 📤 Exports

### PDF

Génère un rapport complet avec :
- Informations du projet
- Tableau des tâches
- Résumé budgétaire
- État de l'inventaire

### Excel

Crée un classeur avec 5 feuilles :
1. Informations du projet
2. Tâches détaillées
3. Budget complet
4. Inventaire matériaux
5. Checklist

### Markdown (Journal uniquement)

Export chronologique du journal de chantier.

## 🎯 Exemple de Workflow

### 1. Initialisation

```bash
python cli.py init
# Suivre les prompts pour configurer le projet
```

### 2. Planning

```bash
# Ajouter les phases principales
python cli.py plan add -p "Préparation" -t "Obtenir permis de construire" --priority 1
python cli.py plan add -p "Gros œuvre" -t "Isolation des murs" --priority 2 --days 5
python cli.py plan add -p "Finitions" -t "Installation panneaux acoustiques" --priority 3 --days 3
```

### 3. Budget

```bash
# Définir le budget
python cli.py budget add -c "Matériaux" -d "Isolation complète" -e 5000
python cli.py budget add -c "Main d'œuvre" -d "Pose isolation" -e 3000
python cli.py budget add -c "Équipement" -d "Panneaux acoustiques" -e 2000
```

### 4. Matériaux

```bash
# Ajouter les matériaux nécessaires
python cli.py materials add -c "Isolation acoustique" -n "Laine de roche 100mm" -q 100 -u "m²" -p 15
python cli.py materials add -c "Traitement acoustique" -n "Panneaux absorbants" -q 20 -u "unité" -p 80

# Commander
python cli.py materials list --to-order
python cli.py materials order 1 -q 100
```

### 5. Suivi quotidien

```bash
# Mettre à jour les tâches
python cli.py plan update 2 --status IN_PROGRESS

# Noter dans le journal
python cli.py journal add -t "Installation jour 1" -c "50m² de laine de roche posés" --type PROGRESS

# Vérifier le statut global
python cli.py status
```

### 6. Export final

```bash
# Générer les rapports
python cli.py export --format all
```

### 🌐 Interface Web

L'application dispose d'une interface web complète avec **collaboration en temps réel**.

#### Démarrer le serveur

```bash
python web/app.py
```

Le serveur démarre sur **http://localhost:5001**

#### 📱 Pages disponibles

1. **Dashboard** (`/`) - Vue d'ensemble du projet
   - Statistiques en temps réel
   - Progression globale
   - Indicateurs clés

2. **Planning** (`/tasks`) - Gestion des tâches
   - Tâches groupées par phase
   - Statuts et priorités
   - Suivi de progression

3. **Budget** (`/budget`) - Suivi budgétaire
   - Résumé financier
   - Coûts par catégorie
   - Analyse estimé vs réel

4. **Matériaux** (`/materials`) - Inventaire
   - Liste des matériaux
   - Quantités nécessaires/commandées/reçues
   - Gestion des commandes

5. **Checklist** (`/checklist`) - Vérifications
   - Items groupés par catégorie
   - Statut de complétion
   - Vérification et validation

6. **Journal** (`/journal`) - Journal de chantier
   - Entrées chronologiques
   - Types d'événements (Note, Problème, Solution, Progrès)
   - Historique complet

#### 🔌 Collaboration en Temps Réel

Le système utilise **WebSocket (Socket.IO)** pour synchroniser instantanément toutes les modifications entre utilisateurs connectés.

**Fonctionnalités temps réel :**

- ✅ **Détection de présence** - Voir qui est connecté en direct
- ✅ **Mises à jour instantanées** - Les modifications apparaissent immédiatement chez tous les utilisateurs
- ✅ **Notifications toast** - Alertes visuelles pour chaque action
- ✅ **Synchronisation automatique** - Données toujours à jour
- ✅ **Indicateurs visuels** - Animations pour les mises à jour en temps réel

**Événements synchronisés :**

- 📝 Modifications de tâches
- 💰 Mises à jour budget
- ✅ Complétion d'items checklist
- 📔 Nouvelles entrées journal

**Présence utilisateur :**

La sidebar affiche en temps réel :
- Nombre d'utilisateurs connectés
- Liste des noms d'utilisateurs
- Indicateur visuel de présence (point vert clignotant)

**Test de la collaboration :**

```bash
# Lancer le script de test multi-utilisateurs
python test_realtime.py
```

Ce script simule 3 utilisateurs (Alice, Bob, Charlie) effectuant diverses actions et vérifie que tous reçoivent les mises à jour instantanément.

**Exemple d'utilisation :**

1. Ouvrez http://localhost:5001 dans plusieurs navigateurs/onglets
2. Chaque fenêtre représente un utilisateur différent
3. Modifiez une tâche dans une fenêtre → Tous voient la mise à jour
4. Observez la liste "En ligne" dans la sidebar
5. Les notifications toast apparaissent pour chaque action

**Architecture technique :**

```
Frontend                  Backend
┌──────────────┐         ┌──────────────┐
│ Socket.IO    │◄───────►│ Flask-SocketIO│
│ Client       │ WebSocket│ Server        │
└──────────────┘         └──────────────┘
       │                        │
       │                        │
       ▼                        ▼
  JavaScript              Python Events
  - Notifications         - user_joined
  - UI Updates            - task_changed
  - Presence              - budget_changed
                          - checklist_changed
                          - journal_entry
```

### 📊 Graphiques de Progression

Générez des visualisations graphiques du projet :

```bash
# Générer tous les graphiques
python cli.py graphs

# Générer un type spécifique
python cli.py graphs --type tasks        # Distribution des tâches
python cli.py graphs --type budget       # Analyse budgétaire
python cli.py graphs --type materials    # Statut matériaux
python cli.py graphs --type checklist    # Progression checklist
python cli.py graphs --type status       # Statuts de tâches
python cli.py graphs --type timeline     # Timeline/Gantt

# Spécifier le dossier de sortie
python cli.py graphs -o exports/graphs
```

**Types de graphiques disponibles :**

1. **tasks** - Camembert de distribution des tâches par phase
2. **budget** - Graphique en barres des coûts par catégorie
3. **materials** - Barres empilées (nécessaire/commandé/reçu)
4. **checklist** - Progression par catégorie avec taux de complétion
5. **status** - Distribution des statuts de tâches
6. **timeline** - Diagramme de Gantt simplifié des tâches

Les graphiques sont sauvegardés au format PNG dans `exports/graphs/`.

## 🔧 Configuration

Le fichier `config.yaml` contient :
- Chemin de la base de données
- Configuration des exports
- Phases par défaut
- Catégories de matériaux
- Paramètres des modules

## 🧪 Tests

```bash
cd tests
pytest
```

## 📁 Structure du Projet

```
chantier-studio-manager/
├── cli.py                    # CLI principale
├── config.yaml              # Configuration
├── database.py              # Gestion DB
├── models.py                # Modèles SQLAlchemy
├── requirements.txt         # Dépendances
├── test_realtime.py         # Test collaboration temps réel
├── modules/
│   ├── project_planner.py  # Module 1 - Planning
│   ├── budget_manager.py   # Module 2 - Budget
│   ├── materials_db.py     # Module 3 - Matériaux
│   ├── checklist.py        # Module 4 - Checklist
│   └── journal.py          # Module 5 - Journal
├── utils/
│   ├── export.py           # Export PDF/Excel
│   ├── json_handler.py     # Import/Export JSON
│   └── visualizer.py       # Graphiques (matplotlib)
├── web/                     # Interface Web Flask
│   ├── app.py              # Application Flask + SocketIO
│   ├── static/             # Assets statiques
│   └── templates/          # Templates Jinja2
│       ├── base.html       # Template de base (avec Socket.IO)
│       ├── dashboard.html  # Tableau de bord
│       ├── tasks.html      # Planning
│       ├── budget.html     # Budget
│       ├── materials.html  # Matériaux
│       ├── checklist.html  # Checklist
│       └── journal.html    # Journal
├── tests/
│   └── ...
└── README.md
```

## 🎨 Catégories Prédéfinies

### Checklist

- `PERMITS` - Permis et autorisations
- `SAFETY` - Sécurité
- `ACOUSTIC` - Acoustique
- `ELECTRICAL` - Électricité
- `VENTILATION` - Ventilation
- `QUALITY` - Contrôle qualité

### Budget

- Matériaux
- Main d'œuvre
- Équipement
- Permis et autorisations
- Imprévus

### Matériaux

- Isolation acoustique
- Matériaux de construction
- Équipement audio
- Électricité
- Câblage
- Mobilier
- Décoration

### Journal

- `NOTE` - Note générale
- `ISSUE` - Problème
- `SOLUTION` - Solution
- `PROGRESS` - Progression

## 💡 Conseils

1. **Utilisez les priorités** : 1 (haute) à 5 (basse) pour organiser vos tâches
2. **Documentez quotidiennement** : Le journal est votre mémoire du chantier
3. **Vérifiez les alertes budgétaires** : Consultez régulièrement le résumé
4. **Exportez régulièrement** : Créez des backups de vos données
5. **Utilisez la checklist par défaut** : Elle couvre les essentiels d'un studio

## 📝 Licence

MIT

## 🤝 Support

Pour toute question ou problème, veuillez consulter la documentation ou ouvrir une issue.

## 🎯 Roadmap

### ✅ Implémenté

- [x] **Import/Export JSON** - Backup, migration et partage de templates
- [x] **Graphiques de progression** - 6 types de visualisations (tâches, budget, matériaux, checklist, statuts, timeline)
- [x] **Interface web Flask** - Dashboard complet avec 6 pages interactives
- [x] **Collaboration en temps réel** - WebSocket avec détection de présence et synchronisation instantanée

### 🚧 À venir

- [ ] Notifications par email
- [ ] Intégration calendrier
- [ ] Photos dans le journal (stockage local)
- [ ] Multi-projets
- [ ] API REST complète avec authentification

---

Créé avec ❤️ pour faciliter la construction de studios d'enregistrement professionnels.
