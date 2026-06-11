"""
Configuration and Example Usage for Recruitment Matching System
Demonstrates all three parts of the assignment
"""

# ============================================================================
# CONFIGURATION
# ============================================================================

class Config:
    """System configuration"""
    
    # Model settings
    MODEL_NAME = "claude-3-5-sonnet-20241022"
    TEMPERATURE = 0.7
    MAX_TOKENS = 2000
    
    # Screening thresholds
    INITIAL_SCREENING_TOP_K = 10
    DEEP_ANALYSIS_TOP_K = 5
    FINAL_CANDIDATES_COUNT = 3
    
    # Scoring weights
    MUST_HAVE_WEIGHT = 0.7
    NICE_TO_HAVE_WEIGHT = 0.3
    
    # Score thresholds for recommendations
    STRONG_HIRE_THRESHOLD = 0.85
    GOOD_FIT_THRESHOLD = 0.70
    CONSIDER_THRESHOLD = 0.55
    
    # RAG settings
    RAG_TOP_K = 10
    MIN_SIMILARITY_SCORE = 0.3
    
    # File settings
    SUPPORTED_RESUME_TYPES = ['.pdf', '.txt', '.docx', '.doc']
    OUTPUT_FORMATS = ['json', 'txt', 'html']
    
    # Conversational settings
    CONVERSATION_HISTORY_LIMIT = 20
    MIN_QUERY_LENGTH = 3
    MAX_QUERY_LENGTH = 500


# ============================================================================
# PART A: BASIC AGENT USAGE
# ============================================================================

async def demo_part_a():
    """
    Part A: Agent Architecture
    Demonstrates LangGraph workflow with state management
    """
    from matching_agent import RecruitmentMatchingAgent, ScreeningRound
    
    # Initialize agent
    print("🤖 Part A: Agent Architecture Demo")
    print("=" * 60)
    
    agent = RecruitmentMatchingAgent()
    
    # Sample data
    jd = """
    Senior Full Stack Engineer
    
    REQUIRED:
    - 5+ years software engineering experience
    - Proficiency in Python or Go
    - React.js or Vue.js experience
    - SQL and NoSQL database knowledge
    - AWS or GCP cloud experience
    - REST API design expertise
    - Git version control
    
    NICE-TO-HAVE:
    - Kubernetes and Docker
    - CI/CD pipeline experience
    - TypeScript knowledge
    - GraphQL experience
    - Team leadership experience
    """
    
    resumes = {
        "alice": """
        Senior Engineer | 6 years experience | Python, Go, React
        AWS, Docker, PostgreSQL, REST APIs
        """,
        "bob": """
        Full Stack Developer | 3 years | JavaScript, Vue.js
        Node.js, MongoDB, Basic AWS knowledge
        """,
        "carol": """
        Principal Engineer | 8 years | Python, Java, Go
        React, Vue, Kubernetes, Docker, AWS, GCP, TypeScript
        """,
        "david": """
        Junior Developer | 1 year | JavaScript, React
        HTML, CSS, Basic databases
        """
    }
    
    # Run agent workflow
    print("\n📋 Running agent workflow...")
    print("  1. Parse job description")
    print("  2. Extract requirements")
    print("  3. Search resumes")
    print("  4. Rank candidates")
    print("  5. Generate reports")
    print("  6. Multi-round screening")
    
    result = await agent.run(jd, resumes)
    
    # Display results
    print("\n✅ Workflow complete!")
    print("\nAgent Explanation:")
    print(agent.get_explanation(result))
    
    print("\n📊 Initial Shortlist:")
    for i, candidate in enumerate(result.get('shortlist', [])[:3], 1):
        print(f"  {i}. {candidate.name if hasattr(candidate, 'name') else 'Unknown'}")


# ============================================================================
# PART B: CONVERSATIONAL INTERFACE
# ============================================================================

def demo_part_b():
    """
    Part B: Interactive Features
    Demonstrates conversational interface with natural language queries
    """
    from matching_agent import ConversationalMatcher
    
    print("\n💬 Part B: Conversational Interface Demo")
    print("=" * 60)
    
    matcher = ConversationalMatcher()
    
    # Example queries demonstrating different intents
    queries = [
        {
            "query": "Find me candidates with Python and AWS experience",
            "intent": "search",
            "description": "Candidate search query"
        },
        {
            "query": "Compare Alice and Carol side by side",
            "intent": "compare",
            "description": "Comparison request"
        },
        {
            "query": "Why did Carol rank higher than Bob?",
            "intent": "explain",
            "description": "Ranking explanation"
        },
        {
            "query": "Actually, remove the Docker requirement and re-rank",
            "intent": "refine",
            "description": "Criteria refinement"
        },
        {
            "query": "Show me candidates with 5+ years experience",
            "intent": "search",
            "description": "Experience-based search"
        }
    ]
    
    for i, query_info in enumerate(queries, 1):
        print(f"\n{i}. Query: \"{query_info['query']}\"")
        print(f"   Intent: {query_info['intent']} ({query_info['description']})")
        
        response = matcher.handle_query(query_info['query'])
        print(f"   Response: {response}")
        
        # Add to conversation history
        matcher.add_message("user", query_info['query'])
        matcher.add_message("assistant", response)
    
    print(f"\n📝 Conversation history: {len(matcher.conversation_history)} messages")


