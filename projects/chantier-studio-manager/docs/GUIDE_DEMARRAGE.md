# 🚀 Guide de Démarrage Rapide

## Installation en 3 étapes

### 1. Installation des dépendances

```bash
cd projects/chantier-studio-manager
pip install -r requirements.txt
```

### 2. Initialisation du projet

```bash
python cli.py init
```

Répondez aux questions :
- Nom du projet : `Mon Studio d'Enregistrement`
- Description : `Construction d'un studio professionnel`
- Chef de projet : `Votre nom`
- Budget total : `50000` (exemple)

Créez la checklist par défaut quand demandé : `y`

### 3. Vérifier le statut

```bash
python cli.py status
```

## Scénario d'utilisation complet

### Étape 1 : Planifier les phases principales

```bash
# Phase 1 : Préparation
python cli.py plan add -p "Préparation" -t "Obtenir permis de construire" --priority 1 --days 30

# Phase 2 : Gros œuvre
python cli.py plan add -p "Gros œuvre" -t "Construction des cloisons" --priority 2 --days 7

# Phase 3 : Isolation acoustique
python cli.py plan add -p "Isolation acoustique" -t "Isolation des murs" --priority 1 --days 5
python cli.py plan add -p "Isolation acoustique" -t "Isolation du plafond" --priority 1 --days 3
python cli.py plan add -p "Isolation acoustique" -t "Isolation du sol" --priority 1 --days 3

# Phase 4 : Électricité
python cli.py plan add -p "Électricité et câblage" -t "Installation tableau électrique dédié" --priority 1 --days 2
python cli.py plan add -p "Électricité et câblage" -t "Installation prises filtrées" --priority 2 --days 2

# Phase 5 : Finitions
python cli.py plan add -p "Finitions" -t "Installation panneaux acoustiques" --priority 2 --days 4
python cli.py plan add -p "Finitions" -t "Installation système ventilation" --priority 2 --days 2

# Phase 6 : Tests
python cli.py plan add -p "Tests et réglages" -t "Tests acoustiques" --priority 1 --days 1
```

### Étape 2 : Définir le budget

```bash
# Matériaux d'isolation
python cli.py budget add -c "Matériaux" -d "Laine de roche 100mm (100m²)" -e 1500 -s "IsoFrance"
python cli.py budget add -c "Matériaux" -d "Placoplatre phonique" -e 2000 -s "BricoDepot"
python cli.py budget add -c "Matériaux" -d "Rails et montants métalliques" -e 800 -s "Leroy Merlin"

# Traitement acoustique
python cli.py budget add -c "Équipement" -d "Panneaux absorbants (20 unités)" -e 1600 -s "AcousticPanel.com"
python cli.py budget add -c "Équipement" -d "Bass traps (4 unités)" -e 400 -s "AcousticPanel.com"

# Électricité
python cli.py budget add -c "Matériaux" -d "Tableau électrique dédié" -e 300 -s "Legrand"
python cli.py budget add -c "Matériaux" -d "Prises filtrées (10 unités)" -e 250 -s "Thomann"
python cli.py budget add -c "Matériaux" -d "Câbles et gaines" -e 150 -s "Leroy Merlin"

# Main d'œuvre
python cli.py budget add -c "Main d'œuvre" -d "Plaquiste (10 jours)" -e 3000
python cli.py budget add -c "Main d'œuvre" -d "Électricien (3 jours)" -e 1200

# Divers
python cli.py budget add -c "Permis et autorisations" -d "Permis de construire" -e 500
python cli.py budget add -c "Imprévus" -d "Marge de sécurité 10%" -e 1200
```

### Étape 3 : Lister les matériaux nécessaires

```bash
# Isolation
python cli.py materials add -c "Isolation acoustique" -n "Laine de roche ROCKWOOL 100mm" -q 100 -u "m²" -b "Rockwool" -p 15 -s "IsoFrance"
python cli.py materials add -c "Isolation acoustique" -n "Placoplatre Phonique BA13" -q 80 -u "m²" -b "Placo" -p 25 -s "BricoDepot"
python cli.py materials add -c "Matériaux de construction" -n "Rails métalliques 48mm" -q 50 -u "mètre" -b "Placo" -p 3.50 -s "Leroy Merlin"
python cli.py materials add -c "Matériaux de construction" -n "Montants métalliques 48mm" -q 80 -u "mètre" -b "Placo" -p 3.20 -s "Leroy Merlin"

# Traitement acoustique
python cli.py materials add -c "Traitement acoustique" -n "Panneau absorbant 60x60cm" -q 20 -u "unité" -b "Vicoustic" -p 80 -s "AcousticPanel.com"
python cli.py materials add -c "Traitement acoustique" -n "Bass trap angle 30cm" -q 4 -u "unité" -b "GIK Acoustics" -p 100 -s "AcousticPanel.com"
python cli.py materials add -c "Traitement acoustique" -n "Diffuseur acoustique" -q 6 -u "unité" -b "Vicoustic" -p 120 -s "AcousticPanel.com"

# Électricité
python cli.py materials add -c "Électricité" -n "Tableau électrique 2 rangées" -q 1 -u "unité" -b "Legrand" -p 300 -s "Legrand"
python cli.py materials add -c "Électricité" -n "Prise filtrée antiparasite" -q 10 -u "unité" -b "Belkin" -p 25 -s "Thomann"
python cli.py materials add -c "Câblage" -n "Câble H07V-K 2.5mm² (100m)" -q 1 -u "rouleau" -p 80 -s "Leroy Merlin"
python cli.py materials add -c "Câblage" -n "Gaine électrique ICTA Ø20mm (25m)" -q 2 -u "rouleau" -p 35 -s "Leroy Merlin"

# Ventilation
python cli.py materials add -c "Ventilation" -n "VMC simple flux silencieuse" -q 1 -u "unité" -b "Atlantic" -p 250 -s "Leroy Merlin"
python cli.py materials add -c "Ventilation" -n "Gaine VMC insonorisée Ø125mm (10m)" -q 1 -u "rouleau" -p 45 -s "Leroy Merlin"
```

