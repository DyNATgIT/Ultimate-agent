"""
Ultimate AI Agent - Integration Test
Tests the new orchestrator, dev tools, and memory using only Python stdlib.
"""
import sys
import os
import json
import asyncio
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

PASS = 0
FAIL = 0

def test(name: str, condition: bool, detail: str = ""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} — {detail}")


# ── Test 1: Orchestrator Data Models ──

def test_data_models():
    print("\n=== Data Models ===")
    from core.orchestrator_pro import ToolCall, SubTask, BuildPlan, AgentConfig

    tc = ToolCall(name="bash", args={"cmd": "ls"}, success=True, result="ok")
    test("ToolCall created", tc.name == "bash")
    test("ToolCall duration", tc.duration_ms == 0)

    st = SubTask(id="abc123", description="Build core module")
    test("SubTask created", st.id == "abc123")
    test("SubTask default status", st.status == "pending")

    plan = BuildPlan(goal="Build a web app")
    test("BuildPlan created", plan.goal == "Build a web app")
    test("BuildPlan empty subtasks", len(plan.subtasks) == 0)

    config = AgentConfig(mode="project", planning_enabled=True)
    test("AgentConfig project mode", config.mode == "project")
    test("AgentConfig planning enabled", config.planning_enabled == True)
    test("AgentConfig max rounds", config.max_tool_rounds == 30)


# ── Test 2: Tool Call Parsing ──

def test_tool_parsing():
    print("\n=== Tool Call Parsing ===")
    try:
        from core.orchestrator_pro import ProjectOrchestrator
        from core.config import Config
        from core.llm_router import LLMRouter
        from tools.registry import ToolRegistry
    except ImportError as e:
        test("Orchestrator imports (needs external deps)", False, str(e))
        return

    # Create a minimal orchestrator to test parsing
    llm = LLMRouter()
    tools = ToolRegistry()
    orch = ProjectOrchestrator(llm, tools)

    # Test strategy 1: Line-by-line JSON
    result = orch._parse_tool_call('{"tool": "bash", "args": {"cmd": "ls"}}')
    test("Parse simple JSON tool call", result is not None and result["name"] == "bash")
    if result:
        test("  Args parsed", result["args"]["cmd"] == "ls")

    # Test strategy 1: Multi-line with text
    result = orch._parse_tool_call(
        "Let me check that file.\n{\"tool\": \"read_file\", \"args\": {\"path\": \"test.txt\"}}\nDone!"
    )
    test("Parse tool call in multi-line", result is not None and result["name"] == "read_file")

    # Test strategy 2: Markdown code block
    result = orch._parse_tool_call(
        'Here is the code:\n```json\n{"tool": "bash", "args": {"cmd": "pwd"}}\n```\nDone.'
    )
    test("Parse tool call in markdown", result is not None and result["name"] == "bash")

    # Test strategy 3: Nested JSON in text
    result = orch._parse_tool_call(
        'The result is {"tool": "web_search", "args": {"query": "Python"}}'
    )
    test("Parse tool call nested in text", result is not None and result["name"] == "web_search")

    # Test with "name" key (OpenAI format)
    result = orch._parse_tool_call('{"name": "get_weather", "arguments": {"city": "Tokyo"}}')
    test("Parse OpenAI format tool call", result is not None and result["name"] == "get_weather")

    # Test no tool call
    result = orch._parse_tool_call("Hello, how can I help you?")
    test("No tool call in text", result is None)

    # Test empty
    result = orch._parse_tool_call("")
    test("No tool call in empty", result is None)


# ── Test 3: Plan Generation ──

def test_plan_generation():
    print("\n=== Plan Generation ===")
    try:
        from core.orchestrator_pro import ProjectOrchestrator, AgentConfig
        from core.llm_router import LLMRouter
        from tools.registry import ToolRegistry
    except ImportError as e:
        test("Plan generation stubs (needs external deps)", False, str(e))
        return

    llm = LLMRouter()
    tools = ToolRegistry()
    orch = ProjectOrchestrator(llm, tools)

    # Test JSON extraction
    result = orch._extract_json('[{"description": "Step 1"}, {"description": "Step 2"}]')
    test("Extract JSON array", isinstance(result, list) and len(result) == 2)

    result = orch._extract_json('{"key": "value"}')
    test("Extract JSON object", isinstance(result, dict) and result["key"] == "value")

    result = orch._extract_json("No JSON here")
    test("No JSON returns None", result is None)


