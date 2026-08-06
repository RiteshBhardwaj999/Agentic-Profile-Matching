"""
Tools for Recruitment Matching Agent
Implements extraction, comparison, and analysis tools
"""

from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import re
from collections import Counter


class SkillType(str, Enum):
    """Categories of skills"""
    TECHNICAL = "technical"
    SOFT_SKILL = "soft_skill"
    EXPERIENCE = "experience"
    EDUCATION = "education"


@dataclass
class RequirementMatch:
    """Result of matching a candidate against a requirement"""
    requirement: str
    match_found: bool
    match_strength: float  # 0-1
    evidence: List[str]  # Quotes from resume
    requirement_type: SkillType


class RequirementExtractor:
    """
    Part A: Extract must-have vs nice-to-have requirements from JD
    """
    
    MUST_HAVE_KEYWORDS = {
        "required", "must have", "essential", "mandatory",
        "must be", "requirement", "will be responsible for"
    }
    
    NICE_TO_HAVE_KEYWORDS = {
        "nice to have", "preferred", "bonus", "ideal", "a plus",
        "helpful", "advantage", "optional", "beneficial"
    }
    
    SKILL_PATTERNS = {
        "technical": [
            r"(?:experience with|expertise in|knowledge of)\s+(.+?)(?:,|and|\.|$)",
            r"(?:proficiency in|skilled in|familiar with)\s+(.+?)(?:,|and|\.|$)",
        ],
        "soft": [
            r"(?:strong|excellent|demonstrated)\s+(.+?)\s+(?:skills|abilities)(?:,|and|\.|$)",
            r"(?:ability to|capable of|proven)\s+(.+?)(?:,|and|\.|$)",
        ],
        "experience": [
            r"(\d+)\+?\s+years?\s+(?:of\s+)?(?:experience|background|expertise)(?:\s+in)?",
        ]
    }
    
    @staticmethod
    def extract_requirements(job_description: str) -> Dict[str, Any]:
        """
        Parse job description into structured requirements.

        Handles two common JD formats:
        1. Section-based: a section header (e.g. "REQUIRED SKILLS:") followed by
           bullet-point lines — all lines in that section are must-haves.
        2. Inline keywords: any sentence/line that contains words like "required",
           "preferred", etc. is classified individually.

        Args:
            job_description: Full JD text

        Returns:
            Dictionary with must_haves, nice_to_haves, and metadata
        """
        extractor = RequirementExtractor()
        must_haves: List[Dict[str, Any]] = []
        nice_to_haves: List[Dict[str, Any]] = []

        # ── Section-based extraction ──────────────────────────────────────────
        # Detect section headers and classify their child lines.
        MUST_HAVE_SECTION_HEADERS = {
            "required", "must have", "requirements", "mandatory",
            "essential", "qualifications", "minimum qualifications",
            "required skills", "you must have", "what you bring"
        }
        NICE_TO_HAVE_SECTION_HEADERS = {
            "nice to have", "nice-to-have", "preferred", "bonus", "ideal",
            "a plus", "good to have", "additional", "optional skills",
            "preferred skills", "desirable"
        }

        lines = job_description.splitlines()
        current_section: str = "unknown"  # "must" | "nice" | "other" | "unknown"

        for line in lines:
            # Strip a trailing "(Must Have)" / "(Nice to Have)" annotation and any
            # trailing colon. NOTE: str.rstrip() strips a *character set*, not a
            # suffix, so the old `.rstrip('(Must Have)')` silently ate trailing
            # letters like the 'a' in "Java". Use an anchored regex instead.
            stripped = line.strip().rstrip(':').strip()
            stripped = re.sub(
                r'\s*\((?:must[\s-]?have|nice[\s-]?to[\s-]?have)\)\s*$',
                '', stripped, flags=re.IGNORECASE
            ).strip()
            lower = stripped.lower()

            # Detect section header (short line, no leading dash/bullet)
            is_bullet = stripped.startswith(('-', '*', '•', '–'))
            is_header = (
                not is_bullet
                and len(stripped) < 80
                and any(kw in lower for kw in
                        MUST_HAVE_SECTION_HEADERS | NICE_TO_HAVE_SECTION_HEADERS)
            )

            if is_header:
                if any(kw in lower for kw in MUST_HAVE_SECTION_HEADERS):
                    current_section = "must"
                elif any(kw in lower for kw in NICE_TO_HAVE_SECTION_HEADERS):
                    current_section = "nice"
                else:
                    current_section = "other"
                continue  # Don't parse the header line itself as a requirement

            # Reset section on blank lines followed by new non-bullet content
            if not stripped:
                continue

            # Parse bullet points within a known section
            if is_bullet and current_section in ("must", "nice"):
                content = re.sub(r'^[-*•–]\s*', '', stripped)
                importance = "must_have" if current_section == "must" else "nice_to_have"
                req = extractor._parse_requirement(content, importance)
                if req:
                    if current_section == "must":
                        must_haves.append(req)
                    else:
                        nice_to_haves.append(req)
                continue

            # ── Inline keyword extraction (fallback for non-section JDs) ──────
            lower_full = line.lower()
            if any(kw in lower_full for kw in RequirementExtractor.MUST_HAVE_KEYWORDS):
                req = extractor._parse_requirement(stripped, "must_have")
                if req and req not in must_haves:
                    must_haves.append(req)
            elif any(kw in lower_full for kw in RequirementExtractor.NICE_TO_HAVE_KEYWORDS):
                req = extractor._parse_requirement(stripped, "nice_to_have")
                if req and req not in nice_to_haves:
                    nice_to_haves.append(req)

        # ── Fallback: sentence-based split (for paragraph-style JDs) ─────────
        if not must_haves and not nice_to_haves:
            for sentence in job_description.split('.'):
                s_lower = sentence.lower().strip()
                if any(kw in s_lower for kw in RequirementExtractor.MUST_HAVE_KEYWORDS):
                    req = extractor._parse_requirement(sentence.strip(), "must_have")
                    if req:
                        must_haves.append(req)
                elif any(kw in s_lower for kw in RequirementExtractor.NICE_TO_HAVE_KEYWORDS):
                    req = extractor._parse_requirement(sentence.strip(), "nice_to_have")
                    if req:
                        nice_to_haves.append(req)

        # Extract seniority years from the full JD text
        exp_match = re.search(r"(\d+)\+?\s+years?", job_description)
        seniority_years = int(exp_match.group(1)) if exp_match else 0

        return {
            "must_haves": must_haves,
            "nice_to_haves": nice_to_haves,
            "seniority_years": seniority_years,
            "total_requirements": len(must_haves) + len(nice_to_haves),
            "raw_jd": job_description
        }
    
    @staticmethod
    def _parse_requirement(sentence: str, importance: str) -> Dict[str, Any] | None:
        """Parse individual requirement from sentence"""
        sentence = sentence.strip()
        if len(sentence) < 10:
            return None
        
        return {
            "text": sentence,
            "importance": importance,
            "skill_types": RequirementExtractor._detect_skill_types(sentence),
            "keywords": RequirementExtractor._extract_keywords(sentence)
        }
    
    @staticmethod
    def _detect_skill_types(text: str) -> List[str]:
        """Detect what types of skills this requirement involves"""
        types = []
        text_lower = text.lower()
        
        if any(tech in text_lower for tech in [
            "python", "java", "javascript", "sql", "api", "cloud", "aws",
            "react", "django", "kubernetes", "docker", "git", "code"
        ]):
            types.append(SkillType.TECHNICAL.value)
        
        if any(soft in text_lower for soft in [
            "communication", "leadership", "teamwork", "problem solving",
            "analytical", "attention to detail", "collaboration", "time management"
        ]):
            types.append(SkillType.SOFT_SKILL.value)
        
        if any(exp in text_lower for exp in ["years", "experience", "background"]):
            types.append(SkillType.EXPERIENCE.value)
        
        if any(edu in text_lower for edu in [
            "degree", "bachelor", "master", "phd", "certification", "diploma"
        ]):
            types.append(SkillType.EDUCATION.value)
        
        return types if types else ["general"]
    
    @staticmethod
    def _extract_keywords(text: str) -> List[str]:
        """Extract key terms from requirement text"""
        # Remove common words
        stop_words = {
            "the", "a", "an", "and", "or", "is", "are", "in", "of", "with",
            "to", "be", "have", "has", "will", "must", "should", "required"
        }
        
        words = re.findall(r'\b\w+\b', text.lower())
        return [w for w in words if w not in stop_words and len(w) > 2]


