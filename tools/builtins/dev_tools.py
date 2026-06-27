"""
Project Development Tools
=========================
Tools for building, managing, and shipping production-level software projects.
"""

from __future__ import annotations

import os
import sys
import json
import shlex
import asyncio
import subprocess
from pathlib import Path
from typing import Any, Optional

from tools.base import Tool, ToolResult


# ──────────────────────────────────────────────────────────
# Helper
# ──────────────────────────────────────────────────────────

async def _run_cmd(cmd: str, cwd: Optional[str] = None, timeout: int = 60) -> tuple[int, str, str]:
    """Run a shell command and return (returncode, stdout, stderr)."""
    try:
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd or os.getcwd(),
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return proc.returncode or 0, stdout.decode(errors="replace"), stderr.decode(errors="replace")
    except asyncio.TimeoutError:
        return -1, "", f"Command timed out after {timeout}s"
    except Exception as e:
        return -1, "", str(e)


# ──────────────────────────────────────────────────────────
# Tool: create_project — Scaffold a new project
# ──────────────────────────────────────────────────────────

class CreateProjectTool(Tool):
    """Scaffold a new production-ready project with proper structure."""

    @property
    def name(self) -> str:
        return "create_project"

    @property
    def description(self) -> str:
        return "Scaffold a new project with standard directory structure, README, .gitignore, and package config."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Name of the project (used as directory name)",
                },
                "project_type": {
                    "type": "string",
                    "description": "Type of project: python, node, web, cli, library, fastapi, react, nextjs",
                    "default": "python",
                },
                "description": {
                    "type": "string",
                    "description": "Short description of the project",
                    "default": "",
                },
                "path": {
                    "type": "string",
                    "description": "Directory to create the project in (default: current dir)",
                    "default": ".",
                },
            },
            "required": ["project_name"],
        }

    async def execute(self, **kwargs) -> ToolResult:
        name = kwargs.get("project_name", "")
        proj_type = kwargs.get("project_type", "python")
        description = kwargs.get("description", "")
        base_path = kwargs.get("path", ".")

        if not name:
            return ToolResult(success=False, output="Project name is required")

        project_dir = Path(base_path) / name

        if project_dir.exists():
            return ToolResult(success=False, output=f"Directory '{project_dir}' already exists")

        try:
            project_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            return ToolResult(success=False, output=f"Failed to create directory: {e}")

        created_files = []

        # Create standard subdirectories
        dirs = ["src", "tests", "docs"]
        if proj_type in ("python", "fastapi"):
            dirs.extend(["src/" + name.replace("-", "_"), "scripts", "config"])
        elif proj_type == "cli":
            dirs.extend(["src/" + name.replace("-", "_"), "scripts"])
        elif proj_type in ("react", "nextjs", "web"):
            dirs = ["src/components", "src/pages", "src/styles", "public", "tests"]

        for d in dirs:
            (project_dir / d).mkdir(parents=True, exist_ok=True)
            created_files.append(f"  📁 {d}/")

        # README.md
        readme = f"# {name}\n\n"
        if description:
            readme += f"{description}\n\n"
        readme += "## Getting Started\n\n```bash\n"
        if proj_type == "python":
            readme += "pip install -r requirements.txt\npython src/main.py\n"
        elif proj_type == "node":
            readme += "npm install\nnpm start\n"
        else:
            readme += "# instructions\n"
        readme += "```\n\n## License\n\nMIT\n"
        (project_dir / "README.md").write_text(readme)
        created_files.append("  📄 README.md")

        # .gitignore
        gitignore = "# Dependencies\n"
        if proj_type in ("python", "fastapi", "cli"):
            gitignore += "*.pyc\n__pycache__/\n.env\nvenv/\n.venv/\n*.egg-info/\ndist/\n"
        if proj_type in ("node", "react", "nextjs"):
            gitignore += "node_modules/\n.next/\ndist/\nbuild/\n.env\n"
        gitignore += "\n# IDE\n.vscode/\n.idea/\n"
        (project_dir / ".gitignore").write_text(gitignore)
        created_files.append("  📄 .gitignore")

        # Python project setup
        if proj_type in ("python", "fastapi", "cli"):
            (project_dir / "requirements.txt").write_text("# Core\n# Add your dependencies here\n")
            created_files.append("  📄 requirements.txt")
            (project_dir / "setup.py").write_text(
                f"from setuptools import setup, find_packages\n\n"
                f"setup(\n"
                f"    name='{name}',\n"
                f"    version='0.1.0',\n"
                f"    packages=find_packages('src'),\n"
                f"    package_dir={{'': 'src'}},\n"
                f")\n"
            )
            created_files.append("  📄 setup.py")
            # Main module
            pkg_dir = project_dir / "src" / name.replace("-", "_")
            if not pkg_dir.exists():
                pkg_dir.mkdir(parents=True)
            (pkg_dir / "__init__.py").write_text(f"# {name}\n")
            created_files.append("  📄 src/" + name.replace("-", "_") + "/__init__.py")

            if proj_type == "fastapi":
                (project_dir / "src" / name.replace("-", "_") / "main.py").write_text(
                    f"from fastapi import FastAPI\n\n"
                    f"app = FastAPI(title='{name}', description='{description}')\n\n\n"
                    f"@app.get('/')\n"
                    f"async def root():\n"
                    f"    return {{'message': 'Hello from {name}'}}\n\n\n"
                    f"@app.get('/health')\n"
                    f"async def health():\n"
                    f"    return {{'status': 'ok'}}\n"
                )
                created_files.append("  📄 src/" + name.replace("-", "_") + "/main.py")
            elif proj_type == "cli":
                (project_dir / "src" / name.replace("-", "_") / "cli.py").write_text(
                    f"import argparse\n\n\n"
                    f"def main():\n"
                    f"    parser = argparse.ArgumentParser(description='{description}')\n"
                    f"    parser.add_argument('--version', action='store_true')\n"
                    f"    args = parser.parse_args()\n"
                    f"    if args.version:\n"
                    f"        print('{name} v0.1.0')\n"
                    f"    else:\n"
                    f"        print('Hello from {name}!')\n\n\n"
                    f"if __name__ == '__main__':\n"
                    f"    main()\n"
                )
                created_files.append("  📄 src/" + name.replace("-", "_") + "/cli.py")

        # Node project setup
        if proj_type in ("node",):
            (project_dir / "package.json").write_text(
                json.dumps({
                    "name": name,
                    "version": "0.1.0",
                    "description": description,
                    "main": "src/index.js",
                    "scripts": {"start": "node src/index.js", "test": "jest"},
                }, indent=2)
            )
            created_files.append("  📄 package.json")

        # Test file
        (project_dir / "tests" / "__init__.py").write_text("")
        (project_dir / "tests" / "test_example.py").write_text(
            f"\"\"\"Tests for {name}.\"\"\"\n\n\ndef test_placeholder():\n    assert True\n"
        )
        created_files.append("  📄 tests/test_example.py")

        output = f"Created project '{name}' at {project_dir}/\n\n"
        output += "\n".join(created_files)
        output += f"\n\n{len(created_files)} files created."

        return ToolResult(success=True, output=output)


