# State Machine Diagram — Recruitment Matching Agent

## LangGraph Workflow (Mermaid)

```mermaid
stateDiagram-v2
    [*] --> parse_jd : START (JD + Resumes input)

    parse_jd --> extract_requirements : JD text pre-processed
    note right of parse_jd
        State fields populated:
        • job_description
        • resume_texts
        • explanation_log[]
    end note

    extract_requirements --> search_resumes : Requirements structured
    note right of extract_requirements
        Calls: RequirementExtractor
        Updates state:
        • parsed_requirements
          - must_haves[]
          - nice_to_haves[]
          - seniority_years
    end note

    search_resumes --> rank_candidates : Candidates pre-filtered
    note right of search_resumes
        Calls: RAGSearchSimulator
        Updates state:
        • all_candidates[] (ordered by relevance)
    end note

    rank_candidates --> generate_reports : Candidates ranked
    note right of rank_candidates
        Calls: CandidateScorer (per candidate)
        Updates state:
        • shortlist[] (sorted by overall_score)
          Each entry: {name, score, must_have_match,
                       nice_to_have_match, strengths, gaps}
        • needs_re_ranking = false
    end note

    generate_reports --> multi_round_screening : Reports ready
    note right of generate_reports
        Calls: MatchReportGenerator,
               InterviewQuestionGenerator
        Updates state:
        • match_reports{}
        • interview_questions{}
    end note

    multi_round_screening --> human_feedback : Round complete
    note right of multi_round_screening
        current_screening_round drives branching:

        INITIAL → top 10 → initial_screening[]
                          → round = DEEP_ANALYSIS

        DEEP_ANALYSIS → top 5 → deep_analysis_results[]
                               → round = FINAL

        FINAL → top 3 → final_recommendations[]
                       (with hire_verdict per candidate)
    end note

    human_feedback --> rank_candidates : needs_re_ranking = true
    human_feedback --> [*] : needs_re_ranking = false (END)
    note right of human_feedback
        Parses user_feedback for refinement keywords.
        If found → sets needs_re_ranking = true
                 → refined_criteria{} updated
        Otherwise → workflow ends
    end note
```

---

## ASCII Version (for terminals / docs without Mermaid)

```
┌─────────────────────────────────────────────────────────────────────┐
│                     AGENT STATE MACHINE                             │
└─────────────────────────────────────────────────────────────────────┘

  INPUT
  job_description + resume_texts
        │
        ▼
  ┌─────────────┐
  │  parse_jd   │  Pre-process JD text, initialise explanation_log
  └──────┬──────┘
         │
         ▼
  ┌──────────────────────┐
  │ extract_requirements │  RequirementExtractor → must_haves[], nice_to_haves[]
  └──────────┬───────────┘
             │
             ▼
  ┌────────────────┐
  │ search_resumes │  RAGSearchSimulator → pre-filtered all_candidates[]
  └───────┬────────┘
          │
          ▼
  ┌─────────────────┐
  │ rank_candidates │◄─────────────────────────────────────┐
  └────────┬────────┘  CandidateScorer → shortlist[]       │
           │           (re-entered if needs_re_ranking)     │
           ▼                                                │
  ┌─────────────────┐                                       │
  │ generate_reports│  MatchReportGenerator → match_reports{}
  └────────┬────────┘  InterviewQuestionGenerator → questions{}
           │
           ▼
  ┌───────────────────────┐
  │ multi_round_screening │
  │                       │
  │  round=INITIAL        │  → initial_screening[] (top 10)
  │  round=DEEP_ANALYSIS  │  → deep_analysis_results[] (top 5)
  │  round=FINAL          │  → final_recommendations[] (top 3)
  └──────────┬────────────┘      each with hire_verdict
             │
             ▼
  ┌────────────────┐
  │ human_feedback │  Parse user_feedback for refinement keywords
  └───────┬────────┘
          │
    ┌─────┴──────┐
    │            │
    ▼            ▼
needs_re_    not re-ranking
ranking=true   needs_re_ranking=false
    │            │
    │            ▼
    │          ╔═════╗
    └─────────►║ END ║
               ╚═════╝
  (goes back to
   rank_candidates)
```

---

## AgentState Fields Reference

| Field | Type | Set by Node | Purpose |
|-------|------|-------------|---------|
| `job_description` | `str` | INPUT | Raw JD text |
| `resume_texts` | `Dict[str,str]` | INPUT | Candidate ID → resume text |
| `parsed_requirements` | `Dict` | extract_requirements | Structured must/nice requirements |
| `all_candidates` | `List[str]` | search_resumes | Pre-filtered candidate IDs |
| `shortlist` | `List[Dict]` | rank_candidates | Ranked scored candidates |
| `initial_screening` | `List[Dict]` | multi_round_screening | Top 10 from round 1 |
| `deep_analysis_results` | `List[Dict]` | multi_round_screening | Top 5 from round 2 |
| `final_recommendations` | `List[Dict]` | multi_round_screening | Top 3 with hire verdict |
| `conversation_history` | `List[BaseMessage]` | (accumulated) | Full chat history |
| `user_feedback` | `str` | INPUT/human_feedback | Recruiter feedback text |
| `refined_criteria` | `Dict` | human_feedback | Updated scoring weights |
| `current_screening_round` | `str` | multi_round_screening | INITIAL / DEEP / FINAL |
| `needs_re_ranking` | `bool` | human_feedback | Trigger re-rank loop |
| `match_reports` | `Dict[str,str]` | generate_reports | Full report per candidate |
| `interview_questions` | `Dict[str,List]` | generate_reports | Questions per candidate |
| `explanation_log` | `List[str]` | every node | Human-readable trace |

---

## Conditional Edge Logic

```
human_feedback node
       │
       ├── user_feedback contains "adjust" / "change" / "refine" / "prioritize" / ...
       │        │
       │        └── needs_re_ranking = True  →  EDGE: "re_rank"  →  rank_candidates
       │
       └── no trigger words found (or no feedback)
                │
                └── needs_re_ranking = False  →  EDGE: "continue"  →  END
```

---

## Tool Binding (Part A)

The following `@tool`-decorated functions are registered with the LangGraph
`ToolNode` so the LLM agent can call them autonomously or they can be invoked
directly from node functions:

| Tool | Calls | Returns |
|------|-------|---------|
| `extract_requirements(jd)` | `RequirementExtractor.extract_requirements` | requirements dict |
| `search_resumes(query, resumes_json, top_k)` | `RAGSearchSimulator.search_resumes` | ranked candidate list |
| `compare_candidates(ids, req_json, resumes_json)` | `CandidateComparator.compare_candidates` | comparison matrix |
| `generate_interview_questions(id, text, req_json)` | `InterviewQuestionGenerator.generate_questions` | question list |
| `rank_candidates_tool(req_json, resumes_json)` | `CandidateScorer.score_candidate` × N | ranked score list |
| `generate_match_report(candidate_json, req_json, text)` | `MatchReportGenerator.generate_report` | formatted report |
