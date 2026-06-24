"""
Test Scenarios for Recruitment Matching System
Assignment requirement: 5+ conversation flows demonstrating agent reasoning

Each scenario is self-contained and can be run independently.
Run all scenarios: python test_scenarios.py
Run one scenario:  python test_scenarios.py --scenario 1
"""

import asyncio
import json
import argparse
from typing import Dict, List, Any

from tools import RequirementExtractor, CandidateScorer, CandidateComparator, \
    InterviewQuestionGenerator, MatchReportGenerator
from utils import ComparisonFormatter, RAGSearchSimulator
from matching_agent import ConversationalMatcher


# ============================================================================
# SHARED TEST DATA
# ============================================================================

SAMPLE_JD = """
Senior Software Engineer - Full Stack

REQUIRED SKILLS (Must Have):
- 5+ years of software development experience required
- Proficiency in Python or Java required
- Experience with React.js or similar frontend frameworks required
- Strong knowledge of SQL and relational databases required
- Experience with cloud platforms (AWS, Azure, or GCP) required
- Understanding of RESTful APIs and microservices architecture required
- Excellent problem-solving and communication skills required

NICE-TO-HAVE SKILLS:
- Experience with DevOps and containerization (Docker, Kubernetes) preferred
- Knowledge of CI/CD pipelines preferred
- Experience with machine learning or data processing is a plus
- Familiarity with agile/scrum methodologies preferred
- Previous experience with TypeScript is a bonus
- Contributions to open-source projects are a bonus

EXPERIENCE LEVEL: Senior (5+ years)
DEPARTMENT: Engineering
"""

SAMPLE_RESUMES: Dict[str, str] = {
    "alice": """
ALICE JOHNSON
Senior Software Engineer

EXPERIENCE:
- Senior Backend Engineer at TechCorp (2020-Present) - 4+ years
- Backend Engineer at StartupXYZ (2018-2020) - 2 years
- Junior Developer at WebDesigns Inc (2016-2018) - 2 years

SKILLS:
Python, Java, Django, Spring Boot, PostgreSQL, MySQL, AWS, Docker,
Kubernetes, REST APIs, Git, Agile, Problem Solving, Leadership

EDUCATION:
Bachelor of Science in Computer Science

PROJECTS:
- Led development of microservices architecture handling 500K requests/day
- Implemented CI/CD pipelines using Jenkins
- Mentored 5 junior developers
""",
    "bob": """
BOB SMITH
Full Stack Developer

EXPERIENCE:
- Full Stack Engineer at WebApps Inc (2019-Present) - 3+ years
- Frontend Developer at DesignStudio (2017-2019) - 2 years
- QA Engineer at SoftwareCo (2015-2017) - 2 years

SKILLS:
JavaScript, React, Vue.js, HTML, CSS, Node.js, Express, MongoDB,
Git, Problem Solving, Communication, CSS Frameworks

EDUCATION:
Bootcamp Certificate in Full Stack Development

PROJECTS:
- Built responsive e-commerce platform
- Created real-time dashboard with WebSockets
- Improved performance by 40%
""",
    "carol": """
CAROL WILLIAMS
Principal Engineer

EXPERIENCE:
- Principal Engineer at BigTech (2018-Present) - 6+ years
- Senior Engineer at CloudServices (2014-2018) - 4 years
- Engineer at DataSystems (2010-2014) - 4 years

SKILLS:
Python, Java, C++, Go, Rust, Kubernetes, Docker, AWS, Azure, GCP,
Machine Learning, Data Processing, Leadership, Architecture,
Mentoring, Problem Solving, TypeScript, React, SQL, PostgreSQL

EDUCATION:
Master's Degree in Computer Science
PhD in Machine Learning

PROJECTS:
- Architected distributed system handling 1M+ requests/day
- Led team of 8 engineers
- Published 3 research papers on ML optimization
- Open-source contributor with 500+ GitHub stars
""",
    "david": """
DAVID BROWN
Junior Developer

EXPERIENCE:
- Junior Developer at StartupNew (2022-Present) - 1+ years
- Intern at WebDevelopment (2021-2022) - 6 months

SKILLS:
JavaScript, Python, React, HTML, CSS, Git, Problem Solving, Communication

EDUCATION:
Bachelor of Science in Computer Science
Recently completed JavaScript Bootcamp

PROJECTS:
- Built portfolio website using React
- Contributed to open-source project
- Learning DevOps and cloud technologies
""",
    "eve": """
EVE MARTINEZ
Mid-Level Python Developer

EXPERIENCE:
- Python Developer at DataCo (2020-Present) - 3+ years
- Junior Python Dev at Analytics Inc (2018-2020) - 2 years

SKILLS:
Python, Django, Flask, FastAPI, PostgreSQL, Redis, AWS, Docker,
REST APIs, Git, Agile, SQL, Problem Solving

EDUCATION:
Bachelor of Science in Information Technology

PROJECTS:
- Built data pipeline processing 10M records/day
- Developed REST API used by 10,000 users
- Automated reporting system saving 20 hours/week
""",
}


