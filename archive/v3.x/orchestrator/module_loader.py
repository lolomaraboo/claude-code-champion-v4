"""
Module Loader - Dynamic Loading and Execution of CCC Modules

Loads modules dynamically and executes their commands via subprocess.

Phase 0 POC uses subprocess for simplicity and safety. Future phases
can optimize with direct Python imports if needed.

Architecture:
    ModuleLoader → subprocess → Module CLI → Database/Core
          ↑
    ModuleRegistry (provides module metadata)
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
import time

from .registry import ModuleRegistry, Module


class ModuleNotFoundError(Exception):
    """Raised when module is not found in registry."""
    pass


class CommandNotFoundError(Exception):
    """Raised when command is not found in module."""
    pass


class ModuleExecutionError(Exception):
    """Raised when module command execution fails."""
    pass


@dataclass
class LoadedModule:
    """Represents a loaded module ready for execution."""

    module: Module
    cli_path: Path

    def has_command(self, command: str) -> bool:
        """Check if module has a specific command."""
        return command in self.module.commands

    def get_commands(self) -> List[str]:
        """Get list of available commands."""
        return self.module.commands.copy()


@dataclass
class ExecutionResult:
    """Result of module command execution."""

    success: bool
    returncode: int
    stdout: str
    stderr: str
    execution_time_ms: float
    command: str
    module_name: str

    def __str__(self) -> str:
        status = "✅ SUCCESS" if self.success else "❌ FAILED"
        return f"{status} [{self.module_name} {self.command}] {self.execution_time_ms:.1f}ms"


class ModuleLoader:
    """
    Dynamically loads and executes CCC modules.

    Features:
    - Load modules from registry
    - Execute commands via subprocess
    - Measure execution time
    - Capture stdout/stderr
    - Error handling with detailed messages

    Usage:
        registry = ModuleRegistry()
        registry.discover_modules()

        loader = ModuleLoader(registry)
        result = loader.execute("ideas", "add", ["Test idea", "--priority", "high"])

        if result.success:
            print(f"Command executed in {result.execution_time_ms}ms")
        else:
            print(f"Error: {result.stderr}")
    """

    def __init__(self, registry: ModuleRegistry):
        """
        Initialize module loader.

        Args:
            registry: ModuleRegistry instance for module metadata
        """
        self.registry = registry
        self.loaded_modules: Dict[str, LoadedModule] = {}

    def load(self, module_name: str) -> LoadedModule:
        """
        Load a module by name.

        Args:
            module_name: Name of module to load

        Returns:
            LoadedModule instance

        Raises:
            ModuleNotFoundError: If module not found in registry
            FileNotFoundError: If module CLI file not found
        """
        # Check cache first
        if module_name in self.loaded_modules:
            return self.loaded_modules[module_name]

        # Get module from registry
        module = self.registry.get(module_name)
        if not module:
            raise ModuleNotFoundError(
                f"Module '{module_name}' not found in registry. "
                f"Available modules: {', '.join(self.registry.modules.keys())}"
            )

        # Build path to CLI entry point
        module_path = Path(module.path)
        cli_path = module_path / module.cli_entry

        if not cli_path.exists():
            raise FileNotFoundError(
                f"Module CLI not found: {cli_path}\n"
                f"Expected at: {module.path}/{module.cli_entry}"
            )

        # Create loaded module
        loaded = LoadedModule(
            module=module,
            cli_path=cli_path
        )

        # Cache for future use
        self.loaded_modules[module_name] = loaded

        return loaded

    def execute(
        self,
        module_name: str,
        command: str,
        args: Optional[List[str]] = None,
        timeout: Optional[float] = None
    ) -> ExecutionResult:
        """
        Execute a module command.

        Args:
            module_name: Name of module
            command: Command to execute
            args: Optional command arguments
            timeout: Optional timeout in seconds (default: 30s)

        Returns:
            ExecutionResult with command output and metrics

        Raises:
            ModuleNotFoundError: If module not found
            CommandNotFoundError: If command not found in module
            ModuleExecutionError: If execution fails catastrophically
        """
        if timeout is None:
            timeout = 30.0  # Default 30 second timeout

        if args is None:
            args = []

        # Load module
        loaded = self.load(module_name)

        # Verify command exists
        if not loaded.has_command(command):
            raise CommandNotFoundError(
                f"Command '{command}' not found in module '{module_name}'. "
                f"Available commands: {', '.join(loaded.get_commands())}"
            )

        # Build subprocess command
        cmd = [sys.executable, str(loaded.cli_path), command] + args

        # Execute with timing
        start_time = time.time()

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False  # Don't raise on non-zero exit
            )

            execution_time_ms = (time.time() - start_time) * 1000

            return ExecutionResult(
                success=result.returncode == 0,
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                execution_time_ms=execution_time_ms,
                command=command,
                module_name=module_name
            )

        except subprocess.TimeoutExpired as e:
            execution_time_ms = (time.time() - start_time) * 1000

            return ExecutionResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr=f"Command timed out after {timeout}s",
                execution_time_ms=execution_time_ms,
                command=command,
                module_name=module_name
            )

        except Exception as e:
            execution_time_ms = (time.time() - start_time) * 1000

            raise ModuleExecutionError(
                f"Failed to execute {module_name} {command}: {str(e)}"
            ) from e

    def execute_raw(
        self,
        module_name: str,
        command: str,
        args: Optional[List[str]] = None
    ) -> None:
        """
        Execute command with direct stdout/stderr (no capture).

        Useful for interactive commands or commands with progress bars.

        Args:
            module_name: Name of module
            command: Command to execute
            args: Optional command arguments

        Raises:
            ModuleNotFoundError: If module not found
            CommandNotFoundError: If command not found
        """
        if args is None:
            args = []

        # Load module
        loaded = self.load(module_name)

        # Verify command exists
        if not loaded.has_command(command):
            raise CommandNotFoundError(
                f"Command '{command}' not found in module '{module_name}'"
            )

        # Build and execute command (inherit stdin/stdout/stderr)
        cmd = [sys.executable, str(loaded.cli_path), command] + args
        subprocess.run(cmd, check=False)

    def is_loaded(self, module_name: str) -> bool:
        """
        Check if module is already loaded.

        Args:
            module_name: Name of module

        Returns:
            True if module is loaded in cache
        """
        return module_name in self.loaded_modules

    def unload(self, module_name: str) -> bool:
        """
        Unload a module from cache.

        Args:
            module_name: Name of module

        Returns:
            True if module was unloaded, False if not loaded
        """
        if module_name in self.loaded_modules:
            del self.loaded_modules[module_name]
            return True
        return False

    def get_loaded_modules(self) -> List[str]:
        """
        Get list of currently loaded modules.

        Returns:
            List of module names
        """
        return list(self.loaded_modules.keys())


# Convenience function for quick execution
def execute_module_command(
    module_name: str,
    command: str,
    args: Optional[List[str]] = None,
    registry: Optional[ModuleRegistry] = None
) -> ExecutionResult:
    """
    Quick helper to execute a module command.

    Args:
        module_name: Module name
        command: Command to execute
        args: Command arguments
        registry: Optional registry (creates new if not provided)

    Returns:
        ExecutionResult
    """
    if registry is None:
        from .registry import get_registry
        registry = get_registry()

    loader = ModuleLoader(registry)
    return loader.execute(module_name, command, args)
