"""
Recruitment Matching Agent using LangGraph
Part A: Agent Architecture with LangGraph workflow
"""

from typing import TypedDict, List, Any, Dict, Annotated
from dataclasses import dataclass, field
from enum import Enum
import json
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langchain_core.messages import AnyMessage, BaseMessage, HumanMessage, AIMessage

# ============================================================================
# PART A: AGENT STATE DESIGN
# ============================================================================

class ScreeningRound(str, Enum):
    INITIAL = "initial"
    DEEP_ANALYSIS = "deep_analysis"
    FINAL = "final"


@dataclass
class CandidateScore:
    """Detailed scoring for a candidate"""
    candidate_id: str
    name: str
    match_score: float  # 0-100
    requirement_matches: Dict[str, float]  # Requirement -> match %
    strengths: List[str]
    gaps: List[str]
    round: ScreeningRound = ScreeningRound.INITIAL
    reasoning: str = ""
    ranking_position: int = -1


@dataclass
class JobRequirements:
    """Parsed job requirements"""
    title: str
    must_haves: List[Dict[str, Any]]  # {requirement, importance, skill_type}
    nice_to_haves: List[Dict[str, Any]]
    experience_level: str
    seniority_years: int
    department: str
    salary_range: str = ""


class AgentState(TypedDict):
    """
    Complete state for the recruitment matching agent
    Tracks all information throughout the multi-round workflow
    """
    # Input data
    job_description: str
    resume_texts: Dict[str, str]  # {candidate_id: resume_text}
    
    # Parsed requirements
    parsed_requirements: JobRequirements | None
    
    # Candidate tracking
    all_candidates: List[str]  # All candidate IDs
    shortlist: List[CandidateScore]  # Current shortlist
    initial_screening: List[CandidateScore]  # Top 10 from initial
    deep_analysis_results: List[CandidateScore]  # Top candidates from round 2
    final_recommendations: List[CandidateScore]  # Final 3-5 candidates
    
    # Conversation and feedback
    conversation_history: List[BaseMessage]
    user_feedback: str = ""
    refined_criteria: Dict[str, Any] = field(default_factory=dict)
    
    # Current state tracking
    current_screening_round: ScreeningRound = ScreeningRound.INITIAL
    needs_re_ranking: bool = False
    
    # Generated outputs
    interview_questions: Dict[str, List[str]] = field(default_factory=dict)
    match_reports: Dict[str, str] = field(default_factory=dict)
    final_report: str = ""
    
    # Metadata
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    explanation_log: List[str] = field(default_factory=list)


# ============================================================================
# PART A: TOOLS AVAILABLE TO AGENT
# ============================================================================

@tool
def extract_requirements(jd: str) -> Dict[str, Any]:
    """
    Parse job description to extract must-have vs nice-to-have requirements
    
    Args:
        jd: Complete job description text
    
    Returns:
        Dictionary with parsed requirements structure
    """
    # This would normally call Claude to parse the JD
    return {
        "title": "Extract requirements from JD",
        "must_haves": [],
        "nice_to_haves": [],
        "experience_level": "",
        "seniority_years": 0
    }


@tool
def search_resumes(
    query: str,
    resume_texts: Dict[str, str],
    top_k: int = 10
) -> List[Dict[str, Any]]:
    """
    Search through resumes using RAG to find matching candidates
    
    Args:
        query: Search query based on requirements
        resume_texts: Dictionary of candidate IDs to resume text
        top_k: Number of top results to return
    
    Returns:
        List of top matching candidates with scores
    """
    # Would integrate with RAG search from Milestone 2
    return []


@tool
def compare_candidates(candidate_ids: List[str], resumes: Dict[str, str]) -> Dict[str, Any]:
    """
    Head-to-head comparison of multiple candidates
    
    Args:
        candidate_ids: List of candidate IDs to compare
        resumes: Resume text dictionary
    
    Returns:
        Detailed comparison matrix and analysis
    """
    return {
        "candidates": candidate_ids,
        "comparison_matrix": {},
        "strengths_by_candidate": {},
        "recommendation": ""
    }


@tool
def generate_interview_questions(candidate_id: str, resume_text: str) -> List[str]:
    """
    Generate targeted interview questions based on candidate profile
    
    Args:
        candidate_id: ID of the candidate
        resume_text: Full resume text
    
    Returns:
        List of targeted screening questions
    """
    return [
        f"Tell us about your experience with...",
        f"How have you handled...",
        f"What interests you about this role?"
    ]


@tool
def rank_candidates_tool(
    candidates_data: List[Dict[str, Any]],
    requirements: Dict[str, Any]
) -> List[CandidateScore]:
    """
    Rank candidates based on requirements match
    
    Args:
        candidates_data: List of candidate data dictionaries
        requirements: Parsed job requirements
    
    Returns:
        Ranked list of CandidateScore objects
    """
    return []


