"""
Utility functions for Recruitment Matching System
File handling, parsing, and data processing
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple, Any


class FileSystemTools:
    """
    Part A: File system tools for reading resumes and JDs
    Adapted from Milestone 1
    """
    
    @staticmethod
    def list_files(directory: str, pattern: str = "*") -> List[str]:
        """
        List files in a directory matching pattern
        
        Args:
            directory: Path to directory
            pattern: File pattern (e.g., "*.pdf", "*.txt")
        
        Returns:
            List of file paths
        """
        try:
            path = Path(directory)
            if not path.exists():
                return []
            
            matching_files = []
            for file in path.glob(pattern):
                if file.is_file():
                    matching_files.append(str(file))
            
            return sorted(matching_files)
        except Exception as e:
            print(f"Error listing files: {e}")
            return []
    
    @staticmethod
    def read_file(file_path: str) -> str:
        """
        Read file content as text
        
        Args:
            file_path: Path to file
        
        Returns:
            File content as string
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, 'r', encoding='latin-1') as f:
                return f.read()
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return ""
    
    @staticmethod
    def write_file(file_path: str, content: str) -> bool:
        """
        Write content to a file
        
        Args:
            file_path: Path to file
            content: Content to write
        
        Returns:
            Success status
        """
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except Exception as e:
            print(f"Error writing file {file_path}: {e}")
            return False
    
    @staticmethod
    def get_file_type(file_path: str) -> str:
        """Determine a file type from extension"""
        _, ext = os.path.splitext(file_path)
        return ext.lower().lstrip('.')
    
    @staticmethod
    def extract_resume_text(file_path: str) -> str:
        """
        Extract text from resume (supports .txt, .pdf, .docx)
        
        Args:
            file_path: Path to a resume file
        
        Returns:
            Extracted text
        """
        file_type = FileSystemTools.get_file_type(file_path)
        
        if file_type == "txt":
            return FileSystemTools.read_file(file_path)
        elif file_type == "pdf":
            return FileSystemTools._extract_pdf_text(file_path)
        elif file_type in ["docx", "doc"]:
            return FileSystemTools._extract_docx_text(file_path)
        else:
            return FileSystemTools.read_file(file_path)
    
    @staticmethod
    def _extract_pdf_text(file_path: str) -> str:
        """Extract text from PDF"""
        try:
            import PyPDF2
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
                return text
        except ImportError:
            print("PyPDF2 not installed. Returning empty text.")
            return ""
        except Exception as e:
            print(f"Error extracting PDF: {e}")
            return ""
    
    @staticmethod
    def _extract_docx_text(file_path: str) -> str:
        """Extract text from DOCX"""
        try:
            from docx import Document
            doc = Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        except ImportError:
            print("python-docx not installed. Returning empty text.")
            return ""
        except Exception as e:
            print(f"Error extracting DOCX: {e}")
            return ""