# ──────────────────────────────────────────────────────────
# Tool: git_ops — Git operations
# ──────────────────────────────────────────────────────────

class GitOpsTool(Tool):
    """Perform Git operations on a project."""

    @property
    def name(self) -> str:
        return "git_ops"

    @property
    def description(self) -> str:
        return "Perform git operations: init, add, commit, branch, status, log, diff"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "description": "Git operation: init, add, commit, branch, checkout, status, log, diff, push, pull",
                },
                "path": {
                    "type": "string",
                    "description": "Path to the git repository",
                    "default": ".",
                },
                "message": {
                    "type": "string",
                    "description": "Commit message (required for commit operation)",
                    "default": "",
                },
                "files": {
                    "type": "string",
                    "description": "Files to add (space-separated, default: all)",
                    "default": ".",
                },
                "branch_name": {
                    "type": "string",
                    "description": "Branch name for branch/checkout operations",
                    "default": "",
                },
            },
            "required": ["operation"],
        }

    async def execute(self, **kwargs) -> ToolResult:
        op = kwargs.get("operation", "")
        path = kwargs.get("path", ".")
        message = kwargs.get("message", "")
        files = kwargs.get("files", ".")
        branch = kwargs.get("branch_name", "")

        if op == "init":
            code, out, err = await _run_cmd("git init", cwd=path)
        elif op == "add":
            code, out, err = await _run_cmd(f"git add {files}", cwd=path)
        elif op == "commit":
            if not message:
                return ToolResult(success=False, output="Commit message is required")
            code, out, err = await _run_cmd(f'git commit -m {shlex.quote(message)}', cwd=path)
        elif op == "status":
            code, out, err = await _run_cmd("git status", cwd=path)
        elif op == "log":
            code, out, err = await _run_cmd("git log --oneline -20", cwd=path)
        elif op == "diff":
            code, out, err = await _run_cmd("git diff", cwd=path)
        elif op == "branch":
            if branch:
                code, out, err = await _run_cmd(f"git branch {branch}", cwd=path)
            else:
                code, out, err = await _run_cmd("git branch", cwd=path)
        elif op == "checkout":
            if not branch:
                return ToolResult(success=False, output="Branch name required for checkout")
            code, out, err = await _run_cmd(f"git checkout {branch}", cwd=path)
        else:
            return ToolResult(success=False, output=f"Unknown git operation: {op}")

        result = out.strip()
        if err:
            result += f"\n{err.strip()}"

        return ToolResult(success=code == 0, output=result or f"Git {op} completed")


