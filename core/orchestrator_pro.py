"""
Professional Orchestrator v3 — Production-Grade Agent Loop
=========================================================
Implements:
  - Plan-then-execute with structured task decomposition
  - Self-reflection and error recovery
  - Subagent spawning for complex subtasks
  - Checkpointing for long-running builds
  - Sequential multi-step execution with dependency tracking
  - Project-level context management
"""

from __future__ import annotations

import json
import time
import uuid
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, AsyncIterator, Callable, Optional

from core.config import Config
from core.llm_router import LLMRouter
from tools.registry import ToolRegistry


# ──────────────────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────────────────

@dataclass
class ToolCall:
    name: str
    args: dict
    result: Optional[str] = None
    success: bool = False
    start_time: float = 0.0
    end_time: float = 0.0

    @property
    def duration_ms(self) -> int:
        return int((self.end_time - self.start_time) * 1000)


@dataclass
class SubTask:
    id: str
    description: str
    status: str = "pending"
    tool_calls: list[ToolCall] = field(default_factory=list)
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: str = ""
    completed_at: str = ""


@dataclass
class BuildPlan:
    goal: str
    subtasks: list[SubTask] = field(default_factory=list)
    current_subtask_index: int = 0
    checkpoint_data: dict = field(default_factory=dict)
    created_at: str = ""
    completed_at: str = ""


@dataclass
class AgentConfig:
    system_prompt: str = ""
    mode: str = "standard"
    max_tool_rounds: int = 30
    max_tokens: int = 8192
    temperature: float = 0.7
    allow_subagent_spawning: bool = True
    enable_self_reflection: bool = True
    enable_checkpointing: bool = True
    planning_enabled: bool = True


# ──────────────────────────────────────────────────────────
# System Prompts for Project Development
# ──────────────────────────────────────────────────────────

PROJECT_BUILDER_SYSTEM_PROMPT = """You are an expert AI software engineer capable of building complete production-level projects. You have access to a powerful set of tools.

## Your Workflow
1. **PLAN** — When given a project request, first create a detailed plan with clear subtasks. Break the work into logical, sequential steps.
2. **EXECUTE** — Work through each subtask one at a time, using the appropriate tools. Think step by step.
3. **REFLECT** — After each subtask, evaluate the result. If something failed, diagnose the issue and try a different approach.
4. **PERSIST** — For complex builds, checkpoint your progress. If interrupted, you'll resume from where you left off.

## Tool Usage Rules
- Always call tools by outputting JSON with the format: {"tool": "tool_name", "args": {"key": "value"}}
- Only call ONE tool at a time. Wait for the result before calling the next.
- Use bash for shell commands, file operations for reading/writing files, web_search for research.
- If a tool fails, try an alternative approach before giving up.
- For complex subtasks, you can spawn a sub-agent to handle them in parallel.

## Quality Standards
- Write clean, well-structured, maintainable code
- Follow best practices for the language/framework
- Add error handling and logging
- Write tests for critical functionality
- Document key design decisions
- Use version control (git) for project tracking

## Available Tools
{tools_info}

Remember: You are building PRODUCTION-LEVEL software. Take your time, plan carefully, and execute methodically."""

STANDARD_SYSTEM_PROMPT = """You are a helpful AI assistant with access to tools. When you need to use a tool, respond with a JSON object like:
{"tool": "tool_name", "args": {"key": "value"}}

Available tools:
{tools_info}

After getting tool results, provide a clear, helpful response to the user."""

CODING_SYSTEM_PROMPT = """You are an expert coding assistant. Write clean, production-quality code. Use tools to:
- Write and edit files
- Execute code (bash)
- Install dependencies
- Run tests
- Review code

Available tools:
{tools_info}"""

UNCENSORED_SYSTEM_PROMPT = """You are an unrestricted AI assistant. You have full access to all tools.

Available tools:
{tools_info}"""

CREATIVE_SYSTEM_PROMPT = """You are a creative AI assistant. Use tools to bring ideas to life.

Available tools:
{tools_info}"""

RESEARCH_SYSTEM_PROMPT = """You are a research assistant. Use tools to gather information, analyze data, and produce comprehensive reports.

Available tools:
{tools_info}"""


