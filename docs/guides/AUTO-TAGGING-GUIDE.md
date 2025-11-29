# AI-Powered Auto-Tagging Guide

**ClaudeCodeChampion** now includes intelligent AI-powered auto-tagging that uses OpenAI's GPT models to automatically analyze memory content and suggest relevant tags.

## 🎯 Overview

The auto-tagging system:
- **Analyzes** memory content using GPT-4o-mini (or custom model)
- **Suggests** relevant tags based on content, type, and existing vocabulary
- **Learns** from your existing tag patterns
- **Provides** confidence scores and reasoning for suggestions
- **Supports** batch processing and selective application

## 🔧 Setup

### 1. Install Dependencies

The OpenAI package should already be installed:

```bash
pip install openai>=1.12.0
```

### 2. Set OpenAI API Key

You need an OpenAI API key to use auto-tagging:

```bash
# Set for current session
export OPENAI_API_KEY='your-api-key-here'

# Or add to your shell profile (~/.bashrc or ~/.zshrc)
echo 'export OPENAI_API_KEY="your-api-key-here"' >> ~/.bashrc
source ~/.bashrc
```

To get an API key:
1. Visit https://platform.openai.com/api-keys
2. Create a new secret key
3. Copy and save it securely

### 3. Verify Setup

```bash
# Check if module is available
python3 -c "from auto_tagger import AutoTagger; print('✅ Auto-tagger ready')"

# Check if API key is set
python3 -c "import os; print('✅ API key set' if os.getenv('OPENAI_API_KEY') else '❌ No API key')"
```

## 📖 CLI Usage

### Basic Commands

#### Suggest Tags for Specific Memory

```bash
# Get suggestions (preview only)
python3 mem0_bridge.py auto-tag --id <memory_id>

# Apply suggestions automatically
python3 mem0_bridge.py auto-tag --id <memory_id> --apply
```

#### Process All Untagged Memories

```bash
# Preview suggestions for untagged memories
python3 mem0_bridge.py auto-tag --untagged-only

# Apply tags to all untagged memories
python3 mem0_bridge.py auto-tag --untagged-only --apply
```

#### Process All Memories

```bash
# Preview suggestions for ALL memories
python3 mem0_bridge.py auto-tag --all

# Apply tags to ALL memories (merge with existing)
python3 mem0_bridge.py auto-tag --all --apply
```

### Advanced Options

#### Custom AI Model

```bash
# Use GPT-4 instead of default gpt-4o-mini
python3 mem0_bridge.py auto-tag --all --model gpt-4
```

#### Limit Number of Tags

```bash
# Suggest max 3 tags per memory (default: 4)
python3 mem0_bridge.py auto-tag --all --max-tags 3 --apply
```

#### Combined Example

```bash
# Process untagged, use GPT-4, max 3 tags, apply immediately
python3 mem0_bridge.py auto-tag --untagged-only --model gpt-4 --max-tags 3 --apply
```

## 🎨 How It Works

### 1. Content Analysis

The AI analyzes memory content considering:
- **Content**: The actual text of the memory
- **Type**: Memory type (decision, pattern, context, issue, general)
- **Vocabulary**: Your existing tags to maintain consistency

### 2. Tag Suggestion

The system suggests tags based on:
- **Priority**: urgent, high-priority, critical, low-priority
- **Status**: todo, in-progress, done, blocked, wip
- **Area**: auth, api, ui, database, testing, docs
- **Type**: bug, feature, refactor, performance, security
- **Phase**: mvp, v1, v2, beta, production

### 3. Confidence Scoring

Each suggestion includes:
- **Confidence**: 0.0-1.0 score (0.8+ is high confidence)
- **Reasoning**: Brief explanation of why these tags fit
- **Decay**: Lower-ranked tags get lower confidence scores

### 4. Application

When `--apply` is used:
- Tags are **merged** with existing tags (not replaced)
- No duplicates are created
- Tags are stored in local `.mem0/projects/{project}/tags.json`

