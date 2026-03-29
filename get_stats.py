import os

py_files = 0
total_lines = 0
for root, dirs, files in os.walk('.'):
    # Skip cache and venv
    dirs[:] = [d for d in dirs if d not in ['__pycache__', '.venv', 'venv', 'node_modules', '.git', 'logs', 'backups', '__pycache__']]
    for f in files:
        if f.endswith('.py'):
            py_files += 1
            try:
                with open(os.path.join(root, f), 'r', encoding='utf-8', errors='ignore') as file:
                    total_lines += len(file.readlines())
            except: pass

print(f'Python files: {py_files}')
print(f'Total lines of Python code: {total_lines}')
