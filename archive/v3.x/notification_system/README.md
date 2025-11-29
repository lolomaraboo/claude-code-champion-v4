# Notification System

**Système de notifications vocales pour ClaudeCodeChampion**

Alerte l'utilisateur via notifications vocales (TTS macOS) quand Claude pose une question ou a besoin d'attention.

## 🎯 Fonctionnalités

- ✅ Notifications vocales en français (voix Thomas par défaut)
- ✅ Configuration flexible (voix, vitesse, mode)
- ✅ Mode TEST (bip simple) et PRODUCTION (lecture vocale)
- ✅ CLI pour configuration facile
- ✅ API Python simple

## 📦 Installation

Le module est déjà installé dans ClaudeCodeChampion :

```bash
# Tester
python3 notification_system/cli.py test "Bonjour"
```

## 🚀 Utilisation

### CLI (Ligne de commande)

```bash
# Tester une notification
python3 notification_system/cli.py test "Mon message"

# Changer la voix
python3 notification_system/cli.py set-voice Jacques

# Changer la vitesse (mots/minute)
python3 notification_system/cli.py set-rate 180

# Lister les voix disponibles
python3 notification_system/cli.py list-voices

# Changer le mode
python3 notification_system/cli.py set-mode test        # Bip simple
python3 notification_system/cli.py set-mode production  # Vocal

# Activer/désactiver
python3 notification_system/cli.py enable
python3 notification_system/cli.py disable

# Voir la configuration
python3 notification_system/cli.py status
```

### API Python

```python
from notification_system import Notifier

# Initialiser
notifier = Notifier()

# Envoyer une notification
notifier.notify("J'ai une question pour toi")

# Changer la configuration
notifier.set_voice("Jacques")
notifier.set_rate(180)
notifier.set_mode("production")

# Tester
notifier.test("Message de test")

# Activer/désactiver
notifier.enable()
notifier.disable()

# Lister les voix françaises
voices = Notifier.list_voices()
print(voices)  # ['Thomas', 'Jacques', 'Eddy', ...]
```

## ⚙️ Configuration

Le fichier de configuration se trouve dans :
`.mem0/projects/notification_system/config.json`

```json
{
  "voice": "Thomas",
  "rate": 200,
  "enabled": true,
  "mode": "production",
  "test_sound": "/System/Library/Sounds/Ping.aiff"
}
```

### Paramètres

| Paramètre | Type | Description |
|-----------|------|-------------|
| `voice` | string | Voix française à utiliser (Thomas, Jacques, Eddy, etc.) |
| `rate` | int | Vitesse en mots/minute (défaut: 200) |
| `enabled` | bool | Activer/désactiver les notifications |
| `mode` | string | `"test"` (bip) ou `"production"` (vocal) |
| `test_sound` | string | Chemin du son pour le mode test |

## 🎤 Voix Disponibles (français)

- **Thomas** (par défaut) - Voix masculine claire
- **Jacques** - Voix masculine alternative
- **Eddy** - Voix jeune
- **Flo** - Voix féminine
- **Grandma** - Voix féminine âgée
- **Grandpa** - Voix masculine âgée
- **Rocko** - Voix dynamique
- **Sandy** - Voix féminine douce
- **Shelley** - Voix féminine élégante

Pour voir toutes les voix :
```bash
python3 notification_system/cli.py list-voices
```

## 📖 Exemples d'Utilisation

### Cas 1 : Claude pose une question

```python
notifier.notify("Question : quel nom pour le projet ?")
```

### Cas 2 : Mode Test (développement)

```python
notifier.set_mode("test")
notifier.notify("Test")  # Juste un bip
```

### Cas 3 : Changer de voix en direct

```bash
python3 notification_system/cli.py set-voice Eddy
# Teste automatiquement la nouvelle voix
```

### Cas 4 : Désactiver temporairement

```python
notifier.disable()
# ... faire des choses sans notifications
notifier.enable()
```

## 🔧 Architecture

```
notification_system/
├── __init__.py       # Module exports
├── notifier.py       # Classe Notifier principale
├── cli.py            # Interface CLI
└── README.md         # Cette documentation

.mem0/projects/notification_system/
├── config.json       # Configuration
├── tags.json         # Tags des mémoires
└── backups/          # Backups des mémoires
```

## 📝 Version

**Version actuelle :** 0.1.0
**Date de création :** 2025-11-13
**Auteur :** ClaudeCodeChampion Team

## 🚧 Roadmap

- [ ] Support multi-plateforme (Linux, Windows)
- [ ] Catégories de notifications (question, warning, success)
- [ ] Queue de notifications
- [ ] Logs des notifications
- [ ] Intégration avec hooks Claude Code

## 📄 License

Partie intégrante de ClaudeCodeChampion