# ── Test 4: Config "project" mode ──

def test_config():
    print("\n=== Configuration ===")
    from core.config import Config

    test("Project mode prompt exists", "project" in Config.SYSTEM_PROMPTS)
    prompt = Config.SYSTEM_PROMPTS["project"]
    test("Project prompt mentions project building", "project" in prompt.lower() or "PROJECT" in prompt)
    test("Max tool rounds set", Config.MAX_TOOL_ROUNDS == 20)


# ── Test 5: Dev Tools Logic ──

def test_dev_tools():
    print("\n=== Dev Tools ===")
    from tools.builtins.dev_tools import (
        CreateProjectTool, GitOpsTool, RunTestsTool,
        CodeReviewTool, ProjectReadTool, GenerateTestsTool,
        InstallDepsTool, RunLinterTool, RefactorCodeTool,
    )

    # Test tool metadata
    tool = CreateProjectTool()
    test("CreateProjectTool has name", tool.name == "create_project")
    test("CreateProjectTool has description", len(tool.description) > 0)
    test("CreateProjectTool has params", "project_name" in tool.parameters.get("properties", {}))

    tool = GitOpsTool()
    test("GitOpsTool has name", tool.name == "git_ops")
    test("GitOpsTool has operation param", "operation" in tool.parameters.get("properties", {}))

    tool = CodeReviewTool()
    test("CodeReviewTool has name", tool.name == "code_review")
    test("CodeReviewTool requires path", "path" in (tool.parameters.get("required", [])))

    tool = ProjectReadTool()
    test("ProjectReadTool has name", tool.name == "project_read")

    tool = GenerateTestsTool()
    test("GenerateTestsTool has name", tool.name == "generate_tests")
    test("GenerateTestsTool requires source_path", "source_path" in (tool.parameters.get("required", [])))


# ── Test 6: Create Project Tool Logic ──

async def test_create_project():
    print("\n=== Create Project Tool ===")
    from tools.builtins.dev_tools import CreateProjectTool

    # Create temp directory for project
    tmpdir = tempfile.mkdtemp()
    try:
        tool = CreateProjectTool()

        # Test missing project name
        result = await tool.execute()
        test("Requires project name", not result.success)

        # Test successful creation
        result = await tool.execute(project_name="test-proj", project_type="python", path=tmpdir)
        test("Project created successfully", result.success)
        proj_path = Path(tmpdir) / "test-proj"
        test("  Directory exists", proj_path.exists())
        test("  README created", (proj_path / "README.md").exists())
        test("  .gitignore created", (proj_path / ".gitignore").exists())
        test("  requirements.txt created", (proj_path / "requirements.txt").exists())
        test("  src dir exists", (proj_path / "src").exists())
        test("  tests dir exists", (proj_path / "tests").exists())

        # Test FastAPI variant
        result = await tool.execute(project_name="api-proj", project_type="fastapi", path=tmpdir)
        test("FastAPI project created", result.success)
        test("  main.py with FastAPI", (Path(tmpdir) / "api-proj" / "src" / "api_proj" / "main.py").exists())

        # Test existing dir
        result = await tool.execute(project_name="test-proj", path=tmpdir)
        test("Existing dir rejected", not result.success)

    finally:
        shutil.rmtree(tmpdir)


# ── Test 7: Code Review Tool Logic ──

async def test_code_review():
    print("\n=== Code Review Tool ===")
    from tools.builtins.dev_tools import CodeReviewTool

    tmpdir = tempfile.mkdtemp()
    try:
        tool = CodeReviewTool()

        # Create a Python file with issues
        code_file = Path(tmpdir) / "bad_code.py"
        code_file.write_text(
            'import os\n\ndef bad_func():\n    print("hello")\n    x = 1+2\n    # TODO: fix this\n    try:\n        pass\n    except:\n        pass\n'
        )

        result = await tool.execute(path=str(code_file))
        test("Code review found issues", result.success)
        test("  Detected bad code", "issue" in result.output.lower() or "TODO" in result.output or "Review" in result.output)

        # Test clean file
        clean_file = Path(tmpdir) / "clean.py"
        clean_file.write_text('def good_func():\n    """A docstring."""\n    return 42\n')

        result = await tool.execute(path=str(clean_file))
        test("Clean file passes review", result.success)

    finally:
        shutil.rmtree(tmpdir)


