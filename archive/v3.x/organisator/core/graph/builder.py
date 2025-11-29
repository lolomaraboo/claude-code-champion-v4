"""
Dependency graph builder using networkx
"""

from pathlib import Path
from typing import Dict, List, Set
import networkx as nx

from organisator.core.types import FileInfo, DependencyEdge


class DependencyGraphBuilder:
    """Builds dependency graphs from parsed files"""

    def __init__(self, project_root: Path):
        """
        Initialize graph builder

        Args:
            project_root: Root directory of the project
        """
        self.project_root = project_root

    def build(
        self,
        files: List[FileInfo],
        dependencies: List[DependencyEdge]
    ) -> nx.DiGraph:
        """
        Build a directed graph from file dependencies

        Args:
            files: List of parsed file information
            dependencies: List of dependency edges

        Returns:
            Directed graph where nodes are files and edges are dependencies
        """
        graph = nx.DiGraph()

        # Add nodes (files)
        for file_info in files:
            graph.add_node(
                file_info.path,
                relative_path=file_info.relative_path,
                language=file_info.language.value,
                size=file_info.size_bytes,
                line_count=file_info.line_count,
                classes=file_info.classes,
                functions=file_info.functions,
            )

        # Add edges (dependencies)
        for dep in dependencies:
            if graph.has_node(dep.source) and graph.has_node(dep.target):
                graph.add_edge(
                    dep.source,
                    dep.target,
                    import_type=dep.import_type,
                    line_number=dep.line_number
                )

        return graph

    def find_circular_dependencies(self, graph: nx.DiGraph) -> List[List[Path]]:
        """
        Find all circular dependencies in the graph

        Args:
            graph: Dependency graph

        Returns:
            List of cycles, where each cycle is a list of file paths
        """
        try:
            # Find all simple cycles in the graph
            cycles = list(nx.simple_cycles(graph))
            return cycles
        except nx.NetworkXError:
            return []

    def find_orphan_files(
        self,
        graph: nx.DiGraph,
        all_files: List[FileInfo]
    ) -> List[Path]:
        """
        Find files that have no dependencies (neither importing nor imported)

        Args:
            graph: Dependency graph
            all_files: List of all files in the project

        Returns:
            List of orphaned file paths
        """
        orphans = []

        for file_info in all_files:
            file_path = file_info.path

            if not graph.has_node(file_path):
                # File not in graph means no dependencies at all
                orphans.append(file_path)
                continue

            # Check if file has any edges (incoming or outgoing)
            in_degree = graph.in_degree(file_path)
            out_degree = graph.out_degree(file_path)

            if in_degree == 0 and out_degree == 0:
                orphans.append(file_path)

        return orphans

    def compute_modules(self, graph: nx.DiGraph) -> Dict[str, List[Path]]:
        """
        Group files into modules based on directory structure

        Args:
            graph: Dependency graph

        Returns:
            Dictionary mapping module names to list of file paths
        """
        modules: Dict[str, List[Path]] = {}

        for node in graph.nodes():
            file_path = Path(node)

            try:
                relative_path = file_path.relative_to(self.project_root)

                # Module is the top-level directory
                if len(relative_path.parts) > 1:
                    module_name = relative_path.parts[0]
                else:
                    module_name = "root"

                if module_name not in modules:
                    modules[module_name] = []

                modules[module_name].append(file_path)

            except ValueError:
                # File not in project root, skip
                continue

        return modules

    def get_dependencies(
        self,
        graph: nx.DiGraph,
        file_path: Path
    ) -> Dict[str, List[Path]]:
        """
        Get all dependencies for a specific file

        Args:
            graph: Dependency graph
            file_path: File to get dependencies for

        Returns:
            Dictionary with 'incoming' and 'outgoing' dependencies
        """
        if not graph.has_node(file_path):
            return {'incoming': [], 'outgoing': []}

        incoming = list(graph.predecessors(file_path))
        outgoing = list(graph.successors(file_path))

        return {
            'incoming': incoming,
            'outgoing': outgoing
        }

    def compute_depth(self, graph: nx.DiGraph) -> int:
        """
        Compute the maximum depth of the dependency tree

        Args:
            graph: Dependency graph

        Returns:
            Maximum depth (number of hops in longest path)
        """
        if graph.number_of_nodes() == 0:
            return 0

        try:
            # Find longest path in DAG
            # Note: This only works if graph is acyclic
            # For cyclic graphs, we'll use an approximation

            if nx.is_directed_acyclic_graph(graph):
                longest_path = nx.dag_longest_path_length(graph)
                return longest_path
            else:
                # For cyclic graphs, use an approximation
                # based on average shortest path length
                try:
                    # Get largest strongly connected component
                    largest_scc = max(
                        nx.strongly_connected_components(graph),
                        key=len
                    )
                    subgraph = graph.subgraph(largest_scc)

                    # Estimate depth as average shortest path
                    if subgraph.number_of_nodes() > 1:
                        avg_path = nx.average_shortest_path_length(
                            subgraph.to_undirected()
                        )
                        return int(avg_path)

                except (nx.NetworkXError, ZeroDivisionError):
                    pass

                # Fallback: return 1
                return 1

        except (nx.NetworkXError, nx.NetworkXPointlessConcept):
            return 0

    def get_strongly_connected_components(
        self,
        graph: nx.DiGraph
    ) -> List[Set[Path]]:
        """
        Get all strongly connected components (groups of mutually dependent files)

        Args:
            graph: Dependency graph

        Returns:
            List of sets, each set containing mutually dependent files
        """
        try:
            sccs = list(nx.strongly_connected_components(graph))
            # Filter out single-node components (no cycles)
            return [scc for scc in sccs if len(scc) > 1]
        except nx.NetworkXError:
            return []

    def compute_complexity_metrics(self, graph: nx.DiGraph) -> Dict[str, float]:
        """
        Compute various complexity metrics for the dependency graph

        Args:
            graph: Dependency graph

        Returns:
            Dictionary of complexity metrics
        """
        num_nodes = graph.number_of_nodes()
        num_edges = graph.number_of_edges()

        metrics = {
            'num_files': num_nodes,
            'num_dependencies': num_edges,
            'density': 0.0,
            'avg_degree': 0.0,
            'max_in_degree': 0,
            'max_out_degree': 0,
        }

        if num_nodes == 0:
            return metrics

        # Graph density (actual edges / possible edges)
        possible_edges = num_nodes * (num_nodes - 1)
        metrics['density'] = num_edges / possible_edges if possible_edges > 0 else 0.0

        # Average degree
        total_degree = sum(dict(graph.degree()).values())
        metrics['avg_degree'] = total_degree / num_nodes

        # Max degrees
        if graph.nodes():
            in_degrees = dict(graph.in_degree())
            out_degrees = dict(graph.out_degree())

            metrics['max_in_degree'] = max(in_degrees.values()) if in_degrees else 0
            metrics['max_out_degree'] = max(out_degrees.values()) if out_degrees else 0

        return metrics

    def visualize_subgraph(
        self,
        graph: nx.DiGraph,
        center_file: Path,
        depth: int = 2
    ) -> nx.DiGraph:
        """
        Extract a subgraph around a specific file for visualization

        Args:
            graph: Full dependency graph
            center_file: File to center the subgraph on
            depth: How many hops away to include

        Returns:
            Subgraph containing nearby nodes
        """
        if not graph.has_node(center_file):
            return nx.DiGraph()

        # Get nodes within depth hops (both directions)
        nodes_to_include = {center_file}

        # BFS outward from center
        current_level = {center_file}
        for _ in range(depth):
            next_level = set()
            for node in current_level:
                # Add predecessors and successors
                next_level.update(graph.predecessors(node))
                next_level.update(graph.successors(node))
            nodes_to_include.update(next_level)
            current_level = next_level

        return graph.subgraph(nodes_to_include).copy()