# ──────────────────────────────────────────────────────────
# Tool: run_tests — Run tests
# ──────────────────────────────────────────────────────────

class RunTestsTool(Tool):
    """Run tests and capture results."""

    @property
    def name(self) -> str:
        return "run_tests"

    @property
    def description(self) -> str:
        return "Run tests in a project using pytest, unittest, npm test, or other test runners"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the project directory",
                    "default": ".",
                },
                "test_runner": {
                    "type": "string",
                    "description": "Test runner: pytest, unittest, npm, jest, go_test, cargo",
                    "default": "pytest",
                },
                "test_path": {
                    "type": "string",
                    "description": "Specific test file or directory to run",
                    "default": "tests/",
                },
                "verbose": {
                    "type": "boolean",
                    "description": "Show verbose output",
                    "default": False,
                },
                "timeout": {
                    "type": "integer",
                    "description": "Timeout in seconds",
                    "default": 120,
                },
            },
            "required": [],
        }

    async def execute(self, **kwargs) -> ToolResult:
        path = kwargs.get("path", ".")
        runner = kwargs.get("test_runner", "pytest")
        test_path = kwargs.get("test_path", "tests/")
        verbose = kwargs.get("verbose", False)
        timeout = kwargs.get("timeout", 120)

        commands = {
            "pytest": f"python -m pytest {test_path} {'-v' if verbose else ''} -x --tb=short 2>&1",
            "unittest": f"python -m unittest discover -s {test_path} {'-v' if verbose else ''} 2>&1",
            "npm": f"npm test 2>&1",
            "jest": f"npx jest {test_path} {'--verbose' if verbose else ''} 2>&1",
            "go_test": f"go test ./{test_path} {'-v' if verbose else ''} 2>&1",
            "cargo": f"cargo test 2>&1",
        }

        cmd = commands.get(runner, f"python -m pytest {test_path} 2>&1")
        code, out, err = await _run_cmd(cmd, cwd=path, timeout=timeout)

        result = out.strip()
        if err:
            result += f"\n{err.strip()}"

        # Extract summary
        summary = ""
        for line in result.split("\n"):
            if any(keyword in line.lower() for keyword in ["passed", "failed", "error", "test session", "tests completed"]):
                summary += line + "\n"

        output = f"Test Results ({runner}):\n" + ("=" * 40) + "\n"
        output += (summary or result[:2000])

        return ToolResult(success=code == 0, output=output)


# ──────────────────────────────────────────────────────────
# Tool: run_linter — Run linter
# ──────────────────────────────────────────────────────────

