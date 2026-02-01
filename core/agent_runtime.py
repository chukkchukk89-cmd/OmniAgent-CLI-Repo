import json
import asyncio
from .llm_core import LLMEngine
from .context import ContextEngine

class Agent:
    def __init__(self, agent_id, config, llm_engine, memory_manager):
        self.id = agent_id
        self.name = config['name']
        self.role = config['role']
        self.system_prompt = config['system_prompt']
        self.model_type = config['model_type']
        self.llm = llm_engine
        self.memory = memory_manager
        self.context_engine = ContextEngine()

    async def run(self, user_objective, global_context=""):
        # 1. Sight: Get raw data
        file_tree = self.context_engine.generate_project_context()
        
        # NOTE: In a future update, we can let the agent REQUEST specific file content.
        # For now, we pass the tree.
        
        # 2. Prism: Assemble the prompt using MemoryManager to respect limits
        # We pass the role so MemoryManager knows what to prioritize
        full_prompt = self.memory.assemble_context(
            agent_role=self.role,
            system_prompt=self.system_prompt,
            user_input=f"{global_context}\n{user_objective}",
            file_tree=file_tree
        )
        
        # 3. Call LLM
        response = await self.llm.query(
            prompt=user_objective, 
            system_prompt=full_prompt, # We pass the constructed context as system prompt
            model_category=self.model_type
        )
        
        # 4. Action Parsing
        result = self.parse_response(response)
        
        # 5. Save to Long Term Memory
        self.memory.add_interaction(user_objective, result[:200] + "...", self.name)
        
        return result

    def parse_response(self, response):
        if "```json" in response:
            try:
                start = response.find("```json") + 7
                end = response.find("```", start)
                json_str = response[start:end].strip()
                action_data = json.loads(json_str)

                # TOOL: File Writer
                if action_data.get("action") == "write_file" and self.id == "engineering":
                    self.write_file(action_data["path"], action_data["content"])
                    return f"{response}\n\n\033[1;32m[SYSTEM] Automatically wrote file to {action_data['path']}\033[0m"

                # TOOL: Shell Executor (Ops Mode)
                if action_data.get("action") == "run_command" and self.id == "ops":
                    cmd = action_data.get("command")
                    confirm = input(f"\n\033[1;33m[SECURITY] Agent wants to run: {cmd}\033[0m\nAllow? (y/N): ")
                    if confirm.lower() == 'y':
                        result = self.run_shell(cmd)
                        return f"{response}\n\n\033[1;32m[SYSTEM] Command Output:\033[0m\n{result}"
                    else:
                        return f"{response}\n\n\033[1;31m[SYSTEM] Command blocked by user.\033[0m"

            except Exception as e:
                return f"{response}\n\n[SYSTEM] Action error: {e}"
        return response

    def write_file(self, path, content):
        import os
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(content)

    def run_shell(self, command):
        import subprocess
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
            return result.stdout if result.stdout else result.stderr
        except Exception as e:
            return str(e)

    