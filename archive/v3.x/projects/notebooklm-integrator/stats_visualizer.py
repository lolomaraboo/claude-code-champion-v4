#!/usr/bin/env python3
"""
Advanced Statistics Visualizer for NotebookLM Integrator
Beautiful ASCII charts and analytics
"""

from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List
from collections import Counter
import json


class StatsVisualizer:
    """Generate beautiful ASCII statistics and visualizations"""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def generate_import_timeline(self, imports: List[Dict], days: int = 30) -> str:
        """Generate ASCII timeline of imports"""
        if not imports:
            return "📊 No imports yet"

        # Group imports by date
        import_dates = Counter()
        for imp in imports:
            date_str = imp['imported_at'][:10]  # YYYY-MM-DD
            import_dates[date_str] += 1

        # Get date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        lines = [f"📅 Import Timeline (Last {days} days)", ""]

        # Generate timeline
        max_count = max(import_dates.values()) if import_dates else 1

        current_date = start_date
        while current_date <= end_date:
            date_str = current_date.strftime("%Y-%m-%d")
            count = import_dates.get(date_str, 0)

            # Calculate bar width (max 30 chars)
            bar_width = int((count / max_count) * 30) if max_count > 0 else 0
            bar = "█" * bar_width

            # Format line
            day_label = current_date.strftime("%b %d")
            lines.append(f"{day_label}  {bar}  {count}")

            current_date += timedelta(days=1)

        return "\n".join(lines)

    def generate_category_chart(self, analysis_results: List[Dict]) -> str:
        """Generate ASCII pie chart of detected categories"""
        if not analysis_results:
            return "📊 No analysis data yet"

        # Count categories
        categories = Counter()
        for result in analysis_results:
            tools = result.get('tool_suggestions', [])
            for tool in tools:
                category = tool.get('category', 'other')
                categories[category] += 1

        if not categories:
            return "📊 No categories detected"

        total = sum(categories.values())
        lines = ["📊 Detected Tool Categories", ""]

        # Sort by count
        sorted_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)

        for category, count in sorted_categories:
            percentage = (count / total) * 100
            bar_width = int(percentage / 2)  # Max 50 chars for 100%
            bar = "■" * bar_width

            lines.append(f"{category:15s} {bar} {percentage:5.1f}% ({count})")

        return "\n".join(lines)

    def generate_top_tools_chart(self, analysis_results: List[Dict], top_n: int = 10) -> str:
        """Generate ASCII chart of most detected tools"""
        if not analysis_results:
            return "📊 No analysis data yet"

        # Count tools
        tools = Counter()
        for result in analysis_results:
            tool_suggestions = result.get('tool_suggestions', [])
            for tool in tool_suggestions:
                tool_name = tool.get('tool', 'unknown')
                tools[tool_name] += 1

        if not tools:
            return "📊 No tools detected"

        lines = [f"🔧 Top {top_n} Detected Tools", ""]

        # Get top N
        top_tools = tools.most_common(top_n)
        max_count = top_tools[0][1] if top_tools else 1

        for i, (tool, count) in enumerate(top_tools, 1):
            bar_width = int((count / max_count) * 40)
            bar = "▓" * bar_width

            lines.append(f"{i:2d}. {tool:25s} {bar} {count}")

        return "\n".join(lines)

    def generate_idea_generation_stats(self, analysis_results: List[Dict]) -> str:
        """Generate statistics about idea generation"""
        if not analysis_results:
            return "💡 No ideas generated yet"

        total_ideas = sum(len(r.get('created_ideas', [])) for r in analysis_results)
        total_suggestions = sum(len(r.get('idea_suggestions', [])) for r in analysis_results)
        total_tool_suggestions = sum(len(r.get('tool_suggestions', [])) for r in analysis_results)

        # Calculate success rate
        success_rate = (total_ideas / total_suggestions * 100) if total_suggestions > 0 else 0

        lines = [
            "💡 Idea Generation Statistics",
            "",
            f"  Total idea suggestions:  {total_suggestions}",
            f"  Successfully created:    {total_ideas}",
            f"  Success rate:            {success_rate:.1f}%",
            "",
            f"  Tool suggestions:        {total_tool_suggestions}",
            "",
            f"  📈 Avg ideas per import:  {total_ideas / len(analysis_results):.1f}" if analysis_results else "",
        ]

        return "\n".join(lines)

    def generate_topics_cloud(self, analysis_results: List[Dict], top_n: int = 20) -> str:
        """Generate ASCII word cloud of topics"""
        if not analysis_results:
            return "🏷️  No topics detected yet"

        # Collect all topics
        all_topics = Counter()
        for result in analysis_results:
            topics = result.get('topics', [])
            for topic in topics:
                all_topics[topic] += 1

        if not all_topics:
            return "🏷️  No topics detected"

        lines = [f"🏷️  Top {top_n} Topics", ""]

        # Get top N topics
        top_topics = all_topics.most_common(top_n)

        # Create visual cloud effect with different sizes
        cloud_lines = []
        current_line = ""

        for topic, count in top_topics:
            # Size based on frequency (1-3 levels)
            if count >= 5:
                size = "BIG"
            elif count >= 3:
                size = "medium"
            else:
                size = "small"

            # Format topic
            if size == "BIG":
                topic_str = f" {topic.upper()} "
            elif size == "medium":
                topic_str = f" {topic.title()} "
            else:
                topic_str = f" {topic} "

            # Check if fits in current line (max 60 chars)
            if len(current_line) + len(topic_str) > 60:
                cloud_lines.append(current_line)
                current_line = topic_str
            else:
                current_line += topic_str

        if current_line:
            cloud_lines.append(current_line)

        lines.extend(cloud_lines)

        return "\n".join(lines)

    def generate_quality_score(self, analysis_results: List[Dict]) -> str:
        """Generate overall quality/value score"""
        if not analysis_results:
            return "⭐ No analysis data yet"

        # Calculate various metrics
        total_imports = len(analysis_results)
        total_ideas = sum(len(r.get('created_ideas', [])) for r in analysis_results)
        total_high_priority = sum(
            len([t for t in r.get('tool_suggestions', []) if t.get('priority') == 'high'])
            for r in analysis_results
        )
        avg_insights = sum(len(r.get('key_insights', [])) for r in analysis_results) / total_imports if total_imports > 0 else 0

        # Calculate quality score (0-100)
        idea_score = min((total_ideas / total_imports) * 10, 40) if total_imports > 0 else 0  # Max 40
        priority_score = min((total_high_priority / total_imports) * 5, 30) if total_imports > 0 else 0  # Max 30
        insight_score = min(avg_insights * 2, 30)  # Max 30

        quality_score = int(idea_score + priority_score + insight_score)

        # Determine rating
        if quality_score >= 90:
            rating = "🌟🌟🌟🌟🌟 EXCEPTIONAL"
            color = "green"
        elif quality_score >= 75:
            rating = "⭐⭐⭐⭐ EXCELLENT"
            color = "green"
        elif quality_score >= 60:
            rating = "⭐⭐⭐ GOOD"
            color = "yellow"
        elif quality_score >= 40:
            rating = "⭐⭐ FAIR"
            color = "yellow"
        else:
            rating = "⭐ NEEDS IMPROVEMENT"
            color = "red"

        # Generate score bar
        filled = int(quality_score / 5)  # 20 chars max
        bar = "█" * filled + "░" * (20 - filled)

        lines = [
            "⭐ NotebookLM Quality Score",
            "",
            f"  {bar}  {quality_score}/100",
            "",
            f"  Rating: {rating}",
            "",
            "  Breakdown:",
            f"    • Idea generation:     {int(idea_score)}/40",
            f"    • High-priority tools: {int(priority_score)}/30",
            f"    • Key insights:        {int(insight_score)}/30",
        ]

        return "\n".join(lines)

    def generate_full_dashboard(self, imports: List[Dict], analysis_results: List[Dict]) -> str:
        """Generate complete dashboard with all stats"""
        sections = [
            "╔══════════════════════════════════════════════════════════════╗",
            "║        📊 NotebookLM Integrator Analytics Dashboard          ║",
            "╚══════════════════════════════════════════════════════════════╝",
            "",
            self.generate_quality_score(analysis_results),
            "",
            "─" * 64,
            "",
            self.generate_idea_generation_stats(analysis_results),
            "",
            "─" * 64,
            "",
            self.generate_top_tools_chart(analysis_results),
            "",
            "─" * 64,
            "",
            self.generate_category_chart(analysis_results),
            "",
            "─" * 64,
            "",
            self.generate_topics_cloud(analysis_results),
            "",
            "─" * 64,
            "",
            self.generate_import_timeline(imports, days=14),
            "",
            "╚══════════════════════════════════════════════════════════════╝",
        ]

        return "\n".join(sections)
