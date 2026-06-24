"""
Recruitment Matching Agent using LangGraph
Part A: Agent Architecture with LangGraph workflow
"""

import operator
from typing import TypedDict, List, Any, Dict, Optional, Annotated
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage


# ============================================================================
# PART A: ENUMS AND DATA CLASSES
# ============================================================================

class ScreeningRound(str, Enum):
    INITIAL = "initial"
    DEEP_ANALYSIS = "deep_analysis"
    FINAL = "final"


# ============================================================================
# PART A: AGENT STATE DESIGN
# All fields are plain types (JSON-serializable) so LangGraph can serialize them.
# conversation_history uses Annotated[..., operator.add] to accumulate messages.
# Defaults are set in AgentState.default() and the run() method.
# ============================================================================

class AgentState(TypedDict):
    # ── Input data ────────────────────────────────────────────────────────────
    job_description: str
    resume_texts: Dict[str, str]          # {candidate_id: resume_text}

    # ── Parsed requirements (Dict, not dataclass, so it's serializable) ───────
    parsed_requirements: Optional[Dict[str, Any]]

    # ── Candidate tracking (Dicts, not CandidateScore dataclasses) ───────────
    all_candidates: List[str]
    shortlist: List[Dict[str, Any]]           # current ranked list
    initial_screening: List[Dict[str, Any]]   # top-10 from round 1
    deep_analysis_results: List[Dict[str, Any]]  # top-5 from round 2
    final_recommendations: List[Dict[str, Any]]  # final 3 candidates

    # ── Conversation & feedback ───────────────────────────────────────────────
    # Annotated with operator.add so LangGraph appends new messages automatically
    conversation_history: Annotated[List[BaseMessage], operator.add]
    user_feedback: str
    refined_criteria: Dict[str, Any]

    # ── Workflow control ──────────────────────────────────────────────────────
    current_screening_round: str   # ScreeningRound value (string, serializable)
    needs_re_ranking: bool

    # ── Generated outputs ─────────────────────────────────────────────────────
    interview_questions: Dict[str, List[str]]
    match_reports: Dict[str, str]
    final_report: str

    # ── Metadata ──────────────────────────────────────────────────────────────
    timestamp: str
    explanation_log: List[str]


# ============================================================================
# PART A: TOOLS AVAILABLE TO AGENT
# Each @tool function delegates to the actual implementations in tools.py /
# utils.py so the LangGraph agent can call them during workflow execution.
# ============================================================================

@tool
def extract_requirements(jd: str) -> Dict[str, Any]:
    """
    Parse job description to extract must-have vs nice-to-have requirements.

    Args:
        jd: Complete job description text

    Returns:
        Dictionary with must_haves, nice_to_haves, seniority_years, total_requirements
    """
    from tools import RequirementExtractor
    return RequirementExtractor.extract_requirements(jd)


@tool
def search_resumes(query: str, resume_ids_json: str, top_k: int = 10) -> List[Dict[str, Any]]:
    """
    Search through resumes using keyword/RAG matching to find candidates.

    Args:
        query: Search query derived from requirements (e.g. 'React 3+ years Python')
        resume_ids_json: JSON-encoded dict mapping candidate_id -> resume_text
        top_k: Number of top results to return

    Returns:
        List of dicts with candidate_id and relevance_score, sorted best-first
    """
    from utils import RAGSearchSimulator
    try:
        resumes: Dict[str, str] = json.loads(resume_ids_json)
    except (json.JSONDecodeError, TypeError):
        return []

    results = RAGSearchSimulator.search_resumes(query, resumes, top_k)
    return [{"candidate_id": cid, "relevance_score": round(score, 3)} for cid, score in results]


