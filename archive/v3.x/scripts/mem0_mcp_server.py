#!/usr/bin/env python3
"""
Mem0 MCP Server - Model Context Protocol integration for ClaudeCodeChampion
Provides Claude Code with native access to Mem0 memory management
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Optional

# MCP SDK imports
try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import TextContent, Tool
except ImportError:
    print("Error: MCP SDK not installed. Install with: pip install mcp", flush=True)
    exit(1)

# Import our Mem0 bridge
import sys

sys.path.insert(0, str(Path(__file__).parent))
from mem0_bridge import Mem0Bridge

# Initialize MCP Server
server = Server("mem0-server")


# Helper to get bridge instance based on current directory
def get_bridge() -> Mem0Bridge:
    """Get Mem0Bridge instance for current project"""
    project_dir = os.getenv("PROJECT_DIR", os.getcwd())
    project_id = Path(project_dir).name
    return Mem0Bridge(project_id=project_id)


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available Mem0 tools for Claude Code"""
    return [
        Tool(
            name="mem0_add_memory",
            description="Add a new memory to the project. Use this to remember important information, decisions, or context.",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "The content to remember"},
                    "memory_type": {
                        "type": "string",
                        "enum": ["decision", "pattern", "context", "issue", "general"],
                        "description": "Type of memory",
                        "default": "general",
                    },
                },
                "required": ["content"],
            },
        ),
        Tool(
            name="mem0_search_memories",
            description="Search memories semantically using natural language. Use this to find relevant past decisions, patterns, or context.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query in natural language"},
                    "limit": {"type": "integer", "description": "Maximum number of results", "default": 10},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="mem0_list_memories",
            description="List all memories for the current project. Use this to see what has been remembered.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "Maximum number of memories to return", "default": 50}
                },
            },
        ),
        Tool(
            name="mem0_add_decision",
            description="Add an architectural decision with reasoning. Use this to document important technical decisions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "decision": {"type": "string", "description": "The decision that was made"},
                    "reason": {"type": "string", "description": "Why this decision was made"},
                },
                "required": ["decision", "reason"],
            },
        ),
        Tool(
            name="mem0_check_consistency",
            description="Check if a proposal conflicts with past decisions. Use this before making significant changes.",
            inputSchema={
                "type": "object",
                "properties": {"proposal": {"type": "string", "description": "The proposal to check for conflicts"}},
                "required": ["proposal"],
            },
        ),
        Tool(
            name="mem0_create_backup",
            description="Create a backup of all memories. Use this before major changes or cleanup operations.",
            inputSchema={
                "type": "object",
                "properties": {"reason": {"type": "string", "description": "Optional reason for the backup"}},
            },
        ),
        Tool(
            name="mem0_list_backups",
            description="List all available backups for the current project.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="mem0_delete_memory",
            description="Delete a specific memory by ID. Use with caution - creates automatic backup first.",
            inputSchema={
                "type": "object",
                "properties": {"memory_id": {"type": "string", "description": "The ID of the memory to delete"}},
                "required": ["memory_id"],
            },
        ),
        Tool(
            name="mem0_update_memory",
            description="Update the content of a specific memory by ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "memory_id": {"type": "string", "description": "The ID of the memory to update"},
                    "new_content": {"type": "string", "description": "New content for the memory"},
                },
                "required": ["memory_id", "new_content"],
            },
        ),
        Tool(
            name="mem0_health_check",
            description="Check the health status of the Mem0 API and connection.",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls from Claude Code"""

    bridge = get_bridge()

    try:
        if name == "mem0_add_memory":
            content = arguments.get("content")
            memory_type = arguments.get("memory_type", "general")
            result = bridge.add_memory(content, memory_type)

            if result.get("success"):
                memories = result.get("result", {}).get("results", [])
                if len(memories) > 0:
                    return [
                        TextContent(
                            type="text",
                            text=f"✅ Added {len(memories)} memories:\n"
                            + "\n".join(f"• {m.get('memory')}" for m in memories),
                        )
                    ]
                else:
                    return [TextContent(type="text", text="⚠️  Memory was filtered by Mem0 (too generic or duplicate)")]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_search_memories":
            query = arguments.get("query")
            limit = arguments.get("limit", 10)
            result = bridge.search_memories(query, limit)

            if result.get("success"):
                results = result.get("results", {}).get("results", [])
                if len(results) == 0:
                    return [TextContent(type="text", text=f"No memories found for query: '{query}'")]

                text = f"🔍 Found {len(results)} memories for '{query}':\n\n"
                for res in results:
                    score = res.get("score", 0)
                    mem_type = res.get("metadata", {}).get("type", "general")
                    text += f"[{mem_type}] {res['memory']} (relevance: {score:.2f})\n\n"

                return [TextContent(type="text", text=text)]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_list_memories":
            limit = arguments.get("limit", 50)
            result = bridge.get_all_memories(limit)

            if result.get("success"):
                memories = result.get("memories", {}).get("results", [])
                if len(memories) == 0:
                    return [TextContent(type="text", text=f"No memories found for project '{bridge.project_id}'")]

                text = f"📚 {len(memories)} memories for '{bridge.project_id}':\n\n"
                for mem in memories:
                    mem_type = mem.get("metadata", {}).get("type", "general")
                    mem_id = mem.get("id", "unknown")
                    text += f"[{mem_type}] {mem['memory']}\n"
                    text += f"   ID: {mem_id}\n\n"

                return [TextContent(type="text", text=text)]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_add_decision":
            decision = arguments.get("decision")
            reason = arguments.get("reason")
            result = bridge.add_decision(decision, reason)

            if result.get("success"):
                return [TextContent(type="text", text=f"✅ Decision saved:\n\nDecision: {decision}\nReason: {reason}")]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_check_consistency":
            proposal = arguments.get("proposal")
            result = bridge.check_consistency(proposal)

            if result.get("success"):
                text = f"🔍 Consistency check for: '{proposal}'\n\n"

                if result["has_conflicts"]:
                    text += f"⚠️  Found {len(result['conflicts'])} potential conflict(s):\n\n"
                    for conflict in result["conflicts"]:
                        text += f"• {conflict['memory']}\n"
                        text += f"  Date: {conflict['date']}\n\n"
                else:
                    text += "✅ No conflicts detected\n\n"

                if result["related_count"] > 0:
                    text += f"📚 Related memories ({result['related_count']}):\n\n"
                    for rel in result["related_memories"][:5]:
                        text += f"• [{rel['type']}] {rel['memory'][:100]}...\n"
                        text += f"  Relevance: {rel['score']:.2f}\n\n"

                return [TextContent(type="text", text=text)]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_create_backup":
            reason = arguments.get("reason", "Manual backup via MCP")
            result = bridge.create_backup(reason)

            if result.get("success"):
                return [
                    TextContent(
                        type="text",
                        text=f"✅ Backup created:\n\n"
                        + f"File: {result['backup_file']}\n"
                        + f"Memories: {result['count']}\n"
                        + f"Timestamp: {result['timestamp']}",
                    )
                ]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_list_backups":
            backups = bridge.list_backups()

            if len(backups) == 0:
                return [TextContent(type="text", text=f"📦 No backups found for project '{bridge.project_id}'")]

            text = f"📦 Available Backups ({len(backups)}):\n\n"
            for i, backup in enumerate(backups, 1):
                text += f"{i}. {backup['file']}\n"
                text += f"   Timestamp: {backup['timestamp'][:19] if backup['timestamp'] else 'unknown'}\n"
                text += f"   Memories: {backup['count']}\n"
                text += f"   Size: {backup['size'] / 1024:.1f} KB\n"
                if backup.get("reason"):
                    text += f"   Reason: {backup['reason']}\n"
                text += "\n"

            return [TextContent(type="text", text=text)]

        elif name == "mem0_delete_memory":
            memory_id = arguments.get("memory_id")

            # Create backup first
            backup_result = bridge.create_backup(reason=f"Auto-backup before deleting {memory_id}")

            result = bridge.delete_memory(memory_id)

            if result.get("success"):
                text = f"✅ Memory deleted: {memory_id}\n"
                if backup_result.get("success"):
                    text += f"\n💾 Backup created: {backup_result['backup_file']}"
                return [TextContent(type="text", text=text)]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_update_memory":
            memory_id = arguments.get("memory_id")
            new_content = arguments.get("new_content")
            result = bridge.update_memory(memory_id, new_content)

            if result.get("success"):
                return [
                    TextContent(
                        type="text", text=f"✅ Memory updated: {memory_id}\n\nNew content: {new_content[:100]}..."
                    )
                ]
            else:
                return [TextContent(type="text", text=f"❌ Error: {result.get('error')}")]

        elif name == "mem0_health_check":
            result = bridge.health()

            if result.get("status") == "healthy":
                return [
                    TextContent(
                        type="text",
                        text=f"✅ Mem0 API is healthy\n\n"
                        + f"LLM: {result.get('llm_provider')} ({result.get('llm_model')})\n"
                        + f"Vector Store: {result.get('vector_store')}",
                    )
                ]
            else:
                return [TextContent(type="text", text=f"❌ Mem0 API error: {result.get('error')}")]

        else:
            return [TextContent(type="text", text=f"❌ Unknown tool: {name}")]

    except Exception as e:
        return [TextContent(type="text", text=f"❌ Error executing {name}: {str(e)}")]


async def main():
    """Run the MCP server"""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
