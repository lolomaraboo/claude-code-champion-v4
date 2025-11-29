#!/usr/bin/env python3
"""
CLI for Notification System
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path to import notification_system
sys.path.insert(0, str(Path(__file__).parent.parent))

from notification_system import Notifier


def main():
    parser = argparse.ArgumentParser(description="Notification System CLI")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Test command
    test_parser = subparsers.add_parser("test", help="Test notification")
    test_parser.add_argument("message", nargs="?", default="Test de notification", help="Message to test")

    # Set voice command
    voice_parser = subparsers.add_parser("set-voice", help="Set voice")
    voice_parser.add_argument("voice", help="Voice name (e.g., Thomas, Jacques, Eddy)")

    # Set rate command
    rate_parser = subparsers.add_parser("set-rate", help="Set speaking rate")
    rate_parser.add_argument("rate", type=int, help="Rate in words per minute (e.g., 175, 200)")

    # Set mode command
    mode_parser = subparsers.add_parser("set-mode", help="Set mode")
    mode_parser.add_argument("mode", choices=["test", "production"], help="Mode")

    # List voices command
    subparsers.add_parser("list-voices", help="List available French voices")

    # Enable/disable commands
    subparsers.add_parser("enable", help="Enable notifications")
    subparsers.add_parser("disable", help="Disable notifications")

    # Status command
    subparsers.add_parser("status", help="Show current configuration")

    args = parser.parse_args()

    notifier = Notifier()

    if args.command == "test":
        notifier.test(args.message)
        print(f"✅ Test notification sent: {args.message}")

    elif args.command == "set-voice":
        notifier.set_voice(args.voice)
        print(f"✅ Voice set to: {args.voice}")
        notifier.test(f"Nouvelle voix configurée : {args.voice}")

    elif args.command == "set-rate":
        notifier.set_rate(args.rate)
        print(f"✅ Rate set to: {args.rate} words/min")
        notifier.test(f"Vitesse configurée à {args.rate} mots par minute")

    elif args.command == "set-mode":
        notifier.set_mode(args.mode)
        print(f"✅ Mode set to: {args.mode}")

    elif args.command == "list-voices":
        voices = Notifier.list_voices()
        print("🎤 Available French voices:")
        for voice in voices:
            print(f"   - {voice}")

    elif args.command == "enable":
        notifier.enable()
        print("✅ Notifications enabled")
        notifier.test("Notifications activées")

    elif args.command == "disable":
        notifier.disable()
        print("❌ Notifications disabled")

    elif args.command == "status":
        print("📊 Current Configuration:")
        print(f"   Voice:   {notifier.config.get('voice')}")
        print(f"   Rate:    {notifier.config.get('rate')} words/min")
        print(f"   Mode:    {notifier.config.get('mode')}")
        print(f"   Enabled: {notifier.config.get('enabled')}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