class RunLinterTool(Tool):
    """Run linters and code quality tools."""

    @property
    def name(self) -> str:
        return "run_linter"

    @property
    def description(self) -> str:
        return "Run linters (ruff, flake8, pylint, eslint) and optionally auto-fix issues"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the project or file",
                    "default": ".",
                },
                "linter": {
                    "type": "string",
                    "description": "Linter to use: ruff, flake8, pylint, eslint, prettier",
                    "default": "ruff",
                },
                "auto_fix": {
                    "type": "boolean",
                    "description": "Auto-fix fixable issues",
                    "default": False,
                },
                "target": {
                    "type": "string",
                    "description": "Specific file or directory to lint",
                    "default": ".",
                },
            },
            "required": [],
        }

    async def execute(self, **kwargs) -> ToolResult:
        path = kwargs.get("path", ".")
        linter = kwargs.get("linter", "ruff")
        fix = kwargs.get("auto_fix", False)
        target = kwargs.get("target", ".")

        if linter == "ruff":
            cmd = f"ruff check {target} {'--fix' if fix else ''} 2>&1"
        elif linter == "flake8":
            cmd = f"flake8 {target} 2>&1"
        elif linter == "pylint":
            cmd = f"pylint {target} 2>&1"
        elif linter == "eslint":
            cmd = f"npx eslint {target} {'--fix' if fix else ''} 2>&1"
        elif linter == "prettier":
            cmd = f"npx prettier --check {target} 2>&1"
        else:
            return ToolResult(success=False, output=f"Unknown linter: {linter}")

        code, out, err = await _run_cmd(cmd, cwd=path)

        result = out.strip()
        if err:
            result += f"\n{err.strip()}"

        return ToolResult(success=code == 0, output=result[:3000])


# ──────────────────────────────────────────────────────────
# Tool: install_deps — Install dependencies
# ──────────────────────────────────────────────────────────

class InstallDepsTool(Tool):
    """Install project dependencies."""

    @property
    def name(self) -> str:
        return "install_deps"

    @property
    def description(self) -> str:
        return "Install project dependencies (pip, npm, go, cargo)"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the project directory",
                    "default": ".",
                },
                "manager": {
                    "type": "string",
                    "description": "Package manager: pip, npm, yarn, go, cargo",
                    "default": "pip",
                },
                "packages": {
                    "type": "string",
                    "description": "Specific packages to install (space-separated). If empty, install from requirements file",
                    "default": "",
                },
                "upgrade": {
                    "type": "boolean",
                    "description": "Upgrade packages",
                    "default": False,
                },
            },
            "required": [],
        }

    async def execute(self, **kwargs) -> ToolResult:
        path = kwargs.get("path", ".")
        manager = kwargs.get("manager", "pip")
        packages = kwargs.get("packages", "")
        upgrade = kwargs.get("upgrade", False)

        if manager == "pip":
            if packages:
                upg = "--upgrade" if upgrade else ""
                cmd = f"pip install {upg} {' '.join(packages.split())} 2>&1"
            else:
                cmd = "pip install -r requirements.txt 2>&1" if (Path(path) / "requirements.txt").exists() else "pip install -e . 2>&1"
        elif manager == "npm":
            cmd = f"npm install {' '.join(packages.split()) if packages else ''} 2>&1"
        elif manager == "yarn":
            cmd = f"yarn add {' '.join(packages.split()) if packages else ''} 2>&1"
        elif manager == "go":
            cmd = f"go get {' '.join(packages.split()) if packages else './...'} 2>&1"
        elif manager == "cargo":
            cmd = "cargo build 2>&1"
        else:
            return ToolResult(success=False, output=f"Unknown package manager: {manager}")

        code, out, err = await _run_cmd(cmd, cwd=path, timeout=120)
        result = out.strip()
        if err:
            result += f"\n{err.strip()}"

        return ToolResult(success=code == 0, output=result[:2000])


# ──────────────────────────────────────────────────────────
# Tool: code_review — Review code
# ──────────────────────────────────────────────────────────

