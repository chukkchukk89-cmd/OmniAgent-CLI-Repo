import json

class MemoryManager:
    def __init__(self, max_tokens=8000):
        self.history = []  # List of {"role": "user/assistant", "content": "..."}
        self.max_tokens = max_tokens
        # Rough approximation: 1 token ~= 4 chars. Safe buffer included.
        self.char_limit = int(self.max_tokens * 3.5) 

    def add_interaction(self, user_input, agent_response, agent_name):
        """Saves the turn to history."""
        self.history.append({
            "role": "user", 
            "content": f"[To {agent_name}]: {user_input}"
        })
        self.history.append({
            "role": "assistant", 
            "content": f"[{agent_name}]: {agent_response}"
        })

    def get_history_string(self):
        """Formats history as text."""
        return "\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in self.history])

    def assemble_context(self, agent_role, system_prompt, user_input, file_tree, file_content=""):
        """
        The Context Prism: Assembles the prompt based on Agent Needs.
        """
        
        # 1. BASE: System Prompt + User Input (Must have)
        base_prompt = f"""
<|system|>
{system_prompt}

<|user|>
TASK: {user_input}
"""
        used_chars = len(base_prompt)
        remaining_chars = self.char_limit - used_chars

        # 2. PRISM LOGIC: What does this agent actually need?
        # If it's a Builder/Engineer, CODE CONTENT is priority.
        # If it's an Architect, FILE TREE is priority.
        
        context_block = ""
        
        if "Engineer" in agent_role or "Builder" in agent_role:
            # Priority: File Content -> File Tree -> History
            if file_content and len(file_content) < (remaining_chars * 0.6):
                context_block += f"\n[ACTIVE FILE CONTENT]\n{file_content}\n"
                used_chars += len(context_block)
            
            if len(file_tree) < (remaining_chars - used_chars) * 0.5:
                context_block += f"\n[FILE STRUCTURE]\n{file_tree}\n"
                
        elif "Architect" in agent_role or "Strategy" in agent_role:
            # Priority: File Tree -> History -> (No file content usually)
            if len(file_tree) < (remaining_chars * 0.8):
                context_block += f"\n[PROJECT STRUCTURE]\n{file_tree}\n"

        else:
            # General generic context
            context_block += f"\n[CONTEXT]\n{file_tree}\n"

        # 3. HISTORY: Fill the rest of the bucket with recent history
        # We perform a "Sliding Window" here
        history_block = ""
        available_for_history = self.char_limit - len(base_prompt) - len(context_block)
        
        if available_for_history > 500:
            # Get latest messages that fit
            full_history = self.get_history_string()
            if len(full_history) > available_for_history:
                # Slice from the END (keep recent)
                history_block = "\n[RECENT MEMORY]\n..." + full_history[-available_for_history:]
            else:
                history_block = "\n[MEMORY]\n" + full_history

        # 4. Final Assembly
        final_prompt = f"{system_prompt}\n{context_block}\n{history_block}\n\nUSER REQUEST: {user_input}"
        
        return final_prompt