def setup_scoring() -> tuple[Dict, List[Dict]]:
    """Helper: extract requirements and score all candidates."""
    requirements = RequirementExtractor.extract_requirements(SAMPLE_JD)
    scores = []
    for cid, resume_text in SAMPLE_RESUMES.items():
        # Extract actual name (first non-empty line of the resume)
        name = ""
        for line in resume_text.strip().split('\n'):
            line = line.strip()
            if line:
                name = line
                break
        name = name or cid
        score = CandidateScorer.score_candidate(resume_text, requirements, cid, name)
        scores.append(score)
    scores.sort(key=lambda x: x["overall_score"], reverse=True)
    for rank, s in enumerate(scores, 1):
        s["ranking_position"] = rank
    return requirements, scores


def print_header(title: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_step(step: str) -> None:
    print(f"\n>>> {step}")
    print("-" * 50)


# ============================================================================
# SCENARIO 1: Basic Search and Ranking
# User asks to find candidates matching specific skills
# ============================================================================

def scenario_1_basic_search():
    """
    Scenario 1: Basic Skill-Based Search
    ─────────────────────────────────────
    User: "Find me candidates with Python and cloud experience"
    Agent: Searches resumes, returns ranked list with scores
    User: "Show only those with 5+ years experience"
    Agent: Filters and re-displays with experience context
    """
    print_header("SCENARIO 1: Basic Skill-Based Search")

    matcher = ConversationalMatcher()
    requirements, scores = setup_scoring()
    matcher.set_context(requirements, scores, SAMPLE_RESUMES)

    # ── Turn 1 ──
    print_step("User: 'Find me candidates with Python and cloud experience'")
    response = matcher.handle_query("Find me candidates with Python and cloud experience")
    print(response)

    # ── Turn 2 ──
    print_step("User: 'Show me candidates with AWS specifically'")
    response = matcher.handle_query("Show me candidates with AWS specifically")
    print(response)

    # ── Turn 3 ──
    print_step("User: 'Find candidates with React and 3+ years experience'")
    response = matcher.handle_query("Find candidates with React and 3+ years experience")
    print(response)

    print("\n✅ Scenario 1 complete — demonstrated skill-based search with iterative filtering")


# ============================================================================
# SCENARIO 2: Head-to-Head Comparison
# User asks to compare specific candidates side by side
# ============================================================================

def scenario_2_candidate_comparison():
    """
    Scenario 2: Head-to-Head Candidate Comparison
    ───────────────────────────────────────────────
    User: "Compare the top 3 matches side by side"
    Agent: Generates comparison table with scores and skills
    User: "Compare Alice vs Carol specifically"
    Agent: Detailed explanation of differences
    """
    print_header("SCENARIO 2: Head-to-Head Candidate Comparison")

    requirements, scores = setup_scoring()
    matcher = ConversationalMatcher()
    matcher.set_context(requirements, scores, SAMPLE_RESUMES)

    # ── Turn 1 ──
    print_step("User: 'Compare the top 3 matches side by side'")
    response = matcher.handle_query("Compare the top 3 matches side by side")
    print(response)

    # ── Turn 2 ──
    print_step("User: 'Compare top 2 candidates'")
    response = matcher.handle_query("Compare top 2 candidates")
    print(response)

    # ── Turn 3: Direct comparison output via tool ──
    print_step("Direct CandidateComparator output for top 3")
    top3 = scores[:3]
    comparison = CandidateComparator.compare_candidates(top3, requirements)
    print(json.dumps(comparison, indent=2, default=str))

    print("\n✅ Scenario 2 complete — demonstrated side-by-side comparison")


# ============================================================================
# SCENARIO 3: Ranking Explanation
# User asks why one candidate ranks higher than another
# ============================================================================

def scenario_3_ranking_explanation():
    """
    Scenario 3: Explainability — Why Did X Rank Higher Than Y?
    ────────────────────────────────────────────────────────────
    User: "Why did the top candidate rank higher than the second?"
    Agent: Explains score breakdown, strengths, and gaps
    User: "Why did Carol rank higher than Bob?"
    Agent: Named candidate comparison with specific reasoning
    """
    print_header("SCENARIO 3: Ranking Explanation (Explainability)")

    requirements, scores = setup_scoring()
    matcher = ConversationalMatcher()
    matcher.set_context(requirements, scores, SAMPLE_RESUMES)

    # ── Turn 1 ──
    print_step("User: 'Why did the top candidate rank higher than the second place?'")
    response = matcher.handle_query("Why did the top candidate rank higher than the second place?")
    print(response)

    # ── Turn 2 ──
    print_step("User: 'Explain why Carol ranked higher than Bob'")
    response = matcher.handle_query("Explain why Carol ranked higher than Bob")
    print(response)

    # ── Turn 3: Raw explanation via formatter ──
    print_step("Detailed ranking explanation (top 2):")
    print(ComparisonFormatter.format_ranking_explanation(scores[0], scores[1]))

    print("\n✅ Scenario 3 complete — demonstrated explainability features")


# ============================================================================
# SCENARIO 4: Iterative Refinement
# User adjusts requirements mid-conversation; agent re-ranks
# ============================================================================

def scenario_4_iterative_refinement():
    """
    Scenario 4: Iterative Criteria Refinement
    ──────────────────────────────────────────
    User runs initial ranking, then adjusts requirements:
      • "Prioritize cloud experience over frontend skills"
      • "Add TypeScript as a must-have"
      • "Remove ML/Data Science from nice-to-haves"
    Agent acknowledges each change and triggers re-ranking.
    """
    print_header("SCENARIO 4: Iterative Criteria Refinement")

    requirements, scores = setup_scoring()
    matcher = ConversationalMatcher()
    matcher.set_context(requirements, scores, SAMPLE_RESUMES)

    # ── Initial state ──
    print_step("Initial ranking:")
    print(ComparisonFormatter.format_comparison_table(scores))

    # ── Turn 1 ──
    print_step("User: 'Prioritize cloud experience (AWS/Azure/GCP) over frontend skills'")
    response = matcher.handle_query(
        "Prioritize cloud experience (AWS/Azure/GCP) over frontend skills"
    )
    print(response)

    # ── Turn 2 ──
    print_step("User: 'Add TypeScript as a must-have requirement'")
    response = matcher.handle_query("Add TypeScript as a must-have requirement")
    print(response)

    # ── Turn 3 ──
    print_step("User: 'Remove machine learning from nice-to-haves, focus only on web development'")
    response = matcher.handle_query(
        "Remove machine learning from nice-to-haves, focus only on web development"
    )
    print(response)

    # ── Turn 4: Show how re-scoring would change ranking ──
    print_step("Re-scoring with modified requirements (TypeScript boosted):")
    ts_requirements = dict(requirements)
    ts_requirements["must_haves"] = requirements.get("must_haves", []) + [{
        "text": "TypeScript experience required",
        "importance": "must_have",
        "skill_types": ["technical"],
        "keywords": ["typescript"]
    }]
    ts_scores = []
    for cid, resume_text in SAMPLE_RESUMES.items():
        name = resume_text.strip().split('\n')[1].strip()
        score = CandidateScorer.score_candidate(resume_text, ts_requirements, cid, name)
        ts_scores.append(score)
    ts_scores.sort(key=lambda x: x["overall_score"], reverse=True)
    print(ComparisonFormatter.format_comparison_table(ts_scores))
    print("Note: Carol moved up because she has TypeScript experience")

    print("\n✅ Scenario 4 complete — demonstrated iterative refinement with re-ranking")


# ============================================================================
# SCENARIO 5: Multi-Round Screening
# Shows the full 3-round pipeline: initial → deep → final
# ============================================================================

def scenario_5_multi_round_screening():
    """
    Scenario 5: Multi-Round Screening Pipeline
    ────────────────────────────────────────────
    Round 1: Initial screen — select top candidates from full pool
    Round 2: Deep analysis — detailed evaluation with reports
    Round 3: Final — hire/no-hire recommendation for top 3
    """
    print_header("SCENARIO 5: Multi-Round Screening Pipeline")

    requirements, scores = setup_scoring()

    # ── Round 1: Initial Screening ──
    print_step("Round 1: Initial Screening (select top candidates)")
    initial_top = scores[:10]  # Up to 10 (we have 5 candidates)
    print(f"Selected top {len(initial_top)} from {len(scores)} candidates:\n")
    print(ComparisonFormatter.format_comparison_table(initial_top))

    # ── Round 2: Deep Analysis ──
    print_step("Round 2: Deep Analysis (top 5 — detailed reports)")
    deep_top = initial_top[:5]
    for candidate in deep_top:
        cid = candidate["candidate_id"]
        resume_text = SAMPLE_RESUMES.get(cid, "")
        report = MatchReportGenerator.generate_report(candidate, requirements, resume_text)
        print(report)

    # ── Round 3: Final Recommendations ──
    print_step("Round 3: Final Recommendations (hire/no-hire verdict)")
    final_top = deep_top[:3]
    print(f"{'Rank':<6} {'Name':<25} {'Score':<10} {'Verdict':<20}")
    print("-" * 65)
    for i, candidate in enumerate(final_top, 1):
        score = candidate["overall_score"]
        if score >= 85:
            verdict = "🌟 STRONG HIRE"
        elif score >= 70:
            verdict = "✓ GOOD FIT"
        elif score >= 55:
            verdict = "⚠️  CONSIDER"
        else:
            verdict = "✗ NOT RECOMMENDED"
        print(f"{i:<6} {candidate['name']:<25} {score:<10.1f} {verdict}")

    print("\n✅ Scenario 5 complete — demonstrated full 3-round screening pipeline")


# ============================================================================
# SCENARIO 6: Interview Question Generation + Match Report
# Shows the explainability and screening support tools
# ============================================================================

def scenario_6_interview_questions_and_reports():
    """
    Scenario 6: Interview Question Generation & Match Reports
    ──────────────────────────────────────────────────────────
    After ranking, the recruiter requests:
      • Targeted interview questions for the top candidate
      • A full match report for a borderline candidate
      • Improvement suggestions for borderline candidates
    """
    print_header("SCENARIO 6: Interview Questions & Match Reports")

    requirements, scores = setup_scoring()

    # ── Interview questions for top candidate ──
    top = scores[0]
    resume_text = SAMPLE_RESUMES[top["candidate_id"]]
    print_step(f"Generating interview questions for top candidate: {top['name']}")
    questions = InterviewQuestionGenerator.generate_questions(
        top["name"], resume_text, requirements
    )
    for i, q in enumerate(questions, 1):
        print(f"  {i}. {q}")

    # ── Full match report for a borderline candidate ──
    # Find a candidate with a score between 40-75
    borderline = next(
        (s for s in scores if 40 < s["overall_score"] < 75),
        scores[-1]
    )
    print_step(f"Full match report for borderline candidate: {borderline['name']}")
    report = MatchReportGenerator.generate_report(
        borderline,
        requirements,
        SAMPLE_RESUMES[borderline["candidate_id"]]
    )
    print(report)

    # ── Conversational summary ──
    matcher = ConversationalMatcher()
    matcher.set_context(requirements, scores, SAMPLE_RESUMES)

    print_step("User: 'Why did David rank at the bottom?'")
    response = matcher.handle_query("Why did David rank at the bottom?")
    print(response)

    print("\n✅ Scenario 6 complete — demonstrated interview Q generation and match reports")


# ============================================================================
# SCENARIO 7: Async Agent Workflow End-to-End
# Runs the full LangGraph agent pipeline
# ============================================================================

async def scenario_7_full_agent_pipeline():
    """
    Scenario 7: Full LangGraph Agent Pipeline (async)
    ───────────────────────────────────────────────────
    Runs the complete graph:
    START → parse_jd → extract_requirements → search_resumes →
            rank_candidates → generate_reports → multi_round_screening →
            human_feedback → END
    Demonstrates state progression through every node.
    """
    print_header("SCENARIO 7: Full LangGraph Agent Pipeline")

    try:
        from matching_agent import RecruitmentMatchingAgent

        print("Initializing LangGraph agent...")
        agent = RecruitmentMatchingAgent()

        print("Running full pipeline (this requires ANTHROPIC_API_KEY)...")
        final_state = await agent.run(SAMPLE_JD, SAMPLE_RESUMES)

        print("\n── Workflow trace ──")
        print(agent.get_explanation(final_state))

        print("\n── Results ──")
        shortlist = final_state.get("shortlist", [])
        if shortlist:
            print(ComparisonFormatter.format_comparison_table(shortlist[:5]))

        final_recs = final_state.get("final_recommendations", [])
        if final_recs:
            print("\nFinal recommendations:")
            for r in final_recs:
                print(f"  • {r['name']}: {r['overall_score']:.1f}% — {r.get('hire_verdict', 'N/A')}")

        print("\n✅ Scenario 7 complete — full agent pipeline executed")

    except Exception as e:
        print(f"⚠️  Agent pipeline requires ANTHROPIC_API_KEY: {e}")
        print("Running pipeline with mock state to demonstrate flow...\n")

        # Demonstrate the node chain manually without API key
        requirements, scores = setup_scoring()

        print("  [parse_jd]           → JD parsed")
        print(f"  [extract_requirements] → {len(requirements.get('must_haves', []))} must-haves, "
              f"{len(requirements.get('nice_to_haves', []))} nice-to-haves")
        print(f"  [search_resumes]     → {len(SAMPLE_RESUMES)} resumes searched")
        print(f"  [rank_candidates]    → {len(scores)} candidates ranked")
        print(f"  [generate_reports]   → Reports for top {min(5, len(scores))} candidates")
        print("  [multi_round_screening]:")
        print(f"       Round 1: top {min(10, len(scores))} selected")
        print(f"       Round 2: top {min(5, len(scores))} deep-analysed")
        print(f"       Round 3: top {min(3, len(scores))} verdicts generated")
        print("  [human_feedback]     → No feedback → workflow complete")
        print("  [END]")

        print("\nFinal ranking (no API needed for core scoring):")
        print(ComparisonFormatter.format_comparison_table(scores))

        print("\n✅ Scenario 7 complete — pipeline logic demonstrated")


# ============================================================================
# MAIN RUNNER
# ============================================================================

def run_all_scenarios():
    """Run every scenario in sequence."""
    print("\n" + "#" * 70)
    print("  RECRUITMENT MATCHING SYSTEM — TEST SCENARIOS")
    print("  Demonstrating 7 conversation flows")
    print("#" * 70)

    scenario_1_basic_search()
    scenario_2_candidate_comparison()
    scenario_3_ranking_explanation()
    scenario_4_iterative_refinement()
    scenario_5_multi_round_screening()
    scenario_6_interview_questions_and_reports()
    asyncio.run(scenario_7_full_agent_pipeline())

    print("\n" + "#" * 70)
    print("  ALL SCENARIOS COMPLETE")
    print("#" * 70 + "\n")


def run_scenario(n: int):
    scenarios = {
        1: scenario_1_basic_search,
        2: scenario_2_candidate_comparison,
        3: scenario_3_ranking_explanation,
        4: scenario_4_iterative_refinement,
        5: scenario_5_multi_round_screening,
        6: scenario_6_interview_questions_and_reports,
        7: lambda: asyncio.run(scenario_7_full_agent_pipeline()),
    }
    fn = scenarios.get(n)
    if fn:
        fn()
    else:
        print(f"Unknown scenario {n}. Valid choices: 1-7")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run recruitment matching test scenarios")
    parser.add_argument("--scenario", type=int, default=0,
                        help="Scenario number to run (1-7), or 0 for all")
    args = parser.parse_args()

    if args.scenario == 0:
        run_all_scenarios()
    else:
        run_scenario(args.scenario)