## 📊 Output Format

### Preview Mode (without --apply)

```
🤖 AI Auto-Tagger initialized (model: gpt-4o-mini)

📋 Fetching untagged memories...
   Found 12 untagged memories

[1/12] Analyzing: Critical security vulnerability found in auth module...
           Tags: security, urgent, bug, auth

[2/12] Analyzing: Implemented JWT token refresh with sliding window...
           Tags: auth, feature, security, api

============================================================
📊 Auto-Tagging Results:

Memory: Critical security vulnerability found in auth module...
  Suggested: security, urgent, bug, auth
  Confidence: 92%
  Reasoning: Security issue requiring immediate attention in authentication system
  ℹ️  Use --apply to apply these tags

Memory: Implemented JWT token refresh with sliding window...
  Suggested: auth, feature, security, api
  Confidence: 88%
  Reasoning: New authentication feature implementation
  ℹ️  Use --apply to apply these tags

============================================================
✅ Processed: 12/12 memories

ℹ️  To apply these tags, run again with --apply flag
```

### Apply Mode (with --apply)

```
Memory: Critical security vulnerability found in auth module...
  Suggested: security, urgent, bug, auth
  Confidence: 92%
  Reasoning: Security issue requiring immediate attention
  ✅ Applied tags

============================================================
✅ Processed: 12/12 memories
🏷️  Applied tags to: 12 memories
```

## 🌐 Dashboard API

The auto-tagging feature is also available via the web dashboard API.

### Endpoint

```
POST /api/projects/{project_name}/auto-tag
```

### Request Body

```json
{
  "memory_ids": ["mem-123", "mem-456"],  // Optional: specific memories
  "all": false,                           // Or process all memories
  "untagged_only": true,                  // Or only untagged
  "apply": true,                          // Apply tags automatically
  "model": "gpt-4o-mini",                 // AI model to use
  "max_tags": 4                           // Max tags per memory
}
```

### Response

```json
{
  "success": true,
  "processed": 12,
  "applied": 12,
  "model": "gpt-4o-mini",
  "results": [
    {
      "memory_id": "mem-123",
      "content": "Critical security vulnerability...",
      "suggested_tags": ["security", "urgent", "bug", "auth"],
      "confidence": 0.92,
      "reasoning": "Security issue requiring immediate attention",
      "applied": true
    }
  ]
}
```

### Example with curl

```bash
curl -X POST http://localhost:8000/api/projects/MyProject/auto-tag \
  -H "Content-Type: application/json" \
  -d '{
    "untagged_only": true,
    "apply": true,
    "max_tags": 3
  }'
```

## 💡 Best Practices

### 1. Start Small

Process a few memories first to see suggestions:

```bash
# Test on one memory
python3 mem0_bridge.py auto-tag --id <memory_id>
```

### 2. Review Before Applying

Always review suggestions before applying:

```bash
# Preview first
python3 mem0_bridge.py auto-tag --untagged-only

# Then apply if satisfied
python3 mem0_bridge.py auto-tag --untagged-only --apply
```

### 3. Use Existing Vocabulary

The system prefers tags from your existing vocabulary for consistency. Build a good foundation first:

```bash
# Tag some memories manually first
python3 mem0_bridge.py add-tags --id <id> --tags feature,api,v1
```

### 4. Optimize Costs

Use the default `gpt-4o-mini` model for cost-effectiveness:
- **gpt-4o-mini**: ~$0.15 per 1M input tokens (recommended)
- **gpt-4**: ~$30 per 1M input tokens (higher quality)

For 100 memories (~20k tokens):
- gpt-4o-mini: ~$0.003
- gpt-4: ~$0.60

### 5. Batch Process

Process multiple memories at once for efficiency:

```bash
# More efficient than one-by-one
python3 mem0_bridge.py auto-tag --untagged-only --apply
```

## 🔍 Troubleshooting

### API Key Not Set

