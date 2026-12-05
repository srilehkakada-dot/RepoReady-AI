from html import escape

import streamlit as st

from ai_agent import generate_roadmap
from checks import analyze
from scanner import ScanError, scan_repository

st.set_page_config(
    page_title="RepoReady AI | Repository Health Analyzer",
    page_icon="🛠️",
    layout="wide",
)

st.markdown(
    """
<style>
.block-container {max-width: 1100px; padding-top: 2.5rem;}
footer, .stDeployButton {visibility: hidden;}
.hero h1 {font-size: 2.8rem; font-weight: 800; margin: 0 0 .3rem 0;}
.hero p {font-size: 1.1rem; opacity: .75; margin-bottom: 1.5rem;}
.card {border: 1px solid rgba(128,128,128,.25); background: rgba(128,128,128,.07);
       border-radius: 14px; padding: 1.1rem 1.3rem; height: 100%;}
.card .label {font-size: .78rem; text-transform: uppercase; letter-spacing: .07em; opacity: .65;}
.card .value {font-size: 1.9rem; font-weight: 700; line-height: 1.3;}
.card .sub {font-size: .88rem; opacity: .7;}
.bar {height: 8px; border-radius: 99px; background: rgba(128,128,128,.25); margin: .5rem 0; overflow: hidden;}
.bar div {height: 100%; border-radius: 99px;}
.gauge {position: relative; width: 150px; height: 150px; margin: .3rem auto;}
.gauge::before {content: ""; position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(var(--c) var(--p), rgba(128,128,128,.25) 0);
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 14px), #000 calc(100% - 13px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 14px), #000 calc(100% - 13px));}
.gauge .num {position: absolute; inset: 0; display: flex; flex-direction: column;
  align-items: center; justify-content: center;}
.gauge .num b {font-size: 2.5rem; line-height: 1;}
.gauge .num span {font-size: .8rem; opacity: .6;}
.issue {border: 1px solid rgba(128,128,128,.25); border-left: 5px solid var(--c);
  border-radius: 10px; padding: .9rem 1.1rem; margin-bottom: .8rem; background: rgba(128,128,128,.05);}
.issue .head {display: flex; align-items: center; gap: .6rem; margin-bottom: .4rem;}
.issue .pts {margin-left: auto; opacity: .6; font-size: .85rem;}
.issue .ev {font-size: .92rem; opacity: .85; margin-top: .25rem;}
.badge {font-size: .68rem; font-weight: 700; letter-spacing: .06em; padding: .15rem .5rem;
  border-radius: 99px; color: #fff; background: var(--c);}
.high {--c: #ef4444;} .medium {--c: #f59e0b;} .low {--c: #3b82f6;}
</style>
""",
    unsafe_allow_html=True,
)


def score_color(value):
    if value >= 85:
        return "#22c55e"
    if value >= 70:
        return "#3b82f6"
    if value >= 50:
        return "#f59e0b"
    return "#ef4444"


def card(label, value, sub=""):
    return (
        f'<div class="card"><div class="label">{label}</div>'
        f'<div class="value">{value}</div><div class="sub">{sub}</div></div>'
    )


@st.cache_data(ttl=600, show_spinner=False)
def load_repo(url):
    return scan_repository(url)


def render_summary(repo, result):
    score = result["score"]
    color = score_color(score)

    st.markdown(f"### [{repo['owner']}/{repo['repo']}]({repo['url']})")
    st.caption(repo["description"])

    left, right = st.columns([1, 2])
    with left:
        st.markdown(
            f'<div class="card" style="text-align:center">'
            f'<div class="label">Repository Health Score</div>'
            f'<div class="gauge" style="--c:{color}; --p:{score}%">'
            f'<div class="num"><b>{score}</b><span>out of 100</span></div></div>'
            f'<div class="value" style="color:{color}; font-size:1.3rem">{result["label"]}</div></div>',
            unsafe_allow_html=True,
        )
    with right:
        c1, c2 = st.columns(2)
        c1.markdown(card("Project type", result["project_type"], f"Main language: {repo['language']}"),
                    unsafe_allow_html=True)
        c2.markdown(card("Files scanned", len(repo["files"]), f"Branch: {repo['branch']}"),
                    unsafe_allow_html=True)
        st.write("")
        c3, c4 = st.columns(2)
        c3.markdown(card("Checks passed", len(result["passed"]), "Requirements met"),
                    unsafe_allow_html=True)
        c4.markdown(card("Issues found", len(result["issues"]), "Ordered by impact"),
                    unsafe_allow_html=True)

    st.write("")
    st.markdown("#### Category breakdown")
    cols = st.columns(len(result["categories"]))
    for col, (name, v) in zip(cols, result["categories"].items()):
        col.markdown(
            f'<div class="card"><div class="label">{name}</div>'
            f'<div class="value">{v["pct"]}%</div>'
            f'<div class="bar"><div style="width:{v["pct"]}%; background:{score_color(v["pct"])}"></div></div>'
            f'<div class="sub">{v["earned"]} of {v["total"]} points</div></div>',
            unsafe_allow_html=True,
        )
    st.write("")


