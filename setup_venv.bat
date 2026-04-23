@echo off
echo Creating FinRAG virtual environment...
python -m venv finrag-venv
call finrag-venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Virtual environment ready!
echo To activate later, run: finrag-venv\Scripts\activate
echo.
echo NOTE: torch installs CPU-only by default.
echo For GPU support, see: https://pytorch.org/get-started/locally/
