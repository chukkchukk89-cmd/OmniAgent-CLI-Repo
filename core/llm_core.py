import aiohttp
import asyncio
import yaml
import json
import os
import time

# Load Config
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "../config/agent_modes.yaml")
with open(CONFIG_PATH, "r") as f:
    CONFIG = yaml.safe_load(f)

HF_API_URL = "https://router.huggingface.co/models/"

class LLMEngine:
    def __init__(self):
        self.hf_token = os.getenv("HF_TOKEN")
        self.headers = {"Authorization": f"Bearer {self.hf_token}"}
        
    async def query(self, prompt, system_prompt, model_category="reasoning"):
        """
        Executes the Cascading Fallback Cycle.
        """
        models = CONFIG["models"][model_category]
        chain = [models["primary"], models["secondary"], models["tertiary"]]
        
        full_prompt = f"""<|system|>
{system_prompt}
<|user|>
{prompt}
<|assistant|>
"""
        
        for model in chain:
            print(f"  >> [LLM] Attempting with {model}...")
            # Retry loop for the specific model
            for attempt in range(CONFIG["system"]["retry_limit"]):
                try:
                    payload = {
                        "inputs": full_prompt,
                        "parameters": {"max_new_tokens": 2048, "temperature": 0.7, "return_full_text": False}
                    }
                    
                    async with aiohttp.ClientSession() as session:
                        async with session.post(f"{HF_API_URL}{model}", headers=self.headers, json=payload) as response:
                            if response.status == 200:
                                result = await response.json()
                                if isinstance(result, list) and "generated_text" in result[0]:
                                    return result[0]["generated_text"]
                                return str(result)
                            
                            # Handle loading/rate limits
                            error_data = await response.json()
                            print(f"  !! [Error] {model}: {error_data.get('error', 'Unknown')}")
                            
                            if "loading" in str(error_data).lower():
                                wait_time = error_data.get("estimated_time", 5)
                                print(f"     ... Model loading, waiting {wait_time}s")
                                await asyncio.sleep(wait_time)
                                continue # Retry same model
                                
                except Exception as e:
                    print(f"  !! [Exception] {e}")
                
                # Exponential backoff before retry
                await asyncio.sleep(CONFIG["system"]["retry_delay_base"] * (attempt + 1))
            
            print(f"  -- [Fallback] {model} failed. Switching to next tier.")
            
        return "CRITICAL FAILURE: All models in the fallback chain failed."