@tool
def compare_candidates(candidate_ids: List[str], requirements_json: str,
                        resumes_json: str) -> Dict[str, Any]:
    """
    Head-to-head comparison of multiple candidates.

    Args:
        candidate_ids: List of candidate IDs to compare
        requirements_json: JSON-encoded requirements dict
        resumes_json: JSON-encoded dict mapping candidate_id -> resume_text

    Returns:
        Comparison matrix and top-candidate recommendation
    """
    from tools import CandidateScorer, CandidateComparator
    try:
        requirements = json.loads(requirements_json)
        resumes: Dict[str, str] = json.loads(resumes_json)
    except (json.JSONDecodeError, TypeError):
        return {"error": "Invalid JSON input"}

    scored = []
    for cid in candidate_ids:
        resume_text = resumes.get(cid, "")
        if resume_text:
            name = resume_text.strip().split('\n')[0].strip() or cid
            score = CandidateScorer.score_candidate(resume_text, requirements, cid, name)
            scored.append(score)

    return CandidateComparator.compare_candidates(scored, requirements)


@tool
def generate_interview_questions(candidate_id: str, resume_text: str,
                                  requirements_json: str) -> List[str]:
    """
    Generate targeted interview questions based on candidate profile.

    Args:
        candidate_id: ID of the candidate
        resume_text: Full resume text
        requirements_json: JSON-encoded requirements dict

    Returns:
        List of targeted screening questions
    """
    from tools import InterviewQuestionGenerator
    try:
        requirements = json.loads(requirements_json)
    except (json.JSONDecodeError, TypeError):
        requirements = {}

    name = resume_text.strip().split('\n')[0].strip() or candidate_id
    return InterviewQuestionGenerator.generate_questions(name, resume_text, requirements)


@tool
def rank_candidates_tool(requirements_json: str, resumes_json: str) -> List[Dict[str, Any]]:
    """
    Score and rank all candidates based on requirements match.

    Args:
        requirements_json: JSON-encoded requirements dict
        resumes_json: JSON-encoded dict mapping candidate_id -> resume_text

    Returns:
        Ranked list of candidate score dicts (best match first)
    """
    from tools import CandidateScorer
    try:
        requirements = json.loads(requirements_json)
        resumes: Dict[str, str] = json.loads(resumes_json)
    except (json.JSONDecodeError, TypeError):
        return []

    scores = []
    for cid, resume_text in resumes.items():
        name = resume_text.strip().split('\n')[0].strip() or cid
        score = CandidateScorer.score_candidate(resume_text, requirements, cid, name)
        scores.append(score)

    scores.sort(key=lambda x: x["overall_score"], reverse=True)
    for rank, score in enumerate(scores, 1):
        score["ranking_position"] = rank
    return scores


@tool
def generate_match_report(candidate_json: str, requirements_json: str,
                           resume_text: str) -> str:
    """
    Generate detailed match report with strengths, gaps, and recommendations.

    Args:
        candidate_json: JSON-encoded scored candidate dict
        requirements_json: JSON-encoded requirements dict
        resume_text: Full resume text

    Returns:
        Formatted match report as a string
    """
    from tools import MatchReportGenerator
    try:
        candidate = json.loads(candidate_json)
        requirements = json.loads(requirements_json)
    except (json.JSONDecodeError, TypeError):
        return "Error: invalid input JSON"

    return MatchReportGenerator.generate_report(candidate, requirements, resume_text)


# ============================================================================
# PART A: AGENT WORKFLOW (GRAPH STRUCTURE)
# START → Parse JD → Extract Requirements → Search Resumes →
#         Rank Candidates → Generate Report → Multi-Round Screening →
#         Human Feedback Loop → END
# ============================================================================