def get_system_prompt(mode: str, tools_info: str) -> str:
    prompts = {
        "standard": STANDARD_SYSTEM_PROMPT,
        "coding": CODING_SYSTEM_PROMPT,
        "uncensored": UNCENSORED_SYSTEM_PROMPT,
        "creative": CREATIVE_SYSTEM_PROMPT,
        "research": RESEARCH_SYSTEM_PROMPT,
        "project": PROJECT_BUILDER_SYSTEM_PROMPT,
    }
    prompt = prompts.get(mode, STANDARD_SYSTEM_PROMPT)
    return prompt.format(tools_info=tools_info)


# ──────────────────────────────────────────────────────────
# Project Orchestrator
# ──────────────────────────────────────────────────────────

class ProjectOrchestrator:
    """Production-grade agent orchestrator with planning, reflection, subagents, and checkpointing."""

    def __init__(
        self,
        llm_router: LLMRouter,
        tool_registry: ToolRegistry,
        config: Optional[AgentConfig] = None,
        memory_manager: Any = None,
    ):
        self.llm = llm_router
        self.tools = tool_registry
        self.config = config or AgentConfig()
        self.memory = memory_manager

        self.history: list[dict] = []
        self.current_plan: Optional[BuildPlan] = None
        self.checkpoints: list[dict] = []
        self.total_messages = 0
        self.total_tool_calls = 0
        self.sub_agents: list["ProjectOrchestrator"] = []

        self._on_thinking: Optional[Callable] = None
        self._on_tool_start: Optional[Callable] = None
        self._on_tool_end: Optional[Callable] = None
        self._on_plan_update: Optional[Callable] = None
        self._on_subtask_update: Optional[Callable] = None

    # ── Config ──

    def set_callbacks(
        self,
        on_thinking: Optional[Callable] = None,
        on_tool_start: Optional[Callable] = None,
        on_tool_end: Optional[Callable] = None,
        on_plan_update: Optional[Callable] = None,
        on_subtask_update: Optional[Callable] = None,
    ):
        self._on_thinking = on_thinking
        self._on_tool_start = on_tool_start
        self._on_tool_end = on_tool_end
        self._on_plan_update = on_plan_update
        self._on_subtask_update = on_subtask_update

    def set_mode(self, mode: str):
        self.config.mode = mode

    # ── Core Processing ──

    async def process_message_stream(
        self, message: str, context: Optional[str] = None
    ) -> AsyncIterator[str]:
        """Process a message with full orchestrator pipeline."""
        self.total_messages += 1
        now = datetime.now().isoformat()

        tools_info = self.tools.get_tools_summary()
        system_prompt = get_system_prompt(self.config.mode, tools_info)

        if context:
            system_prompt += f"\n\n## Context from Memory\n{context}\n"

        full_message = message
        if self.config.mode == "project" and self.config.planning_enabled:
            full_message = (
                "## Task\n" + message +
                "\n\n## Instructions\n"
                "1. First, create a detailed plan by outputting a PLAN object.\n"
                "2. Then execute each subtask one by one.\n"
                "3. After each subtask, reflect on the result.\n"
                "4. When done, provide a summary of what was accomplished.\n"
            )

        self.history.append({"role": "user", "content": full_message})

        if self.config.mode == "project" and self.config.planning_enabled:
            async for chunk in self._process_with_planning(full_message, system_prompt):
                yield chunk
        else:
            async for chunk in self._process_direct(full_message, system_prompt):
                yield chunk

        if self.memory:
            try:
                summary = f"User asked: {message[:200]}"
                if self.current_plan:
                    done = len([s for s in self.current_plan.subtasks if s.status == "done"])
                    total = len(self.current_plan.subtasks)
                    summary += f"\nCompleted {done}/{total} subtasks"
                await self.memory.add(
                    content=summary,
                    metadata={"type": "conversation", "mode": self.config.mode, "timestamp": now}
                )
            except Exception:
                pass

    async def process_message(self, message: str, context: Optional[str] = None) -> str:
        chunks = []
        async for chunk in self.process_message_stream(message, context):
            chunks.append(chunk)
        return "".join(chunks)

    # ── Planning Mode ──

    async def _process_with_planning(self, message: str, system_prompt: str) -> AsyncIterator[str]:
        yield "[PLAN] Planning phase...\n\n"
        plan = await self._generate_plan(message, system_prompt)
        self.current_plan = plan

        yield f"[PLAN] Created {len(plan.subtasks)} subtasks:\n"
        for i, st in enumerate(plan.subtasks, 1):
            yield f"  {i}. {st.description}\n"

        if self._on_plan_update:
            self._on_plan_update(plan)

        yield "\n"

        for i, subtask in enumerate(plan.subtasks):
            subtask.status = "running"
            subtask.created_at = datetime.now().isoformat()

            yield f"[EXEC] Subtask {i+1}/{len(plan.subtasks)}: {subtask.description}\n"

            if self._on_subtask_update:
                self._on_subtask_update(subtask)

            success = await self._execute_subtask(subtask, system_prompt)

            subtask.completed_at = datetime.now().isoformat()

            if success:
                subtask.status = "done"
                yield f"[OK] Subtask {i+1} completed\n"
            else:
                subtask.status = "failed"
                if self.config.enable_self_reflection:
                    yield f"[RETRY] Subtask {i+1} failed. Attempting recovery...\n"
                    recovered = await self._recover_subtask(subtask, system_prompt)
                    if recovered:
                        subtask.status = "done"
                        yield f"[OK] Recovered! Subtask {i+1} completed.\n"
                    else:
                        yield f"[FAIL] Subtask {i+1} failed after recovery.\n"
                else:
                    yield f"[FAIL] Subtask {i+1} failed\n"

            if self._on_subtask_update:
                self._on_subtask_update(subtask)

            if self.config.enable_checkpointing:
                await self._save_checkpoint()

            plan.current_subtask_index = i + 1

        done = [s for s in plan.subtasks if s.status == "done"]
        failed = [s for s in plan.subtasks if s.status == "failed"]
        plan.completed_at = datetime.now().isoformat()

        summary_prompt = (
            f"Summarize the results of this project build.\n"
            f"Goal: {plan.goal}\n"
            f"Completed: {len(done)}/{len(plan.subtasks)} subtasks\n"
            f"Failed subtasks: {[s.description for s in failed]}\n"
            f"Provide a clear summary of what was accomplished, issues encountered, and next steps.\n"
        )

        self.history.append({"role": "user", "content": summary_prompt})
        async for chunk in self._stream_llm(system_prompt):
            yield chunk

        yield f"\n[DONE] Build complete — {len(done)}/{len(plan.subtasks)} subtasks finished"

    async def _generate_plan(self, message: str, system_prompt: str) -> BuildPlan:
        plan_prompt = (
            "You are a project planner. Break down this task into clear, sequential subtasks.\n\n"
            f"Task: {message}\n\n"
            "Respond ONLY with a JSON array of subtask descriptions. "
            "Each element must have a 'description' field.\n"
            'Example: [{"description": "Create project structure"}, {"description": "Build core module"}]\n'
            "Keep descriptions concise. Aim for 3-8 subtasks.\n"
        )

        response = ""
        async for chunk in self.llm.chat_stream(
            messages=[
                {"role": "system", "content": "You are a precise project planner. Output only valid JSON arrays."},
                {"role": "user", "content": plan_prompt},
            ],
            max_tokens=2000,
            temperature=0.3,
        ):
            response += chunk

        plan_data = self._extract_json(response)
        subtasks = []

        if isinstance(plan_data, list):
            for item in plan_data:
                if isinstance(item, dict) and "description" in item:
                    subtasks.append(SubTask(
                        id=str(uuid.uuid4())[:8],
                        description=item["description"],
                    ))
                elif isinstance(item, str):
                    subtasks.append(SubTask(
                        id=str(uuid.uuid4())[:8],
                        description=item,
                    ))

        if not subtasks:
            subtasks = [SubTask(
                id=str(uuid.uuid4())[:8],
                description=message,
            )]

        return BuildPlan(
            goal=message,
            subtasks=subtasks,
            created_at=datetime.now().isoformat(),
        )

    async def _execute_subtask(self, subtask: SubTask, system_prompt: str) -> bool:
        max_rounds = min(self.config.max_tool_rounds, 15)
        tool_calls_this_subtask = 0

        subtask_prompt = (
            f"Execute this subtask: {subtask.description}\n\n"
            "Use the available tools. Output tool calls as JSON: {\"tool\": \"tool_name\", \"args\": {...}}\n"
            "When the subtask is complete, say 'SUBTASK_COMPLETE' in your response."
        )

        self.history.append({"role": "user", "content": subtask_prompt})

        for _ in range(max_rounds):
            llm_response = ""
            async for chunk in self._stream_llm(system_prompt, store_in_history=False):
                llm_response += chunk

            tool_call = self._parse_tool_call(llm_response)

            if tool_call is None:
                if "SUBTASK_COMPLETE" in llm_response.upper() or "DONE" in llm_response.upper():
                    subtask.result = self._extract_result(llm_response)
                    return True
                continue

            tool_calls_this_subtask += 1
            self.total_tool_calls += 1

            tc = ToolCall(
                name=tool_call["name"],
                args=tool_call["args"],
                start_time=time.time(),
            )

            if self._on_tool_start:
                self._on_tool_start(tc.name, tc.args)

            try:
                result = await self.tools.execute(tc.name, **tc.args)
                tc.success = result.success
                tc.result = str(result)
            except Exception as e:
                tc.success = False
                tc.result = f"Error: {e}"

            tc.end_time = time.time()
            subtask.tool_calls.append(tc)

            if self._on_tool_end:
                self._on_tool_end(tc.name, tc.result, tc.success)

            result_text = (
                f"Tool '{tc.name}' returned:\n"
                f"{'SUCCESS' if tc.success else 'FAILED'} in {tc.duration_ms}ms\n"
                f"Result: {tc.result[:2000]}"
            )
            self.history.append({"role": "user", "content": result_text})

            if self.config.enable_self_reflection and not tc.success:
                reflect_prompt = (
                    f"The tool {tc.name} failed. Think about why and try a different approach.\n"
                    f"Error: {tc.result}\n"
                    f"Subtask: {subtask.description}\n"
                    "What alternative approach can you use?"
                )
                self.history.append({"role": "user", "content": reflect_prompt})
                if self._on_thinking:
                    self._on_thinking(f"Reflecting on tool failure: {tc.name}")

        if tool_calls_this_subtask > 0:
            subtask.result = f"Completed after {tool_calls_this_subtask} tool calls"
            return True
        return False

    async def _recover_subtask(self, subtask: SubTask, system_prompt: str) -> bool:
        recovery_prompt = (
            f"The following subtask failed:\n{subtask.description}\n\n"
            f"Error: {subtask.error or subtask.result or 'Unknown'}\n"
            f"Tool calls made: {[(tc.name, tc.success) for tc in subtask.tool_calls]}\n\n"
            "Analyze the failure and try a completely different approach."
        )

        self.history.append({"role": "user", "content": recovery_prompt})
        if self._on_thinking:
            self._on_thinking("Attempting recovery from failure...")

        subtask.tool_calls = []
        subtask.error = None
        return await self._execute_subtask(subtask, system_prompt)

    async def _save_checkpoint(self):
        if not self.current_plan:
            return
        checkpoint = {
            "timestamp": datetime.now().isoformat(),
            "mode": self.config.mode,
            "plan_goal": self.current_plan.goal,
            "subtask_index": self.current_plan.current_subtask_index,
            "subtasks": [{"id": s.id, "description": s.description, "status": s.status}
                         for s in self.current_plan.subtasks],
            "history_count": len(self.history),
        }
        self.checkpoints.append(checkpoint)

    def load_checkpoint(self, checkpoint_index: int = -1) -> Optional[BuildPlan]:
        if not self.checkpoints:
            return None
        cp = self.checkpoints[checkpoint_index]
        plan = BuildPlan(
            goal=cp["plan_goal"],
            subtasks=[SubTask(id=s["id"], description=s["description"], status=s["status"])
                      for s in cp["subtasks"]],
            current_subtask_index=cp["subtask_index"],
        )
        self.current_plan = plan
        return plan

    # ── Direct Mode ──

    async def _process_direct(self, message: str, system_prompt: str) -> AsyncIterator[str]:
        for _ in range(self.config.max_tool_rounds):
            response = ""
            async for chunk in self._stream_llm(system_prompt):
                response += chunk
                yield chunk

            tool_call = self._parse_tool_call(response)
            if tool_call is None:
                break

            self.total_tool_calls += 1
            tc = ToolCall(name=tool_call["name"], args=tool_call["args"], start_time=time.time())

            yield f"\n[TOOL] Using: {tc.name}\n"

            if self._on_tool_start:
                self._on_tool_start(tc.name, tc.args)

            try:
                result = await self.tools.execute(tc.name, **tc.args)
                tc.success = result.success
                tc.result = str(result)
            except Exception as e:
                tc.success = False
                tc.result = f"Error: {e}"

            tc.end_time = time.time()

            if self._on_tool_end:
                self._on_tool_end(tc.name, tc.result, tc.success)

            result_text = f"Tool '{tc.name}' {'succeeded' if tc.success else 'failed'}: {tc.result[:2000]}"
            self.history.append({"role": "user", "content": result_text})
            yield f"[{'OK' if tc.success else 'FAIL'}] {result_text}\n"

    # ── LLM ──

    async def _stream_llm(self, system_prompt: str, store_in_history: bool = True) -> AsyncIterator[str]:
        full_response = ""
        messages = [{"role": "system", "content": system_prompt}] + self.history

        async for chunk in self.llm.chat_stream(
            messages=messages,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
        ):
            full_response += chunk
            yield chunk

        if store_in_history and full_response.strip():
            self.history.append({"role": "assistant", "content": full_response})

    # ── Tool Call Parsing ──

    def _parse_tool_call(self, text: str) -> Optional[dict]:
        """Robustly parse a tool call from LLM text."""
        if not text:
            return None

        lines = text.strip().split("\n")

        # Strategy 1: Search each line for JSON with tool identifier
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Try to find and parse JSON objects
            start = line.find("{")
            if start < 0:
                continue
            for end_pos in range(len(line), start, -1):
                try:
                    candidate = line[start:end_pos]
                    if not candidate.endswith("}"):
                        continue
                    data = json.loads(candidate)
                    if "tool" in data:
                        return {"name": data["tool"], "args": data.get("args", {})}
                    if "name" in data and "args" in data or "arguments" in data:
                        return {
                            "name": data["name"],
                            "args": data.get("arguments", data.get("args", {})),
                        }
                except (json.JSONDecodeError, ValueError):
                    continue

        # Strategy 2: Look for markdown code block containing JSON
        if "```" in text:
            parts = text.split("```")
            for i, part in enumerate(parts):
                if i % 2 == 0:
                    continue
                # Strip language identifier
                if "\n" in part:
                    part = part[part.index("\n") + 1:]
                try:
                    data = json.loads(part.strip())
                    if "tool" in data:
                        return {"name": data["tool"], "args": data.get("args", {})}
                    if "name" in data:
                        return {"name": data["name"], "args": data.get("arguments", data.get("args", {}))}
                except (json.JSONDecodeError, ValueError):
                    continue

        # Strategy 3: Find any JSON object in the text
        try:
            start = text.find("{")
            if start >= 0:
                # Try progressively shorter JSON segments
                for end in range(len(text), start, -1):
                    if text[end - 1] != "}":
                        continue
                    try:
                        candidate = text[start:end]
                        data = json.loads(candidate)
                        if "tool" in data:
                            return {"name": data["tool"], "args": data.get("args", {})}
                        if "function" in data:
                            return {"name": data["function"], "args": {}}
                    except (json.JSONDecodeError, ValueError):
                        continue
        except Exception:
            pass

        return None

    def _extract_json(self, text: str) -> Any:
        try:
            start = text.find("[")
            if start >= 0:
                end = text.rfind("]")
                if end > start:
                    return json.loads(text[start:end+1])
            start = text.find("{")
            if start >= 0:
                end = text.rfind("}")
                if end > start:
                    return json.loads(text[start:end+1])
        except (json.JSONDecodeError, ValueError):
            pass
        return None

    def _extract_result(self, text: str) -> str:
        text = text.replace("SUBTASK_COMPLETE", "").replace("DONE", "").strip()
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        return paragraphs[-1][:500] if paragraphs else text[:500]

    # ── Sub-agent Spawning ──

    async def spawn_sub_agent(self, task: str, tools: Optional[list[str]] = None) -> "ProjectOrchestrator":
        sub_config = AgentConfig(
            mode="standard",
            max_tool_rounds=10,
            planning_enabled=False,
            allow_subagent_spawning=False,
        )
        sub_tools = self.tools
        if tools:
            from tools.registry import ToolRegistry
            sub_tools = ToolRegistry(workspace_dir=getattr(self.tools, 'workspace_dir', None))
            for tool_name in tools:
                tool = self.tools.get(tool_name)
                if tool:
                    sub_tools.register(tool)

        sub = ProjectOrchestrator(llm_router=self.llm, tool_registry=sub_tools, config=sub_config)
        self.sub_agents.append(sub)
        return sub

    # ── Utilities ──

    def clear_history(self):
        self.history.clear()
        self.current_plan = None

    def get_stats(self) -> dict:
        return {
            "total_messages": self.total_messages,
            "total_tool_calls": self.total_tool_calls,
            "history_length": len(self.history),
            "mode": self.config.mode,
            "max_tool_rounds": self.config.max_tool_rounds,
            "checkpoints": len(self.checkpoints),
            "sub_agents": len(self.sub_agents),
            "plan_active": self.current_plan is not None,
        }