class CandidateScorer:
    """
    Score and rank candidates against requirements
    """
    
    @staticmethod
    def score_candidate(
        resume_text: str,
        requirements: Dict[str, Any],
        candidate_id: str,
        candidate_name: str
    ) -> Dict[str, Any]:
        """
        Score a candidate against job requirements
        
        Args:
            resume_text: Full resume text
            requirements: Parsed requirements dict
            candidate_id: Unique candidate identifier
            candidate_name: Candidate's name
        
        Returns:
            Scored candidate dict with match percentages
        """
        scorer = CandidateScorer()
        
        # Score against must-haves (weighted more heavily)
        must_have_matches = []
        for req in requirements.get("must_haves", []):
            match_strength = scorer._calculate_match_strength(resume_text, req)
            must_have_matches.append(match_strength)
        
        # Score against nice-to-haves
        nice_to_have_matches = []
        for req in requirements.get("nice_to_haves", []):
            match_strength = scorer._calculate_match_strength(resume_text, req)
            nice_to_have_matches.append(match_strength)
        
        # Calculate weighted score
        must_have_avg = sum(must_have_matches) / len(must_have_matches) if must_have_matches else 0
        nice_to_have_avg = sum(nice_to_have_matches) / len(nice_to_have_matches) if nice_to_have_matches else 0
        
        # Experience match: compare candidate's years against the JD's seniority.
        experience_match = scorer._score_experience(resume_text, requirements)

        # Blended score: must-haves dominate (60%), then nice-to-haves and
        # seniority (20% each). Seniority is now an explicit factor rather than
        # being parsed from the JD and then ignored.
        overall_score = (
            must_have_avg * 0.6
            + nice_to_have_avg * 0.2
            + experience_match * 0.2
        ) * 100

        # Extract strengths and gaps
        strengths, gaps = scorer._identify_strengths_and_gaps(
            resume_text,
            requirements,
            must_have_matches,
            nice_to_have_matches
        )

        return {
            "candidate_id": candidate_id,
            "name": candidate_name,
            "overall_score": round(overall_score, 1),
            "must_have_match": round(must_have_avg * 100, 1),
            "nice_to_have_match": round(nice_to_have_avg * 100, 1),
            "experience_match": round(experience_match * 100, 1),
            "strengths": strengths,
            "gaps": gaps,
            "match_details": {
                "must_have_matches": must_have_matches,
                "nice_to_have_matches": nice_to_have_matches
            }
        }

    @staticmethod
    def _score_experience(resume_text: str, requirements: Dict[str, Any]) -> float:
        """
        Score the candidate's years of experience against the JD's seniority.
        Returns 0-1. Neutral (0.7) when the JD specifies no seniority so a
        missing requirement neither rewards nor heavily punishes candidates.
        """
        from utils import TextParser

        required_years = requirements.get("seniority_years", 0) or 0
        candidate_years = TextParser.extract_years_of_experience(resume_text)

        if required_years <= 0:
            return 1.0 if candidate_years > 0 else 0.7
        return min(1.0, candidate_years / required_years)
    
    @staticmethod
    def _calculate_match_strength(resume_text: str, requirement: Dict[str, Any]) -> float:
        """
        Calculate how well a resume matches a requirement
        Returns: 0-1 score
        """
        resume_lower = resume_text.lower()
        req_text = requirement.get("text", "").lower()
        keywords = requirement.get("keywords", [])

        # Find keyword matches using word boundaries so "go" no longer matches
        # "governance" and "r" no longer matches every word containing an 'r'.
        def _present(term: str) -> bool:
            return re.search(rf'\b{re.escape(term)}\b', resume_lower) is not None

        matched_keywords = sum(1 for kw in keywords if _present(kw))
        keyword_score = matched_keywords / max(len(keywords), 1) if keywords else 0

        # Find exact or close phrase matches (word-boundary, not substring)
        phrase_score = 0
        if any(_present(phrase) for phrase in req_text.split()[:5]):
            phrase_score = 0.5
        
        # Weight toward keywords (they're more specific)
        return min(1.0, keyword_score * 0.7 + phrase_score * 0.3)
    
    @staticmethod
    def _identify_strengths_and_gaps(
        resume_text: str,
        requirements: Dict[str, Any],
        must_have_scores: List[float],
        nice_to_have_scores: List[float]
    ) -> Tuple[List[str], List[str]]:
        """
        Extract candidate strengths and gaps.

        Thresholds are tuned to the keyword-fraction scoring scale (0-1), where a
        per-requirement score above ~0.6 is a solid match. The old bar of 0.8 was
        almost never cleared, so even top candidates reported no strengths.
        """
        STRONG = 0.6   # solid match
        GAP = 0.34     # clearly unmet

        must_haves = requirements.get("must_haves", [])
        strengths: List[str] = []
        gaps: List[str] = []

        # Solid must-have matches
        for i, score in enumerate(must_have_scores):
            if i < len(must_haves) and score >= STRONG:
                strengths.append(f"Strong match for: {must_haves[i]['text'][:60]}")

        # Fallback: if nothing cleared the bar, surface the best partial match(es)
        # so a leading candidate still shows why they ranked well.
        if not strengths and must_have_scores:
            best = sorted(range(len(must_have_scores)),
                          key=lambda i: must_have_scores[i], reverse=True)
            for i in best[:2]:
                if must_have_scores[i] > 0 and i < len(must_haves):
                    strengths.append(f"Partial match for: {must_haves[i]['text'][:60]}")

        # Clearly unmet must-haves
        for i, score in enumerate(must_have_scores):
            if i < len(must_haves) and score < GAP:
                gaps.append(f"Gap in: {must_haves[i]['text'][:60]}")

        return strengths, gaps


