#!/usr/bin/env python3
"""
ClaudeCodeChampion Web Dashboard

A lightweight web interface for managing memories, projects, and tags.
Uses FastAPI backend + Alpine.js frontend.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from mem0_bridge import Mem0Bridge
from project_manager import ProjectManager

app = FastAPI(title="ClaudeCodeChampion Dashboard", version="1.0.0")


# Initialize managers
project_manager = ProjectManager()


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the dashboard HTML"""
    html_path = Path(__file__).parent / "dashboard.html"
    if html_path.exists():
        return html_path.read_text()
    return HTMLResponse(content="<h1>Dashboard HTML not found</h1>", status_code=404)


@app.get("/api/health")
async def health():
    """Health check"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/api/projects")
async def list_projects():
    """List all projects"""
    result = project_manager.list_projects()
    return result


@app.get("/api/projects/{project_name}/stats")
async def get_project_stats(project_name: str):
    """Get statistics for a project"""
    try:
        # Get project info
        info = project_manager.get_project_info(project_name)
        if not info.get("success"):
            raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found")

        # Initialize bridge for this project
        bridge = Mem0Bridge(project_id=project_name)

        # Get all memories
        memories_data = bridge.get_all_memories(limit=10000)
        if not memories_data.get("success"):
            return {"success": False, "error": memories_data.get("error")}

        memories = memories_data.get("memories", {}).get("results", [])

        # Count by type
        type_counts = {}
        for mem in memories:
            if mem and isinstance(mem, dict):
                metadata = mem.get("metadata") or {}
                mem_type = metadata.get("type", "general")
                type_counts[mem_type] = type_counts.get(mem_type, 0) + 1

        # Get tag statistics
        tags_data = bridge.list_all_tags()
        total_tags = tags_data.get("total_tags", 0)
        top_tags = list(tags_data.get("tags", {}).items())[:10] if tags_data.get("success") else []

        # Get recent memories (last 7 days)
        from datetime import datetime, timedelta

        seven_days_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        recent_data = bridge.get_all_memories(limit=10000, since=seven_days_ago)
        recent_count = 0
        if recent_data.get("success"):
            recent_memories = recent_data.get("memories", {}).get("results", [])
            recent_count = len(recent_memories)

        return {
            "success": True,
            "project": project_name,
            "total_memories": len(memories),
            "type_counts": type_counts,
            "total_tags": total_tags,
            "top_tags": top_tags,
            "recent_count": recent_count,
            "backup_count": info["project"].get("backup_count", 0),
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/projects/{project_name}/memories")
async def get_memories(
    project_name: str,
    limit: int = 50,
    memory_type: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
):
    """Get memories for a project with filters"""
    try:
        bridge = Mem0Bridge(project_id=project_name)
        result = bridge.get_all_memories(limit=limit, memory_type=memory_type, since=since, until=until)

        # Enrich with tags
        if result.get("success"):
            memories = result.get("memories", {}).get("results", [])
            for mem in memories:
                if mem and isinstance(mem, dict):
                    memory_id = mem.get("id")
                    if memory_id:
                        tags = bridge.tag_manager.get_tags(memory_id)
                        if mem.get("metadata") is None:
                            mem["metadata"] = {}
                        mem["metadata"]["tags"] = tags

        return result

    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/projects/{project_name}/search")
async def search_memories(
    project_name: str, query: str, limit: int = 10, memory_type: Optional[str] = None, tags: Optional[str] = None
):
    """Search memories in a project"""
    try:
        bridge = Mem0Bridge(project_id=project_name)

        # Parse tags
        tag_list = None
        if tags:
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]

        result = bridge.search_memories(query, limit=limit, tags=tag_list, memory_type=memory_type)
        return result

    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/projects/{project_name}/tags")
async def get_tags(project_name: str):
    """Get all tags for a project"""
    try:
        bridge = Mem0Bridge(project_id=project_name)
        result = bridge.list_all_tags()
        return result

    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/api/projects/{project_name}/switch")
async def switch_project(project_name: str):
    """Switch active project"""
    try:
        result = project_manager.switch_project(project_name)
        return result

    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/api/projects/{project_name}/auto-tag")
async def auto_tag_memories(
    project_name: str,
    request: Request,
):
    """AI-powered auto-tagging for memories

    Body params:
    - memory_ids: List[str] - specific memory IDs to tag (optional)
    - all: bool - process all memories
    - untagged_only: bool - process only untagged memories
    - apply: bool - apply tags automatically
    - model: str - AI model to use (default: gpt-4o-mini)
    - max_tags: int - max tags per memory (default: 4)
    """
    try:
        # Import auto-tagger
        try:
            from auto_tagger import AutoTagger
        except ImportError:
            return {
                "success": False,
                "error": "Auto-tagger module not available"
            }

        # Check for OpenAI API key
        import os
        if not os.getenv("OPENAI_API_KEY"):
            return {
                "success": False,
                "error": "OPENAI_API_KEY environment variable not set"
            }

        # Parse request body
        body = await request.json()
        memory_ids = body.get("memory_ids", [])
        all_memories = body.get("all", False)
        untagged_only = body.get("untagged_only", False)
        apply = body.get("apply", False)
        model = body.get("model", "gpt-4o-mini")
        max_tags = body.get("max_tags", 4)

        # Initialize
        bridge = Mem0Bridge(project_id=project_name)
        tagger = AutoTagger(model=model)

        # Determine which memories to process
        if memory_ids:
            # Specific memories
            all_mems_data = bridge.get_all_memories(limit=10000)
            if not all_mems_data.get("success"):
                return {"success": False, "error": "Failed to fetch memories"}

            all_mems = all_mems_data.get("memories", {}).get("results", [])
            memories_to_process = [m for m in all_mems if m.get("id") in memory_ids]

        elif all_memories:
            # All memories
            all_mems_data = bridge.get_all_memories(limit=10000)
            if not all_mems_data.get("success"):
                return {"success": False, "error": "Failed to fetch memories"}
            memories_to_process = all_mems_data.get("memories", {}).get("results", [])

        elif untagged_only:
            # Only untagged
            all_mems_data = bridge.get_all_memories(limit=10000)
            if not all_mems_data.get("success"):
                return {"success": False, "error": "Failed to fetch memories"}

            all_mems = all_mems_data.get("memories", {}).get("results", [])
            memories_to_process = []
            for mem in all_mems:
                mem_id = mem.get("id")
                existing_tags = bridge.tag_manager.get_tags(mem_id)
                if not existing_tags:
                    memories_to_process.append(mem)
        else:
            return {
                "success": False,
                "error": "Specify memory_ids, all, or untagged_only"
            }

        if len(memories_to_process) == 0:
            return {
                "success": True,
                "processed": 0,
                "applied": 0,
                "results": []
            }

        # Get existing vocabulary
        existing_tags_vocab = list(bridge.tag_manager.list_all_tags().keys())

        # Prepare for batch processing
        memories_for_tagger = []
        for mem in memories_to_process:
            memories_for_tagger.append({
                "id": mem.get("id"),
                "content": mem.get("memory", ""),
                "type": (mem.get("metadata") or {}).get("type", "general")
            })

        # Process
        results = tagger.batch_suggest_tags(
            memories=memories_for_tagger,
            max_tags=max_tags,
            use_vocabulary=True,
            existing_tags=existing_tags_vocab
        )

        # Apply if requested
        applied_count = 0
        processed_results = []

        for mem_id, result in results.items():
            if result.get("success"):
                suggested_tags = result.get("suggested_tags", [])

                # Find original content
                original_content = ""
                for mem in memories_to_process:
                    if mem.get("id") == mem_id:
                        original_content = mem.get("memory", "")
                        break

                # Apply if requested
                if apply and suggested_tags:
                    bridge.tag_manager.add_tags(
                        memory_id=mem_id,
                        tags=suggested_tags,
                        content_preview=original_content
                    )
                    applied_count += 1

                processed_results.append({
                    "memory_id": mem_id,
                    "content": original_content[:100],
                    "suggested_tags": suggested_tags,
                    "confidence": result.get("confidence", 0),
                    "reasoning": result.get("reasoning", ""),
                    "applied": apply and len(suggested_tags) > 0
                })

        return {
            "success": True,
            "processed": len(processed_results),
            "applied": applied_count,
            "results": processed_results,
            "model": model
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    import uvicorn

    print("🚀 Starting ClaudeCodeChampion Dashboard...")
    print("📊 Dashboard: http://localhost:8000")
    print("📖 API Docs: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop")

    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
