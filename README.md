# RepoReady AI

A web app that analyzes any public GitHub repository and produces a transparent
health score with evidence-based findings and recommended fixes.

**Live demo:** https://repoready-ai.streamlit.app

## Features
- Detects project type (Python, Node.js, static website) and applies relevant checks
- Evaluates documentation, testing, configuration, and project structure
- Clear 100-point scoring with an explanation for every issue
- Never executes code from scanned repositories

## Installation
pip install -r requirements.txt

## Usage
python -m streamlit run app.py

## Roadmap
- Python code-quality analysis (AST)
- AI-generated improvement roadmap
- Score history and re-scan comparison
