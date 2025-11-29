#!/usr/bin/env python3
"""
Advanced Pattern Detection for NotebookLM Content
Enhanced detection with scoring, context awareness, and smart categorization
"""

import re
from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class DetectionPattern:
    """Pattern for detecting tools/concepts"""
    name: str
    patterns: List[str]
    category: str
    priority_base: str  # high, medium, low
    score_multiplier: float
    context_keywords: List[str]  # Boost score if these are nearby


class AdvancedPatternDetector:
    """Advanced pattern detection with scoring and context awareness"""

    def __init__(self):
        self.tool_patterns = self._initialize_tool_patterns()
        self.framework_patterns = self._initialize_framework_patterns()
        self.concept_patterns = self._initialize_concept_patterns()

    def _initialize_tool_patterns(self) -> Dict[str, DetectionPattern]:
        """Initialize comprehensive tool detection patterns"""
        return {
            # DevOps & Infrastructure
            'docker': DetectionPattern(
                name='Docker',
                patterns=[r'\bdocker\b', r'\bcontaineriz', r'\bimage build', r'\bdockerfile\b'],
                category='devops',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['deploy', 'production', 'microservice', 'container']
            ),
            'kubernetes': DetectionPattern(
                name='Kubernetes',
                patterns=[r'\bkubernetes\b', r'\bk8s\b', r'\bkubectl\b', r'\bhelm\b', r'\borchestration\b'],
                category='devops',
                priority_base='high',
                score_multiplier=1.3,
                context_keywords=['cluster', 'pod', 'deployment', 'scaling']
            ),
            'terraform': DetectionPattern(
                name='Terraform',
                patterns=[r'\bterraform\b', r'\biac\b', r'\binfrastructure.as.code\b'],
                category='devops',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['aws', 'cloud', 'provision']
            ),

            # CI/CD
            'github-actions': DetectionPattern(
                name='GitHub Actions',
                patterns=[r'\bgithub.actions\b', r'\b\.github/workflows\b', r'\bworkflow automation\b'],
                category='cicd',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['ci', 'cd', 'automation', 'pipeline']
            ),
            'gitlab-ci': DetectionPattern(
                name='GitLab CI',
                patterns=[r'\bgitlab.ci\b', r'\b\.gitlab-ci\.yml\b'],
                category='cicd',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['ci', 'cd', 'pipeline']
            ),

            # Testing
            'pytest': DetectionPattern(
                name='pytest',
                patterns=[r'\bpytest\b', r'\btest.framework\b', r'\bunit.test'],
                category='testing',
                priority_base='high',
                score_multiplier=1.3,
                context_keywords=['tdd', 'coverage', 'quality', 'test']
            ),
            'jest': DetectionPattern(
                name='Jest',
                patterns=[r'\bjest\b', r'\bjavascript.test'],
                category='testing',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['react', 'node', 'frontend']
            ),

            # Monitoring & Observability
            'prometheus': DetectionPattern(
                name='Prometheus',
                patterns=[r'\bprometheus\b', r'\bmetrics.collection\b'],
                category='monitoring',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['monitoring', 'alert', 'grafana', 'observability']
            ),
            'grafana': DetectionPattern(
                name='Grafana',
                patterns=[r'\bgrafana\b', r'\bdashboard.visual', r'\bdata.visual'],
                category='monitoring',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['prometheus', 'monitoring', 'metrics']
            ),
            'datadog': DetectionPattern(
                name='Datadog',
                patterns=[r'\bdatadog\b', r'\bapm\b', r'\bapplication.monitoring\b'],
                category='monitoring',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['monitoring', 'apm', 'traces']
            ),

            # AI/LLM
            'claude-api': DetectionPattern(
                name='Claude API',
                patterns=[r'\bclaude\b', r'\banthrop', r'\bclaude.ai\b'],
                category='ai',
                priority_base='high',
                score_multiplier=1.4,
                context_keywords=['llm', 'ai', 'prompt', 'generation']
            ),
            'openai': DetectionPattern(
                name='OpenAI API',
                patterns=[r'\bopenai\b', r'\bgpt-\d', r'\bChatGPT\b'],
                category='ai',
                priority_base='high',
                score_multiplier=1.3,
                context_keywords=['llm', 'ai', 'prompt']
            ),
            'langchain': DetectionPattern(
                name='LangChain',
                patterns=[r'\blangchain\b', r'\bllm.chain', r'\bllm.framework\b'],
                category='ai',
                priority_base='medium',
                score_multiplier=1.2,
                context_keywords=['llm', 'rag', 'agent']
            ),
            'mcp': DetectionPattern(
                name='Model Context Protocol',
                patterns=[r'\bmcp\b', r'\bmodel.context.protocol\b', r'\bcontext.protocol\b'],
                category='ai',
                priority_base='high',
                score_multiplier=1.4,
                context_keywords=['llm', 'anthropic', 'context']
            ),

            # Productivity & Knowledge Management
            'notion': DetectionPattern(
                name='Notion API',
                patterns=[r'\bnotion\b', r'\bnotion.api\b', r'\bnotion.integration\b'],
                category='productivity',
                priority_base='high',
                score_multiplier=1.3,
                context_keywords=['knowledge', 'documentation', 'workspace']
            ),
            'obsidian': DetectionPattern(
                name='Obsidian',
                patterns=[r'\bobsidian\b', r'\bmarkdown.vault\b'],
                category='productivity',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['knowledge', 'note', 'markdown']
            ),

            # Caching & Databases
            'redis': DetectionPattern(
                name='Redis',
                patterns=[r'\bredis\b', r'\bin-memory.cache\b', r'\bkey-value.store\b'],
                category='database',
                priority_base='medium',
                score_multiplier=1.2,
                context_keywords=['cache', 'performance', 'session']
            ),
            'postgresql': DetectionPattern(
                name='PostgreSQL',
                patterns=[r'\bpostgres', r'\bpsql\b', r'\bpostgresql\b'],
                category='database',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['database', 'sql', 'relational']
            ),
            'mongodb': DetectionPattern(
                name='MongoDB',
                patterns=[r'\bmongo', r'\bnosql\b'],
                category='database',
                priority_base='medium',
                score_multiplier=1.0,
                context_keywords=['database', 'document', 'nosql']
            ),

            # Communication
            'slack': DetectionPattern(
                name='Slack Integration',
                patterns=[r'\bslack\b', r'\bslack.bot\b', r'\bslack.webhook\b'],
                category='communication',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['notification', 'alert', 'webhook']
            ),
            'discord': DetectionPattern(
                name='Discord',
                patterns=[r'\bdiscord\b', r'\bdiscord.bot\b'],
                category='communication',
                priority_base='low',
                score_multiplier=0.9,
                context_keywords=['notification', 'bot']
            ),
        }

    def _initialize_framework_patterns(self) -> Dict[str, DetectionPattern]:
        """Initialize framework detection patterns"""
        return {
            'react': DetectionPattern(
                name='React',
                patterns=[r'\breact\b', r'\bjsx\b', r'\bcomponent', r'\bhooks?\b'],
                category='frontend',
                priority_base='medium',
                score_multiplier=1.1,
                context_keywords=['frontend', 'ui', 'web']
            ),
            'fastapi': DetectionPattern(
                name='FastAPI',
                patterns=[r'\bfastapi\b', r'\bpydantic\b', r'\basync.api\b'],
                category='backend',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['python', 'api', 'rest']
            ),
            'nextjs': DetectionPattern(
                name='Next.js',
                patterns=[r'\bnext\.js\b', r'\bnextjs\b'],
                category='frontend',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['react', 'ssr', 'vercel']
            ),
        }

    def _initialize_concept_patterns(self) -> Dict[str, DetectionPattern]:
        """Initialize concept/practice detection patterns"""
        return {
            'microservices': DetectionPattern(
                name='Microservices Architecture',
                patterns=[r'\bmicroservice', r'\bservice.mesh\b', r'\bdistributed.system\b'],
                category='architecture',
                priority_base='high',
                score_multiplier=1.3,
                context_keywords=['docker', 'kubernetes', 'api']
            ),
            'event-driven': DetectionPattern(
                name='Event-Driven Architecture',
                patterns=[r'\bevent.driven\b', r'\bevent.bus\b', r'\bmessage.queue\b'],
                category='architecture',
                priority_base='high',
                score_multiplier=1.2,
                context_keywords=['async', 'kafka', 'rabbitmq']
            ),
            'ci-cd': DetectionPattern(
                name='CI/CD Pipeline',
                patterns=[r'\bci/cd\b', r'\bpipeline\b', r'\bcontinuous.integration\b'],
                category='devops',
                priority_base='high',
                score_multiplier=1.3,
                context_keywords=['automation', 'deployment', 'testing']
            ),
        }

    def detect_with_scoring(self, content: str, context_window: int = 100) -> List[Dict]:
        """
        Detect patterns with advanced scoring

        Returns list of detections with scores
        """
        detections = []
        content_lower = content.lower()

        # Combine all pattern types
        all_patterns = {
            **self.tool_patterns,
            **self.framework_patterns,
            **self.concept_patterns
        }

        for key, pattern_obj in all_patterns.items():
            matches = []

            # Find all matches for this pattern
            for pattern in pattern_obj.patterns:
                found = list(re.finditer(pattern, content_lower, re.IGNORECASE))
                matches.extend(found)

            if not matches:
                continue

            # Calculate score based on:
            # 1. Number of mentions
            # 2. Context keywords nearby
            # 3. Pattern multiplier

            mention_count = len(matches)
            context_boost = 0

            # Check context around matches
            for match in matches:
                start = max(0, match.start() - context_window)
                end = min(len(content), match.end() + context_window)
                context = content_lower[start:end]

                # Count context keywords
                for keyword in pattern_obj.context_keywords:
                    if keyword in context:
                        context_boost += 0.2

            # Calculate final score (0-10 scale)
            base_score = min(mention_count * 2, 5)  # Max 5 from mentions
            context_score = min(context_boost, 3)    # Max 3 from context
            multiplier_bonus = pattern_obj.score_multiplier - 1.0  # Convert multiplier to bonus

            final_score = (base_score + context_score) * (1 + multiplier_bonus)
            final_score = min(final_score, 10)  # Cap at 10

            # Determine priority based on score
            if final_score >= 7:
                priority = 'critical'
            elif final_score >= 5:
                priority = 'high'
            elif final_score >= 3:
                priority = 'medium'
            else:
                priority = 'low'

            detections.append({
                'tool': pattern_obj.name,
                'category': pattern_obj.category,
                'mentions': mention_count,
                'score': round(final_score, 2),
                'priority': priority,
                'reason': f"{pattern_obj.name} mentioned {mention_count} time(s) with relevant context"
            })

        # Sort by score descending
        detections.sort(key=lambda x: x['score'], reverse=True)

        return detections
