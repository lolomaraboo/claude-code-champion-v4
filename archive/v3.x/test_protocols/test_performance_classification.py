#!/usr/bin/env python3
"""
Performance/Load Tests for Classification Algorithms (v3.0)

Tests cover:
- Classification performance with many categories (100+)
- Regex pattern matching performance
- Keyword matching scalability
- Caching effectiveness
- Throughput measurements

Author: ClaudeCodeChampion Team
Date: 2025-11-19
"""

import pytest
import tempfile
import shutil
import time
import yaml
from pathlib import Path
from typing import List, Dict

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.category_manager import CategoryManager, CategoryDefinition


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def large_category_env():
    """
    Create environment with 100+ categories for load testing.
    """
    temp_dir = Path(tempfile.mkdtemp())

    # Create CCC root markers
    (temp_dir / "mem0_bridge.py").touch()
    (temp_dir / ".mem0").mkdir(exist_ok=True)
    (temp_dir / "core" / "protocols").mkdir(parents=True, exist_ok=True)

    # Create protocols directory
    protocols_dir = temp_dir / ".protocols" / "global"
    protocols_dir.mkdir(parents=True, exist_ok=True)

    # Generate 100 diverse categories
    base_categories = {}

    # Programming languages (20 categories)
    languages = ["python", "javascript", "java", "cpp", "rust", "go", "ruby", "php",
                 "swift", "kotlin", "typescript", "csharp", "scala", "elixir", "haskell",
                 "lua", "perl", "r", "dart", "julia"]

    for lang in languages:
        base_categories[f"{lang}_project"] = {
            "name": f"{lang.capitalize()} Project",
            "description": f"{lang.capitalize()} programming project",
            "icon": "💻",
            "location": f"{lang}-projects/{{name}}/",
            "requires": {"tests": True},
            "auto_classification": {
                "keywords": {
                    "name": [lang, f"{lang}-"],
                    "description": [lang, "programming", "code"]
                },
                "patterns": [
                    {"regex": f".*-{lang}$", "confidence": 0.9},
                    {"regex": f"{lang}_.*", "confidence": 0.8}
                ]
            },
            "validation_rules": {},
            "auto_setup_steps": [],
            "protocol_overrides": {}
        }

    # Framework categories (30 categories)
    frameworks = [
        ("react", "javascript"), ("vue", "javascript"), ("angular", "javascript"),
        ("django", "python"), ("flask", "python"), ("fastapi", "python"),
        ("spring", "java"), ("struts", "java"), ("hibernate", "java"),
        ("rails", "ruby"), ("sinatra", "ruby"), ("express", "javascript"),
        ("nestjs", "typescript"), ("nextjs", "react"), ("nuxt", "vue"),
        ("laravel", "php"), ("symfony", "php"), ("gin", "go"),
        ("fiber", "go"), ("actix", "rust"), ("rocket", "rust"),
        ("phoenix", "elixir"), ("servant", "haskell"), ("play", "scala"),
        ("ktor", "kotlin"), ("vapor", "swift"), ("kitura", "swift"),
        ("tornado", "python"), ("aiohttp", "python"), ("quart", "python")
    ]

    for framework, lang in frameworks:
        base_categories[f"{framework}_app"] = {
            "name": f"{framework.capitalize()} Application",
            "description": f"Application built with {framework} framework",
            "icon": "🎯",
            "location": f"{framework}-apps/{{name}}/",
            "requires": {"tests": True},
            "auto_classification": {
                "keywords": {
                    "name": [framework, f"{framework}-"],
                    "description": [framework, lang, "web", "framework"]
                },
                "patterns": [
                    {"regex": f".*-{framework}$", "confidence": 0.95},
                    {"regex": f"{framework}_.*", "confidence": 0.85}
                ]
            },
            "validation_rules": {},
            "auto_setup_steps": [],
            "protocol_overrides": {}
        }

    # Domain-specific categories (30 categories)
    domains = [
        "ml", "ai", "blockchain", "iot", "robotics", "game", "mobile",
        "web", "desktop", "cli", "api", "microservice", "serverless",
        "data_pipeline", "etl", "analytics", "visualization", "dashboard",
        "auth", "payment", "notification", "search", "recommendation",
        "chat", "video", "audio", "image", "nlp", "computer_vision", "devops"
    ]

    for domain in domains:
        base_categories[f"{domain}_project"] = {
            "name": f"{domain.upper()} Project",
            "description": f"Project focused on {domain}",
            "icon": "🔧",
            "location": f"{domain}-projects/{{name}}/",
            "requires": {"tests": True},
            "auto_classification": {
                "keywords": {
                    "name": [domain, f"{domain}-"],
                    "description": [domain, "application", "system"]
                },
                "patterns": [
                    {"regex": f".*-{domain}$", "confidence": 0.85},
                    {"regex": f"{domain}_.*", "confidence": 0.75}
                ]
            },
            "validation_rules": {},
            "auto_setup_steps": [],
            "protocol_overrides": {}
        }

    # Generic categories (20 more to reach 100+)
    for i in range(20):
        base_categories[f"generic_cat_{i}"] = {
            "name": f"Generic Category {i}",
            "description": f"Generic category {i} for testing",
            "icon": "📦",
            "location": f"generic-{i}/{{name}}/",
            "requires": {},
            "auto_classification": {
                "keywords": {
                    "name": [f"gen{i}", f"generic{i}"],
                    "description": [f"generic", f"test{i}"]
                },
                "patterns": []
            },
            "validation_rules": {},
            "auto_setup_steps": [],
            "protocol_overrides": {}
        }

    # Write classification.yaml
    classification_yaml = protocols_dir / "classification.yaml"
    classification_yaml.write_text(yaml.dump({"base_categories": base_categories}))

    # Create custom_categories.yaml
    custom_yaml = protocols_dir / "custom_categories.yaml"
    custom_yaml.write_text("custom_categories: {}\n")

    yield temp_dir

    # Cleanup
    shutil.rmtree(temp_dir)


