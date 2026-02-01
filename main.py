import asyncio
import os
import sys
from dotenv import load_dotenv
from core.orchestrator import Orchestrator

# Load environment variables from .env
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def main_loop():
    print("\n\033[1;36m=== OmniAgent CLI: The Cockpit ===\033[0m")
    
    if not os.getenv("HF_TOKEN"):
        print("\033[91mERROR: HF_TOKEN not set.\033[0m")
        return

    orch = Orchestrator()
    await orch.startup_scan()
    
    print("\033[92mSystem Ready.\033[0m Type \033[1m/help\033[0m for commands.")
    
    while True:
        # Dynamic Prompt
        mode_label = f"({orch.locked_mode.upper()})" if orch.locked_mode else "(Auto)"
        prompt_str = f"\n\033[1;34mOmni {mode_label}>\033[0m "
        
        try:
            user_input = input(prompt_str).strip()
            
            if not user_input:
                continue

            # --- Slash Command Handling ---
            if user_input.startswith("/"):
                cmd_parts = user_input.split()
                cmd = cmd_parts[0].lower()
                
                if cmd == "/exit" or cmd == "/quit":
                    break
                
                elif cmd == "/help":
                    print("""
\033[1mCOMMAND CENTER:\033[0m
  /modes          - List all available Agent Personas
  /switch <mode>  - Lock the system to a specific agent
  /auto           - Release lock (let AI decide)
  /tools          - List capabilities and how to prompt them
  /scan           - Re-run the project analysis
  /exit           - Shutdown
""")
                
                elif cmd == "/modes":
                    print(orch.list_modes())
                
                elif cmd == "/tools":
                    print(orch.list_tools())
                
                elif cmd == "/switch":
                    if len(cmd_parts) > 1:
                        print(orch.set_mode(cmd_parts[1]))
                    else:
                        print("Usage: /switch <mode_name>")
                        
                elif cmd == "/auto":
                    print(orch.set_mode("auto"))
                    
                elif cmd == "/scan":
                    await orch.startup_scan()
                    
                else:
                    print(f"Unknown command: {cmd}")
                
                continue 
            # ------------------------------

            await orch.process(user_input)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main_loop())
