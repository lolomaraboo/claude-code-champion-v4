#!/usr/bin/env python3
"""
Sync Metrics and Performance Tracking

Tracks sync performance metrics including:
- Sync duration
- Data transferred
- Operations count
- Success/failure rates
"""

import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List
import json


class SyncMetrics:
    """Track and analyze sync performance metrics"""

    def __init__(self, project_dir: Path = None):
        """Initialize metrics tracker

        Args:
            project_dir: Project directory for metrics storage
        """
        self.project_dir = project_dir or Path.cwd() / ".mem0"
        self.metrics_file = self.project_dir / "sync_metrics.json"
        self.current_sync = {}

    def start_sync(self, strategy: str, dry_run: bool = False):
        """Start tracking a sync operation

        Args:
            strategy: Sync strategy being used
            dry_run: Whether this is a dry run
        """
        self.current_sync = {
            'start_time': time.time(),
            'strategy': strategy,
            'dry_run': dry_run,
            'timestamp': datetime.now().isoformat()
        }

    def end_sync(self, result: Dict) -> Dict:
        """Complete sync tracking and save metrics

        Args:
            result: Sync result dictionary

        Returns:
            Updated result with metrics
        """
        if not self.current_sync:
            return result

        # Calculate duration
        duration = time.time() - self.current_sync['start_time']

        # Build metrics
        metrics = {
            'timestamp': self.current_sync['timestamp'],
            'strategy': self.current_sync['strategy'],
            'dry_run': self.current_sync['dry_run'],
            'duration_seconds': round(duration, 2),
            'success': result.get('success', False)
        }

        # Add summary stats if available
        if 'summary' in result:
            summary = result['summary']
            metrics.update({
                'local_count': summary.get('local_count', 0),
                'vps_count': summary.get('vps_count', 0),
                'only_local': summary.get('only_local', 0),
                'only_vps': summary.get('only_vps', 0),
                'in_both': summary.get('in_both', 0)
            })

        # Add actions stats
        if 'local_actions' in result:
            actions = result['local_actions']
            metrics.update({
                'added_locally': actions.get('added', 0),
                'updated_locally': actions.get('updated', 0),
                'failed_locally': actions.get('failed', 0)
            })

        # Save metrics
        self._save_metrics(metrics)

        # Add to result
        result['metrics'] = metrics

        return result

    def _save_metrics(self, metrics: Dict):
        """Save metrics to file

        Args:
            metrics: Metrics dictionary to save
        """
        try:
            # Load existing metrics
            all_metrics = []
            if self.metrics_file.exists():
                with open(self.metrics_file) as f:
                    all_metrics = json.load(f)

            # Append new metrics
            all_metrics.append(metrics)

            # Keep last 100 syncs
            all_metrics = all_metrics[-100:]

            # Save
            self.metrics_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.metrics_file, 'w') as f:
                json.dump(all_metrics, f, indent=2)

        except Exception as e:
            print(f"⚠️  Failed to save metrics: {e}")

    def get_stats(self, last_n: int = 10) -> Dict:
        """Get sync statistics

        Args:
            last_n: Number of recent syncs to analyze

        Returns:
            Statistics dictionary
        """
        try:
            if not self.metrics_file.exists():
                return {"message": "No metrics available"}

            with open(self.metrics_file) as f:
                all_metrics = json.load(f)

            if not all_metrics:
                return {"message": "No metrics available"}

            # Get last N syncs
            recent = all_metrics[-last_n:]

            # Calculate stats
            total_syncs = len(recent)
            successful = sum(1 for m in recent if m.get('success'))
            failed = total_syncs - successful

            # Average duration
            durations = [m.get('duration_seconds', 0) for m in recent if m.get('duration_seconds')]
            avg_duration = sum(durations) / len(durations) if durations else 0

            # Total operations
            total_added = sum(m.get('added_locally', 0) for m in recent)
            total_updated = sum(m.get('updated_locally', 0) for m in recent)
            total_failed = sum(m.get('failed_locally', 0) for m in recent)

            # Strategy distribution
            strategies = {}
            for m in recent:
                strategy = m.get('strategy', 'unknown')
                strategies[strategy] = strategies.get(strategy, 0) + 1

            return {
                'last_n_syncs': total_syncs,
                'successful': successful,
                'failed': failed,
                'success_rate': round(successful / total_syncs * 100, 1) if total_syncs > 0 else 0,
                'avg_duration_seconds': round(avg_duration, 2),
                'total_added': total_added,
                'total_updated': total_updated,
                'total_failed': total_failed,
                'strategies_used': strategies
            }

        except Exception as e:
            return {"error": str(e)}

    def print_stats(self, last_n: int = 10):
        """Print sync statistics

        Args:
            last_n: Number of recent syncs to analyze
        """
        stats = self.get_stats(last_n)

        if 'message' in stats or 'error' in stats:
            print(f"📊 {stats.get('message') or stats.get('error')}")
            return

        print(f"\n📊 Sync Statistics (Last {stats['last_n_syncs']} syncs)")
        print(f"{'='*50}")
        print(f"Success rate: {stats['success_rate']}% ({stats['successful']}/{stats['last_n_syncs']})")
        print(f"Average duration: {stats['avg_duration_seconds']}s")
        print(f"\nOperations:")
        print(f"  Added locally: {stats['total_added']}")
        print(f"  Updated locally: {stats['total_updated']}")
        print(f"  Failed: {stats['total_failed']}")
        print(f"\nStrategies used:")
        for strategy, count in stats['strategies_used'].items():
            print(f"  {strategy}: {count}")
        print()