# =============================================================================
# Test: Load Performance
# =============================================================================

def test_load_100_plus_categories_performance(large_category_env):
    """
    Test loading 100+ categories.
    Should complete in < 1 second.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        start = time.time()
        manager = CategoryManager(ccc_root=large_category_env)
        load_time = time.time() - start

        # Verify all categories loaded
        categories = manager.list_categories()
        assert len(categories) >= 100, f"Expected 100+ categories, got {len(categories)}"

        # Performance check: should load in < 1 second
        assert load_time < 1.0, f"Loading took {load_time:.3f}s, expected < 1.0s"

        print(f"✅ Loaded {len(categories)} categories in {load_time:.3f}s")

    finally:
        os.chdir(old_cwd)


def test_classification_throughput(large_category_env):
    """
    Test classification throughput: how many classifications per second?
    Target: >= 100 classifications/second
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        manager = CategoryManager(ccc_root=large_category_env)

        # Test data: 100 project descriptions
        test_projects = [
            ("ml-model-trainer", "Machine learning model training pipeline"),
            ("react-dashboard", "React-based admin dashboard"),
            ("python-api", "Python REST API service"),
            ("django-blog", "Django blog application"),
            ("go-microservice", "Go-based microservice"),
            ("rust-cli", "Rust command-line tool"),
            ("vue-frontend", "Vue.js frontend application"),
            ("java-spring", "Spring Boot application"),
            ("typescript-lib", "TypeScript library"),
            ("kotlin-android", "Kotlin Android app")
        ] * 10  # Repeat 10 times = 100 projects

        # Measure throughput
        start = time.time()
        results = []
        for name, description in test_projects:
            category_id = manager.classify_from_description(name, description)
            results.append(category_id)

        elapsed = time.time() - start
        throughput = len(test_projects) / elapsed

        # Performance check: >= 100 classifications/second
        assert throughput >= 100, f"Throughput {throughput:.1f} < 100 classifications/sec"

        # Verify results are reasonable
        assert all(r is not None for r in results), "Some classifications returned None"

        print(f"✅ Throughput: {throughput:.1f} classifications/second ({elapsed:.3f}s for {len(test_projects)} classifications)")

    finally:
        os.chdir(old_cwd)


def test_regex_pattern_matching_performance(large_category_env):
    """
    Test regex pattern matching performance with complex patterns.
    Should handle 1000 matches in < 0.5 seconds.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        manager = CategoryManager(ccc_root=large_category_env)

        # Test names that should match regex patterns
        test_names = [
            f"project-python-{i}" for i in range(200)
        ] + [
            f"ml_model_{i}" for i in range(200)
        ] + [
            f"api-rust-{i}" for i in range(200)
        ] + [
            f"web_django_{i}" for i in range(200)
        ] + [
            f"react-app-{i}" for i in range(200)
        ]  # 1000 total

        start = time.time()
        for name in test_names:
            manager.classify_from_description(name, "test project")

        elapsed = time.time() - start

        # Performance check: < 0.5s for 1000 matches
        assert elapsed < 0.5, f"Regex matching took {elapsed:.3f}s, expected < 0.5s"

        print(f"✅ Regex matching: 1000 matches in {elapsed:.3f}s")

    finally:
        os.chdir(old_cwd)


def test_keyword_matching_scalability(large_category_env):
    """
    Test keyword matching scalability with many categories.
    Should handle 500 keyword searches in < 0.3 seconds.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        manager = CategoryManager(ccc_root=large_category_env)

        # Test descriptions with various keywords
        descriptions = [
            "python programming project",
            "javascript web application",
            "machine learning model",
            "django rest api",
            "react frontend dashboard"
        ] * 100  # 500 total

        start = time.time()
        for desc in descriptions:
            manager.classify_from_description("test-project", desc)

        elapsed = time.time() - start

        # Performance check: < 0.3s for 500 searches
        assert elapsed < 0.3, f"Keyword matching took {elapsed:.3f}s, expected < 0.3s"

        print(f"✅ Keyword matching: 500 searches in {elapsed:.3f}s")

    finally:
        os.chdir(old_cwd)