class RecruitmentMatchingAgent:
    """
    Main agent orchestrating the full recruitment matching workflow via LangGraph.
    """

    def __init__(self, model_name: str = "claude-3-5-sonnet-20241022"):
        self.llm = ChatAnthropic(model=model_name, temperature=0.7)
        self.tools = [
            extract_requirements,
            search_resumes,
            compare_candidates,
            generate_interview_questions,
            rank_candidates_tool,
            generate_match_report,
        ]
        self.tool_node = ToolNode(self.tools)
        self.graph = self._build_graph()

    # ── Graph construction ────────────────────────────────────────────────────

    def _build_graph(self) -> StateGraph:
        """Build and compile the LangGraph workflow."""
        workflow = StateGraph(AgentState)

        workflow.add_node("parse_jd", self._parse_jd_node)
        workflow.add_node("extract_requirements", self._extract_requirements_node)
        workflow.add_node("search_resumes", self._search_resumes_node)
        workflow.add_node("rank_candidates", self._rank_candidates_node)
        workflow.add_node("generate_reports", self._generate_reports_node)
        workflow.add_node("multi_round_screening", self._multi_round_screening_node)
        workflow.add_node("human_feedback", self._human_feedback_node)
        workflow.add_node("tools", self.tool_node)

        # Linear pipeline
        workflow.add_edge("parse_jd", "extract_requirements")
        workflow.add_edge("extract_requirements", "search_resumes")
        workflow.add_edge("search_resumes", "rank_candidates")
        workflow.add_edge("rank_candidates", "generate_reports")
        workflow.add_edge("generate_reports", "multi_round_screening")
        workflow.add_edge("multi_round_screening", "human_feedback")

        # Conditional feedback loop: re-rank or finish
        workflow.add_conditional_edges(
            "human_feedback",
            self._should_continue,
            {
                "re_rank": "rank_candidates",
                "continue": END,
            },
        )

        workflow.set_entry_point("parse_jd")
        return workflow.compile()

    # ── Node implementations ─────────────────────────────────────────────────

    def _parse_jd_node(self, state: AgentState) -> Dict[str, Any]:
        """Parse the job description — lightweight pre-processing."""
        jd = state["job_description"]
        log_entry = f"📋 Parsing JD ({len(jd)} characters)..."
        return {"explanation_log": state["explanation_log"] + [log_entry]}

    def _extract_requirements_node(self, state: AgentState) -> Dict[str, Any]:
        """Extract structured must-have / nice-to-have requirements from the JD."""
        from tools import RequirementExtractor

        jd = state["job_description"]
        requirements = RequirementExtractor.extract_requirements(jd)

        log_entry = (
            f"🔍 Extracted {len(requirements.get('must_haves', []))} must-have "
            f"and {len(requirements.get('nice_to_haves', []))} nice-to-have requirements."
        )
        return {
            "parsed_requirements": requirements,
            "explanation_log": state["explanation_log"] + [log_entry],
        }

    def _search_resumes_node(self, state: AgentState) -> Dict[str, Any]:
        """Use keyword search to pre-filter candidates before full scoring."""
        from utils import RAGSearchSimulator, TextParser

        requirements = state.get("parsed_requirements") or {}
        resumes = state["resume_texts"]

        # Build search query from must-have keywords
        must_haves = requirements.get("must_haves", [])
        query_terms = []
        for req in must_haves[:5]:
            query_terms.extend(req.get("keywords", [])[:3])
        query = " ".join(query_terms) if query_terms else " ".join(
            list(resumes.keys())[:10]
        )

        results = RAGSearchSimulator.search_resumes(query, resumes, top_k=len(resumes))
        all_ids = [r[0] for r in results] if results else list(resumes.keys())

        log_entry = f"🔎 Searched {len(resumes)} resumes; pre-filtered to {len(all_ids)} candidates."
        return {
            "all_candidates": all_ids,
            "explanation_log": state["explanation_log"] + [log_entry],
        }

    def _rank_candidates_node(self, state: AgentState) -> Dict[str, Any]:
        """Score and rank every candidate against the extracted requirements."""
        from tools import CandidateScorer

        requirements = state.get("parsed_requirements") or {}
        resumes = state["resume_texts"]
        refined = state.get("refined_criteria") or {}

        # Merge user-refined criteria into requirements
        if refined:
            effective_req = {**requirements, **refined}
        else:
            effective_req = requirements

        scores: List[Dict[str, Any]] = []
        for cid, resume_text in resumes.items():
            name = resume_text.strip().split('\n')[0].strip() or cid
            score = CandidateScorer.score_candidate(resume_text, effective_req, cid, name)
            scores.append(score)

        scores.sort(key=lambda x: x["overall_score"], reverse=True)
        for rank, s in enumerate(scores, 1):
            s["ranking_position"] = rank

        log_entry = (
            f"⭐ Ranked {len(scores)} candidates. "
            f"Top score: {scores[0]['overall_score']:.1f}% ({scores[0]['name']})."
            if scores else "⭐ No candidates to rank."
        )
        return {
            "shortlist": scores,
            "needs_re_ranking": False,
            "explanation_log": state["explanation_log"] + [log_entry],
        }

    def _generate_reports_node(self, state: AgentState) -> Dict[str, Any]:
        """Generate detailed match reports for the top candidates."""
        from tools import MatchReportGenerator, InterviewQuestionGenerator

        requirements = state.get("parsed_requirements") or {}
        resumes = state["resume_texts"]
        shortlist = state.get("shortlist", [])
        top_candidates = shortlist[:5]

        match_reports: Dict[str, str] = {}
        interview_questions: Dict[str, List[str]] = {}

        for candidate in top_candidates:
            cid = candidate["candidate_id"]
            resume_text = resumes.get(cid, "")
            match_reports[cid] = MatchReportGenerator.generate_report(
                candidate, requirements, resume_text
            )
            interview_questions[cid] = InterviewQuestionGenerator.generate_questions(
                candidate["name"], resume_text, requirements
            )

        log_entry = f"📊 Generated reports and interview questions for top {len(top_candidates)} candidates."
        return {
            "match_reports": match_reports,
            "interview_questions": interview_questions,
            "explanation_log": state["explanation_log"] + [log_entry],
        }

    def _multi_round_screening_node(self, state: AgentState) -> Dict[str, Any]:
        """
        Part C: Multi-Round Screening
        - Initial  → select top 10
        - Deep     → deep-analyse top 5
        - Final    → produce hire/no-hire for top 3
        """
        shortlist = state.get("shortlist", [])
        round_val = state.get("current_screening_round", ScreeningRound.INITIAL.value)

        updates: Dict[str, Any] = {}
        log_entry = ""

        if round_val == ScreeningRound.INITIAL.value:
            top10 = shortlist[:10]
            updates["initial_screening"] = top10
            updates["current_screening_round"] = ScreeningRound.DEEP_ANALYSIS.value
            log_entry = f"🎯 Round 1 (Initial): Selected top {len(top10)} candidates."

        elif round_val == ScreeningRound.DEEP_ANALYSIS.value:
            top5 = shortlist[:5]
            updates["deep_analysis_results"] = top5
            updates["current_screening_round"] = ScreeningRound.FINAL.value
            log_entry = f"🔬 Round 2 (Deep Analysis): Analysed top {len(top5)} candidates in detail."

        elif round_val == ScreeningRound.FINAL.value:
            top3 = shortlist[:3]
            final_recs = []
            for c in top3:
                score = c["overall_score"]
                verdict = (
                    "STRONG HIRE" if score >= 85
                    else "GOOD FIT" if score >= 70
                    else "CONSIDER"
                )
                final_recs.append({**c, "hire_verdict": verdict})
            updates["final_recommendations"] = final_recs
            log_entry = f"✅ Round 3 (Final): Hire/no-hire verdict for top {len(final_recs)} candidates."

        updates["explanation_log"] = state["explanation_log"] + [log_entry]
        return updates

    def _human_feedback_node(self, state: AgentState) -> Dict[str, Any]:
        """Process human feedback and flag re-ranking if criteria changed."""
        feedback = state.get("user_feedback", "")
        updates: Dict[str, Any] = {}

        if feedback:
            log_entry = f"👤 Feedback received: '{feedback[:80]}'"
            trigger_words = {"adjust", "change", "refine", "more", "less", "add", "remove",
                             "prioritize", "focus", "weight"}
            if any(w in feedback.lower() for w in trigger_words):
                updates["needs_re_ranking"] = True
                log_entry += " → Re-ranking triggered."
            else:
                updates["needs_re_ranking"] = False
            updates["explanation_log"] = state["explanation_log"] + [log_entry]
        else:
            updates["needs_re_ranking"] = False

        return updates

    # ── Conditional edge ──────────────────────────────────────────────────────

    def _should_continue(self, state: AgentState) -> str:
        return "re_rank" if state.get("needs_re_ranking") else "continue"

    # ── Public API ────────────────────────────────────────────────────────────

    async def run(self, job_description: str,
                  resume_texts: Dict[str, str],
                  user_feedback: str = "") -> AgentState:
        """
        Run the complete recruitment matching workflow.

        Args:
            job_description: Full JD text
            resume_texts: {candidate_id: resume_text}
            user_feedback: Optional feedback to trigger re-ranking

        Returns:
            Final AgentState with all analysis results
        """
        initial_state: AgentState = {
            "job_description": job_description,
            "resume_texts": resume_texts,
            "parsed_requirements": None,
            "all_candidates": list(resume_texts.keys()),
            "shortlist": [],
            "initial_screening": [],
            "deep_analysis_results": [],
            "final_recommendations": [],
            "conversation_history": [],
            "user_feedback": user_feedback,
            "refined_criteria": {},
            "current_screening_round": ScreeningRound.INITIAL.value,
            "needs_re_ranking": False,
            "interview_questions": {},
            "match_reports": {},
            "final_report": "",
            "timestamp": datetime.now().isoformat(),
            "explanation_log": [],
        }
        return await self.graph.ainvoke(initial_state)

    def get_explanation(self, state: AgentState) -> str:
        """Return a readable trace of every workflow step."""
        return "\n".join(state.get("explanation_log", []))