class CandidateComparator:
    """
    Part A: Compare multiple candidates head-to-head
    """
    
    @staticmethod
    def compare_candidates(
        candidate_scores: List[Dict[str, Any]],
        requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate head-to-head comparison matrix
        
        Args:
            candidate_scores: List of scored candidate dicts
            requirements: Job requirements
        
        Returns:
            Comparison analysis
        """
        if not candidate_scores:
            return {"error": "No candidates to compare"}

        # Rank once, up front, so the "top candidate" reflects actual scores
        # rather than assuming the caller passed a pre-sorted list.
        ranked = sorted(candidate_scores, key=lambda x: x["overall_score"], reverse=True)

        # Create comparison matrix. Include the experience column so the ranking
        # is explainable: overall_score blends must-have (60%), nice-to-have (20%)
        # and experience (20%), so a candidate can lead on overall while trailing
        # on the must/nice columns — the experience column shows why.
        comparison_matrix = {
            "candidates": [],
            "overall_scores": [],
            "must_have_scores": [],
            "nice_to_have_scores": [],
            "experience_scores": [],
        }

        for candidate in ranked:
            comparison_matrix["candidates"].append(candidate["name"])
            comparison_matrix["overall_scores"].append(candidate["overall_score"])
            comparison_matrix["must_have_scores"].append(candidate["must_have_match"])
            comparison_matrix["nice_to_have_scores"].append(candidate["nice_to_have_match"])
            comparison_matrix["experience_scores"].append(candidate.get("experience_match", 0))

        # Identify winner and runner-ups
        top_candidate = ranked[0]
        top_score = top_candidate["overall_score"]
        top_name = top_candidate["name"]

        # Recommendation reflects the actual score tier rather than always claiming
        # a "strong" match (50% is not a strong recommendation).
        if top_score >= 85:
            recommendation = f"Strong recommendation for {top_name} ({top_score}% match)"
        elif top_score >= 70:
            recommendation = f"{top_name} is a good fit ({top_score}% match)"
        elif top_score >= 55:
            recommendation = f"{top_name} is a possible fit with some gaps ({top_score}% match)"
        else:
            recommendation = (
                f"{top_name} is the strongest of this set ({top_score}% match), "
                f"but no candidate closely meets the requirements"
            )

        comparison_summary = {
            "comparison_matrix": comparison_matrix,
            "top_candidate": {
                "name": top_name,
                "score": top_score,
                "must_have_match": top_candidate["must_have_match"],
                "nice_to_have_match": top_candidate["nice_to_have_match"],
                "experience_match": top_candidate.get("experience_match", 0),
                "strengths": top_candidate["strengths"],
            },
            "recommendation": recommendation,
        }

        return comparison_summary


class InterviewQuestionGenerator:
    """
    Part A: Generate targeted screening questions for candidates
    """
    
    QUESTION_TEMPLATES = {
        "technical": [
            "Tell us about your most challenging technical project and how you solved it.",
            "Describe your experience with [{skill}]. What projects have you worked on?",
            "Walk us through how you would approach [{task}].",
            "What's your experience with [{technology}] and what did you build with it?"
        ],
        "behavioral": [
            "Tell us about a time you had to learn a new technology quickly. How did you approach it?",
            "Describe a situation where you had to collaborate with team members on a complex project.",
            "Tell us about a time you faced a challenging problem. How did you solve it?",
            "Describe your experience working on teams with different skill levels."
        ],
        "experience": [
            "What attracted you to this role and our company?",
            "Where do you see your career in [{years}] years?",
            "What's your experience with [{requirement}]?",
            "How would you approach the responsibilities outlined for this role?"
        ]
    }
    
    @staticmethod
    def generate_questions(
        candidate_name: str,
        resume_text: str,
        requirements: Dict[str, Any]
    ) -> List[str]:
        """
        Generate targeted interview questions based on candidate and role
        
        Args:
            candidate_name: Candidate's name
            resume_text: Full resume text
            requirements: Job requirements
        
        Returns:
            List of targeted questions
        """
        generator = InterviewQuestionGenerator()
        questions = []
        
        # Add technical questions based on must-haves
        for req in requirements.get("must_haves", [])[:3]:
            skills = generator._extract_skills(req.get("text", ""))
            for skill in skills[:2]:
                q = generator._customize_question(
                    "technical",
                    skill,
                    candidate_name
                )
                questions.append(q)
        
        # Add behavioral questions
        for _ in range(2):
            q = generator._get_random_question("behavioral", candidate_name)
            questions.append(q)
        
        # Add role-specific questions
        for _ in range(1):
            q = generator._get_random_question("experience", candidate_name)
            questions.append(q)
        
        return questions[:5]  # Return top 5 questions
    
    @staticmethod
    def _extract_skills(text: str) -> List[str]:
        """Extract skill names from text"""
        # Simple extraction - would be enhanced in production
        words = text.split()
        return [w for w in words if len(w) > 3][:3]
    
    @staticmethod
    def _customize_question(question_type: str, skill: str, candidate: str) -> str:
        """Customize question template with specific skill"""
        templates = InterviewQuestionGenerator.QUESTION_TEMPLATES.get(question_type, [])
        if templates:
            template = templates[0]
            return template.replace("[{skill}]", skill).replace("[{candidate}]", candidate)
        return "Tell us more about your experience."
    
    @staticmethod
    def _get_random_question(question_type: str, candidate: str) -> str:
        """Get a question template of given type"""
        templates = InterviewQuestionGenerator.QUESTION_TEMPLATES.get(question_type, [])
        return templates[-1] if templates else "Tell us about your experience."


class MatchReportGenerator:
    """
    Part C: Generate detailed explainability reports
    Highlight strengths, gaps, and improvement suggestions
    """
    
    @staticmethod
    def generate_report(
        candidate_score: Dict[str, Any],
        requirements: Dict[str, Any],
        resume_text: str
    ) -> str:
        """
        Generate detailed match report
        
        Args:
            candidate_score: Scored candidate dictionary
            requirements: Job requirements
            resume_text: Full resume text
        
        Returns:
            Formatted report as string
        """
        report = f"""
╔══════════════════════════════════════════════════════════════════════╗
║                    CANDIDATE MATCH REPORT                            ║
╚══════════════════════════════════════════════════════════════════════╝

CANDIDATE: {candidate_score['name']}
OVERALL MATCH SCORE: {candidate_score['overall_score']:.1f}%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 MATCH BREAKDOWN:
   • Must-Have Requirements:  {candidate_score['must_have_match']:.1f}%
   • Nice-to-Have Skills:     {candidate_score['nice_to_have_match']:.1f}%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ STRENGTHS ({len(candidate_score['strengths'])} identified):
"""
        for strength in candidate_score['strengths']:
            report += f"   • {strength}\n"
        
        report += f"""
⚠️  GAPS ({len(candidate_score['gaps'])} identified):
"""
        for gap in candidate_score['gaps']:
            report += f"   • {gap}\n"
        
        report += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 RECOMMENDATION:
"""
        
        score = candidate_score['overall_score']
        if score >= 85:
            recommendation = "🌟 STRONG HIRE - Excellent fit for the role"
        elif score >= 70:
            recommendation = "✓ GOOD CANDIDATE - Meets most requirements, consider for next round"
        elif score >= 55:
            recommendation = "⚠️  POSSIBLE CANDIDATE - Some gaps but worth further evaluation"
        else:
            recommendation = "✗ NOT RECOMMENDED - Too many gaps in critical areas"
        
        report += f"   {recommendation}\n"
        
        report += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 IMPROVEMENT SUGGESTIONS FOR BORDERLINE CANDIDATES:
"""
        if 50 < score < 75:
            report += """   • Prioritize filling identified gaps in must-have skills
   • Consider mentoring/training opportunities
   • Evaluate growth potential and learning capacity
   • Assess cultural fit and team dynamics
"""
        else:
            report += "   • Candidate is either strong or weak - no intermediate suggestions needed\n"
        
        report += """
╚══════════════════════════════════════════════════════════════════════╝
"""
        
        return report


if __name__ == "__main__":
    print("Recruitment Matching Tools loaded successfully")
    print("Available tools:")
    print("  - RequirementExtractor: Parse JD into requirements")
    print("  - CandidateScorer: Score candidates against requirements")
    print("  - CandidateComparator: Compare multiple candidates")
    print("  - InterviewQuestionGenerator: Generate screening questions")
    print("  - MatchReportGenerator: Generate detailed match reports")
