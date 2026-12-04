@echo off
cd /d "%~dp0"
if not exist data\audit_dataset.json (set PYTHONPATH=D:\sylva_tools\python_libs& python build_dataset.py)
start "" http://localhost:8770
set PYTHONPATH=D:\sylva_tools\python_libs
python server.py 8770