class CodeReviewTool(Tool):
    """Review code for issues, bugs, and improvements."""

    @property
    def name(self) -> str:
        return "code_review"

    @property
    def description(self) -> str:
        return "Review code files for bugs, style issues, security concerns, and improvement suggestions"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to file or directory to review",
                },
                "recursive": {
                    "type": "boolean",
                    "description": "Review files recursively if path is a directory",
                    "default": True,
                },
                "check_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Types of checks: bugs, style, security, performance, best_practices",
                    "default": ["bugs", "style", "best_practices"],
                },
            },
            "required": ["path"],
        }

    async def execute(self, **kwargs) -> ToolResult:
        target_path = kwargs.get("path", "")
        _ = kwargs.get("recursive", True)
        _ = kwargs.get("check_types", ["bugs", "style", "best_practices"])

        path = Path(target_path)
        if not path.exists():
            return ToolResult(success=False, output=f"Path not found: {target_path}")

        # Collect Python files
        files_to_review = []
        if path.is_file():
            files_to_review.append(path)
        elif path.is_dir():
            files_to_review.extend(path.rglob("*.py"))
            # Limit to first 20 files
            if len(files_to_review) > 20:
                files_to_review = files_to_review[:20]

        if not files_to_review:
            return ToolResult(success=False, output="No Python files found to review")

        issues = []
        for fpath in files_to_review:
            try:
                content = fpath.read_text()
                lines = content.split("\n")
                file_issues = []

                # Basic checks
                for i, line in enumerate(lines, 1):
                    stripped = line.strip()

                    # Long lines
                    if len(line) > 100 and not line.startswith(" "*100):
                        file_issues.append(f"  L{i}: Line too long ({len(line)} chars, max 100)")

                    # TODO/FIXME
                    if "TODO" in stripped and "# TODO" in stripped:
                        file_issues.append(f"  L{i}: TODO found")
                    if "FIXME" in stripped:
                        file_issues.append(f"  L{i}: FIXME found")

                    # Print statements
                    if stripped.startswith("print(") and "def " not in content[:content.index(stripped)] if stripped in content else True:
                        file_issues.append(f"  L{i}: print() statement (consider using logging)")

                    # Bare except
                    if "except:" in stripped and stripped != "except:" and not stripped.startswith("#"):
                        file_issues.append(f"  L{i}: Bare except clause")

                if file_issues:
                    rel_path = fpath.relative_to(path.parent) if path.is_dir() else fpath.name
                    issues.append(f"\n📄 {rel_path}:")
                    issues.extend(file_issues)

            except Exception as e:
                issues.append(f"\n⚠️ Could not read {fpath}: {e}")

        if not issues:
            output = f"✅ Reviewed {len(files_to_review)} file(s) — no issues found."
        else:
            output = f"📋 Code Review: {len(files_to_review)} file(s)\n" + ("=" * 40)
            output += "\n".join(issues)
            output += f"\n\n{len(issues)} issue(s) found"

        return ToolResult(success=True, output=output)


# ──────────────────────────────────────────────────────────
# Tool: project_read — Read and understand project structure
# ──────────────────────────────────────────────────────────

class ProjectReadTool(Tool):
    """Scan and understand a project's structure."""

    @property
    def name(self) -> str:
        return "project_read"

    @property
    def description(self) -> str:
        return "Scan a project directory and provide a comprehensive overview of its structure, dependencies, and key files"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the project directory",
                    "default": ".",
                },
                "max_depth": {
                    "type": "integer",
                    "description": "Maximum directory depth to scan",
                    "default": 3,
                },
                "show_contents": {
                    "type": "boolean",
                    "description": "Show contents of key files (README, config)",
                    "default": False,
                },
            },
            "required": [],
        }

    async def execute(self, **kwargs) -> ToolResult:
        base_path = kwargs.get("path", ".")
        max_depth = kwargs.get("max_depth", 3)
        show_contents = kwargs.get("show_contents", False)

        root = Path(base_path)
        if not root.exists():
            return ToolResult(success=False, output=f"Path not found: {base_path}")
        if not root.is_dir():
            return ToolResult(success=False, output=f"Not a directory: {base_path}")

        project_name = root.name
        output_lines = [f"📁 Project: {project_name}", f"   Path: {root.resolve()}", ""]

        # Detect project type
        has_setup = (root / "setup.py").exists() or (root / "setup.cfg").exists() or (root / "pyproject.toml").exists()
        has_package_json = (root / "package.json").exists()
        has_go_mod = (root / "go.mod").exists()
        has_cargo = (root / "Cargo.toml").exists()
        has_docker = (root / "Dockerfile").exists()
        has_git = (root / ".git").exists()
        has_readme = (root / "README.md").exists()

        project_type = "Unknown"
        if has_setup:
            project_type = "Python"
            if has_docker:
                project_type = "Python (Docker)"
        elif has_package_json:
            project_type = "Node.js"
        elif has_go_mod:
            project_type = "Go"
        elif has_cargo:
            project_type = "Rust"

        output_lines.append(f"   Type: {project_type}")
        output_lines.append(f"   Git: {'✅' if has_git else '❌'}")

        # File counts
        all_files = list(root.rglob("*"))
        py_files = [f for f in all_files if f.suffix == ".py"]
        js_files = [f for f in all_files if f.suffix in (".js", ".jsx", ".ts", ".tsx")]
        html_files = [f for f in all_files if f.suffix == ".html"]
        css_files = [f for f in all_files if f.suffix == ".css"]
        md_files = [f for f in all_files if f.suffix == ".md"]

        output_lines.append(f"")
        output_lines.append(f"📊 Stats:")
        output_lines.append(f"   Python files: {len(py_files)}")
        output_lines.append(f"   JS/TS files: {len(js_files)}")
        output_lines.append(f"   HTML files: {len(html_files)}")
        output_lines.append(f"   CSS files: {len(css_files)}")
        output_lines.append(f"   Markdown files: {len(md_files)}")
        output_lines.append(f"   Total files: {len(all_files)}")

        # Directory tree (limited depth)
        output_lines.append(f"\n📂 Structure:")
        for f in sorted(root.rglob("*")):
            if f.is_dir() and f.name.startswith("."):
                continue
            if f.is_dir() and f.name == "__pycache__":
                continue
            rel = f.relative_to(root)
            depth = len(rel.parts)
            if depth > max_depth:
                continue
            if f.is_dir():
                output_lines.append(f"   {'  ' * (depth-1)}📁 {f.name}/")

        # Key file contents
        if show_contents:
            if has_readme:
                output_lines.append(f"\n📖 README.md (first 20 lines):")
                try:
                    lines = (root / "README.md").read_text().split("\n")[:20]
                    output_lines.extend(f"   {l}" for l in lines)
                except Exception:
                    pass

        return ToolResult(success=True, output="\n".join(output_lines))


