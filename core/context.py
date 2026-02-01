import os
import subprocess
import glob

class ContextEngine:
    def __init__(self, root_dir="."):
        self.root = root_dir
        self.ignore_patterns = [
            "node_modules", ".git", "__pycache__", "dist", "build", "coverage", 
            "*.lock", "*.log", ".DS_Store"
        ]

    def get_file_tree(self, max_depth=3):
        """Generates a text representation of the file structure."""
        tree = []
        start_level = self.root.count(os.sep)
        for root, dirs, files in os.walk(self.root):
            level = root.count(os.sep) - start_level
            if level > max_depth:
                continue
            
            # Filtering
            dirs[:] = [d for d in dirs if d not in self.ignore_patterns]
            
            indent = "  " * level
            tree.append(f"{indent}{os.path.basename(root)}/")
            for f in files:
                if not any(fn in f for fn in ['.pyc', '.png', '.jpg']): # Simple binary filter
                    tree.append(f"{indent}  {f}")
        return "\n".join(tree)

    def read_critical_files(self):
        """Reads config files to determine tech stack."""
        critical_files = ["package.json", "requirements.txt", "Dockerfile", "docker-compose.yml", "Cargo.toml", "gemini.md"]
        content = ""
        for fname in critical_files:
            if os.path.exists(fname):
                try:
                    with open(fname, 'r') as f:
                        content += f"\n--- {fname} ---\n{f.read()[:1000]}\n" # Limit to 1000 chars
                except:
                    pass
        return content

    def get_code_snippet(self, file_path, lines=50):
        """Reads a specific file for the Builder agent."""
        if not os.path.exists(file_path):
            return "File not found."
        try:
            with open(file_path, 'r') as f:
                return f.read()[:(lines*100)] # Rough char limit
        except Exception as e:
            return f"Error reading file: {e}"

    def generate_project_context(self):
        """Compiles the 'State of the Union' for the AI."""
        return f"""
PROJECT CONTEXT:
[Directory Structure]
{self.get_file_tree()}

[Critical Configuration]
{self.read_critical_files()}
"""
