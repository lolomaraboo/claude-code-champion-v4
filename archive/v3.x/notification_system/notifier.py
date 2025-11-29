"""
Vocal Notification System for Claude Code
Alerts user when questions are asked
"""

import os
import json
from pathlib import Path
from typing import Optional


class Notifier:
    """Vocal notification system using macOS `say` command"""

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize the notifier

        Args:
            config_path: Path to config.json (default: .mem0/projects/notification_system/config.json)
        """
        if config_path is None:
            project_root = Path(__file__).parent.parent
            config_path = project_root / ".mem0" / "projects" / "notification_system" / "config.json"

        self.config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> dict:
        """Load configuration from JSON file"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            return {
                "voice": "Thomas",
                "rate": 200,
                "enabled": True,
                "mode": "production",
                "test_sound": "/System/Library/Sounds/Ping.aiff"
            }

    def _save_config(self):
        """Save configuration to JSON file"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)

    def notify(self, message: str, category: str = "question"):
        """
        Send vocal notification to user

        Args:
            message: Message to read aloud
            category: Type of notification (question, info, warning, success)
        """
        if not self.config.get("enabled", True):
            return

        mode = self.config.get("mode", "production")

        if mode == "test":
            # Test mode: just play a sound
            sound = self.config.get("test_sound", "/System/Library/Sounds/Ping.aiff")
            os.system(f'afplay "{sound}"')
        else:
            # Production mode: read message aloud
            voice = self.config.get("voice", "Thomas")
            rate = self.config.get("rate", 200)

            # Sanitize message for shell
            safe_message = message.replace('"', '\\"')

            # Build and execute command
            cmd = f'say -v {voice} -r {rate} "{safe_message}"'
            os.system(cmd)

    def set_voice(self, voice: str):
        """Change the voice"""
        self.config["voice"] = voice
        self._save_config()

    def set_rate(self, rate: int):
        """Change the speaking rate (words per minute)"""
        self.config["rate"] = rate
        self._save_config()

    def set_mode(self, mode: str):
        """Set mode: 'test' or 'production'"""
        if mode not in ["test", "production"]:
            raise ValueError(f"Invalid mode: {mode}. Must be 'test' or 'production'")
        self.config["mode"] = mode
        self._save_config()

    def enable(self):
        """Enable notifications"""
        self.config["enabled"] = True
        self._save_config()

    def disable(self):
        """Disable notifications"""
        self.config["enabled"] = False
        self._save_config()

    def test(self, message: str = "Test de notification vocale"):
        """Test the notification system"""
        self.notify(message, category="info")

    @staticmethod
    def list_voices() -> list:
        """List available French voices"""
        import subprocess
        result = subprocess.run(
            ["say", "-v", "?"],
            capture_output=True,
            text=True
        )

        french_voices = []
        for line in result.stdout.split('\n'):
            if 'fr_FR' in line:
                voice_name = line.split()[0]
                french_voices.append(voice_name)

        return french_voices
