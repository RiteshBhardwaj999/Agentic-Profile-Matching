# 🚀 Recruitment Matching System - Complete Implementation

A recruitment matching system built on a **LangGraph workflow** that scores and ranks
candidates against a job description, with multi-round screening, a conversational
interface, and detailed match reports.

> **How it works (important):** The scoring, requirement extraction, search, and
> explanation logic in this project is **deterministic and rule-based** — keyword and
> regex matching with word-boundary checks, not an LLM. The `RecruitmentMatchingAgent`
> is built as a LangGraph graph and includes an LLM-ready scaffold (a `ChatAnthropic`
> client and a `ToolNode`), but the current pipeline does **not** call an LLM, so it
> runs offline and **does not require an API key**. See
> [Architecture](#architecture) for how to wire in a live model.

---

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Assignment Requirements](#assignment-requirements)
3. [Installation & Setup](#installation--setup)
4. [Project Structure](#project-structure)
5. [Usage Guide](#usage-guide)
6. [API Reference](#api-reference)
7. [Advanced Features](#advanced-features)
8. [Architecture](#architecture)

---

## 🎯 Project Overview

This is a comprehensive solution for recruiting that combines:

- **Part A: Agent Architecture** - LangGraph-based workflow with structured state
- **Part B: Interactive Features** - Natural language interface with iterative refinement  
- **Part C: Advanced Capabilities** - Multi-round screening with detailed match reports

The system processes a batch of resumes, ranks them with a transparent scoring
algorithm (must-have / nice-to-have / experience weighting), and produces a
step-by-step explanation for each candidate's position in the ranking. Because the
scoring is rule-based, every ranking decision is fully inspectable and reproducible.

---

## 📝 Assignment Requirements

### Part A: Agent Architecture (40%)

✅ **Agent State Design**
- Tracks conversation history throughout workflow
- Maintains parsed job requirements understanding
- Stores candidate shortlist and scoring reasoning
- Supports multi-round screening progression

✅ **Agent Workflow (Graph Structure)**
```
START → Parse JD → Extract Requirements → Search Resumes → 
Rank Candidates → Generate Report → Human Feedback Loop → END
```

✅ **Tools Available to Agent**
- `extract_requirements(jd)` - Parse must-have vs nice-to-have requirements
- `search_resumes(query, resumes)` - Keyword/TF-IDF-style resume search (a RAG *simulator*; swap in a real vector store for production)
- `compare_candidates(candidates)` - Head-to-head comparison analysis
- `generate_interview_questions(candidate)` - Create screening questions
- `rank_candidates_tool(candidates, requirements)` - Intelligent ranking
- `generate_match_report(candidate, requirements)` - Detailed analysis

**Implementation:**
- `matching_agent.py` - Core LangGraph workflow with state management
- `AgentState` TypedDict - Complete state tracking
- `RecruitmentMatchingAgent` - Main orchestrator class
- Async/await support for scalability

---

### Part B: Interactive Features (30%)

✅ **Conversational Interface**
- Natural language queries: "Find me candidates with React and 3+ years experience"
- Comparison requests: "Compare the top 3 matches side by side"
- Explainability: "Why did John rank higher than Jane?"
- Intent detection and routing

✅ **Iterative Refinement**
- Allow mid-conversation criteria adjustments
- Automatic re-ranking based on refined requirements
- Explanation of ranking changes
- Feedback loop integration

**Implementation:**
- `ConversationalMatcher` class with intent detection
- `_handle_search_query()` - Search-based queries
- `_handle_compare_query()` - Comparison analysis
- `_handle_explain_query()` - Ranking explanations
- `_handle_refine_query()` - Iterative refinement
- Web interface (React + CSS) for visual interaction

---

### Part C: Advanced Capabilities (30%)

✅ **Multi-Round Screening**
- Round 1: Initial screening - Top 10 from all candidates
- Round 2: Deep analysis - Detailed evaluation of top 10
- Round 3: Final recommendations - Generate hire/no-hire verdict
- Progressive narrowing with increasing analysis depth

✅ **Explainability**
- Generate detailed match reports per candidate
- Highlight strengths and gaps
- Provide improvement suggestions for borderline cases
- Show comparison matrices between candidates
- Explain ranking decision logic

**Implementation:**
- `_multi_round_screening_node()` - Multi-round orchestration
- `MatchReportGenerator` class - Detailed report generation
- `CandidateComparator` - Comparison analysis
- Strength/gap identification algorithms
- Scoring visualization and explanations

---

## 🔧 Installation & Setup

### Prerequisites
```bash
Python 3.10+
pip
virtualenv (optional but recommended)
```

### Step 1: Clone/Setup Project
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Install Dependencies

A `requirements.txt` is already included. Install it with:
```bash
pip install -r requirements.txt
```

Core dependencies are `langchain`, `langgraph`, `langchain-anthropic`, `pydantic`
(all `>=` pinned), plus optional `PyPDF2` / `python-docx` for PDF/DOCX resume
parsing. See `requirements.txt` for the authoritative list.

### Step 3: Configure API Keys (optional)

The current pipeline is deterministic and **runs without an API key**. You only
need one if you extend the agent to call a live model (see
[Architecture](#architecture)):
```bash
# Optional — only needed once you wire in a live LLM
export ANTHROPIC_API_KEY="your-api-key-here"
```

---

## 📁 Project Structure

```
recruitment-matcher/
├── matching_agent.py          # Part A: LangGraph agent, state & conversational interface
├── tools.py                   # Part A: Extraction, comparison, scoring tools
├── utils.py                   # Utilities: File I/O, text parsing, RAG simulator
├── demo_app.py                # Part B: Interactive CLI demo
├── test_scenarios.py          # 7 end-to-end demonstration scenarios
├── config_and_examples.py     # Sample JDs/resumes and configuration
├── web_interface.jsx          # Part B: React component (integrate into your own app)
├── web_interface.css          # Part B: Styling for the React component
├── state_machine_diagram.md   # Workflow / state diagram
├── IMPLEMENTATION_GUIDE.md    # Deep-dive implementation notes
├── QUICK_REFERENCE.md         # Quick API reference
├── requirements.txt           # Dependencies
└── README.md                  # This file

Approximate sizes (lines):
- matching_agent.py:  ~795   (LangGraph workflow + ConversationalMatcher)
- tools.py:           ~625   (extraction, scoring, comparison, reports)
- utils.py:           ~504   (file I/O, text parsing, RAG simulator)
- demo_app.py:        ~508   (interactive CLI demo)
- test_scenarios.py:  ~593   (7 demonstration scenarios)
- web_interface.jsx:  ~385   (React component)
- web_interface.css:  ~715   (styling)
```

---

## 🚀 Usage Guide

### Option 1: Interactive CLI Demo

```bash
python demo_app.py
```

This launches an interactive menu where you can:

1. **Load Job Description** - Paste JD or use sample
2. **Load Resumes** - Load from directory or use samples (4 candidates)
3. **Extract Requirements** - Parse must-have/nice-to-have skills
4. **Score Candidates** - Run intelligent ranking algorithm
5. **Compare Candidates** - Head-to-head analysis of top 3
6. **Natural Language Query** - Ask questions like "Why did X rank higher?"
7. **Multi-Round Screening** - See all 3 screening rounds
8. **Generate Interview Questions** - Get screening questions for top candidate
9. **View Reports** - See detailed match reports with strengths/gaps

**Sample Interaction:**
```
📋 MAIN MENU
1. Load Job Description
2. Load Resumes
...

Enter your choice: 1
1. Use sample JD
Enter choice: 1
✅ Sample JD loaded

Enter your choice: 2
1. Use sample resumes
Enter choice: 1
✅ Loaded 4 sample resumes
   • Alice
   • Bob
   • Carol
   • David
```

### Option 2: Programmatic Usage

```python
import asyncio
from matching_agent import RecruitmentMatchingAgent, ConversationalMatcher
from utils import DataProcessor

# Initialize agent
agent = RecruitmentMatchingAgent()

# Load data
jd = "Senior Software Engineer..."
resumes = {
    "candidate_1": "Resume text...",
    "candidate_2": "Resume text..."
}

# Run workflow
result = await agent.run(jd, resumes)

# Access results
print(f"Shortlist: {result['shortlist']}")
print(f"Reports: {result['match_reports']}")
```

### Option 3: Conversational Interface

```python
from matching_agent import ConversationalMatcher

matcher = ConversationalMatcher()

# Natural language queries
response = matcher.handle_query("Find candidates with React and 3+ years")
print(response)  # Returns: "🔍 Searching for candidates matching..."

response = matcher.handle_query("Why did Alice rank higher than Bob?")
print(response)  # Returns: Detailed explanation of ranking differences
```

### Option 4: Web Interface

`web_interface.jsx` and `web_interface.css` are provided as a standalone React
component, **not a runnable app** — there is no `package.json` or build setup in
this repo. To use it, drop the component into your own React project (e.g. one
scaffolded with Vite or Create React App), wire it to a backend that exposes the
`RecruitmentMatchingAgent` results as JSON, and import the CSS.

Once integrated, the interface provides:
- Visual candidate ranking with score bars
- Interactive natural language query builder
- Multi-round screening visualization
- Detailed candidate profile cards
- Real-time search and filtering

---

## 🔌 API Reference

### RecruitmentMatchingAgent

Main orchestrator class implementing the LangGraph workflow.

```python
class RecruitmentMatchingAgent:
    def __init__(self, model_name: str = "claude-3-5-sonnet-20241022")

    async def run(self, job_description: str,
                  resume_texts: Dict[str, str],
                  user_feedback: str = "") -> AgentState

    def get_explanation(self, state: AgentState) -> str
```

> `model_name` is only used if you wire in a live LLM (the default pipeline never
> calls it). If you do, consider updating this to a current Claude model id.

**Example:**
```python
agent = RecruitmentMatchingAgent()
result = await agent.run(jd, resumes)
explanation = agent.get_explanation(result)
```

### ConversationalMatcher

Wrapper for conversational interface with intent detection.

```python
class ConversationalMatcher:
    def handle_query(self, query: str) -> str
    
    def add_message(self, role: str, content: str)
    
    def _detect_intent(self, query: str) -> str
```

**Supported Intents:**
- `search` - Find candidates matching criteria
- `compare` - Head-to-head comparison
- `explain` - Ranking explanations
- `refine` - Adjust criteria and re-rank

### RequirementExtractor

Extract and structure job requirements.

```python
class RequirementExtractor:
    @staticmethod
    def extract_requirements(job_description: str) -> Dict[str, Any]
```

**Returns:**
```python
{
    "must_haves": [{"text": "...", "importance": "must_have", "skill_types": [...]}],
    "nice_to_haves": [...],
    "seniority_years": 5,
    "total_requirements": 12
}
```

### CandidateScorer

Score candidates against requirements.

```python
class CandidateScorer:
    @staticmethod
    def score_candidate(
        resume_text: str,
        requirements: Dict[str, Any],
        candidate_id: str,
        candidate_name: str
    ) -> Dict[str, Any]
```

**Returns:**
```python
{
    "candidate_id": "alice",
    "name": "Alice Johnson",
    "overall_score": 51.7,       # weighted blend, see below
    "must_have_match": 49.0,
    "nice_to_have_match": 31.7,
    "experience_match": 100.0,   # candidate years vs. JD seniority
    "strengths": ["Strong match for: ..."],
    "gaps": ["Gap in: ..."]
}
```

**Scoring formula:** `overall = must_have*0.6 + nice_to_have*0.2 + experience*0.2`
(scaled to 0–100). Keyword matching uses word boundaries, so short tokens like
`go` or `r` don't produce false matches inside longer words. Scores are absolute
against the requirements, so a realistic run typically lands in the 30–65% range
rather than near 100% — the numbers above are real output from the sample data.

### CandidateComparator

Compare multiple candidates.

```python
class CandidateComparator:
    @staticmethod
    def compare_candidates(
        candidate_scores: List[Dict[str, Any]],
        requirements: Dict[str, Any]
    ) -> Dict[str, Any]
```

### InterviewQuestionGenerator

Generate targeted screening questions.

```python
class InterviewQuestionGenerator:
    @staticmethod
    def generate_questions(
        candidate_name: str,
        resume_text: str,
        requirements: Dict[str, Any]
    ) -> List[str]
```

**Returns:**
```python
[
    "Tell us about your most challenging technical project...",
    "Describe your experience with Python...",
    "Walk us through how you would approach...",
    ...
]
```

### MatchReportGenerator

Generate detailed match reports.

```python
class MatchReportGenerator:
    @staticmethod
    def generate_report(
        candidate_score: Dict[str, Any],
        requirements: Dict[str, Any],
        resume_text: str
    ) -> str
```

**Returns:** Formatted report with scores, strengths, gaps, and recommendations.

---

## 🎓 Advanced Features

### Multi-Round Screening

The `multi_round_screening` node runs all three rounds in a single pass, with each
round narrowing the **survivors** of the previous round (not re-slicing the full
pool):

**Round 1: Initial Screening**
- Full candidate pool → top 10
- Focuses on hard requirements match

**Round 2: Deep Analysis**
- Round-1 survivors → top 5
- Detailed match reports and interview questions (generated in `generate_reports`)

**Round 3: Final Recommendations**
- Round-2 survivors → top 3
- Hire/no-hire verdict per candidate: `STRONG HIRE` (≥85), `GOOD FIT` (≥70),
  else `CONSIDER`

All three rounds populate state (`initial_screening`, `deep_analysis_results`,
`final_recommendations`) on every run.

### Explainability

The system provides multiple levels of explanation:

1. **Score Breakdown**
   - Overall match percentage
   - Must-have vs nice-to-have scores
   - Individual requirement matching

2. **Strengths & Gaps**
   - Specific strengths identified
   - Specific gaps identified
   - Evidence from resume

3. **Ranking Explanations**
   - Why candidate A ranked higher than B
   - Key differentiators
   - Score deltas and reasoning

4. **Improvement Suggestions**
   - For borderline candidates (50-75% match)
   - Gap-specific recommendations
   - Learning opportunities

### Conversational Refinement

Refinement queries actually mutate the active requirements, re-score every
candidate, and persist the refined context so later queries stay consistent. Two
operations are supported:

- **Boost** (`prioritize`, `focus on`, `add`, `weight`, `more`) — adds the named
  skill as a new must-have.
- **Drop** (`remove`, `less`, `deprioritize`, `ignore`, `drop`) — removes
  requirements referencing the named skill.

```
User: "Add TypeScript as a must-have requirement"
Agent: 🔄 Criteria updated and candidates re-ranked:
         • Boosted 'typescript' to a must-have
       Updated ranking:
         1. Carol Williams — 61.2%  (—)
         2. Alice Johnson  — 48.1%  (▼ down 0)
         ...

User: "Remove machine learning from nice-to-haves"
Agent: Re-scores and shows the new ranking with ▲/▼ movement indicators
```

> Note: refinement is applied through `ConversationalMatcher` (which holds the
> scored context), not through the graph's `refined_criteria` field.

---

## 🏗️ Architecture

### LangGraph Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                    START                                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │    Parse Job Desc.    │
         └───────────┬───────────┘
                     │
                     ▼
       ┌─────────────────────────────┐
       │  Extract Requirements       │
       │ (Must-have vs Nice-to-have) │
       └──────────┬──────────────────┘
                  │
                  ▼
        ┌─────────────────────┐
        │  Search Resumes     │
        │   (RAG-style)       │
        └────────┬────────────┘
                 │
                 ▼
       ┌──────────────────────┐
       │  Rank Candidates     │
       │  (Score: 0-100%)     │
       └────────┬─────────────┘
                │
                ▼
       ┌──────────────────────┐
       │  Generate Reports    │
       │  (Strengths, Gaps)   │
       └────────┬─────────────┘
                │
                ▼
      ┌────────────────────────┐
      │ Multi-Round Screening  │
      │ (Rounds 1, 2, 3)       │
      └────────┬───────────────┘
               │
               ▼
      ┌────────────────────┐
      │  Human Feedback    │
      │   (Refinement)     │
      └────────┬───────────┘
               │
         ┌─────┴─────┐
         │           │
    Re-rank?    Continue
         │           │
         ▼           ▼
      YES           END
         │
         └──→ Re-rank Candidates
              │
              └──→ Generate Reports
                  │
                  └──→ Human Feedback
```

### State Management

`AgentState` tracks:
- Input data (JD, resumes)
- Parsed requirements
- All candidates and shortlist
- Conversation history
- Current screening round
- Generated outputs (reports, questions)
- Metadata and explanations

### Tool Integration

Each tool is implemented as a LangChain `@tool`:
- Standardized interface
- Error handling (invalid-JSON guards)
- Async-compatible graph (`ainvoke`)

**Current status:** the graph nodes call the tool/scoring classes directly with
deterministic logic. The `ChatAnthropic` client (`self.llm`) and `ToolNode`
(`self.tool_node`) are constructed in `RecruitmentMatchingAgent.__init__` but are
**not yet wired into the graph** — no LLM call happens during a run.

**To make it a true LLM agent:** bind the tools to the model
(`self.llm.bind_tools(self.tools)`), route a node's output to the `"tools"` node
via `add_conditional_edges`, and replace (or augment) the deterministic nodes with
model calls. Set a low `temperature` (e.g. `0`) for extraction/scoring — the
current default of `0.7` is only appropriate for generative text.

---

## 📊 Sample Output

> The scores below are **illustrative formatting examples**, not output from the
> current scoring algorithm. Real scores on the sample data land in the ~30–65%
> range (see [CandidateScorer](#candidatescorer)); the layout is accurate.

### Candidate Ranking
```
CANDIDATE COMPARISON
═════════════════════════════════════════════════════════════════
Name                 | Match %    | Must-Have    | Nice-to-Have
─────────────────────────────────────────────────────────────────
Carol Williams       |    95.0%   |     98.1%    |     92.0%
Alice Johnson        |    88.0%   |     92.0%    |     75.0%
Bob Smith            |    65.0%   |     60.0%    |     75.0%
David Brown          |    45.0%   |     40.0%    |     55.0%
═════════════════════════════════════════════════════════════════
```

### Match Report
```
╔══════════════════════════════════════════════════════════════════════╗
║                    CANDIDATE MATCH REPORT                            ║
╚══════════════════════════════════════════════════════════════════════╝

CANDIDATE: Carol Williams
OVERALL MATCH SCORE: 95.0%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 MATCH BREAKDOWN:
   • Must-Have Requirements:  98.1%
   • Nice-to-Have Skills:     92.0%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ STRENGTHS (3 identified):
   • 6+ years software development experience
   • Expertise in Python, Java, Rust, Go
   • Cloud platform knowledge (AWS, Azure, GCP)

⚠️  GAPS (1 identified):
   • Limited recent experience with Vue.js

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 RECOMMENDATION:
   🌟 STRONG HIRE - Excellent fit for the role

╚══════════════════════════════════════════════════════════════════════╝
```

### Natural Language Query Response
```
Query: "Why did Carol rank higher than Alice?"

Ranking Explanation: Why Carol ranked higher than Alice

Score Comparison:
  Carol: 95.0%
  Alice: 88.0%
  Difference: 7.0%

Key Differences:
  Must-Have Match:
    Carol: 98.1%
    Alice: 92.0%
  
  Nice-to-Have Match:
    Carol: 92.0%
    Alice: 75.0%

Strengths of Carol:
  • 6+ years experience vs Alice's 3+ years
  • Knowledge of Kubernetes and Docker
  • Open-source contributions

Gaps for Alice:
  • Limited DevOps experience
  • No Kubernetes background
  • Less extensive backend work
```

---

## 🛠️ Customization

### Add Custom Tool
```python
from langchain_core.tools import tool

@tool
def custom_tool(param: str) -> Dict[str, Any]:
    """Tool description"""
    return {"result": "value"}

# Add to agent
agent.tools.append(custom_tool)
```

### Customize Scoring Algorithm
```python
class CustomScorer(CandidateScorer):
    @staticmethod
    def _calculate_match_strength(resume_text: str, requirement: Dict) -> float:
        # Custom scoring logic
        return score
```

### Add New Screening Round
```python
# In _multi_round_screening_node
elif state["current_screening_round"] == ScreeningRound.CUSTOM:
    # Custom logic
    state["current_screening_round"] = ScreeningRound.NEXT
```

---

## 📈 Performance & Scalability

- **Handles**: batches of resumes held in memory as a `{id: text}` dict
- **Fast scoring**: pure Python string/regex matching, no network calls, so a run
  completes in milliseconds per candidate
- **Async-compatible**: the graph is invoked via `ainvoke`
- **Extensible**: add new `@tool` functions or scoring classes without touching the graph

> Note: resumes are loaded fully into memory (no streaming yet), and scoring is
> single-threaded. For very large pools, batch the input or add a real vector store
> in place of `RAGSearchSimulator`.

---

## 🐛 Troubleshooting

### API Key Issues

The default pipeline is deterministic and needs **no API key**. If you've wired in
a live LLM and hit auth errors:
```bash
export ANTHROPIC_API_KEY="your-key"
# Verify
python -c "import os; print(os.getenv('ANTHROPIC_API_KEY'))"
```

### Import Errors
```bash
pip install --upgrade -r requirements.txt
```

### Async Issues
```python
# Use asyncio.run() for standalone scripts
import asyncio
result = asyncio.run(agent.run(jd, resumes))
```

---

## 📚 References

- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [LangChain Tools](https://python.langchain.com/docs/modules/tools/)
- [Anthropic API](https://docs.anthropic.com/)

---

## 📄 License

This project is provided as-is for educational purposes.

---

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section
2. Review code comments and docstrings
3. Check sample usage in demo_app.py
4. Review the architecture diagrams

---

**Last Updated:** 2026-08
**Version:** 1.1
**Status:** All 3 parts implemented (deterministic/rule-based; LLM scaffold ready but not yet wired in)