class TextParser:
    """
    Parse and clean text from resumes and job descriptions
    """
    
    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize text for processing"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep meaningful punctuation
        text = re.sub(r'[^\w\s.,\-:()]', '', text)
        return text.strip()
    
    @staticmethod
    def extract_skills(text: str) -> List[str]:
        """
        Extract technical and soft skills from text
        
        Args:
            text: Resume or JD text
        
        Returns:
            List of identified skills
        """
        # Common technical skills
        technical_skills = {
            "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go",
            "rust", "kotlin", "swift", "php", "scala", "r", "matlab", "perl",
            "sql", "mysql", "postgresql", "mongodb", "cassandra", "redis",
            "react", "angular", "vue", "django", "flask", "fastapi", "spring",
            "kubernetes", "docker", "terraform", "aws", "azure", "gcp",
            "git", "jenkins", "ci/cd", "agile", "scrum", "jira",
            "html", "css", "xml", "json", "rest", "graphql",
            "machine learning", "deep learning", "nlp", "data science",
            "tableau", "power bi", "excel", "vba"
        }
        
        # Common soft skills
        soft_skills = {
            "communication", "leadership", "teamwork", "problem solving",
            "critical thinking", "analytical", "creative", "adaptable",
            "time management", "attention to detail", "collaboration",
            "negotiation", "conflict resolution", "mentoring", "coaching"
        }
        
        text_lower = text.lower()
        found_skills = []
        
        for skill in technical_skills | soft_skills:
            if re.search(rf'\b{re.escape(skill)}\b', text_lower):
                found_skills.append(skill.title())
        
        return list(set(found_skills))  # Remove duplicates
    
    @staticmethod
    def extract_years_of_experience(text: str) -> int:
        """Extract total years of experience"""
        matches = re.findall(r'(\d+)\+?\s*years?(?:\s+of\s+experience)?', text.lower())
        if matches:
            return max(int(m) for m in matches)
        return 0
    
    @staticmethod
    def extract_education(text: str) -> List[str]:
        """Extract education qualifications"""
        education = []
        
        degrees = {
            "bachelor": r"bachelor'?s?|bs|b\.s\.|ba|b\.a\.|beng",
            "master": r"master'?s?|ms|m\.s\.|ma|m\.a\.|men",
            "phd": r"phd|ph\.d\.|doctorate|dr\.",
            "diploma": r"diploma|associate",
            "bootcamp": r"bootcamp|coding bootcamp"
        }
        
        text_lower = text.lower()
        for degree_type, pattern in degrees.items():
            if re.search(pattern, text_lower):
                education.append(degree_type.title())
        
        return education
    
    @staticmethod
    def extract_work_history(text: str) -> List[Dict[str, str]]:
        """Extract work history entries"""
        # Pattern: Company Name, Job Title, dates
        pattern = r'([A-Z][A-Za-z\s&,\.]+)\s+(?:\||·|-)\s+([A-Z][A-Za-z\s,\.]+)\s+\(([0-9]{4}[-–][0-9]{4}|[0-9]{4})\)'
        
        matches = re.findall(pattern, text)
        return [
            {
                "company": m[0].strip(),
                "title": m[1].strip(),
                "period": m[2].strip()
            }
            for m in matches
        ]


