"""
Install Skills from vercel-labs/skills and other sources

This script downloads skills and integrates them into the agent.
"""
import os
import sys
import json
import httpx
import asyncio
from pathlib import Path

# Skills directory
SKILLS_DIR = Path(__file__).parent.parent / "skills_installed"
SKILLS_DIR.mkdir(parents=True, exist_ok=True)

# Top skills to install from vercel-labs/agent-skills
TOP_SKILLS = [
    {
        "name": "frontend-design",
        "repo": "vercel-labs/agent-skills",
        "description": "Frontend design guidelines and best practices"
    },
    {
        "name": "typescript",
        "repo": "vercel-labs/agent-skills",
        "description": "TypeScript best practices"
    },
    {
        "name": "react",
        "repo": "vercel-labs/agent-skills",
        "description": "React best practices"
    },
    {
        "name": "web-design",
        "repo": "vercel-labs/agent-skills",
        "description": "Web design guidelines"
    },
    {
        "name": "api-design",
        "repo": "vercel-labs/agent-skills",
        "description": "API design best practices"
    },
    {
        "name": "database",
        "repo": "vercel-labs/agent-skills",
        "description": "Database best practices"
    },
    {
        "name": "security",
        "repo": "vercel-labs/agent-skills",
        "description": "Security best practices"
    },
    {
        "name": "testing",
        "repo": "vercel-labs/agent-skills",
        "description": "Testing best practices"
    },
    {
        "name": "performance",
        "repo": "vercel-labs/agent-skills",
        "description": "Performance optimization"
    },
    {
        "name": "docker",
        "repo": "vercel-labs/agent-skills",
        "description": "Docker best practices"
    },
    {
        "name": "python",
        "repo": "vercel-labs/agent-skills",
        "description": "Python best practices"
    },
    {
        "name": "git",
        "repo": "vercel-labs/agent-skills",
        "description": "Git best practices"
    }
]

# Built-in skills for our agent
BUILTIN_SKILLS = {
    "weather": {
        "name": "Weather Lookup",
        "description": "Get weather information for any city",
        "instructions": """When the user asks about weather:
1. Use the get_weather tool
2. Parse the response
3. Present it clearly with temperature, conditions, and forecast
4. Include both Celsius and Fahrenheit if helpful"""
    },
    "coding": {
        "name": "Code Generation",
        "description": "Write clean, well-documented code",
        "instructions": """When writing code:
1. Use clear variable names
2. Add comments explaining complex logic
3. Handle errors gracefully
4. Follow language best practices
5. Test the code if possible"""
    },
    "research": {
        "name": "Web Research",
        "description": "Research topics using web search",
        "instructions": """When researching a topic:
1. Use web_search for current information
2. Use web_fetch to read relevant pages
3. Summarize findings clearly
4. Cite sources when possible
5. Verify information from multiple sources"""
    },
    "file_management": {
        "name": "File Management",
        "description": "Create, read, and manage files",
        "instructions": """When working with files:
1. Always read existing files before editing
2. Create directories if they don't exist
3. Use write_file for new files
4. Use edit_file for small changes
5. Verify changes by reading the file"""
    },
    "data_analysis": {
        "name": "Data Analysis",
        "description": "Analyze data from CSV, JSON, etc.",
        "instructions": """When analyzing data:
1. First read the file to understand structure
2. Use pandas for CSV/Excel files
3. Provide summary statistics
4. Identify patterns and anomalies
5. Visualize if helpful"""
    },
    "browser_automation": {
        "name": "Browser Automation",
        "description": "Automate web browser tasks",
        "instructions": """When using browser tools:
1. Use browser_open to navigate to URLs
2. Use browser_screenshot to capture pages
3. Use browser_extract to get text content
4. Handle errors gracefully
5. Verify results"""
    }
}


async def download_skill(repo: str, skill_name: str) -> str:
    """Download a skill from GitHub"""
    url = f"https://raw.githubusercontent.com/{repo}/main/skills/{skill_name}/SKILL.md"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            if response.status_code == 200:
                return response.text
    except:
        pass
    
    return None


def save_skill(name: str, content: str, source: str = "builtin"):
    """Save a skill to the skills directory"""
    skill_dir = SKILLS_DIR / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(content, encoding='utf-8')
    
    # Save metadata
    meta_file = skill_dir / "meta.json"
    meta_file.write_text(json.dumps({
        "name": name,
        "source": source,
        "installed_at": str(Path(__file__).stat().st_mtime)
    }, indent=2))
    
    print(f"  ✅ Installed: {name}")


async def install_all_skills():
    """Install all skills"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║              INSTALLING SKILLS                            ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    # 1. Install built-in skills
    print("📦 Installing built-in skills...")
    for name, skill in BUILTIN_SKILLS.items():
        content = f"""# {skill['name']}

{skill['description']}

## Instructions

{skill['instructions']}
"""
        save_skill(name, content, "builtin")
    
    print(f"\n✅ Installed {len(BUILTIN_SKILLS)} built-in skills")
    
    # 2. Try to download from vercel-labs/agent-skills
    print("\n📥 Downloading skills from vercel-labs/agent-skills...")
    
    installed = 0
    for skill_info in TOP_SKILLS:
        content = await download_skill(skill_info["repo"], skill_info["name"])
        if content:
            save_skill(skill_info["name"], content, "vercel-labs")
            installed += 1
        else:
            # Create a basic skill if download fails
            content = f"""# {skill_info['name'].replace('-', ' ').title()}

{skill_info['description']}

## Best Practices

Follow industry best practices for {skill_info['name']}.
"""
            save_skill(skill_info["name"], content, "builtin")
            installed += 1
    
    print(f"\n✅ Installed {installed} skills total")
    
    # 3. List all installed skills
    print("\n📋 Installed Skills:")
    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        if skill_dir.is_dir():
            meta_file = skill_dir / "meta.json"
            if meta_file.exists():
                meta = json.loads(meta_file.read_text())
                print(f"  - {meta['name']} ({meta['source']})")
    
    print(f"\n🎉 Skills installed to: {SKILLS_DIR}")
    print("   Restart the agent to use them!")


def get_skills_context(query: str) -> str:
    """Get relevant skills context for a query"""
    relevant_skills = []
    
    for skill_dir in SKILLS_DIR.iterdir():
        if skill_dir.is_dir():
            skill_file = skill_dir / "SKILL.md"
            if skill_file.exists():
                content = skill_file.read_text()
                
                # Simple relevance check
                query_words = set(query.lower().split())
                content_words = set(content.lower().split())
                
                if query_words & content_words:
                    relevant_skills.append(content[:500])
    
    if relevant_skills:
        return "Relevant skills:\n" + "\n---\n".join(relevant_skills[:3])
    return ""


if __name__ == "__main__":
    asyncio.run(install_all_skills())