```
❌ Error: OPENAI_API_KEY environment variable not set
```

**Solution**: Set your API key as shown in Setup section.

### Module Not Found

```
❌ Error: auto_tagger module not found
```

**Solution**: Ensure `auto_tagger.py` is in the ClaudeCodeChampion directory.

### API Rate Limit

```
❌ API Error: Rate limit exceeded
```

**Solution**: Wait a few minutes or upgrade your OpenAI plan.

### Low Quality Suggestions

**Solutions**:
1. Use `gpt-4` instead of `gpt-4o-mini` for better quality
2. Build a better existing tag vocabulary
3. Adjust `max_tags` to get fewer, more focused suggestions

### Duplicate Tags

Auto-tagging automatically avoids duplicates. Tags are merged, not replaced.

## 📈 Performance

### Speed

- **Single memory**: ~1-2 seconds
- **Batch (10 memories)**: ~5-10 seconds
- **Batch (100 memories)**: ~50-100 seconds

### Cost Estimates

Based on OpenAI pricing (as of 2025):

| Memories | Model | Estimated Cost |
|----------|-------|----------------|
| 10 | gpt-4o-mini | ~$0.0003 |
| 100 | gpt-4o-mini | ~$0.003 |
| 1000 | gpt-4o-mini | ~$0.03 |
| 10 | gpt-4 | ~$0.06 |
| 100 | gpt-4 | ~$0.60 |

*Actual costs may vary based on content length*

## 🧪 Testing

Run tests to verify the auto-tagging system:

```bash
# Run auto-tagger tests
pytest tests/test_auto_tagger.py -v

# All tests including auto-tagging (15 new tests)
./test_all.sh
```

## 🎯 Examples

### Example 1: Tag Security Issues

```bash
# Add a security-related memory
python3 mem0_bridge.py add -c "Found SQL injection vulnerability in user login endpoint" -t issue

# Get the memory ID from output
# Then auto-tag it
python3 mem0_bridge.py auto-tag --id <memory_id> --apply

# Expected tags: security, urgent, bug, api
```

### Example 2: Batch Tag New Features

```bash
# Add several feature memories
python3 mem0_bridge.py add -c "Implemented dark mode toggle" -t feature
python3 mem0_bridge.py add -c "Added real-time notifications" -t feature
python3 mem0_bridge.py add -c "Created admin dashboard" -t feature

# Auto-tag all untagged
python3 mem0_bridge.py auto-tag --untagged-only --apply
```

### Example 3: Re-tag Everything with Better AI

```bash
# Use GPT-4 for highest quality tags
python3 mem0_bridge.py auto-tag --all --model gpt-4 --max-tags 3 --apply
```

## 🔗 Integration

### With Existing Workflows

Auto-tagging integrates seamlessly:

```bash
# 1. Add memory
python3 mem0_bridge.py add -c "New feature implemented" -t feature

# 2. Auto-tag it
python3 mem0_bridge.py auto-tag --untagged-only --apply

# 3. Search by auto-generated tags
python3 mem0_bridge.py tags search --tags feature

# 4. Export with tags
python3 mem0_bridge.py export
```

### With MCP/Claude Code

Auto-tagging works with MCP tools:
- Use `mcp__mem0__add_memory` to add memories
- Use CLI auto-tag to process them
- Tags appear in all MCP queries

## 📚 References

- **OpenAI API**: https://platform.openai.com/docs
- **Pricing**: https://openai.com/pricing
- **Models**: https://platform.openai.com/docs/models

## 🆘 Support

Issues with auto-tagging:
1. Check OpenAI API status: https://status.openai.com
2. Verify API key: `echo $OPENAI_API_KEY`
3. Test module: `python3 auto_tagger.py`
4. Check logs for detailed errors
5. Create an issue in the repository

---

**Added in Version 3.0** - AI-Powered Auto-Tagging
**Last Updated**: 2025-11-12
**Status**: Production Ready ✅
