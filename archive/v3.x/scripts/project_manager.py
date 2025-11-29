#!/usr/bin/env python3
"""
Multi-Project Manager for ClaudeCodeChampion

Manages multiple projects with isolated memories, tags, backups, and configs.
Each project has its own namespace in the Mem0 API (user_id) and local storage.

Architecture:
.mem0/
├── projects.json          # Registry of all projects
├── active_project         # Current active project name
└── projects/
    ├── ProjectA/
    │   ├── config.json
    │   ├── tags.json
    │   └── backups/
    └── ProjectB/
        ├── config.json
        ├── tags.json
        └── backups/
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional


class ProjectManager:
    """Manages multiple projects with isolation"""

    def __init__(self, base_dir: Path = None):
        """Initialize project manager

        Args:
            base_dir: Base directory (defaults to current directory)
        """
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.mem0_dir = self.base_dir / ".mem0"
        self.projects_dir = self.mem0_dir / "projects"
        self.projects_file = self.mem0_dir / "projects.json"
        self.active_project_file = self.mem0_dir / "active_project"

        # Ensure directories exist
        self.mem0_dir.mkdir(exist_ok=True)
        self.projects_dir.mkdir(exist_ok=True)

        # Initialize or migrate
        self._initialize()

    def _initialize(self):
        """Initialize project registry or migrate existing setup"""
        if not self.projects_file.exists():
            # Check if there's an old single-project setup to migrate
            old_config = self.mem0_dir / "config.json"
            old_tags = self.mem0_dir / "tags.json"
            old_backups = self.mem0_dir / "backups"

            if old_config.exists() or old_tags.exists() or old_backups.exists():
                # Migration: Convert existing setup to a project
                self._migrate_single_to_multi()
            else:
                # Fresh start
                self._save_projects({})
                self._set_active_project(None)

    def _migrate_single_to_multi(self):
        """Migrate existing single-project setup to multi-project"""
        # Try to get project name from old config
        old_config_path = self.mem0_dir / "config.json"
        project_name = "ClaudeCodeChampion"  # Default

        if old_config_path.exists():
            try:
                with open(old_config_path) as f:
                    old_config = json.load(f)
                    project_name = old_config.get("project_name", project_name)
            except Exception:
                pass

        # Create project directory
        project_dir = self.projects_dir / project_name
        project_dir.mkdir(exist_ok=True)

        # Move files
        for item in ["config.json", "tags.json", "backups"]:
            old_path = self.mem0_dir / item
            if old_path.exists():
                new_path = project_dir / item
                if old_path.is_dir():
                    if new_path.exists():
                        shutil.rmtree(new_path)
                    shutil.copytree(old_path, new_path)
                else:
                    shutil.copy2(old_path, new_path)

        # Create project registry
        projects = {
            project_name: {
                "name": project_name,
                "description": "Migrated from single-project setup",
                "created_at": datetime.now().isoformat(),
                "memory_count": 0,
            }
        }

        self._save_projects(projects)
        self._set_active_project(project_name)

    def _load_projects(self) -> Dict:
        """Load projects registry"""
        if self.projects_file.exists():
            try:
                with open(self.projects_file) as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_projects(self, projects: Dict):
        """Save projects registry"""
        with open(self.projects_file, "w") as f:
            json.dump(projects, f, indent=2)

    def _get_active_project(self) -> Optional[str]:
        """Get active project name"""
        if self.active_project_file.exists():
            return self.active_project_file.read_text().strip()
        return None

    def _set_active_project(self, project_name: Optional[str]):
        """Set active project"""
        if project_name is None:
            if self.active_project_file.exists():
                self.active_project_file.unlink()
        else:
            self.active_project_file.write_text(project_name)

    def list_projects(self) -> Dict:
        """List all projects

        Returns:
            Dict with project information
        """
        projects = self._load_projects()
        active = self._get_active_project()

        return {"success": True, "projects": projects, "active_project": active, "total": len(projects)}

    def create_project(self, name: str, description: str = "") -> Dict:
        """Create a new project

        Args:
            name: Project name (alphanumeric, hyphens, underscores)
            description: Project description

        Returns:
            Status dict
        """
        # Validate name
        if not name or not name.replace("-", "").replace("_", "").isalnum():
            return {"success": False, "error": "Invalid project name. Use alphanumeric, hyphens, or underscores."}

        projects = self._load_projects()

        if name in projects:
            return {"success": False, "error": f"Project '{name}' already exists"}

        # Create project directory
        project_dir = self.projects_dir / name
        project_dir.mkdir(exist_ok=True)

        # Create subdirectories
        (project_dir / "backups").mkdir(exist_ok=True)

        # Create initial config
        config = {
            "project_name": name,
            "created": datetime.now().isoformat(),
            "auto_export_to_claude_md": False,
            "memory_types": ["decision", "pattern", "context", "issue", "general"],
            "isolation": "strict",
        }

        with open(project_dir / "config.json", "w") as f:
            json.dump(config, f, indent=2)

        # Create empty tags file
        with open(project_dir / "tags.json", "w") as f:
            json.dump({}, f, indent=2)

        # Add to registry
        projects[name] = {
            "name": name,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "memory_count": 0,
        }

        self._save_projects(projects)

        # Set as active if it's the first project
        if len(projects) == 1:
            self._set_active_project(name)

        return {"success": True, "project": name, "path": str(project_dir)}

    def switch_project(self, name: str) -> Dict:
        """Switch to a different project

        Args:
            name: Project name to switch to

        Returns:
            Status dict
        """
        projects = self._load_projects()

        if name not in projects:
            return {"success": False, "error": f"Project '{name}' not found"}

        self._set_active_project(name)

        return {"success": True, "active_project": name}

    def delete_project(self, name: str, confirm: bool = False) -> Dict:
        """Delete a project

        Args:
            name: Project name to delete
            confirm: Must be True to actually delete

        Returns:
            Status dict
        """
        if not confirm:
            return {"success": False, "error": "Confirmation required. Use confirm=True"}

        projects = self._load_projects()

        if name not in projects:
            return {"success": False, "error": f"Project '{name}' not found"}

        # Don't allow deleting active project
        active = self._get_active_project()
        if active == name:
            return {"success": False, "error": "Cannot delete active project. Switch to another project first."}

        # Delete project directory
        project_dir = self.projects_dir / name
        if project_dir.exists():
            shutil.rmtree(project_dir)

        # Remove from registry
        del projects[name]
        self._save_projects(projects)

        return {"success": True, "deleted_project": name}

    def get_project_info(self, name: str = None) -> Dict:
        """Get information about a project

        Args:
            name: Project name (defaults to active project)

        Returns:
            Project information
        """
        if name is None:
            name = self._get_active_project()
            if name is None:
                return {"success": False, "error": "No active project"}

        projects = self._load_projects()

        if name not in projects:
            return {"success": False, "error": f"Project '{name}' not found"}

        project_info = projects[name].copy()
        project_dir = self.projects_dir / name

        # Add additional info
        project_info["path"] = str(project_dir)
        project_info["is_active"] = name == self._get_active_project()

        # Count backups
        backups_dir = project_dir / "backups"
        if backups_dir.exists():
            project_info["backup_count"] = len(list(backups_dir.glob("backup_*.json")))
        else:
            project_info["backup_count"] = 0

        # Load config
        config_file = project_dir / "config.json"
        if config_file.exists():
            with open(config_file) as f:
                project_info["config"] = json.load(f)

        return {"success": True, "project": project_info}

    def get_active_project_name(self) -> Optional[str]:
        """Get the active project name

        Returns:
            Active project name or None
        """
        return self._get_active_project()

    def get_project_dir(self, project_name: str = None) -> Optional[Path]:
        """Get the directory path for a project

        Args:
            project_name: Project name (defaults to active)

        Returns:
            Path to project directory or None
        """
        if project_name is None:
            project_name = self._get_active_project()

        if project_name is None:
            return None

        return self.projects_dir / project_name


if __name__ == "__main__":
    # Test the project manager
    pm = ProjectManager()

    print("🏗️  Multi-Project Manager Test")
    print("=" * 60)

    # List projects
    result = pm.list_projects()
    print(f"\n📋 Projects: {result['total']}")
    print(f"   Active: {result['active_project']}")

    # Create a test project
    print("\n➕ Creating test project...")
    result = pm.create_project("TestProject", "A test project")
    if result["success"]:
        print(f"   ✅ Created: {result['project']}")
    else:
        print(f"   ❌ Error: {result['error']}")

    # List again
    result = pm.list_projects()
    print(f"\n📋 Projects after creation: {result['total']}")
    for name, info in result["projects"].items():
        active = "⭐" if name == result["active_project"] else "  "
        print(f"   {active} {name}: {info.get('description', 'No description')}")

    print("\n✅ Project Manager test complete!")
