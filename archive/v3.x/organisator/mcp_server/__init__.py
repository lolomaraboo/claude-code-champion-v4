"""
MCP Server module for Organisator

Provides Claude Code integration via Model Context Protocol (MCP).

Tools available:
- analyze_project_structure: Analyze codebase health and structure
- suggest_reorganization: Get improvement suggestions
- validate_migration: Validate migration plans (dry-run)
- execute_migration: Execute approved migrations

Usage:
    from organisator.mcp_server import OrganisatorMCPServer

    server = OrganisatorMCPServer()
    result = await server.analyze_project_structure("/path/to/project")
"""

from organisator.mcp_server.server import OrganisatorMCPServer

__all__ = ['OrganisatorMCPServer']
__version__ = '0.4.0'
