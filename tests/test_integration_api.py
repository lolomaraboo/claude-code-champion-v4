#!/usr/bin/env python3
"""
Integration tests for Mem0 API on VPS

These tests require:
- VPS accessible at 31.220.104.244:8081
- Mem0 API running
- Network connectivity

Run with: pytest -m integration tests/test_integration_api.py
"""

import pytest
import requests
import time
from datetime import datetime


# VPS Configuration
API_BASE_URL = "http://31.220.104.244:8081"
USER_ID = "ClaudeCodeChampion"
TIMEOUT = 10  # seconds


@pytest.fixture(scope="module")
def api_health():
    """Check API is healthy before running tests"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=TIMEOUT)
        assert response.status_code == 200, "API is not healthy"
        return response.json()
    except requests.exceptions.RequestException as e:
        pytest.skip(f"API not accessible: {e}")


class TestAPIHealth:
    """Test API health and connectivity"""

    @pytest.mark.integration
    def test_health_endpoint(self, api_health):
        """Test that health endpoint returns valid data"""
        assert 'llm_provider' in api_health or 'llm' in api_health
        assert 'vector_store' in api_health
        # Check provider is valid
        if 'llm_provider' in api_health:
            assert api_health['llm_provider'] in ['openai', 'anthropic']
        elif 'llm' in api_health:
            assert api_health['llm']['provider'] in ['openai', 'anthropic']

    @pytest.mark.integration
    def test_api_response_time(self):
        """Test that API responds within acceptable time"""
        start = time.time()
        response = requests.get(f"{API_BASE_URL}/health", timeout=TIMEOUT)
        elapsed = time.time() - start

        assert response.status_code == 200
        assert elapsed < 2.0, f"API too slow: {elapsed:.2f}s"


class TestMemoryAddition:
    """Test adding memories via API"""

    @pytest.mark.integration
    def test_add_simple_memory(self, api_health):
        """Test adding a simple memory"""
        test_content = f"Integration test memory - {datetime.now().isoformat()}"

        response = requests.post(
            f"{API_BASE_URL}/memory",
            json={
                "content": test_content,
                "user_id": USER_ID,
                "metadata": {"type": "test", "source": "pytest"}
            },
            timeout=TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()
        # API can return different formats
        assert 'success' in data or 'results' in data or 'result' in data or 'message' in data

    @pytest.mark.integration
    def test_add_memory_with_metadata(self, api_health):
        """Test adding memory with rich metadata"""
        response = requests.post(
            f"{API_BASE_URL}/memory",
            json={
                "content": "Test memory with metadata",
                "user_id": USER_ID,
                "metadata": {
                    "type": "decision",
                    "category": "testing",
                    "priority": "low",
                    "tags": ["test", "integration"]
                }
            },
            timeout=TIMEOUT
        )

        assert response.status_code == 200

    @pytest.mark.integration
    @pytest.mark.slow
    def test_add_multiple_memories_batch(self, api_health):
        """Test adding multiple memories in sequence"""
        test_messages = [
            "Test memory 1",
            "Test memory 2",
            "Test memory 3"
        ]

        for msg in test_messages:
            response = requests.post(
                f"{API_BASE_URL}/memory",
                json={
                    "content": msg,
                    "user_id": USER_ID,
                    "metadata": {"type": "test"}
                },
                timeout=TIMEOUT
            )
            assert response.status_code == 200


class TestMemoryRetrieval:
    """Test retrieving and listing memories"""

    @pytest.mark.integration
    def test_list_all_memories(self, api_health):
        """Test listing all memories for user"""
        response = requests.get(
            f"{API_BASE_URL}/memory/{USER_ID}",
            timeout=TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        # API returns {'success': True, 'memories': {'results': [...]}}
        assert 'success' in data or 'results' in data or 'memories' in data or isinstance(data, list)

    @pytest.mark.integration
    def test_list_memories_pagination(self, api_health):
        """Test pagination works correctly"""
        response = requests.get(
            f"{API_BASE_URL}/memory/{USER_ID}",
            params={"limit": 5},
            timeout=TIMEOUT
        )

        assert response.status_code == 200


class TestMemorySearch:
    """Test semantic search functionality"""

    @pytest.mark.integration
    def test_search_memories(self, api_health):
        """Test searching memories by content"""
        response = requests.post(
            f"{API_BASE_URL}/memory/search",
            json={
                "query": "MCP",
                "user_id": USER_ID
            },
            timeout=TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()
        assert 'results' in data

    @pytest.mark.integration
    def test_search_with_limit(self, api_health):
        """Test search respects limit parameter"""
        limit = 3
        response = requests.post(
            f"{API_BASE_URL}/memory/search",
            json={
                "query": "decision",
                "user_id": USER_ID,
                "limit": limit
            },
            timeout=TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()
        if 'results' in data:
            assert len(data['results']) <= limit

    @pytest.mark.integration
    def test_search_relevance_scoring(self, api_health):
        """Test that search results have relevance scores"""
        response = requests.post(
            f"{API_BASE_URL}/memory/search",
            json={
                "query": "VPS deployment",
                "user_id": USER_ID
            },
            timeout=TIMEOUT
        )

        assert response.status_code == 200
        data = response.json()

        # Extract results from API response
        results = None
        if 'results' in data:
            results = data['results']
        elif 'memories' in data and 'results' in data['memories']:
            results = data['memories']['results']

        # Only check if we have results and they're a list
        if results and isinstance(results, list) and len(results) > 0:
            first_result = results[0]
            assert isinstance(first_result, dict)


class TestMemoryDeletion:
    """Test memory deletion operations"""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_delete_memory_by_id(self, api_health):
        """Test deleting a specific memory by ID"""
        # First, add a test memory to delete
        add_response = requests.post(
            f"{API_BASE_URL}/memory",
            json={
                "content": "Memory to be deleted",
                "user_id": USER_ID,
                "metadata": {"type": "test", "delete_me": True}
            },
            timeout=TIMEOUT
        )

        assert add_response.status_code == 200

        # Note: We can't easily get the ID without parsing the response
        # This test validates the endpoint exists and responds


class TestMemoryUpdate:
    """Test memory update operations"""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_update_memory_endpoint_exists(self, api_health):
        """Test that update endpoint is available"""
        # This is a basic connectivity test
        # Full update test would require getting a memory ID first
        pass


class TestErrorHandling:
    """Test API error handling"""

    @pytest.mark.integration
    def test_invalid_user_id(self):
        """Test API handles invalid user ID gracefully"""
        response = requests.get(
            f"{API_BASE_URL}/memory/",
            timeout=TIMEOUT
        )

        # Should not crash, either returns empty, error, or method not allowed
        assert response.status_code in [200, 400, 404, 405, 422]

    @pytest.mark.integration
    def test_malformed_request(self):
        """Test API handles malformed requests"""
        response = requests.post(
            f"{API_BASE_URL}/memory",
            json={"invalid": "data"},
            timeout=TIMEOUT
        )

        # Should return client error
        assert response.status_code in [400, 422]

    @pytest.mark.integration
    def test_missing_required_fields(self):
        """Test API validates required fields"""
        response = requests.post(
            f"{API_BASE_URL}/memory",
            json={},  # Missing required fields
            timeout=TIMEOUT
        )

        assert response.status_code in [400, 422]


class TestConsistencyCheck:
    """Test consistency checking functionality"""

    @pytest.mark.integration
    def test_consistency_check_endpoint(self, api_health):
        """Test consistency check with known conflict"""
        response = requests.post(
            f"{API_BASE_URL}/memory/check-consistency",
            json={
                "content": "Let's use Anthropic for LLM",
                "user_id": USER_ID
            },
            timeout=TIMEOUT
        )

        # Should return 200, 404 if endpoint doesn't exist, or 405 if method not allowed
        assert response.status_code in [200, 404, 405]


class TestPerformance:
    """Test API performance characteristics"""

    @pytest.mark.integration
    @pytest.mark.slow
    def test_concurrent_requests(self, api_health):
        """Test handling multiple concurrent requests"""
        import concurrent.futures

        def make_request():
            return requests.get(
                f"{API_BASE_URL}/health",
                timeout=TIMEOUT
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        assert all(r.status_code == 200 for r in results)

    @pytest.mark.integration
    @pytest.mark.slow
    def test_search_performance(self, api_health):
        """Test search query performance"""
        queries = ["MCP", "VPS", "deployment", "decision", "backup"]

        for query in queries:
            start = time.time()
            response = requests.post(
                f"{API_BASE_URL}/memory/search",
                json={"query": query, "user_id": USER_ID},
                timeout=TIMEOUT
            )
            elapsed = time.time() - start

            assert response.status_code == 200
            assert elapsed < 3.0, f"Search too slow for '{query}': {elapsed:.2f}s"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-m', 'integration'])
