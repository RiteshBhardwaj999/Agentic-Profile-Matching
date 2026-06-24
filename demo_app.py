"""
Interactive Demo Application for Recruitment Matching System
Part B: Conversational Interface with Iterative Refinement
"""

import asyncio
import json
from typing import Dict, List, Any
from datetime import datetime
from matching_agent import RecruitmentMatchingAgent, ConversationalMatcher, ScreeningRound
from tools import (
    RequirementExtractor, CandidateScorer, CandidateComparator,
    InterviewQuestionGenerator, MatchReportGenerator
)
from utils import (
    FileSystemTools, TextParser, RAGSearchSimulator,
    DataProcessor, ComparisonFormatter
)


class InteractiveRecrutionDemo:
    """
    Interactive demo showcasing the recruitment matching system
    Demonstrates all three parts of the assignment:
    - Part A: Agent architecture and workflow
    - Part B: Conversational interface with iterative refinement
    - Part C: Multi-round screening and explainability
    """
    
    def __init__(self):
        self.agent = RecruitmentMatchingAgent()
        self.matcher = ConversationalMatcher()
        self.current_jd = ""
        self.current_resumes = {}
        self.current_requirements = None
        self.candidate_scores = []
        self.screening_round = ScreeningRound.INITIAL
    
    def display_welcome(self):
        """Display welcome screen"""
        print("\n" + "="*70)
        print(" "*15 + "🚀 RECRUITMENT MATCHING SYSTEM 🚀")
        print("="*70)
        print("\nAI-Powered Candidate Matching with Multi-Round Screening")
        print("\nFeatures:")
        print("  ✓ Part A: LangGraph agent with intelligent workflow")
        print("  ✓ Part B: Conversational interface with natural language")
        print("  ✓ Part C: Multi-round screening and explainability")
        print("\n" + "="*70 + "\n")
    
    def display_menu(self):
        """Display main menu"""
        print("\n📋 MAIN MENU")
        print("-" * 50)
        print("1. Load Job Description")
        print("2. Load Resumes")
        print("3. Extract Requirements")
        print("4. Score Candidates (Part A)")
        print("5. Compare Candidates (Part A)")
        print("6. Natural Language Query (Part B)")
        print("7. Multi-Round Screening (Part C)")
        print("8. Generate Interview Questions")
        print("9. View Reports")
        print("0. Exit")
        print("-" * 50)
    
    def load_sample_jd(self) -> str:
        """Load sample job description for demo"""
        return """
        Senior Software Engineer - Full Stack

        We're looking for an experienced Senior Software Engineer to join our growing team.

        REQUIRED SKILLS (Must Have):
        - 5+ years of software development experience
        - Proficiency in Python or Java
        - Experience with React.js or similar modern frontend frameworks
        - Strong knowledge of SQL and relational databases
        - Experience with cloud platforms (AWS, Azure, or GCP)
        - Understanding of RESTful APIs and microservices architecture
        - Experience with Git and version control systems
        - Excellent problem-solving and communication skills

        NICE-TO-HAVE SKILLS:
        - Experience with DevOps and containerization (Docker, Kubernetes)
        - Knowledge of CI/CD pipelines
        - Experience with machine learning or data processing
        - Familiarity with agile/scrum methodologies
        - Previous experience with TypeScript
        - Contributions to open-source projects
        
        RESPONSIBILITIES:
        - Design and implement scalable backend systems
        - Build responsive and user-friendly frontend interfaces
        - Collaborate with cross-functional teams
        - Mentor junior developers
        - Participate in code reviews and architectural discussions
        - Optimize application performance and security
        
        EXPERIENCE LEVEL: Mid to Senior
        DEPARTMENT: Engineering
        """
    
    def load_sample_resumes(self) -> Dict[str, str]:
        """Load sample resumes for demo"""
        return {
            "alice": """
            ALICE JOHNSON
            Senior Software Engineer
            
            EXPERIENCE:
            - Senior Backend Engineer at TechCorp (2020-Present) - 3+ years
            - Backend Engineer at StartupXYZ (2018-2020)
            - Junior Developer at WebDesigns Inc (2016-2018)
            
            SKILLS:
            Python, Java, Django, Spring Boot, PostgreSQL, MySQL, AWS, Docker,
            Kubernetes, REST APIs, Git, Agile, Problem Solving, Leadership
            
            EDUCATION:
            Bachelor of Science in Computer Science
            
            PROJECTS:
            - Led development of microservices architecture
            - Implemented CI/CD pipelines using Jenkins
            - Mentored 5 junior developers
            """,
            
            "bob": """
            BOB SMITH
            Full Stack Developer
            
            EXPERIENCE:
            - Full Stack Engineer at WebApps Inc (2019-Present) - 3+ years
            - Frontend Developer at DesignStudio (2017-2019)
            - QA Engineer at SoftwareCo (2015-2017)
            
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
            - Senior Engineer at CloudServices (2014-2018)
            - Engineer at DataSystems (2010-2014)
            
            SKILLS:
            Python, Java, C++, Go, Rust, Kubernetes, Docker, AWS, Azure, GCP,
            Machine Learning, Data Processing, Leadership, Architecture,
            Mentoring, Problem Solving, TypeScript, React
            
            EDUCATION:
            Master's Degree in Computer Science
            PhD in Machine Learning
            
            PROJECTS:
            - Architected distributed system handling 1M+ requests/day
            - Led team of 8 engineers
            - Published 3 research papers on ML optimization
            - Open-source contributor
            """,
            
            "david": """
            DAVID BROWN
            Junior Developer
            
            EXPERIENCE:
            - Junior Developer at StartupNew (2022-Present) - 1+ years
            - Intern at WebDevelopment (2021-2022)
            
            SKILLS:
            JavaScript, Python, React, HTML, CSS, Git, Problem Solving,
            Communication, Learning
            
            EDUCATION:
            Bachelor of Science in Computer Science
            Recently completed JavaScript Bootcamp
            
            PROJECTS:
            - Built portfolio website using React
            - Contributed to open-source project
            - Learning DevOps and cloud technologies
            """
        }
    
    async def run_interactive(self):
        """Main interactive loop"""
        self.display_welcome()
        
        while True:
            self.display_menu()
            choice = input("\nEnter your choice (0-9): ").strip()
            
            if choice == "1":
                self.load_jd()
            elif choice == "2":
                self.load_resumes()
            elif choice == "3":
                self.extract_requirements()
            elif choice == "4":
                self.score_candidates()
            elif choice == "5":
                self.compare_candidates()
            elif choice == "6":
                self.natural_language_query()
            elif choice == "7":
                await self.multi_round_screening()
            elif choice == "8":
                self.generate_interview_questions()
            elif choice == "9":
                self.view_reports()
            elif choice == "0":
                self.goodbye()
                break
            else:
                print("❌ Invalid choice. Please try again.")
    
    def load_jd(self):
        """Load job description"""
        print("\n📄 LOAD JOB DESCRIPTION")
        print("-" * 50)
        print("1. Use sample JD")
        print("2. Load from file")
        choice = input("Enter choice: ").strip()
        
        if choice == "1":
            self.current_jd = self.load_sample_jd()
            print("✅ Sample JD loaded")
        elif choice == "2":
            file_path = input("Enter file path: ").strip()
            self.current_jd = FileSystemTools.read_file(file_path)
            print("✅ JD loaded from file")
        
        if self.current_jd:
            print(f"\nJD Length: {len(self.current_jd)} characters")
            print("\nPreview:")
            print(self.current_jd[:300] + "...")
    
    def load_resumes(self):
        """Load resumes"""
        print("\n📝 LOAD RESUMES")
        print("-" * 50)
        print("1. Use sample resumes")
        print("2. Load from directory")
        choice = input("Enter choice: ").strip()
        
        if choice == "1":
            self.current_resumes = self.load_sample_resumes()
            print(f"✅ Loaded {len(self.current_resumes)} sample resumes")
            for candidate_id in self.current_resumes.keys():
                print(f"   • {candidate_id.title()}")
        elif choice == "2":
            directory = input("Enter directory path: ").strip()
            self.current_resumes = DataProcessor.load_resume_batch(directory)
            print(f"✅ Loaded {len(self.current_resumes)} resumes")
    
    def extract_requirements(self):
        """Extract requirements from JD"""
        print("\n🔍 EXTRACT REQUIREMENTS (Part A)")
        print("-" * 50)
        
        if not self.current_jd:
            print("❌ Please load JD first")
            return
        
        print("Parsing job description...")
        requirements = RequirementExtractor.extract_requirements(self.current_jd)
        self.current_requirements = requirements
        
        print(f"\n✅ Requirements extracted:")
        print(f"\n Must-Have Requirements ({len(requirements['must_haves'])}):")
        for i, req in enumerate(requirements['must_haves'][:5], 1):
            print(f"   {i}. {req['text'][:60]}...")
        
        print(f"\n Nice-to-Have Requirements ({len(requirements['nice_to_haves'])}):")
        for i, req in enumerate(requirements['nice_to_haves'][:5], 1):
            print(f"   {i}. {req['text'][:60]}...")
        
        print(f"\n📊 Summary:")
        print(f"   Seniority: {requirements.get('seniority_years', 0)}+ years")
        print(f"   Total Requirements: {requirements.get('total_requirements', 0)}")
    
    def score_candidates(self):
        """Score candidates against requirements"""
        print("\n⭐ SCORE CANDIDATES (Part A)")
        print("-" * 50)

        if not self.current_jd or not self.current_resumes:
            print("❌ Please load JD and resumes first")
            return

        if not self.current_requirements:
            self.extract_requirements()

        print(f"Scoring {len(self.current_resumes)} candidates...")

        self.candidate_scores = []
        for candidate_id, resume_text in self.current_resumes.items():
            # Extract name from the first non-empty line of the resume
            name_match = ""
            for line in resume_text.strip().split('\n'):
                line = line.strip()
                if line:
                    name_match = line.upper()
                    break
            name_match = name_match or candidate_id
            score = CandidateScorer.score_candidate(
                resume_text,
                self.current_requirements,
                candidate_id,
                name_match
            )
            self.candidate_scores.append(score)

        # Sort by overall score
        self.candidate_scores.sort(key=lambda x: x['overall_score'], reverse=True)

        # Update conversational matcher context so Part B queries use real data
        self.matcher.set_context(
            self.current_requirements,
            self.candidate_scores,
            self.current_resumes
        )

        print("\n✅ Scoring complete:\n")
        print(ComparisonFormatter.format_comparison_table(self.candidate_scores))
    
    def compare_candidates(self):
        """Compare top candidates"""
        print("\n⚖️  COMPARE CANDIDATES (Part A)")
        print("-" * 50)
        
        if not self.candidate_scores:
            print("❌ Please score candidates first")
            return
        
        print("Comparing top 3 candidates...\n")
        
        comparison = CandidateComparator.compare_candidates(
            self.candidate_scores[:3],
            self.current_requirements
        )
        
        print(json.dumps(comparison, indent=2))
    
    def natural_language_query(self):
        """Handle natural language queries"""
        print("\n💬 NATURAL LANGUAGE QUERY (Part B)")
        print("-" * 50)
        print("Examples:")
        print("  • 'Find me candidates with React and 3+ years experience'")
        print("  • 'Compare the top 3 matches side by side'")
        print("  • 'Why did Alice rank higher than Bob?'")
        print("  • 'Show me candidates with Python and AWS'")
        
        query = input("\nEnter your query: ").strip()
        if not query:
            return
        
        print(f"\n🤔 Processing: '{query}'")
        response = self.matcher.handle_query(query)
        print(f"\n{response}")
        
        # Additional context based on query type
        if "compare" in query.lower() and len(self.candidate_scores) >= 2:
            explanation = ComparisonFormatter.format_ranking_explanation(
                self.candidate_scores[0],
                self.candidate_scores[1]
            )
            print(explanation)
    
    async def multi_round_screening(self):
        """Run multi-round screening"""
        print("\n🎯 MULTI-ROUND SCREENING (Part C)")
        print("-" * 50)
        
        if not self.candidate_scores:
            print("❌ Please score candidates first")
            return
        
        print("\n📋 ROUND 1: Initial Screening")
        print("-" * 50)
        initial_top = self.candidate_scores[:10]
        print(f"Selected top {len(initial_top)} candidates from {len(self.candidate_scores)}")
        print(ComparisonFormatter.format_comparison_table(initial_top))
        
        input("\nPress Enter to continue to Round 2...")
        
        print("\n🔬 ROUND 2: Deep Analysis")
        print("-" * 50)
        deep_top = initial_top[:5]
        print(f"Deep analysis of top {len(deep_top)} candidates\n")
        
        for candidate in deep_top:
            report = MatchReportGenerator.generate_report(
                candidate,
                self.current_requirements,
                self.current_resumes.get(candidate['candidate_id'], '')
            )
            print(report)
        
        input("\nPress Enter to continue to Round 3...")
        
        print("\n✅ ROUND 3: Final Recommendations")
        print("-" * 50)
        final = deep_top[:3]
        print(f"Final {len(final)} candidates for hire/no-hire recommendation\n")
        
        for i, candidate in enumerate(final, 1):
            score = candidate['overall_score']
            if score >= 85:
                recommendation = "🌟 STRONG HIRE"
            elif score >= 70:
                recommendation = "✓ GOOD FIT"
            else:
                recommendation = "⚠️  CONSIDER"
            
            print(f"{i}. {candidate['name']} - {score:.1f}% Match - {recommendation}")
    
    def generate_interview_questions(self):
        """Generate interview questions for top candidate"""
        print("\n❓ GENERATE INTERVIEW QUESTIONS")
        print("-" * 50)
        
        if not self.candidate_scores or not self.current_resumes:
            print("❌ Please score candidates first")
            return
        
        top_candidate = self.candidate_scores[0]
        resume_text = self.current_resumes.get(top_candidate['candidate_id'], '')
        
        print(f"Generating questions for {top_candidate['name']}...\n")
        
        questions = InterviewQuestionGenerator.generate_questions(
            top_candidate['name'],
            resume_text,
            self.current_requirements
        )
        
        print("🎤 Recommended Interview Questions:\n")
        for i, question in enumerate(questions, 1):
            print(f"{i}. {question}\n")
    
    def view_reports(self):
        """View detailed reports"""
        print("\n📊 VIEW REPORTS")
        print("-" * 50)
        
        if not self.candidate_scores:
            print("❌ Please score candidates first")
            return
        
        print("Available reports:")
        for i, candidate in enumerate(self.candidate_scores[:5], 1):
            print(f"{i}. {candidate['name']} ({candidate['overall_score']:.1f}%)")
        
        choice = input("\nSelect candidate (1-5, or 0 to cancel): ").strip()
        
        if choice == "0":
            return
        
        try:
            idx = int(choice) - 1
            if 0 <= idx < min(5, len(self.candidate_scores)):
                candidate = self.candidate_scores[idx]
                resume = self.current_resumes.get(candidate['candidate_id'], '')
                
                report = MatchReportGenerator.generate_report(
                    candidate,
                    self.current_requirements,
                    resume
                )
                print(report)
        except (ValueError, IndexError):
            print("❌ Invalid selection")
    
    def goodbye(self):
        """Display goodbye message"""
        print("\n" + "="*70)
        print("Thank you for using the Recruitment Matching System!")
        print("="*70 + "\n")


def main():
    """Run the demo application"""
    print("\n🚀 Starting Recruitment Matching System Demo...\n")
    
    demo = InteractiveRecrutionDemo()
    
    # Run async event loop
    asyncio.run(demo.run_interactive())


if __name__ == "__main__":
    main()
