import asyncio
import json
import yaml
import os
from .llm_core import LLMEngine
from .agent_runtime import Agent
from .context import ContextEngine
from .memory import MemoryManager

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "../config/agent_modes.yaml")
with open(CONFIG_PATH, "r") as f:
    CONFIG = yaml.safe_load(f)

class Orchestrator:
    def __init__(self):
        self.llm = LLMEngine()
        self.context_engine = ContextEngine()
        self.memory = MemoryManager() # The Shared Brain
        self.agent_config = CONFIG["agents"]
        self.active_agents = {}
        self.global_context = "Session Started."
        self.locked_mode = None 

        # Initialize Agent Instances with Memory
        for aid, aconf in self.agent_config.items():
            self.active_agents[aid] = Agent(aid, aconf, self.llm, self.memory)

    def list_modes(self):
        output = "\n\033[1;33mAVAILABLE MODES (AGENTS):\033[0m\n"
        for aid, data in self.agent_config.items():
            active_marker = " [ACTIVE]" if self.locked_mode == aid else ""
            output += f"- \033[1m{aid:<12}\033[0m : {data['description']}{active_marker}\n"
        return output

    def list_tools(self):
        return """
\033[1;33mTOOL REGISTRY & TRIGGER PROMPTS:\033[0m

1. \033[1mFileSystem Scanner\033[0m (Passive / All Modes)
   - \033[3m"What files are in this project?"\033[0m
   - \033[3m"Analyze the file structure."\033[0m

2. \033[1mFile Writer\033[0m (Engineering Mode Only)
   - \033[3m"Create a file named server.py..."\033[0m
   - \033[3m"Refactor main.py to include..."\033[0m

3. \033[1mStrategy Analyzer\033[0m (Strategy Mode)
   - \033[3m"Find missed opportunities."\033[0m
   - \033[3m"/scan" command\033[0m
"""

    def set_mode(self, mode_name):
        if mode_name == "auto":
            self.locked_mode = None
            return "Switched to \033[1mAUTO (Orchestrator)\033[0m mode."
        
        if mode_name in self.active_agents:
            self.locked_mode = mode_name
            return f"Switched to \033[1m{mode_name.upper()}\033[0m mode."
        return f"Error: Mode '{mode_name}' not found."

    async def startup_scan(self):
        print("\n  >> [Orchestrator] Running Deep Project Scan...")
        
        # We don't need to manually read files here anymore; 
        # The Agent.run() method will pull context automatically via MemoryManager.
        
        prompt = f"""
        Analyze this project context immediately.
        Identify:
        1. Current Tech Stack & Maturity.
        2. 3 Critical Missing Features or Risks.
        3. 3 Low-hanging 'Missed Opportunities' for refactoring.
        4. A suggested objective for this session.
        """
        
        analysis = await self.active_agents["strategy"].run(prompt, "INITIALIZATION")
        self.global_context = analysis
        print(f"\n=== 🧠 PROJECT SITREP ===\n{analysis}\n=========================\n")

    async def route_request(self, user_input):
        if self.locked_mode:
            return [self.locked_mode]

        router_prompt = f"""
        [Global Context] {self.global_context}
        [User Request] "{user_input}"
        
        Select the best agents (max 2) from: {list(self.active_agents.keys())}
        Return JSON list: ["agent_id"]
        """
        
        response = await self.llm.query(
            prompt=router_prompt, 
            system_prompt="You are the Manager. Return ONLY JSON.",
            model_category="reasoning"
        )
        
        try:
            clean = response.replace("```json", "").replace("```", "").strip()
            return json.loads(clean)
        except:
            return ["engineering"]

    async def process(self, user_input):
        agents = await self.route_request(user_input)
        
        if self.locked_mode:
            print(f"  >> [Locked] Using: {agents[0]}")
        else:
            print(f"  >> [Auto-Pilot] Delegating to: {', '.join(agents)}")
        
        tasks = []
        for agent_id in agents:
            if agent_id in self.active_agents:
                tasks.append(self.active_agents[agent_id].run(user_input, self.global_context))
        
        results = await asyncio.gather(*tasks)
        
        for i, res in enumerate(results):
            name = self.active_agents[agents[i]].name
            print(f"\n> [{name}]:\n{res}\n")