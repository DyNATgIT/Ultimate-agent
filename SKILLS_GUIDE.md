# How to Use Skills from vercel-labs/skills

## What is skills.sh?

skills.sh is a CLI tool for managing AI agent skills. It supports 70+ agents including:
- Claude Code
- Cursor
- OpenCode
- Codex
- And many more

## How to Use

### 1. Install Node.js (if not installed)
```powershell
# Download from https://nodejs.org or:
winget install OpenJS.NodeJS.LTS
```

### 2. Search for Skills
```powershell
# Search interactively
npx skills find

# Search by keyword
npx skills find --query "frontend"
npx skills find --query "react"
npx skills find --query "typescript"
```

### 3. Install Skills
```powershell
# Install all skills from a repo
npx skills add vercel-labs/agent-skills

# Install specific skill
npx skills add vercel-labs/agent-skills --skill frontend-design

# Install from other repos
npx skills add user/repo-name
```

### 4. List Installed Skills
```powershell
npx skills list
```

### 5. Update Skills
```powershell
npx skills update
```

---

## Best Skills to Install

### For Our Agent

```powershell
# Frontend design guidelines
npx skills add vercel-labs/agent-skills --skill frontend-design

# TypeScript best practices
npx skills add vercel-labs/agent-skills --skill typescript

# React best practices
npx skills add vercel-labs/agent-skills --skill react

# Web design
npx skills add vercel-labs/agent-skills --skill web-design
```

### Popular Skill Repos

```powershell
# Vercel Labs (official)
npx skills add vercel-labs/agent-skills

# Community skills
npx skills find --query "python"
npx skills find --query "api"
npx skills find --query "database"
```

---

## How Skills Work

Skills are markdown files (SKILL.md) that contain:
- Instructions for specific tasks
- Best practices
- Code examples
- Patterns to follow

When installed, they're added to your agent's context so it knows how to do things properly.

---

## Adding Skills to Our Agent

After installing skills with npx, the skill files are stored locally. We can:

1. **Read them into our agent's context**
2. **Use them as system prompt additions**
3. **Reference them when answering questions**

### Example: Adding a skill to our agent

```python
# In our agent's system prompt
system_prompt = """
You are a helpful AI assistant.

When working with frontend code, follow these guidelines:
[Frontend design skill content here]

When writing TypeScript, follow these best practices:
[TypeScript skill content here]
"""
```

---

## Quick Start

```powershell
# 1. Install Node.js (if needed)
winget install OpenJS.NodeJS.LTS

# 2. Install some skills
npx skills add vercel-labs/agent-skills --skill frontend-design
npx skills add vercel-labs/agent-skills --skill typescript

# 3. List installed skills
npx skills list

# 4. Skills are now available for your agent to use!
```