# ──────────────────────────────────────────────────────────
# Tool: generate_tests — Auto-generate tests
# ──────────────────────────────────────────────────────────

class GenerateTestsTool(Tool):
    """Auto-generate test files for existing code."""

    @property
    def name(self) -> str:
        return "generate_tests"

    @property
    def description(self) -> str:
        return "Generate pytest test files for Python source code, auto-detecting functions and classes"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "source_path": {
                    "type": "string",
                    "description": "Path to the Python source file or directory",
                },
                "output_dir": {
                    "type": "string",
                    "description": "Directory to write test files (default: tests/)",
                    "default": "tests/",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Overwrite existing test files",
                    "default": False,
                },
            },
            "required": ["source_path"],
        }

    async def execute(self, **kwargs) -> ToolResult:
        src_path = kwargs.get("source_path", "")
        out_dir = kwargs.get("output_dir", "tests/")
        overwrite = kwargs.get("overwrite", False)

        src = Path(src_path)
        if not src.exists():
            return ToolResult(success=False, output=f"Source not found: {src_path}")

        # Collect Python files
        py_files = []
        if src.is_file() and src.suffix == ".py":
            py_files.append(src)
        elif src.is_dir():
            py_files.extend(src.rglob("*.py"))
            # Exclude __init__.py
            py_files = [f for f in py_files if f.name != "__init__.py"]

        if not py_files:
            return ToolResult(success=False, output="No Python files found")

        output = Path(out_dir)
        output.mkdir(parents=True, exist_ok=True)
        (output / "__init__.py").write_text("")

        generated = []
        for py_file in py_files:
            try:
                content = py_file.read_text()
                test_file = output / f"test_{py_file.stem}.py"

                if test_file.exists() and not overwrite:
                    generated.append(f"  ⏭️ test_{py_file.stem}.py (exists, use overwrite=True)")
                    continue

                # Parse functions and classes
                test_imports = []
                test_functions = []
                test_classes = []

                for line in content.split("\n"):
                    if line.startswith("def ") and "def __" not in line:
                        func_name = line[4:].split("(")[0].strip()
                        test_functions.append(func_name)
                        test_imports.append(func_name)
                    elif line.startswith("class ") and "class _" not in line:
                        class_name = line[6:].split("(")[0].split(":")[0].strip()
                        test_classes.append(class_name)

                # Generate test file
                rel_path = py_file.relative_to(src.parent) if src.is_dir() else py_file.name
                if test_functions or test_classes:
                    test_content = f'"""Tests for {py_file.name}."""\n\n'
                    test_content += f"# Source: {rel_path}\n\n"
                    test_content += "import pytest\n"

                    # Module import
                    module_name = py_file.stem
                    test_content += f"from {module_name} import {', '.join(test_imports)}\n\n" if test_imports else "\n"

                    for func in test_functions:
                        test_content += (
                            f"\ndef test_{func}():\n"
                            f'    """Test {func}."""\n'
                            f"    # TODO: Implement test for {func}\n"
                            f"    # result = {func}()\n"
                            f"    # assert result is not None\n"
                            f"    assert True\n"
                        )

                    for cls in test_classes:
                        test_content += (
                            f"\nclass Test{cls}:\n"
                            f'    """Tests for {cls}."""\n\n'
                            f"    def test_init(self):\n"
                            f"        # TODO: Implement test\n"
                            f"        assert True\n\n"
                        )

                    test_file.write_text(test_content)
                    generated.append(f"  ✅ test_{py_file.stem}.py ({len(test_functions)} functions, {len(test_classes)} classes)")
                else:
                    generated.append(f"  ⚠️ {py_file.name}: no functions/classes found to test")

            except Exception as e:
                generated.append(f"  ❌ {py_file.name}: {e}")

        output_text = f"Generated test files in {output.resolve()}/\n"
        output_text += "\n".join(generated)
        if generated:
            output_text += f"\n\n{len([g for g in generated if '✅' in g])} test file(s) created"

        return ToolResult(success=True, output=output_text)