def render_issues(result):
    if not result["issues"]:
        st.success("No issues found. This repository passes every applicable check.")
    for c in result["issues"]:
        sev = c["severity"]
        st.markdown(
            f'<div class="issue {sev}"><div class="head">'
            f'<span class="badge">{sev.upper()}</span><b>{escape(c["name"])}</b>'
            f'<span class="pts">-{c["points"]} pts</span></div>'
            f'<div class="ev"><b>Evidence:</b> {escape(c["evidence"])}</div>'
            f'<div class="ev"><b>Recommended fix:</b> {escape(c["fix"])}</div></div>',
            unsafe_allow_html=True,
        )


def render_ai(repo, result):
    with st.spinner("Generating AI roadmap..."):
        plan, error = generate_roadmap(repo, result)
    if error:
        st.info(error)
        return
    if not plan:
        return
    st.markdown(f"**Summary:** {plan.get('summary', '')}")
    for r in plan.get("roadmap", []):
        st.markdown(
            f"**{r.get('priority')}. {r.get('task')}** (effort: {r.get('effort')})  \n"
            f"{r.get('why')}  \n"
            f"*Based on finding: {r.get('finding')}*"
        )
    if plan.get("resume_description"):
        st.markdown("**Suggested resume description**")
        st.code(plan["resume_description"], language=None)


def render_passed(result):
    if not result["passed"]:
        st.info("No checks passed yet.")
    for c in result["passed"]:
        st.markdown(f"✅ **{c['name']}**  \n{c['evidence']}")


def render_scoring(result):
    st.markdown(
        "The score is calculated with fixed, transparent rules. The same repository always "
        "receives the same score.\n\n"
        "- **Documentation (30):** README, detail level, installation, usage, license\n"
        "- **Testing (25):** automated tests, continuous integration\n"
        "- **Configuration (25):** dependency file, .gitignore\n"
        "- **Structure (20):** folder organization, clean root, no committed .env files\n"
        "- **Code quality (25):** valid syntax, unused imports, function length, docstrings (Python only)\n\n"
        f"Detected project type: **{result['project_type']}**. Checks that do not apply to this type "
        "are skipped and do not affect the score."
    )
    if result["skipped"]:
        st.caption("Skipped: " + ", ".join(c["name"] for c in result["skipped"]))


def render(repo, result):
    render_summary(repo, result)
    tab1, tab_ai, tab2, tab3 = st.tabs(
        ["Priority improvements", "AI roadmap", "Passed checks", "How scoring works"]
    )
    with tab1:
        render_issues(result)
    with tab_ai:
        render_ai(repo, result)
    with tab2:
        render_passed(result)
    with tab3:
        render_scoring(result)


st.markdown(
    '<div class="hero"><h1>RepoReady AI</h1>'
    "<p>Analyze any public GitHub repository and get a transparent health score, "
    "evidence-based findings, and a clear improvement plan.</p></div>",
    unsafe_allow_html=True,
)

with st.form("scan_form"):
    col_a, col_b = st.columns([5, 1])
    url = col_a.text_input(
        "Repository URL",
        placeholder="https://github.com/username/repository",
        label_visibility="collapsed",
    )
    submitted = col_b.form_submit_button("Analyze", type="primary", use_container_width=True)

if submitted:
    if not url.strip():
        st.warning("Please enter a GitHub repository URL.")
        st.stop()
    try:
        with st.spinner("Scanning repository..."):
            repo = load_repo(url)
        render(repo, analyze(repo))
    except ScanError as e:
        st.error(str(e))
    except Exception:
        st.error("Something went wrong while analyzing this repository. Please try again.")
else:
    a, b, c = st.columns(3)
    a.markdown(card("1. Paste", "Repository URL", "Any public GitHub repository"), unsafe_allow_html=True)
    b.markdown(card("2. Analyze", "Automated checks", "Documentation, tests, configuration, code quality"),
               unsafe_allow_html=True)
    c.markdown(card("3. Improve", "Clear action plan", "Evidence and a fix for every issue"),
               unsafe_allow_html=True)

st.write("")
st.caption("RepoReady AI analyzes repository files only. It never runs any code from the repositories it scans.")