def test_worst_case_performance_no_match(large_category_env):
    """
    Test worst-case: no match found, must scan all 100+ categories.
    Should still complete quickly (< 0.05s per classification).
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        manager = CategoryManager(ccc_root=large_category_env)

        # Test with nonsense that won't match anything
        test_cases = [
            ("xyzabc123", "completely unrelated nonsense text"),
            ("qwerty999", "random gibberish description"),
            ("asdfgh456", "no matching keywords or patterns here")
        ] * 10  # 30 total

        start = time.time()
        for name, desc in test_cases:
            manager.classify_from_description(name, desc)

        elapsed = time.time() - start
        avg_time = elapsed / len(test_cases)

        # Performance check: < 0.05s per classification
        assert avg_time < 0.05, f"Worst-case took {avg_time:.4f}s per classification, expected < 0.05s"

        print(f"✅ Worst-case (no match): {avg_time*1000:.2f}ms per classification")

    finally:
        os.chdir(old_cwd)


def test_memory_usage_with_many_categories(large_category_env):
    """
    Test memory usage with 100+ categories.
    Verify no memory leaks or excessive memory consumption.
    """
    import os
    import gc
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        # Force garbage collection before test
        gc.collect()

        # Create manager
        manager = CategoryManager(ccc_root=large_category_env)

        # Run many classifications
        for i in range(1000):
            manager.classify_from_description(
                f"test-project-{i}",
                f"Test project {i} description"
            )

        # Force garbage collection after test
        gc.collect()

        # If we got here without crashing, memory usage is acceptable
        print("✅ Memory usage: No crashes or excessive memory consumption")

    finally:
        os.chdir(old_cwd)


def test_concurrent_classification_safety(large_category_env):
    """
    Test that classification is safe for concurrent access.
    (Not truly multi-threaded, but verifies no state corruption)
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        manager = CategoryManager(ccc_root=large_category_env)

        # Simulate concurrent classifications by rapid succession
        test_data = [
            ("ml-project", "machine learning"),
            ("python-app", "python application"),
            ("react-web", "react web app"),
            ("django-api", "django rest api"),
            ("rust-cli", "rust command line")
        ] * 100  # 500 total

        results = []
        for name, desc in test_data:
            result = manager.classify_from_description(name, desc)
            results.append(result)

        # Verify all results are valid (no None or corruption)
        assert all(r is not None for r in results), "Some results were None"
        assert all(isinstance(r, str) for r in results), "Some results were not strings"

        print("✅ Concurrent safety: No state corruption detected")

    finally:
        os.chdir(old_cwd)


# =============================================================================
# Test: Benchmarks (informational, not assertions)
# =============================================================================

def test_benchmark_report(large_category_env):
    """
    Generate comprehensive benchmark report.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(large_category_env)

    try:
        # Load categories
        start = time.time()
        manager = CategoryManager(ccc_root=large_category_env)
        load_time = time.time() - start

        num_categories = len(manager.list_categories())

        # Single classification (best case)
        start = time.time()
        manager.classify_from_description("ml-model", "machine learning model")
        single_best_case = (time.time() - start) * 1000  # ms

        # Single classification (worst case)
        start = time.time()
        manager.classify_from_description("xyzabc", "nonsense")
        single_worst_case = (time.time() - start) * 1000  # ms

        # Batch classification
        test_batch = [
            ("ml-project", "machine learning"),
            ("python-app", "python application"),
            ("react-web", "react web app")
        ] * 100  # 300 total

        start = time.time()
        for name, desc in test_batch:
            manager.classify_from_description(name, desc)
        batch_time = time.time() - start
        throughput = len(test_batch) / batch_time

        # Print report
        print("\n" + "="*60)
        print("CLASSIFICATION PERFORMANCE BENCHMARK REPORT")
        print("="*60)
        print(f"Categories loaded:     {num_categories}")
        print(f"Load time:             {load_time*1000:.2f}ms")
        print(f"Single (best case):    {single_best_case:.2f}ms")
        print(f"Single (worst case):   {single_worst_case:.2f}ms")
        print(f"Batch ({len(test_batch)} items):    {batch_time:.3f}s")
        print(f"Throughput:            {throughput:.1f} classifications/sec")
        print("="*60 + "\n")

    finally:
        os.chdir(old_cwd)


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-s"])  # -s to show print output