### Étape 4 : Commencer les travaux

```bash
# Démarrer la première tâche
python cli.py plan update 1 --status IN_PROGRESS

# Noter dans le journal
python cli.py journal add \
  -t "Démarrage du chantier" \
  -c "Début des travaux. Réception de la première livraison de matériaux (laine de roche et rails). Temps clair, conditions idéales pour commencer." \
  --type PROGRESS \
  -w "Ensoleillé, 18°C"

# Commander les premiers matériaux
python cli.py materials order 1 -q 100  # Laine de roche
python cli.py materials order 2 -q 80   # Placoplatre
python cli.py materials order 3 -q 50   # Rails

# Générer la liste de courses pour le reste
python cli.py materials shopping-list
```

### Étape 5 : Suivi quotidien

```bash
# Matin : Vérifier le statut
python cli.py status

# Pendant la journée : Noter les avancements
python cli.py journal add \
  -t "Isolation mur nord" \
  -c "Installation de 25m² de laine de roche sur le mur nord. Bon remplissage, pas de ponts thermiques détectés." \
  --type PROGRESS

# Si problème rencontré
python cli.py journal add \
  -t "Problème humidité détectée" \
  -c "Traces d'humidité dans l'angle nord-est. Travaux suspendus en attendant expertise." \
  --type ISSUE

# Solution apportée
python cli.py journal add \
  -t "Traitement humidité appliqué" \
  -c "Application d'un traitement anti-humidité Sika. Séchage : 48h requis avant reprise des travaux." \
  --type SOLUTION

# Fin de journée : Cocher les items complétés
python cli.py checklist list --pending
python cli.py checklist check 5 --by "Jean"  # Item complété
```

### Étape 6 : Gestion du budget

```bash
# Enregistrer les paiements au fur et à mesure
python cli.py budget pay 1 -a 1500.00 -i "FACT-2024-001"  # Laine de roche
python cli.py budget pay 2 -a 2100.00 -i "FACT-2024-002"  # Placoplatre (dépassement!)

# Vérifier le résumé budgétaire
python cli.py budget summary

# Lister les paiements en attente
python cli.py budget list --unpaid
```

### Étape 7 : Réception des livraisons

```bash
# Matériau reçu
python cli.py materials receive 1 -q 100  # Laine de roche
python cli.py materials receive 2 -q 80   # Placoplatre

# Vérifier les livraisons en attente
python cli.py materials list --pending

# Voir l'inventaire global
python cli.py materials list
```

### Étape 8 : Fin des travaux

```bash
# Compléter les dernières tâches
python cli.py plan update 10 --status COMPLETED  # Tests acoustiques

# Cocher tous les items de la checklist
python cli.py checklist summary

# Vérifier la conformité
python cli.py checklist list --category ACOUSTIC
python cli.py checklist verify 14 --by "Acousticien Certifié"

# Générer les rapports finaux
python cli.py export --format all

# Note finale dans le journal
python cli.py journal add \
  -t "Fin des travaux" \
  -c "Chantier terminé ! Tests acoustiques concluants : isolation >50dB, RT60 optimal à 0.3s. Le studio est prêt pour l'installation de l'équipement audio." \
  --type PROGRESS
```

## Commandes utiles au quotidien

```bash
# Vue d'ensemble rapide
python cli.py status

# Tâches du jour
python cli.py plan list --status IN_PROGRESS

# Budget restant
python cli.py budget summary

# Ce qu'il faut commander
python cli.py materials list --to-order

# Items checklist en attente
python cli.py checklist list --pending

# Journal des 7 derniers jours
python cli.py journal list --recent 7

# Export hebdomadaire
python cli.py export --format pdf -o rapport_hebdo_$(date +%Y%m%d).pdf
```

## Astuces

1. **Utilisez les filtres** : Toutes les commandes `list` supportent des filtres
2. **Exportez régulièrement** : Créez des rapports PDF/Excel chaque semaine
3. **Documentez quotidiennement** : Le journal est votre mémoire
4. **Suivez les alertes** : Le système vous alerte en cas de dépassement budgétaire
5. **Checklist par défaut** : Elle couvre tous les points critiques d'un studio

## Aide

Chaque commande a une aide détaillée :

```bash
python cli.py --help
python cli.py plan --help
python cli.py budget --help
python cli.py materials --help
python cli.py checklist --help
python cli.py journal --help
```

---

**Bon chantier ! 🏗️🎵**
