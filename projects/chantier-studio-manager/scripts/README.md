# Scripts Utilitaires

Ce dossier contient les scripts d'aide pour la gestion du projet.

## Scripts disponibles

### `init_db.py`
Initialise la base de données complète avec toutes les tables.

```bash
python3 scripts/init_db.py
```

### `init_users.py`
Crée les utilisateurs par défaut (admin, chef, ouvrier, fournisseur).

```bash
python3 scripts/init_users.py
```

### `add_tasks_tomorrow.py`
Script d'exemple pour ajouter rapidement des tâches pour le lendemain.

```bash
python3 scripts/add_tasks_tomorrow.py
```

### `add_subtasks_regie.py`
Crée des sous-tâches détaillées pour le déplacement de la régie.

```bash
python3 scripts/add_subtasks_regie.py
```

### `fix_dates_today.py`
Corrige les dates des tâches pour les mettre aujourd'hui au lieu de demain.

```bash
python3 scripts/fix_dates_today.py
```

## Utilisation

Tous les scripts doivent être exécutés depuis la racine du projet :

```bash
cd /path/to/chantier-studio-manager
python3 scripts/nom_du_script.py
```
