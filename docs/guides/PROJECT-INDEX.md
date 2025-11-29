# PROJECT-INDEX - ClaudeCodeChampion
Last Updated: 2025-11-14
**⚠️ This file is auto-generated from SQLite database (.mem0/project_index.db)**
**DO NOT EDIT MANUALLY. Use `ccc index add/update/delete` commands.**

---

## 🔧 CORE MODULES

### cache_manager.py
- **Type:** core_module
- **Purpose:** Performance optimization with intelligent caching (264.8x faster)
- **Dependencies:** mem0_bridge.py
- **Created:** 2025-10-20
- **Status:** active

### core/protocols
- **Type:** core_module
- **Purpose:** V1 → V2 protocol migration infrastructure (6 protocols)
- **Dependencies:** sqlite3, yaml
- **Created:** 2025-11-13
- **Status:** active

### mem0-bridge-v2
- **Type:** core_module
- **Purpose:** Main API for mem0 persistent memory
- **Created:** 2025-11-13
- **Status:** active

### mem0_bridge.py
- **Type:** core_module
- **Purpose:** Main API for mem0 persistent memory with cache invalidation
- **Dependencies:** requests, mem0
- **Used by:** project_manager.py, cache_manager.py, tag_manager.py, all tools
- **Created:** 2025-10-15
- **Status:** active

### project_index.py
- **Type:** core_module
- **Purpose:** PROJECT-INDEX database management with SQLite and FTS5 search
- **Dependencies:** sqlite3
- **Created:** 2025-11-13
- **Status:** active

### project_manager.py
- **Type:** core_module
- **Purpose:** Multi-project isolation and management
- **Dependencies:** mem0_bridge.py
- **Created:** 2025-10-22
- **Status:** active

### tag_manager.py
- **Type:** core_module
- **Purpose:** Tag system and batch operations for memory organization
- **Dependencies:** mem0_bridge.py
- **Created:** 2025-10-25
- **Status:** active

## 🛠️ PRODUCTIVITY TOOLS

### idea-capture
- **Type:** productivity_tool
- **Purpose:** Rapid idea capture and management system with AI-powered classification
- **Created:** 2025-11-14
- **Status:** active

### memory_guard
- **Type:** productivity_tool
- **Purpose:** Project attribution verification to prevent cross-project pollution
- **LOC:** 2,200
- **Created:** 2025-09-15
- **Status:** active

### notification_system
- **Type:** productivity_tool
- **Purpose:** TTS notifications for user feedback across all tools
- **LOC:** 500
- **Created:** 2025-09-20
- **Status:** active

### organisator
- **Type:** productivity_tool
- **Purpose:** Code analysis and reorganization (AST parsing, architecture detection)
- **LOC:** 3,618
- **Created:** 2025-09-01
- **Status:** active

### unique-tool
- **Type:** productivity_tool
- **Purpose:** Completely unique tool for testing workflows
- **Created:** 2025-11-13
- **Status:** active

## 🔌 INTEGRATIONS

### notion_integration.py
- **Type:** integration
- **Purpose:** Bi-directional Notion database sync via MCP protocol
- **Dependencies:** mcp__notion__*
- **Created:** 2025-11-05
- **Status:** active

### vps_api
- **Type:** integration
- **Purpose:** VPS mem0 API server (FastAPI + Qdrant + PostgreSQL)
- **Dependencies:** FastAPI, Qdrant, PostgreSQL
- **Created:** 2025-10-01
- **Status:** active

## 👤 USER PROJECTS (Managed by CCC)

### RecupVersionAnterieure
- **Type:** user_project
- **Purpose:** Multi-machine session recovery system with Notion sync
- **Location:** .mem0/user_projects/RecupVersionAnterieure/
- **Created:** 2025-11-10
- **Status:** active

### actions-test
- **Type:** user_project
- **Purpose:** Test action tracking
- **Location:** projects/actions-test
- **Created:** 2025-11-13
- **Status:** active

### external-app
- **Type:** user_project
- **Purpose:** External project outside CCC
- **Location:** /private/var/folders/ym/sbblbmv91vs68yldg5n_77dw0000gn/T/pytest-of-marabook_m1/pytest-9/test_setup_project_external0/external_projects/external-app
- **Created:** 2025-11-13
- **Status:** active

### git-test
- **Type:** user_project
- **Purpose:** Test Git initialization
- **Location:** projects/git-test
- **Created:** 2025-11-13
- **Status:** active

### index-test
- **Type:** user_project
- **Purpose:** Test INDEX registration
- **Location:** projects/index-test
- **Created:** 2025-11-13
- **Status:** active

### my-new-app
- **Type:** user_project
- **Purpose:** REST API for user management
- **Location:** projects/my-new-app
- **Created:** 2025-11-13
- **Status:** active

### production-test
- **Type:** user_project
- **Purpose:** Real production test of Protocol 1 and 4
- **Location:** projects/production-test
- **Created:** 2025-11-13
- **Status:** active

### readme-test
- **Type:** user_project
- **Purpose:** Test README generation
- **Location:** projects/readme-test
- **Created:** 2025-11-13
- **Status:** active