class RAGSearchSimulator:
    """
    Simulates RAG search functionality from Milestone 2
    In production, would connect to the actual vector DB or RAG system
    """
    
    @staticmethod
    def search_resumes(
        query: str,
        resumes: Dict[str, str],
        top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """
        Search resumes for matches to query
        Returns: List of (candidate_id, relevance_score)
        
        Args:
            query: Search query (e.g., "React 3+ years")
            resumes: Dict of candidate_id -> resume_text
            top_k: Number of results to return
        
        Returns:
            List of (candidate_id, similarity_score) tuples
        """
        query_terms = set(query.lower().split())
        results = []
        
        for candidate_id, resume_text in resumes.items():
            resume_lower = resume_text.lower()
            
            # Simple TF-IDF-like scoring
            matching_terms = sum(1 for term in query_terms 
                               if term in resume_lower)
            
            # Bonus for phrase matches
            if any(phrase in resume_lower 
                   for phrase in [query.lower()]):
                matching_terms += 2
            
            if matching_terms > 0:
                score = matching_terms / len(query_terms)
                results.append((candidate_id, score))
        
        # Sort by score and return top_k
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
    
    @staticmethod
    def semantic_similarity(text1: str, text2: str) -> float:
        """
        Calculate semantic similarity between two texts
        Range: 0-1
        
        In production, would use actual embeddings
        """
        # Simple word overlap similarity
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return intersection / union if union > 0 else 0.0


class DataProcessor:
    """
    Process and transform data for the matching agent
    """
    
    @staticmethod
    def load_resume_batch(resume_directory: str) -> Dict[str, str]:
        """
        Load all resumes from a directory
        
        Args:
            resume_directory: Path to the directory containing resume files
        
        Returns:
            Dictionary of candidate_id -> resume_text
        """
        resumes = {}
        
        for file_path in FileSystemTools.list_files(resume_directory):
            try:
                candidate_id = Path(file_path).stem  # Use filename without extension
                text = FileSystemTools.extract_resume_text(file_path)
                if text:
                    resumes[candidate_id] = text
            except Exception as e:
                print(f"Error processing resume {file_path}: {e}")
        
        return resumes
    
    @staticmethod
    def load_job_description(jd_file: str) -> str:
        """
        Load a job description from a file
        
        Args:
            jd_file: Path to a job description file
        
        Returns:
            Job description text
        """
        return FileSystemTools.read_file(jd_file)
    
    @staticmethod
    def export_results(
        results: Dict[str, Any],
        output_file: str,
        format: str = "json"
    ) -> bool:
        """
        Export matching results to a file
        
        Args:
            results: Results dictionary
            output_file: Path to output file
            format: Output format (json, txt, csv)
        
        Returns:
            Success status
        """
        try:
            if format == "json":
                content = json.dumps(results, indent=2, default=str)
            elif format == "txt":
                content = DataProcessor._format_as_text(results)
            else:
                content = json.dumps(results, indent=2, default=str)
            
            return FileSystemTools.write_file(output_file, content)
        except Exception as e:
            print(f"Error exporting results: {e}")
            return False
    
    @staticmethod
    def _format_as_text(results: Dict[str, Any]) -> str:
        """Format results as plain text"""
        text = "RECRUITMENT MATCHING RESULTS\n"
        text += "=" * 50 + "\n\n"
        
        for key, value in results.items():
            text += f"{key}:\n"
            if isinstance(value, list):
                for item in value:
                    text += f"  - {item}\n"
            else:
                text += f"  {value}\n"
            text += "\n"
        
        return text
    
    @staticmethod
    def create_candidate_profile(candidate_id: str, resume_text: str) -> Dict[str, Any]:
        """
        Create structured profile from resume
        
        Args:
            candidate_id: Candidate identifier
            resume_text: Full resume text
        
        Returns:
            Structured candidate profile
        """
        return {
            "candidate_id": candidate_id,
            "resume_text": resume_text,
            "skills": TextParser.extract_skills(resume_text),
            "years_experience": TextParser.extract_years_of_experience(resume_text),
            "education": TextParser.extract_education(resume_text),
            "work_history": TextParser.extract_work_history(resume_text),
            "text_normalized": TextParser.normalize_text(resume_text)
        }


class ComparisonFormatter:
    """
    Format comparisons and reports for display
    """
    
    @staticmethod
    def format_comparison_table(candidates: List[Dict[str, Any]]) -> str:
        """Format candidates as a comparison table"""
        table = "CANDIDATE COMPARISON\n"
        table += "=" * 100 + "\n"
        table += (f"{'Name':<20} | {'Match %':<10} | {'Must-Have':<12} | "
                  f"{'Nice-to-Have':<12} | {'Experience':<10}\n")
        table += "-" * 100 + "\n"

        for candidate in sorted(candidates, key=lambda x: x.get("overall_score", 0), reverse=True):
            name = candidate.get("name", "Unknown")[:20]
            score = candidate.get("overall_score", 0)
            must = candidate.get("must_have_match", 0)
            nice = candidate.get("nice_to_have_match", 0)
            exp = candidate.get("experience_match", 0)

            table += (f"{name:<20} | {score:>8.1f}% | {must:>10.1f}% | "
                      f"{nice:>10.1f}% | {exp:>8.1f}%\n")

        return table
    
    @staticmethod
    def format_ranking_explanation(
        candidate1: Dict[str, Any],
        candidate2: Dict[str, Any]
    ) -> str:
        """Explain why one candidate ranked higher"""
        name1 = candidate1.get("name", "Candidate 1")
        name2 = candidate2.get("name", "Candidate 2")
        score1 = candidate1.get("overall_score", 0)
        score2 = candidate2.get("overall_score", 0)
        
        explanation = f"""
RANKING EXPLANATION: Why {name1} ranked higher than {name2}

Score Comparison:
  {name1}: {score1:.1f}%
  {name2}: {score2:.1f}%
  Difference: {abs(score1 - score2):.1f}%

Key Differences:
  Must-Have Match:
    {name1}: {candidate1.get('must_have_match', 0):.1f}%
    {name2}: {candidate2.get('must_have_match', 0):.1f}%
  
  Nice-to-Have Match:
    {name1}: {candidate1.get('nice_to_have_match', 0):.1f}%
    {name2}: {candidate2.get('nice_to_have_match', 0):.1f}%

  Experience Match:
    {name1}: {candidate1.get('experience_match', 0):.1f}%
    {name2}: {candidate2.get('experience_match', 0):.1f}%

Strengths of {name1}:
"""
        for strength in candidate1.get("strengths", [])[:3]:
            explanation += f"  • {strength}\n"
        
        explanation += f"\nGaps for {name2}:\n"
        for gap in candidate2.get("gaps", [])[:3]:
            explanation += f"  • {gap}\n"
        
        return explanation


if __name__ == "__main__":
    print("Utility modules loaded successfully")
    print("Available utilities:")
    print("  - FileSystemTools: Read/write files, extract resume text")
    print("  - TextParser: Parse skills, experience, education")
    print("  - RAGSearchSimulator: Search resumes")
    print("  - DataProcessor: Batch load and export data")
    print("  - ComparisonFormatter: Format comparison tables")
