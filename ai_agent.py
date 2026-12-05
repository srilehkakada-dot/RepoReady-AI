import json
import os

from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")


def _get_api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


def _extract_json(text):
    text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON found in model output")
    return json.loads(text[start:end + 1])


def generate_roadmap(repo, result):
    """Ask Gemini to prioritize the findings. Returns (plan, error_message)."""
    key = _get_api_key()
    if not key:
        return None, "AI roadmap is unavailable because no API key is configured."
    if not result["issues"]:
        return {
            "summary": "This repository passes every applicable check. No improvements are required.",
            "roadmap": [],
            "resume_description": "",
        }, None

    from google import genai

    findings = [
        {
            "name": c["name"],
            "severity": c["severity"],
            "points": c["points"],
            "evidence": c["evidence"],
        }
        for c in result["issues"]
    ]
    prompt = f"""You are a senior software engineer reviewing a GitHub repository.

Repository: {repo['owner']}/{repo['repo']}
Project type: {result['project_type']}
Health score: {result['score']}/100
Findings (each has evidence from an automated scan):
{json.dumps(findings, indent=2)}

Write an improvement plan using ONLY these findings. Do not invent problems that are not listed.

Return ONLY valid JSON in exactly this shape:
{{
  "summary": "2 sentences describing the repository's current state",
  "roadmap": [
    {{"priority": 1, "task": "specific action", "why": "why it matters", "effort": "S or M or L", "finding": "exact name of one finding above"}}
  ],
  "resume_description": "two professional sentences describing this project for a resume"
}}
Order the roadmap by impact. Write in clear, professional English."""

    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(model=MODEL, contents=prompt)
        plan = _extract_json(response.text)
    except Exception as e:
        return None, f"The AI roadmap could not be generated right now ({type(e).__name__}). The analysis above is still valid."

    # Verification: every task must reference a real finding
    known = {f["name"] for f in findings}
    plan["roadmap"] = [r for r in plan.get("roadmap", []) if r.get("finding") in known]
    return plan, None