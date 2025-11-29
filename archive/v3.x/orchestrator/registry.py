"""
Module Registry - Discovery and Registration of CCC Modules

Discovers modules from .ccc-module manifest files and maintains
a registry of available modules with their metadata.

Architecture:
    projects/*/ccc-module (YAML) → ModuleRegistry → .mem0/module_registry.json
                                         ↓
                                   Module objects
"""

import json
import yaml
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class Module:
    """Represents a registered CCC module with metadata from manifest."""

    name: str
    version: str
    description: str
    path: str
    cli_entry: str
    commands: List[str]
    events_emit: List[str]
    events_listen: List[str]
    dependencies_python: str
    dependencies_packages: List[str]
    config_paths: Dict[str, str]
    health_check_command: Optional[str]
    health_check_interval: Optional[int]
    registered_at: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert module to dictionary for serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Module':
        """Create module from dictionary."""
        return cls(**data)


class ModuleRegistry:
    """
    Module registry for discovering and managing CCC modules.

    Features:
    - Discover modules from .ccc-module manifests
    - Parse YAML manifests into Module objects
    - Persist registry to JSON file
    - Query modules by name
    - List all registered modules

    Usage:
        registry = ModuleRegistry()
        registry.discover_modules("projects/")
        module = registry.get("ideas")
        if module:
            print(f"Found module: {module.name} v{module.version}")
    """

    def __init__(self, registry_path: Optional[str] = None):
        """
        Initialize module registry.

        Args:
            registry_path: Path to registry JSON file (default: .mem0/module_registry.json)
        """
        if registry_path is None:
            # Default to .mem0/module_registry.json
            script_dir = Path(__file__).parent.parent
            registry_path = script_dir / ".mem0" / "module_registry.json"

        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

        self.modules: Dict[str, Module] = {}
        self.load_registry()

    def discover_modules(self, projects_dir: str = "projects/") -> List[Module]:
        """
        Discover modules by scanning for .ccc-module manifest files.

        Args:
            projects_dir: Directory to scan for modules (default: projects/)

        Returns:
            List of discovered modules
        """
        projects_path = Path(projects_dir)
        if not projects_path.exists():
            raise FileNotFoundError(f"Projects directory not found: {projects_dir}")

        discovered = []

        # Scan each subdirectory for .ccc-module files
        for module_dir in projects_path.iterdir():
            if not module_dir.is_dir():
                continue

            manifest_path = module_dir / ".ccc-module"
            if manifest_path.exists():
                try:
                    module = self.register_from_manifest(manifest_path)
                    discovered.append(module)
                except Exception as e:
                    print(f"Warning: Failed to register module from {manifest_path}: {e}")
                    continue

        return discovered

    def register_from_manifest(self, manifest_path: Path) -> Module:
        """
        Register a module from its .ccc-module manifest file.

        Args:
            manifest_path: Path to .ccc-module YAML file

        Returns:
            Registered Module object

        Raises:
            ValueError: If manifest is invalid
            FileNotFoundError: If manifest file doesn't exist
        """
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {manifest_path}")

        # Load and parse YAML manifest
        with open(manifest_path, 'r') as f:
            manifest_data = yaml.safe_load(f)

        # Validate required fields
        required_fields = ['name', 'version', 'description', 'cli']
        for field in required_fields:
            if field not in manifest_data:
                raise ValueError(f"Missing required field '{field}' in manifest: {manifest_path}")

        # Extract module metadata
        module_path = manifest_path.parent
        cli_config = manifest_data.get('cli', {})
        events_config = manifest_data.get('events', {})
        deps_config = manifest_data.get('dependencies', {})
        config_config = manifest_data.get('config', {})
        health_config = manifest_data.get('health', {})

        # Create Module object
        module = Module(
            name=manifest_data['name'],
            version=manifest_data['version'],
            description=manifest_data['description'],
            path=str(module_path.resolve()),
            cli_entry=cli_config.get('entry', 'cli.py'),
            commands=cli_config.get('commands', []),
            events_emit=events_config.get('emit', []),
            events_listen=events_config.get('listen', []),
            dependencies_python=deps_config.get('python', '>=3.9'),
            dependencies_packages=deps_config.get('packages', []),
            config_paths=config_config,
            health_check_command=health_config.get('check_command'),
            health_check_interval=health_config.get('check_interval'),
            registered_at=datetime.now().isoformat()
        )

        # Register module
        self.modules[module.name] = module
        self.save_registry()

        return module

    def register(self, module: Module) -> None:
        """
        Register a module directly.

        Args:
            module: Module object to register
        """
        self.modules[module.name] = module
        self.save_registry()

    def get(self, name: str) -> Optional[Module]:
        """
        Get module by name.

        Args:
            name: Module name

        Returns:
            Module object or None if not found
        """
        return self.modules.get(name)

    def has(self, name: str) -> bool:
        """
        Check if module is registered.

        Args:
            name: Module name

        Returns:
            True if module exists
        """
        return name in self.modules

    def list_modules(self) -> List[Module]:
        """
        List all registered modules.

        Returns:
            List of Module objects
        """
        return list(self.modules.values())

    def unregister(self, name: str) -> bool:
        """
        Unregister a module.

        Args:
            name: Module name

        Returns:
            True if module was removed, False if not found
        """
        if name in self.modules:
            del self.modules[name]
            self.save_registry()
            return True
        return False

    def save_registry(self) -> None:
        """Save registry to JSON file."""
        registry_data = {
            'version': '1.0',
            'updated_at': datetime.now().isoformat(),
            'modules': {
                name: module.to_dict()
                for name, module in self.modules.items()
            }
        }

        with open(self.registry_path, 'w') as f:
            json.dump(registry_data, f, indent=2)

    def load_registry(self) -> None:
        """Load registry from JSON file."""
        if not self.registry_path.exists():
            # No existing registry - start fresh
            return

        try:
            with open(self.registry_path, 'r') as f:
                registry_data = json.load(f)

            # Load modules from registry
            modules_data = registry_data.get('modules', {})
            for name, module_data in modules_data.items():
                self.modules[name] = Module.from_dict(module_data)

        except Exception as e:
            print(f"Warning: Failed to load registry from {self.registry_path}: {e}")
            # Continue with empty registry

    def get_stats(self) -> Dict[str, Any]:
        """
        Get registry statistics.

        Returns:
            Dictionary with registry stats
        """
        total_commands = sum(len(m.commands) for m in self.modules.values())
        total_events_emit = sum(len(m.events_emit) for m in self.modules.values())
        total_events_listen = sum(len(m.events_listen) for m in self.modules.values())

        return {
            'total_modules': len(self.modules),
            'total_commands': total_commands,
            'total_events_emit': total_events_emit,
            'total_events_listen': total_events_listen,
            'modules': list(self.modules.keys())
        }


# Singleton for easy access
_registry = None


def get_registry() -> ModuleRegistry:
    """Get the global ModuleRegistry instance."""
    global _registry
    if _registry is None:
        _registry = ModuleRegistry()
    return _registry