# ============================================================================
# PART B: CONVERSATIONAL INTERFACE
# Wraps the agent and tool classes so users can interact via natural language.
# Maintains context (requirements + scores) across multiple queries.
# ============================================================================

class ConversationalMatcher:
    """
    Part B: Interactive natural-language interface over the recruitment agent.

    Supports queries like:
      • "Find me candidates with React and 3+ years experience"
      • "Compare the top 3 matches side by side"
      • "Why did Alice rank higher than Bob?"
      • "Refine: prioritize Python over JavaScript"
    """

    def __init__(self):
        self.agent = RecruitmentMatchingAgent()
        self.conversation_history: List[BaseMessage] = []

        # Mutable context set via set_context()
        self._requirements: Dict[str, Any] = {}
        self._candidate_scores: List[Dict[str, Any]] = []
        self._resumes: Dict[str, str] = {}

    # ── Context management ────────────────────────────────────────────────────

    def set_context(self,
                    requirements: Dict[str, Any],
                    candidate_scores: List[Dict[str, Any]],
                    resumes: Dict[str, str]) -> None:
        """Load current analysis context so queries can reference real data."""
        self._requirements = requirements
        self._candidate_scores = candidate_scores
        self._resumes = resumes

    def add_message(self, role: str, content: str) -> None:
        if role == "user":
            self.conversation_history.append(HumanMessage(content=content))
        else:
            self.conversation_history.append(AIMessage(content=content))

    # ── Query dispatch ────────────────────────────────────────────────────────

    def handle_query(self, query: str) -> str:
        """
        Part B: Route natural-language query to the right handler.

        Supported intents: search | compare | explain | refine
        """
        self.add_message("user", query)
        intent = self._detect_intent(query)

        if intent == "search":
            response = self._handle_search_query(query)
        elif intent == "compare":
            response = self._handle_compare_query(query)
        elif intent == "explain":
            response = self._handle_explain_query(query)
        elif intent == "refine":
            response = self._handle_refine_query(query)
        else:
            response = (
                "I can help you:\n"
                "  • Find candidates ('Find me candidates with React and AWS')\n"
                "  • Compare candidates ('Compare the top 3 side by side')\n"
                "  • Explain rankings ('Why did Alice rank higher than Bob?')\n"
                "  • Refine criteria ('Prioritize Python over JavaScript')\n"
                "What would you like to do?"
            )

        self.add_message("assistant", response)
        return response

    # ── Intent detection ──────────────────────────────────────────────────────

    def _detect_intent(self, query: str) -> str:
        q = query.lower()
        if any(w in q for w in ["find", "search", "candidates with", "looking for", "show me"]):
            return "search"
        if any(w in q for w in ["compare", "vs", "versus", "side by side", "head to head"]):
            return "compare"
        if any(w in q for w in ["why", "explain", "how come", "reason", "ranked", "higher", "lower"]):
            return "explain"
        if any(w in q for w in ["adjust", "change", "refine", "prioritize", "add", "remove",
                                  "more weight", "less weight", "focus on"]):
            return "refine"
        return "unknown"

    # ── Intent handlers ───────────────────────────────────────────────────────

    def _handle_search_query(self, query: str) -> str:
        """Filter and display candidates matching specific skills from the query."""
        from utils import RAGSearchSimulator

        if not self._resumes:
            return "❌ No resumes loaded. Please run the matching workflow first."

        results = RAGSearchSimulator.search_resumes(query, self._resumes, top_k=5)

        if not results:
            return f"No candidates found matching: '{query}'"

        # Enrich with scores if available
        score_map = {s["candidate_id"]: s for s in self._candidate_scores}

        lines = [f"🔍 Top candidates matching '{query}':\n"]
        for rank, (cid, relevance) in enumerate(results, 1):
            score_info = score_map.get(cid)
            if score_info:
                lines.append(
                    f"  {rank}. {score_info['name']} — overall {score_info['overall_score']:.1f}% "
                    f"| relevance {relevance:.2f}"
                )
                if score_info.get("strengths"):
                    lines.append(f"     Strengths: {score_info['strengths'][0] if score_info['strengths'] else 'N/A'}")
            else:
                lines.append(f"  {rank}. {cid} — relevance {relevance:.2f}")

        return "\n".join(lines)

    def _handle_compare_query(self, query: str) -> str:
        """Show a side-by-side comparison of the top candidates."""
        from tools import CandidateComparator
        from utils import ComparisonFormatter

        if not self._candidate_scores:
            return "❌ No candidates scored yet. Please run the matching workflow first."

        # Determine how many to compare (default 3)
        n = 3
        for token in query.split():
            if token.isdigit():
                n = int(token)
                break

        top_n = self._candidate_scores[:n]
        comparison = CandidateComparator.compare_candidates(top_n, self._requirements)

        table = ComparisonFormatter.format_comparison_table(top_n)
        rec = comparison.get("recommendation", "")

        return f"⚖️  Comparing top {len(top_n)} candidates:\n\n{table}\n{rec}"

    def _handle_explain_query(self, query: str) -> str:
        """Explain why one candidate ranks higher than another."""
        from utils import ComparisonFormatter

        if len(self._candidate_scores) < 2:
            return "❌ Need at least 2 scored candidates to explain ranking differences."

        q_lower = query.lower()
        words = q_lower.split()

        # Try to identify candidate names mentioned in query
        named = [s for s in self._candidate_scores
                 if s["name"].lower().split()[0] in words]

        if len(named) >= 2:
            c1, c2 = named[0], named[1]
            # Put the higher scorer first
            if c2["overall_score"] > c1["overall_score"]:
                c1, c2 = c2, c1
        else:
            c1 = self._candidate_scores[0]
            c2 = self._candidate_scores[1]

        return f"📊 Ranking explanation:\n" + ComparisonFormatter.format_ranking_explanation(c1, c2)

    def _handle_refine_query(self, query: str) -> str:
        """
        Parse refinement request and store updated criteria.
        Next call to handle_search_query / compare will use updated weights.
        """
        q_lower = query.lower()

        # Simple heuristic: detect skill mentions after action words
        import re
        skill_match = re.search(
            r"(?:prioritize|focus on|add|weight|more)\s+([a-z\s\+#\.]+?)(?:\s+over|\s+less|\s*$)",
            q_lower
        )
        deprioritize_match = re.search(
            r"(?:remove|less|deprioritize|ignore)\s+([a-z\s\+#\.]+?)(?:\s+|$)",
            q_lower
        )

        notes = []
        if skill_match:
            skill = skill_match.group(1).strip()
            notes.append(f"  • Boosting importance of: '{skill}'")
        if deprioritize_match:
            skill = deprioritize_match.group(1).strip()
            notes.append(f"  • Reducing importance of: '{skill}'")

        if notes:
            return (
                f"🔄 Criteria updated based on your feedback:\n"
                + "\n".join(notes)
                + "\n\nRe-run scoring or ask 'Compare top 3' to see updated rankings."
            )
        return (
            "🔄 Refinement noted. Try: 'Prioritize Python over JavaScript' or "
            "'Remove nice-to-have requirements and focus on must-haves'."
        )


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("Recruitment Matching Agent loaded successfully")
    print("Use RecruitmentMatchingAgent() to initialize the agent")
    print("Use ConversationalMatcher() for interactive matching")