# ============================================================================
# PART C: MULTI-ROUND SCREENING & EXPLAINABILITY
# ============================================================================

def demo_part_c():
    """
    Part C: Advanced Capabilities
    Demonstrates multi-round screening and explainability features
    """
    from tools import (
        RequirementExtractor, CandidateScorer, MatchReportGenerator,
        InterviewQuestionGenerator
    )
    
    print("\n🎯 Part C: Advanced Capabilities Demo")
    print("=" * 60)
    
    # Sample data
    jd = """
    Senior Software Engineer
    
    REQUIRED: Python, React, AWS, SQL, REST APIs, 5+ years experience
    NICE-TO-HAVE: Docker, Kubernetes, TypeScript, GraphQL
    """
    
    resumes = {
        "carol": """
        Principal Engineer
        Experience: 8+ years
        Skills: Python, Java, Go, React, Vue, Kubernetes, Docker, AWS, GCP
        TypeScript, GraphQL, Leadership, Team mentoring
        """
    }
    
    # Step 1: Extract Requirements (Round Analysis)
    print("\n📊 ROUND 1: Extract Requirements")
    print("-" * 60)
    requirements = RequirementExtractor.extract_requirements(jd)
    print(f"Must-Have Requirements: {len(requirements['must_haves'])}")
    print(f"Nice-to-Have Requirements: {len(requirements['nice_to_haves'])}")
    print(f"Required Experience: {requirements.get('seniority_years')}+ years")
    
    # Step 2: Score Candidate
    print("\n⭐ ROUND 2: Deep Analysis & Scoring")
    print("-" * 60)
    score = CandidateScorer.score_candidate(
        resumes['carol'],
        requirements,
        'carol',
        'Carol Williams'
    )
    print(f"Overall Score: {score['overall_score']}%")
    print(f"Must-Have Match: {score['must_have_match']}%")
    print(f"Nice-to-Have Match: {score['nice_to_have_match']}%")
    
    # Step 3: Generate Detailed Report (Explainability)
    print("\n📋 ROUND 3: Generate Explainability Report")
    print("-" * 60)
    report = MatchReportGenerator.generate_report(
        score,
        requirements,
        resumes['carol']
    )
    print(report)
    
    # Step 4: Generate Interview Questions
    print("\n❓ Interview Questions for Top Candidate")
    print("-" * 60)
    questions = InterviewQuestionGenerator.generate_questions(
        'Carol Williams',
        resumes['carol'],
        requirements
    )
    for i, question in enumerate(questions, 1):
        print(f"{i}. {question}")


# ============================================================================
# COMBINED WORKFLOW EXAMPLE
# ============================================================================