@tool
def generate_match_report(
    candidate: CandidateScore,
    requirements: JobRequirements,
    resume_text: str
) -> str:
    """
    Generate detailed match report with strengths, gaps, and recommendations
    
    Args:
        candidate: Scored candidate object
        requirements: Job requirements
        resume_text: Full resume text
    
    Returns:
        Formatted match report
    """
    return f"""
    Match Report for {candidate.name}
    Overall Score: {candidate.match_score}/100
    
    Strengths:
    - {chr(10).join(candidate.strengths)}
    
    Gaps:
    - {chr(10).join(candidate.gaps)}
    
    Recommendation: {'STRONG MATCH' if candidate.match_score >= 80 else 'CONSIDER' if candidate.match_score >= 60 else 'LOWER PRIORITY'}
    """


# ============================================================================
# PART A: AGENT WORKFLOW (GRAPH STRUCTURE)
# ============================================================================

class RecruitmentMatchingAgent:
    """
    Main agent orchestrating the recruitment matching workflow
    Implements the graph: START → Parse JD → Extract Requirements → 
    Search Resumes → Rank Candidates → Generate Report → 
    Human Feedback Loop → END
    """
    
    def __init__(self, model_name: str = "claude-3-5-sonnet-20241022"):
        self.llm = ChatAnthropic(model=model_name, temperature=0.7)
        self.tools = [
            extract_requirements,
            search_resumes,
            compare_candidates,
            generate_interview_questions,
            rank_candidates_tool,
            generate_match_report
        ]
        self.tool_node = ToolNode(self.tools)
        self.graph = self._build_graph()
    
    def _build_graph(self):
        """Build the LangGraph workflow"""
        workflow = StateGraph(AgentState)
        
        # Define nodes
        workflow.add_node("parse_jd", self._parse_jd_node)
        workflow.add_node("extract_requirements", self._extract_requirements_node)
        workflow.add_node("search_resumes", self._search_resumes_node)
        workflow.add_node("rank_candidates", self._rank_candidates_node)
        workflow.add_node("generate_reports", self._generate_reports_node)
        workflow.add_node("multi_round_screening", self._multi_round_screening_node)
        workflow.add_node("human_feedback", self._human_feedback_node)
        workflow.add_node("tools", self.tool_node)
        
        # Define edges
        workflow.add_edge("parse_jd", "extract_requirements")
        workflow.add_edge("extract_requirements", "search_resumes")
        workflow.add_edge("search_resumes", "rank_candidates")
        workflow.add_edge("rank_candidates", "generate_reports")
        workflow.add_edge("generate_reports", "multi_round_screening")
        workflow.add_edge("multi_round_screening", "human_feedback")
        
        # Conditional edges for feedback loop
        workflow.add_conditional_edges(
            "human_feedback",
            self._should_continue,
            {
                "re_rank": "rank_candidates",
                "continue": END,
            }
        )
        
        workflow.set_entry_point("parse_jd")
        return workflow.compile()
    
    def _parse_jd_node(self, state: AgentState) -> AgentState:
        """Parse the job description"""
        state["explanation_log"].append(
            "📋 Parsing job description..."
        )
        return state
    
    def _extract_requirements_node(self, state: AgentState) -> AgentState:
        """Extract structured requirements from JD"""
        state["explanation_log"].append(
            "🔍 Extracting must-have and nice-to-have requirements..."
        )
        # In production, would call extract_requirements tool
        state["parsed_requirements"] = JobRequirements(
            title="Software Engineer",
            must_haves=[],
            nice_to_haves=[],
            experience_level="Mid-level",
            seniority_years=3,
            department="Engineering"
        )
        return state
    
    def _search_resumes_node(self, state: AgentState) -> AgentState:
        """Search resumes using RAG"""
        state["explanation_log"].append(
            f"🔎 Searching {len(state['resume_texts'])} resumes using semantic matching..."
        )
        return state
    
    def _rank_candidates_node(self, state: AgentState) -> AgentState:
        """Rank candidates based on requirements match"""
        state["explanation_log"].append(
            "⭐ Ranking candidates based on requirement match..."
        )
        state["needs_re_ranking"] = False
        return state
    
    def _generate_reports_node(self, state: AgentState) -> AgentState:
        """Generate detailed match reports for top candidates"""
        state["explanation_log"].append(
            "📊 Generating detailed match reports with strengths and gaps..."
        )
        return state
    
    def _multi_round_screening_node(self, state: AgentState) -> AgentState:
        """
        Part C: Multi-Round Screening
        - Initial: Top 10 from all candidates
        - Deep Analysis: Detailed evaluation of top 10
        - Final: Generate hire/no-hire recommendation
        """
        if state["current_screening_round"] == ScreeningRound.INITIAL:
            state["explanation_log"].append(
                "🎯 Round 1: Initial screening complete - Top 10 candidates selected"
            )
            state["current_screening_round"] = ScreeningRound.DEEP_ANALYSIS
        
        elif state["current_screening_round"] == ScreeningRound.DEEP_ANALYSIS:
            state["explanation_log"].append(
                "🔬 Round 2: Deep analysis - Evaluating top 10 in detail"
            )
            state["current_screening_round"] = ScreeningRound.FINAL
        
        elif state["current_screening_round"] == ScreeningRound.FINAL:
            state["explanation_log"].append(
                "✅ Round 3: Final recommendations generated"
            )
        
        return state
    
    def _human_feedback_node(self, state: AgentState) -> AgentState:
        """Handle human feedback and iterative refinement"""
        if state["user_feedback"]:
            state["explanation_log"].append(
                f"👤 Received feedback: {state['user_feedback']}"
            )
            
            if any(word in state["user_feedback"].lower() 
                   for word in ["adjust", "change", "refine", "more", "less"]):
                state["needs_re_ranking"] = True
                state["explanation_log"].append(
                    "🔄 Re-ranking candidates with updated criteria..."
                )
        
        return state
    
    def _should_continue(self, state: AgentState) -> str:
        """Decide whether to continue feedback loop or end"""
        return "re_rank" if state["needs_re_ranking"] else "continue"
    
    async def run(self, job_description: str, resume_texts: Dict[str, str]) -> AgentState:
        """
        Run the complete recruitment matching workflow
        
        Args:
            job_description: Complete job description text
            resume_texts: Dictionary of candidate_id -> resume_text
        
        Returns:
            Final agent state with all analysis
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
            "current_screening_round": ScreeningRound.INITIAL,
            "interview_questions": {},
            "match_reports": {},
        }
        
        result = await self.graph.ainvoke(initial_state)
        return result
    
    def get_explanation(self, state: AgentState) -> str:
        """Get readable explanation of the workflow"""
        return "\n".join(state["explanation_log"])


# ============================================================================
# PART B & C: CONVERSATIONAL INTERFACE SUPPORT
# ============================================================================

class ConversationalMatcher:
    """
    Wrapper for the agent to support Part B: Interactive Features
    - Conversational interface with natural language queries
    - Iterative refinement with re-ranking
    """
    
    def __init__(self):
        self.agent = RecruitmentMatchingAgent()
        self.conversation_history: List[BaseMessage] = []
        self.current_state: AgentState | None = None
    
    def add_message(self, role: str, content: str):
        """Add message to conversation history"""
        if role == "user":
            self.conversation_history.append(HumanMessage(content=content))
        else:
            self.conversation_history.append(AIMessage(content=content))
    
    def handle_query(self, query: str) -> str:
        """
        Part B: Handle natural language queries like:
        - "Find me candidates with React and 3+ years experience"
        - "Compare the top 3 matches side by side"
        - "Why did John rank higher than Jane?"
        """
        intent = self._detect_intent(query)
        
        if intent == "search":
            return self._handle_search_query(query)
        elif intent == "compare":
            return self._handle_compare_query(query)
        elif intent == "explain":
            return self._handle_explain_query(query)
        elif intent == "refine":
            return self._handle_refine_query(query)
        else:
            return "I can help you find candidates, compare them, or explain rankings. What would you like to do?"
    
    def _detect_intent(self, query: str) -> str:
        """Detect user intent from query"""
        query_lower = query.lower()
        if any(word in query_lower for word in ["find", "search", "candidates with", "looking for"]):
            return "search"
        elif any(word in query_lower for word in ["compare", "vs", "versus", "side by side"]):
            return "compare"
        elif any(word in query_lower for word in ["why", "explain", "how", "reason", "ranked"]):
            return "explain"
        elif any(word in query_lower for word in ["adjust", "change", "refine", "more", "less", "remove"]):
            return "refine"
        return "unknown"
    
    def _handle_search_query(self, query: str) -> str:
        """Handle candidate search queries"""
        return f"🔍 Searching for candidates matching: {query}\nTop matches will be ranked by requirement alignment."
    
    def _handle_compare_query(self, query: str) -> str:
        """Handle candidate comparison queries"""
        return f"⚖️  Comparing candidates side-by-side:\nShowing experience, skills match, and strengths/gaps."
    
    def _handle_explain_query(self, query: str) -> str:
        """Handle explainability queries"""
        return f"📊 Explaining ranking differences:\nShowing skill gaps, experience match, and decision factors."
    
    def _handle_refine_query(self, query: str) -> str:
        """Handle criteria refinement queries"""
        return f"🔄 Re-ranking with updated criteria:\nConsidering your new preferences..."


if __name__ == "__main__":
    print("Recruitment Matching Agent loaded successfully")
    print("Use RecruitmentMatchingAgent() to initialize the agent")
    print("Use ConversationalMatcher() for interactive matching")