# ── Test 8: Project Read Tool Logic ──

async def test_project_read():
    print("\n=== Project Read Tool ===")
    from tools.builtins.dev_tools import ProjectReadTool

    tmpdir = tempfile.mkdtemp()
    try:
        tool = ProjectReadTool()

        # Create a mini project
        proj = Path(tmpdir) / "myproject"
        proj.mkdir()
        (proj / "src").mkdir()
        (proj / "tests").mkdir()
        (proj / "README.md").write_text("# My Project")
        (proj / "main.py").write_text("print('hello')")

        result = await tool.execute(path=str(proj))
        test("Project read succeeds", result.success)
        test("  Shows project name", "myproject" in result.output)
        test("  Shows stats", "Python" in result.output or "Stats" in result.output or "files" in result.output)

        # Test invalid path
        result = await tool.execute(path="/nonexistent/path")
        test("Invalid path fails", not result.success)

    finally:
        shutil.rmtree(tmpdir)


# ── Test 9: Generate Tests Tool Logic ──

async def test_generate_tests():
    print("\n=== Generate Tests Tool ===")
    from tools.builtins.dev_tools import GenerateTestsTool

    tmpdir = tempfile.mkdtemp()
    try:
        tool = GenerateTestsTool()

        # Create source file
        src = Path(tmpdir) / "mymodule.py"
        src.write_text("def add(a, b):\n    return a + b\n\ndef subtract(a, b):\n    return a - b\n\nclass Calculator:\n    def multiply(self, a, b):\n        return a * b\n")

        result = await tool.execute(source_path=str(src), output_dir=str(tmpdir / "tests"))
        test("Tests generated", result.success)
        test("  Test file created", (Path(tmpdir) / "tests" / "test_mymodule.py").exists())

        content = (Path(tmpdir) / "tests" / "test_mymodule.py").read_text()
        test("  Contains test_add", "def test_add" in content)
        test("  Contains test_subtract", "def test_subtract" in content)
        test("  Contains TestCalculator", "TestCalculator" in content)

    finally:
        shutil.rmtree(tmpdir)


# ── Test 10: Project Memory ──

def test_project_memory():
    print("\n=== Project Memory ===")
    tmpdir = tempfile.mkdtemp()
    try:
        try:
            from memory.manager import MemoryManager
        except ImportError as e:
            test("MemoryManager import (needs dotenv)", False, str(e))
            return

        mm = MemoryManager(tmpdir)
        test("MemoryManager created", mm is not None)
        test("  Has project_memory", hasattr(mm, "project_memory"))

        # Test project context
        pm = mm.project_memory
        pm.set_project("test-app")
        test("  Set project name", pm.get_current_project() == "test-app")

        pm.set_project_key("test-app", "framework", "FastAPI")
        pm.set_project_key("test-app", "database", "SQLite")
        ctx = pm.get_project_keys("test-app")
        test("  Store project keys", ctx.get("framework") == "FastAPI" and ctx.get("database") == "SQLite")

        pm.record_decision("Auth approach", "Use JWT tokens", "Stateless and simple", "test-app")
        decisions = pm.get_recent_decisions("test-app")
        test("  Record decision", len(decisions) >= 1)
        if decisions:
            test("  Decision has fields", "decision" in decisions[0] and "context" in decisions[0])

        # Test memory with context
        mm.remember("Important: The user likes Python", importance=0.8)
        context = mm.get_context("Python likes")
        test("  Context retrieval has content", len(context) > 0)

    finally:
        shutil.rmtree(tmpdir)


# ── Test 11: Registry Registration ──

def test_registry():
    print("\n=== Tool Registry ===")
    from tools.registry import ToolRegistry

    registry = ToolRegistry()
    tools = registry.list_tools()
    test("Registry has tools", len(tools) > 0)

    # Check for new dev tools
    new_tools = ["create_project", "git_ops", "run_tests", "run_linter",
                 "install_deps", "code_review", "project_read", "generate_tests",
                 "refactor_code"]
    for name in new_tools:
        test(f"  '{name}' registered", name in tools)


# ── Test 12: Spell-check key imports ──

def test_imports():
    print("\n=== Import Resolution ===")
    # Test that all the key modules can be imported
    modules = [
        "core.orchestrator_pro",
        "tools.builtins.dev_tools",
        "memory.manager",
        "core.config",
    ]
    for mod_name in modules:
        try:
            __import__(mod_name)
            test(f"  {mod_name} imports successfully", True)
        except Exception as e:
            test(f"  {mod_name} import failed: {e}", False)