async def demo_complete_workflow():
    """
    Complete end-to-end workflow combining all three parts
    """
    print("\n🚀 COMPLETE WORKFLOW DEMO")
    print("=" * 80)
    
    from matching_agent import RecruitmentMatchingAgent, ConversationalMatcher
    from tools import RequirementExtractor, CandidateScorer, MatchReportGenerator
    
    # Initialize components
    agent = RecruitmentMatchingAgent()
    matcher = ConversationalMatcher()
    
    # Sample recruitment scenario
    jd = """
    Senior Full Stack Engineer
    
    REQUIRED:
    - 5+ years of software development experience
    - Strong Python or Java skills
    - React or Vue.js frontend experience
    - SQL database knowledge
    - AWS or Azure cloud experience
    - REST API design
    - Git version control
    
    NICE-TO-HAVE:
    - Docker and Kubernetes
    - CI/CD pipelines (Jenkins, GitHub Actions)
    - TypeScript
    - GraphQL
    - Team leadership or mentoring
    
    RESPONSIBILITIES:
    - Design and implement scalable backend systems
    - Build responsive frontend interfaces
    - Collaborate with cross-functional teams
    - Mentor junior developers
    """
    
    # Sample candidate pool
    resumes = {
        "alice": """
        Senior Software Engineer
        Experience: 6 years
        Skills: Python, Django, React, PostgreSQL, AWS, Docker, Git, REST APIs
        Education: BS Computer Science
        """,
        "bob": """
        Full Stack Developer
        Experience: 3 years
        Skills: JavaScript, React, Node.js, MongoDB, AWS basics, Git
        Education: Bootcamp Certificate
        """,
        "carol": """
        Principal Engineer
        Experience: 8+ years
        Skills: Python, Java, Go, React, Vue, Kubernetes, Docker, AWS, GCP, TypeScript,
        GraphQL, Team Leadership, Mentoring
        Education: MS Computer Science
        """,
        "david": """
        Junior Developer
        Experience: 1 year
        Skills: JavaScript, React, HTML, CSS, Git, learning backend
        Education: BS Computer Science
        """
    }
    
    # PART A: Run Agent Workflow
    print("\n[PART A] 🤖 Running LangGraph Agent Workflow...")
    print("-" * 80)
    
    result = await agent.run(jd, resumes)
    explanation = agent.get_explanation(result)
    
    print(explanation)
    
    # Extract requirements for later use
    requirements = RequirementExtractor.extract_requirements(jd)
    
    # Score all candidates
    print("\n[PART A] 📊 Candidate Scoring Results:")
    print("-" * 80)
    
    scores = []
    for candidate_id, resume_text in resumes.items():
        score = CandidateScorer.score_candidate(
            resume_text,
            requirements,
            candidate_id,
            candidate_id.title()
        )
        scores.append(score)
    
    # Sort by score
    scores.sort(key=lambda x: x['overall_score'], reverse=True)
    
    for i, s in enumerate(scores, 1):
        status = "🌟" if s['overall_score'] >= 85 else "✓" if s['overall_score'] >= 70 else "⚠️"
        print(f"{i}. {s['name']:<20} {s['overall_score']:>6.1f}% {status}")
    
    # PART B: Conversational Queries
    print("\n[PART B] 💬 Natural Language Queries (Iterative Refinement):")
    print("-" * 80)
    
    conversational_queries = [
        "Find candidates with strong Python skills",
        "Compare the top 2 candidates",
        "Why did Carol rank higher than Alice?",
        "Are there candidates with Kubernetes experience?",
    ]
    
    for query in conversational_queries:
        print(f"\nUser: \"{query}\"")
        response = matcher.handle_query(query)
        print(f"Agent: {response}")
    
    # PART C: Multi-Round Screening
    print("\n[PART C] 🎯 Multi-Round Screening & Explainability:")
    print("-" * 80)
    
    print("\n📋 ROUND 1: Initial Screening")
    print(f"Candidates selected: {min(10, len(scores))} from {len(scores)}")
    for candidate in scores[:min(10, len(scores))]:
        print(f"  • {candidate['name']} ({candidate['overall_score']:.1f}%)")
    
    print("\n🔬 ROUND 2: Deep Analysis (Top 5)")
    for candidate in scores[:5]:
        report = MatchReportGenerator.generate_report(
            candidate,
            requirements,
            resumes[candidate['candidate_id']]
        )
        # Show summary
        print(f"\n{candidate['name']}:")
        print(f"  Score: {candidate['overall_score']:.1f}%")
        print(f"  Strengths: {', '.join(candidate['strengths'][:2])}")
        print(f"  Gaps: {', '.join(candidate['gaps'][:2])}")
    
    print("\n✅ ROUND 3: Final Recommendations (Top 3)")
    for i, candidate in enumerate(scores[:3], 1):
        score = candidate['overall_score']
        if score >= 85:
            rec = "🌟 STRONG HIRE"
        elif score >= 70:
            rec = "✓ GOOD CANDIDATE"
        else:
            rec = "⚠️ CONSIDER"
        print(f"{i}. {candidate['name']:<20} {score:>6.1f}% {rec}")
    
    print("\n" + "=" * 80)
    print("✅ Complete workflow demonstration finished!")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    import asyncio
    
    print("\n" + "=" * 80)
    print("RECRUITMENT MATCHING SYSTEM - EXAMPLE USAGE")
    print("=" * 80)
    
    # Display configuration
    print("\n⚙️  Configuration:")
    print(f"  Model: {Config.MODEL_NAME}")
    print(f"  Temperature: {Config.TEMPERATURE}")
    print(f"  Initial Screening: Top {Config.INITIAL_SCREENING_TOP_K}")
    print(f"  Deep Analysis: Top {Config.DEEP_ANALYSIS_TOP_K}")
    print(f"  Final Candidates: {Config.FINAL_CANDIDATES_COUNT}")
    print(f"  Strong Hire Threshold: {Config.STRONG_HIRE_THRESHOLD * 100:.0f}%")
    print(f"  Good Fit Threshold: {Config.GOOD_FIT_THRESHOLD * 100:.0f}%")
    
    # Run demos
    print("\n" + "=" * 80)
    print("Running individual demos...")
    print("=" * 80)
    
    # Part A
    try:
        asyncio.run(demo_part_a())
    except Exception as e:
        print(f"Part A demo note: {e}")
    
    # Part B
    try:
        demo_part_b()
    except Exception as e:
        print(f"Part B demo note: {e}")
    
    # Part C
    try:
        demo_part_c()
    except Exception as e:
        print(f"Part C demo note: {e}")
    
    # Complete workflow
    print("\n" + "=" * 80)
    print("Running complete end-to-end workflow...")
    print("=" * 80)
    
    try:
        asyncio.run(demo_complete_workflow())
    except Exception as e:
        print(f"Complete workflow note: {e}")
    
    print("\n" + "=" * 80)
    print("All demos completed!")
    print("=" * 80)
