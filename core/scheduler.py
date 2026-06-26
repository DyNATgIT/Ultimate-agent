"""
Task Scheduler - Run tasks automatically

Schedule tasks like:
- Daily weather report at 9am
- Check stock prices every hour
- Send daily summary at 6pm
- Backup files every night
"""
import json
import time
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class ScheduledTask:
    """A scheduled task"""
    id: str
    name: str
    description: str
    prompt: str  # What to ask the agent
    schedule: str  # "daily:09:00", "hourly", "every:30m", "once:2024-01-01T09:00"
    enabled: bool = True
    last_run: Optional[float] = None
    next_run: Optional[float] = None
    created_at: float = 0
    run_count: int = 0


class TaskScheduler:
    """
    Manages scheduled tasks
    
    Schedule formats:
    - "daily:HH:MM" - Run daily at specific time
    - "hourly" - Run every hour
    - "every:NNm" - Run every NN minutes
    - "once:YYYY-MM-DDTHH:MM" - Run once at specific time
    """
    
    def __init__(self, workspace_dir: str, agent=None):
        self.workspace = Path(workspace_dir)
        self.tasks_file = self.workspace / "scheduled_tasks.json"
        self.tasks: Dict[str, ScheduledTask] = {}
        self.agent = agent
        self._load_tasks()
    
    def _load_tasks(self):
        """Load tasks from disk"""
        if self.tasks_file.exists():
            try:
                data = json.loads(self.tasks_file.read_text())
                for task_id, task_data in data.items():
                    self.tasks[task_id] = ScheduledTask(**task_data)
            except:
                pass
    
    def _save_tasks(self):
        """Save tasks to disk"""
        self.workspace.mkdir(parents=True, exist_ok=True)
        data = {tid: asdict(task) for tid, task in self.tasks.items()}
        self.tasks_file.write_text(json.dumps(data, indent=2))
    
    def add_task(
        self,
        name: str,
        prompt: str,
        schedule: str,
        description: str = ""
    ) -> ScheduledTask:
        """Add a new scheduled task"""
        task_id = f"task_{int(time.time())}_{len(self.tasks)}"
        
        task = ScheduledTask(
            id=task_id,
            name=name,
            description=description or name,
            prompt=prompt,
            schedule=schedule,
            created_at=time.time(),
            next_run=self._calculate_next_run(schedule)
        )
        
        self.tasks[task_id] = task
        self._save_tasks()
        
        return task
    
    def remove_task(self, task_id: str):
        """Remove a task"""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self._save_tasks()
    
    def enable_task(self, task_id: str):
        """Enable a task"""
        if task_id in self.tasks:
            self.tasks[task_id].enabled = True
            self._save_tasks()
    
    def disable_task(self, task_id: str):
        """Disable a task"""
        if task_id in self.tasks:
            self.tasks[task_id].enabled = False
            self._save_tasks()
    
    def _calculate_next_run(self, schedule: str) -> float:
        """Calculate next run time from schedule"""
        now = time.time()
        
        if schedule.startswith("daily:"):
            # daily:HH:MM
            time_str = schedule.split(":")[1] + ":" + schedule.split(":")[2]
            hour, minute = map(int, time_str.split(":"))
            
            # Calculate next run
            now_dt = datetime.now()
            next_dt = now_dt.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            if next_dt <= now_dt:
                next_dt = next_dt.replace(day=next_dt.day + 1)
            
            return next_dt.timestamp()
        
        elif schedule == "hourly":
            return now + 3600
        
        elif schedule.startswith("every:"):
            # every:NNm
            minutes = int(schedule.replace("every:", "").replace("m", ""))
            return now + (minutes * 60)
        
        elif schedule.startswith("once:"):
            # once:YYYY-MM-DDTHH:MM
            time_str = schedule.replace("once:", "")
            dt = datetime.fromisoformat(time_str)
            return dt.timestamp()
        
        return now + 3600  # Default: 1 hour
    
    async def check_and_run(self):
        """Check for tasks that need to run"""
        now = time.time()
        
        for task_id, task in self.tasks.items():
            if not task.enabled:
                continue
            
            if task.next_run and task.next_run <= now:
                await self._run_task(task)
    
    async def _run_task(self, task: ScheduledTask):
        """Run a scheduled task"""
        if not self.agent:
            return
        
        print(f"⏰ Running scheduled task: {task.name}")
        
        try:
            # Run the task
            response = await self.agent.chat(task.prompt)
            
            # Update task
            task.last_run = time.time()
            task.run_count += 1
            task.next_run = self._calculate_next_run(task.schedule)
            
            self._save_tasks()
            
            print(f"✅ Task completed: {task.name}")
            print(f"   Response: {response[:100]}...")
            
            return response
            
        except Exception as e:
            print(f"❌ Task failed: {task.name} - {e}")
            return None
    
    def list_tasks(self) -> List[Dict[str, Any]]:
        """List all tasks"""
        return [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "prompt": t.prompt[:100],
                "schedule": t.schedule,
                "enabled": t.enabled,
                "run_count": t.run_count,
                "next_run": datetime.fromtimestamp(t.next_run).strftime("%Y-%m-%d %H:%M") if t.next_run else None
            }
            for t in self.tasks.values()
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get scheduler statistics"""
        return {
            "total_tasks": len(self.tasks),
            "enabled_tasks": sum(1 for t in self.tasks.values() if t.enabled),
            "total_runs": sum(t.run_count for t in self.tasks.values())
        }


# Example scheduled tasks
EXAMPLE_TASKS = [
    {
        "name": "Morning Weather",
        "prompt": "What's the weather in my city today?",
        "schedule": "daily:09:00",
        "description": "Get daily weather report"
    },
    {
        "name": "Stock Check",
        "prompt": "What's the current price of AAPL?",
        "schedule": "hourly",
        "description": "Check Apple stock price"
    },
    {
        "name": "Daily Summary",
        "prompt": "Give me a summary of what we discussed today",
        "schedule": "daily:18:00",
        "description": "Daily conversation summary"
    },
    {
        "name": "Joke of the Day",
        "prompt": "Tell me a joke",
        "schedule": "daily:12:00",
        "description": "Daily joke at noon"
    }
]
