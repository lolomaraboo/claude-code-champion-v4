"""
MCP Server for Organisator - Claude Code Integration

Provides 4 MCP tools for intelligent code organization:
1. analyze_project_structure - Analyze codebase health and structure
2. suggest_reorganization - Get AI-powered improvement suggestions
3. validate_migration - Validate migration plan before execution
4. execute_migration - Execute approved migration plans

Usage:
    Run as MCP server: python -m organisator.mcp_server.server
"""

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List

from organisator.core.analyzer import ProjectAnalyzer
from organisator.core.engine.suggestion_engine import SuggestionEngine
from organisator.core.automation import MigrationPlanner, MigrationExecutor


class OrganisatorMCPServer:
    """
    MCP Server implementation for Organisator.

    Exposes 4 tools for Claude Code integration:
    - analyze_project_structure
    - suggest_reorganization
    - validate_migration
    - execute_migration
    """

    def __init__(self):
        self.name = "organisator"
        self.version = "0.4.0"

    async def analyze_project_structure(
        self,
        project_path: str,
        save_to_memory: bool = True
    ) -> Dict[str, Any]:
        """
        Analyze project structure and calculate health score.

        Args:
            project_path: Absolute path to project directory
            save_to_memory: Whether to save analysis to Mem0 (default: True)

        Returns:
            Dict with analysis results including health score, issues, metrics
        """
        try:
            path = Path(project_path).resolve()
            if not path.exists():
                return {
                    "success": False,
                    "error": f"Project path does not exist: {project_path}"
                }

            # Run analysis
            analyzer = ProjectAnalyzer(path)
            result = await analyzer.analyze()

            # Format response
            response = {
                "success": True,
                "project_path": str(result.project_path),
                "timestamp": result.analysis_timestamp,
                "health_score": {
                    "overall": round(result.health_score.overall, 2),
                    "breakdown": {
                        k: round(v, 2)
                        for k, v in result.health_score.breakdown.items()
                    }
                },
                "structure": {
                    "total_files": result.structure.total_files,
                    "total_lines": result.structure.total_lines,
                    "directory_depth": result.structure.directory_depth,
                    "main_language": result.structure.main_language.value
                },
                "metrics": {
                    k: round(v, 2) if isinstance(v, float) else v
                    for k, v in result.metrics.items()
                },
                "issues": [
                    {
                        "type": issue.type.value,
                        "severity": issue.severity.value,
                        "description": issue.description,
                        "file_path": str(issue.file_path) if issue.file_path else None,
                        "suggested_fix": issue.suggested_fix
                    }
                    for issue in result.issues[:20]  # First 20 issues
                ],
                "circular_dependencies": len(result.circular_dependencies),
                "orphan_files": len(result.orphan_files),
                "detected_patterns": [
                    {
                        "name": pattern.pattern_name,
                        "confidence": round(pattern.confidence, 2),
                        "description": pattern.description
                    }
                    for pattern in result.patterns[:5]  # Top 5 patterns
                ]
            }

            # Save to Mem0 if requested
            if save_to_memory:
                try:
                    from mem0_bridge import Mem0Bridge
                    bridge = Mem0Bridge(project_id='organisator')

                    memory_content = (
                        f"Project analysis for {path.name}: "
                        f"Health score {response['health_score']['overall']}/100. "
                        f"{response['structure']['total_files']} files, "
                        f"{response['structure']['total_lines']} lines. "
                        f"{len(response['issues'])} issues detected. "
                        f"Cohesion: {response['metrics'].get('module_cohesion', 0)}, "
                        f"Coupling: {response['metrics'].get('coupling', 0)}."
                    )

                    bridge.add_memory(
                        content=memory_content,
                        memory_type='context',
                        tags=['organisator', 'analysis', 'health-score', path.name]
                    )
                    response['memory_saved'] = True
                except Exception as e:
                    response['memory_saved'] = False
                    response['memory_error'] = str(e)

            return response

        except Exception as e:
            return {
                "success": False,
                "error": f"Analysis failed: {str(e)}"
            }

    async def suggest_reorganization(
        self,
        project_path: str,
        include_analysis: bool = False
    ) -> Dict[str, Any]:
        """
        Generate reorganization suggestions based on project analysis.

        Args:
            project_path: Absolute path to project directory
            include_analysis: Include full analysis results (default: False)

        Returns:
            Dict with suggestions categorized by type
        """
        try:
            path = Path(project_path).resolve()
            if not path.exists():
                return {
                    "success": False,
                    "error": f"Project path does not exist: {project_path}"
                }

            # Run analysis
            analyzer = ProjectAnalyzer(path)
            result = await analyzer.analyze()

            # Generate suggestions
            suggestion_engine = SuggestionEngine()
            suggestions = suggestion_engine.generate_suggestions(result, result.patterns)

            # Format response
            response = {
                "success": True,
                "project_path": str(path),
                "health_score": round(result.health_score.overall, 2),
                "detected_patterns": [
                    {
                        "name": pattern.pattern_name,
                        "confidence": round(pattern.confidence, 2),
                        "description": pattern.description
                    }
                    for pattern in result.patterns
                ],
                "suggestions": {
                    category: items
                    for category, items in suggestions.items()
                    if items  # Only include non-empty categories
                }
            }

            if include_analysis:
                response['analysis'] = await self.analyze_project_structure(project_path, save_to_memory=False)

            return response

        except Exception as e:
            return {
                "success": False,
                "error": f"Suggestion generation failed: {str(e)}"
            }

    async def validate_migration(
        self,
        project_path: str,
        target_pattern: str
    ) -> Dict[str, Any]:
        """
        Validate migration plan without executing it (dry-run).

        Args:
            project_path: Absolute path to project directory
            target_pattern: Target architectural pattern (MVC | Feature-Based | Clean Architecture)

        Returns:
            Dict with migration plan preview and validation results
        """
        try:
            path = Path(project_path).resolve()
            if not path.exists():
                return {
                    "success": False,
                    "error": f"Project path does not exist: {project_path}"
                }

            if target_pattern not in ['MVC', 'Feature-Based', 'Clean Architecture']:
                return {
                    "success": False,
                    "error": f"Invalid pattern. Must be one of: MVC, Feature-Based, Clean Architecture"
                }

            # Run analysis
            analyzer = ProjectAnalyzer(path)
            analysis = await analyzer.analyze()

            # Create migration plan
            planner = MigrationPlanner(path)
            plan = planner.create_plan(analysis, target_pattern)

            # Validate with executor (dry-run)
            executor = MigrationExecutor(path)
            validation_result = executor.execute_plan(plan, dry_run=True, backup=False)

            # Format response
            response = {
                "success": True,
                "project_path": str(path),
                "target_pattern": target_pattern,
                "plan": {
                    "plan_id": plan.plan_id,
                    "name": plan.name,
                    "total_steps": len(plan.steps),
                    "affected_files": len(plan.affected_files),
                    "estimated_duration_minutes": plan.estimated_duration_minutes,
                    "steps_preview": [
                        {
                            "step_number": step.step_number,
                            "action": step.action,
                            "description": step.description,
                            "source": str(step.source) if step.source else None,
                            "destination": str(step.destination) if step.destination else None
                        }
                        for step in plan.steps[:15]  # First 15 steps
                    ]
                },
                "validation": {
                    "dry_run": validation_result['dry_run'],
                    "steps_executed": validation_result['steps_executed'],
                    "steps_failed": validation_result['steps_failed'],
                    "success": validation_result['success'],
                    "errors": validation_result['errors'][:10] if validation_result['errors'] else []
                },
                "recommendation": "Plan is valid and ready for execution" if validation_result['success'] else "Plan has errors, review before executing"
            }

            return response

        except Exception as e:
            return {
                "success": False,
                "error": f"Validation failed: {str(e)}"
            }

    async def execute_migration(
        self,
        project_path: str,
        target_pattern: str,
        plan_id: str = None,
        create_backup: bool = True
    ) -> Dict[str, Any]:
        """
        Execute approved migration plan.

        Args:
            project_path: Absolute path to project directory
            target_pattern: Target architectural pattern
            plan_id: Optional plan ID to verify (safety check)
            create_backup: Whether to create backup before execution (default: True)

        Returns:
            Dict with execution results and backup location
        """
        try:
            path = Path(project_path).resolve()
            if not path.exists():
                return {
                    "success": False,
                    "error": f"Project path does not exist: {project_path}"
                }

            # Run analysis
            analyzer = ProjectAnalyzer(path)
            analysis = await analyzer.analyze()

            # Create migration plan
            planner = MigrationPlanner(path)
            plan = planner.create_plan(analysis, target_pattern)

            # Verify plan ID if provided (safety check)
            if plan_id and plan.plan_id != plan_id:
                return {
                    "success": False,
                    "error": f"Plan ID mismatch. Expected {plan_id}, got {plan.plan_id}. Run validate_migration first."
                }

            # Execute plan
            executor = MigrationExecutor(path)
            result = executor.execute_plan(plan, dry_run=False, backup=create_backup)

            # Format response
            response = {
                "success": result['success'],
                "project_path": str(path),
                "plan_id": plan.plan_id,
                "target_pattern": target_pattern,
                "execution": {
                    "steps_executed": result['steps_executed'],
                    "steps_failed": result['steps_failed'],
                    "backup_path": result.get('backup_path'),
                    "errors": result['errors'][:10] if result['errors'] else []
                },
                "message": "Migration completed successfully" if result['success'] else "Migration completed with errors"
            }

            # Save to Mem0
            try:
                from mem0_bridge import Mem0Bridge
                bridge = Mem0Bridge(project_id='organisator')

                memory_content = (
                    f"Migration executed for {path.name}: "
                    f"{target_pattern} pattern. "
                    f"{result['steps_executed']}/{len(plan.steps)} steps completed. "
                    f"{'Success' if result['success'] else 'Failed'}. "
                    f"Backup: {result.get('backup_path', 'None')}."
                )

                bridge.add_memory(
                    content=memory_content,
                    memory_type='context',
                    tags=['organisator', 'migration', 'execution', target_pattern, path.name]
                )
                response['memory_saved'] = True
            except Exception as e:
                response['memory_saved'] = False

            return response

        except Exception as e:
            return {
                "success": False,
                "error": f"Execution failed: {str(e)}"
            }

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """
        Get MCP tool definitions for registration.

        Returns:
            List of tool definitions with names, descriptions, and parameters
        """
        return [
            {
                "name": "analyze_project_structure",
                "description": "Analyze project structure, calculate health score (0-100), detect issues, and identify architectural patterns. Returns comprehensive analysis including metrics, circular dependencies, and orphaned files.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_path": {
                            "type": "string",
                            "description": "Absolute path to the project directory to analyze"
                        },
                        "save_to_memory": {
                            "type": "boolean",
                            "description": "Whether to save analysis results to Mem0 for historical tracking (default: true)",
                            "default": True
                        }
                    },
                    "required": ["project_path"]
                }
            },
            {
                "name": "suggest_reorganization",
                "description": "Generate AI-powered reorganization suggestions based on project analysis. Returns categorized suggestions (Architecture, Organization, Refactoring, Best Practices) with detected patterns and confidence scores.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_path": {
                            "type": "string",
                            "description": "Absolute path to the project directory"
                        },
                        "include_analysis": {
                            "type": "boolean",
                            "description": "Include full analysis results in response (default: false)",
                            "default": False
                        }
                    },
                    "required": ["project_path"]
                }
            },
            {
                "name": "validate_migration",
                "description": "Validate migration plan with dry-run simulation before execution. Creates detailed migration plan for target pattern (MVC, Feature-Based, or Clean Architecture) and simulates execution to detect potential issues.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_path": {
                            "type": "string",
                            "description": "Absolute path to the project directory"
                        },
                        "target_pattern": {
                            "type": "string",
                            "enum": ["MVC", "Feature-Based", "Clean Architecture"],
                            "description": "Target architectural pattern to migrate to"
                        }
                    },
                    "required": ["project_path", "target_pattern"]
                }
            },
            {
                "name": "execute_migration",
                "description": "Execute approved migration plan to reorganize codebase. Creates automatic backup, moves files to target architecture, updates all import statements. Use validate_migration first to verify the plan.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_path": {
                            "type": "string",
                            "description": "Absolute path to the project directory"
                        },
                        "target_pattern": {
                            "type": "string",
                            "enum": ["MVC", "Feature-Based", "Clean Architecture"],
                            "description": "Target architectural pattern"
                        },
                        "plan_id": {
                            "type": "string",
                            "description": "Optional plan ID from validate_migration for safety verification"
                        },
                        "create_backup": {
                            "type": "boolean",
                            "description": "Whether to create timestamped backup before execution (default: true, RECOMMENDED)",
                            "default": True
                        }
                    },
                    "required": ["project_path", "target_pattern"]
                }
            }
        ]


# MCP Server entry point
async def main():
    """Run Organisator MCP Server"""
    server = OrganisatorMCPServer()

    print(f"Organisator MCP Server v{server.version}")
    print(f"Available tools: {len(server.get_tool_definitions())}")
    print("\nTools:")
    for tool in server.get_tool_definitions():
        print(f"  - {tool['name']}: {tool['description'][:80]}...")

    # Keep server running
    while True:
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