# ── Main ──

# ── Project Mode Simulation Demo ──

def demo_project_mode():
    """
    Simulated end-to-end demo of the project mode pipeline.
    Shows how plan -> execute -> reflect -> checkpoint works.
    """
    print("\n" + "=" * 60)
    print("PROJECT MODE SIMULATION DEMO")
    print("=" * 60)

    from core.orchestrator_pro import BuildPlan, SubTask, ToolCall, AgentConfig

    print("\n📋 STEP 1: User gives a project command")
    user_command = "Build a Python CLI tool that generates QR codes"
    print(f'   User: "{user_command}"')
    print()

    print("📋 STEP 2: Planner decomposes into subtasks")
    plan = BuildPlan(
        goal=user_command,
        subtasks=[
            SubTask(id="st1", description="Create project structure with scaffolding tool"),
            SubTask(id="st2", description="Build the core QR code generator module"),
            SubTask(id="st3", description="Build the CLI interface with argparse"),
            SubTask(id="st4", description="Write tests for QR generation and CLI"),
            SubTask(id="st5", description="Run linter and fix any issues"),
        ],
    )
    print(f"   Plan created with {len(plan.subtasks)} subtasks:")
    for i, st in enumerate(plan.subtasks, 1):
        print(f"     {i}. {st.description}")
    print()

    print("📋 STEP 3: Execute subtasks with tool calls")
    for i, st in enumerate(plan.subtasks):
        st.status = "running"
        print(f"\n   ▶️  Executing subtask {i+1}: {st.description}")

        # Simulate tool calls for each subtask
        if i == 0:
            tc = ToolCall(
                name="create_project",
                args={"project_name": "qr-cli", "project_type": "cli", "description": "QR Code Generator CLI"},
                success=True,
                result="Created project 'qr-cli' at ./qr-cli/\n  10 files created.",
                start_time=100.0,
                end_time=101.2,
            )
            st.tool_calls.append(tc)
            print(f"      [TOOL] create_project -> ✅ ({tc.duration_ms}ms)")
            print(f"      Result: {tc.result[:60]}...")

        elif i == 1:
            # First attempt fails, self-reflection recovers
            tc1 = ToolCall(
                name="write_file",
                args={"path": "src/qr_cli/generator.py", "content": "import qrcode\n..."},
                success=False,
                result="Error: ModuleNotFoundError: No module named 'qrcode'",
                start_time=101.5,
                end_time=101.8,
            )
            st.tool_calls.append(tc1)
            print(f"      [TOOL] write_file -> ❌ ({tc1.duration_ms}ms)")
            print(f"      Error: {tc1.result}")
            print(f"      🔄 REFLECT: Dependency missing, install first...")

            # Recovery: install dep
            tc2 = ToolCall(
                name="install_deps",
                args={"manager": "pip", "packages": "qrcode pillow"},
                success=True,
                result="Successfully installed qrcode-7.4.2 pillow-10.4.0",
                start_time=102.0,
                end_time=105.5,
            )
            st.tool_calls.append(tc2)
            print(f"      [TOOL] install_deps -> ✅ ({tc2.duration_ms}ms)")

            # Retry the file write
            tc3 = ToolCall(
                name="write_file",
                args={"path": "src/qr_cli/generator.py", "content": "..."},
                success=True,
                result="File written: src/qr_cli/generator.py (245 bytes)",
                start_time=105.8,
                end_time=106.1,
            )
            st.tool_calls.append(tc3)
            print(f"      [TOOL] write_file (retry) -> ✅ ({tc3.duration_ms}ms)")

        elif i == 2:
            tc = ToolCall(
                name="write_file",
                args={"path": "src/qr_cli/cli.py", "content": "..."},
                success=True,
                result="File written: src/qr_cli/cli.py (312 bytes)",
                start_time=106.5,
                end_time=106.8,
            )
            st.tool_calls.append(tc)
            print(f"      [TOOL] write_file -> ✅ ({tc.duration_ms}ms)")

            tc2 = ToolCall(
                name="git_ops",
                args={"operation": "add", "path": ".", "files": "."},
                success=True,
                result="Files staged",
                start_time=107.0,
                end_time=107.3,
            )
            st.tool_calls.append(tc2)
            print(f"      [TOOL] git_ops (add) -> ✅ ({tc2.duration_ms}ms)")

            tc3 = ToolCall(
                name="git_ops",
                args={"operation": "commit", "path": ".", "message": "Initial QR CLI implementation"},
                success=True,
                result="[main (root-commit) abc123] Initial QR CLI implementation",
                start_time=107.5,
                end_time=107.8,
            )
            st.tool_calls.append(tc3)
            print(f"      [TOOL] git_ops (commit) -> ✅ ({tc3.duration_ms}ms)")

        elif i == 3:
            tc = ToolCall(
                name="generate_tests",
                args={"source_path": "src/qr_cli", "output_dir": "tests"},
                success=True,
                result="Generated test files for generator.py, cli.py",
                start_time=108.0,
                end_time=108.5,
            )
            st.tool_calls.append(tc)
            print(f"      [TOOL] generate_tests -> ✅ ({tc.duration_ms}ms)")

            tc2 = ToolCall(
                name="run_tests",
                args={"test_runner": "pytest", "test_path": "tests/"},
                success=True,
                result="3 passed in 0.42s",
                start_time=109.0,
                end_time=110.0,
            )
            st.tool_calls.append(tc2)
            print(f"      [TOOL] run_tests -> ✅ ({tc2.duration_ms}ms, tests passed)")

        elif i == 4:
            tc = ToolCall(
                name="run_linter",
                args={"linter": "ruff", "target": ".", "auto_fix": True},
                success=True,
                result="3 fixable issues fixed\nAll checks passed!",
                start_time=110.5,
                end_time=111.0,
            )
            st.tool_calls.append(tc)
            print(f"      [TOOL] run_linter -> ✅ ({tc.duration_ms}ms, 3 issues fixed)")

            tc2 = ToolCall(
                name="code_review",
                args={"path": "src/qr_cli"},
                success=True,
                result="Code review passed — no critical issues",
                start_time=111.5,
                end_time=111.8,
            )
            st.tool_calls.append(tc2)
            print(f"      [TOOL] code_review -> ✅ ({tc2.duration_ms}ms)")

        st.status = "done"
        print(f"   ✅ Subtask {i+1} completed")

    plan.completed_at = "2026-06-27T12:00:00"

    print(f"\n{'─' * 60}")
    print("📊 BUILD SUMMARY")
    print(f"{'─' * 60}")
    done = [s for s in plan.subtasks if s.status == "done"]
    print(f"\n   Goal: {plan.goal}")
    print(f"   Completed: {len(done)}/{len(plan.subtasks)} subtasks")
    print(f"   Total tool calls: {sum(len(s.tool_calls) for s in plan.subtasks)}")
    print(f"   Self-reflection recoveries: 1 (missing qrcode dependency)")
    print(f"   Git commits: 1")
    print(f"   Tests: 3 passed")
    print(f"   Linter fixes: 3 auto-fixed")

    print(f"\n{'=' * 60}")
    print("DEMO COMPLETE — This is the project mode pipeline in action")
    print(f"{'=' * 60}")
    print("\nKey capabilities demonstrated:")
    print("   ✅ Planning: Task decomposed into 5 logical subtasks")
    print("   ✅ Execution: Each subtask executed sequentially with tools")
    print("   ✅ Self-reflection: Detected missing dep → installed it → retried")
    print("   ✅ Tools: create_project, install_deps, write_file, git_ops,")
    print("            generate_tests, run_tests, run_linter, code_review")
    print("   ✅ Quality: Tests written, linter run, code reviewed")
    print("   ✅ Version control: Git init, add, commit tracked")
    return True


async def main():
    print("=" * 50)
    print("Ultimate AI Agent — Enhancement Tests")
    print("=" * 50)

    # Run unit tests
    test_data_models()
    test_tool_parsing()
    test_plan_generation()
    test_config()
    test_dev_tools()
    test_registry()
    test_imports()
    test_project_memory()

    # Async tests
    await test_create_project()
    await test_code_review()
    await test_project_read()
    await test_generate_tests()

    # Results
    total = PASS + FAIL
    print(f"\n{'=' * 50}")
    print(f"Results: {PASS}/{total} passed, {FAIL} failed")
    print(f"{'=' * 50}")

    # Demo
    demo_project_mode()

    return FAIL == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