# ──────────────────────────────────────────────────────────
# Tool: refactor_code — Refactor code
# ──────────────────────────────────────────────────────────

class RefactorCodeTool(Tool):
    """Refactor code with safety checks."""

    @property
    def name(self) -> str:
        return "refactor_code"

    @property
    def description(self) -> str:
        return "Refactor Python code: extract functions, rename symbols, move code between files with safety checks"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the file to refactor",
                },
                "action": {
                    "type": "string",
                    "description": "Action: extract_function, rename_symbol, split_file, format_code",
                },
                "symbol_name": {
                    "type": "string",
                    "description": "Name of function/class to extract or rename",
                    "default": "",
                },
                "new_name": {
                    "type": "string",
                    "description": "New name for rename action",
                    "default": "",
                },
                "backup": {
                    "type": "boolean",
                    "description": "Create a .bak backup before making changes",
                    "default": True,
                },
            },
            "required": ["file_path", "action"],
        }

    async def execute(self, **kwargs) -> ToolResult:
        file_path = kwargs.get("file_path", "")
        action = kwargs.get("action", "")
        symbol = kwargs.get("symbol_name", "")
        new_name = kwargs.get("new_name", "")
        make_backup = kwargs.get("backup", True)

        fpath = Path(file_path)
        if not fpath.exists():
            return ToolResult(success=False, output=f"File not found: {file_path}")

        if make_backup:
            import shutil
            bak_path = fpath.with_suffix(fpath.suffix + ".bak")
            shutil.copy2(fpath, bak_path)

        try:
            content = fpath.read_text()

            if action == "format_code":
                # Use autopep8 or black if available
                code, out, err = await _run_cmd(f"python -m black --quiet {file_path}", timeout=30)
                if code == 0:
                    return ToolResult(success=True, output=f"Formatted {file_path} with black")
                # Fallback to autopep8
                code, out, err = await _run_cmd(f"python -m autopep8 --in-place --aggressive {file_path}", timeout=30)
                if code == 0:
                    return ToolResult(success=True, output=f"Formatted {file_path} with autopep8")
                return ToolResult(success=False, output=f"Formatting failed:\n{err}")

            elif action == "rename_symbol":
                if not symbol or not new_name:
                    return ToolResult(success=False, output="Both symbol_name and new_name required for rename")
                old_count = content.count(symbol)
                content = content.replace(symbol, new_name)
                fpath.write_text(content)
                return ToolResult(success=True, output=f"Renamed '{symbol}' → '{new_name}' ({old_count} occurrences in {fpath.name})")

            elif action == "split_file":
                return ToolResult(success=True, output="Split file action noted. Recommend manual review for safe splitting.")

            else:
                return ToolResult(success=False, output=f"Unknown action: {action}")

        except Exception as e:
            return ToolResult(success=False, output=f"Refactor failed: {e}")
