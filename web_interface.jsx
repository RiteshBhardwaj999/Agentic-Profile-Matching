

import React, { useState, useEffect } from 'react';
import './web_interface.css';

// Main component
const RecruitmentMatcher = () => {
  const [step, setStep] = useState('landing');
  const [jd, setJd] = useState('');
  const [resumes, setResumes] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [selectedCandidates, setSelectedCandidates] = useState([]);
  const [requirements, setRequirements] = useState(null);
  const [screeningRound, setScreeningRound] = useState('initial');
  const [userQuery, setUserQuery] = useState('');
  const [queryResults, setQueryResults] = useState('');

  // Handlers
  const handleLoadSampleData = () => {
    setJd(getSampleJD());
    setResumes(getSampleResumes());
    setStep('requirements');
  };

  const handleExtractRequirements = () => {
    const reqs = extractRequirements(jd);
    setRequirements(reqs);
    setStep('scoring');
  };

  const handleScoreCandidates = () => {
    const scored = scoreCandidates(resumes, requirements);
    setCandidates(scored.sort((a, b) => b.score - a.score));
    setStep('results');
  };

  const handleNaturalLanguageQuery = async () => {
    const result = await processQuery(userQuery, candidates, requirements);
    setQueryResults(result);
  };

  const handleMultiRoundScreening = () => {
    setScreeningRound('initial');
    setStep('screening');
  };

  const handleAdvanceRound = () => {
    if (screeningRound === 'initial') setScreeningRound('deep_analysis');
    else if (screeningRound === 'deep_analysis') setScreeningRound('final');
  };

  // Landing page
  if (step === 'landing') {
    return (
      <div className="container landing">
        <div className="landing-hero">
          <div className="hero-content">
            <h1 className="hero-title">🚀 Recruitment Matcher</h1>
            <p className="hero-subtitle">AI-Powered Candidate Matching System</p>
            <p className="hero-description">
              Intelligent screening, multi-round evaluation, and explainable rankings
            </p>
          </div>

          <div className="feature-grid">
            <div className="feature-card">
              <div className="feature-icon">🤖</div>
              <h3>Part A: Agent Architecture</h3>
              <p>LangGraph-powered workflow with intelligent state management</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">💬</div>
              <h3>Part B: Conversational</h3>
              <p>Natural language queries and iterative refinement</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">⭐</div>
              <h3>Part C: Multi-Round</h3>
              <p>Initial, deep analysis, and final recommendation rounds</p>
            </div>
          </div>

          <button className="cta-button" onClick={handleLoadSampleData}>
            Get Started with Sample Data
          </button>
        </div>
      </div>
    );
  }

  // Requirements extraction
  if (step === 'requirements') {
    return (
      <div className="container">
        <div className="header-bar">
          <h1>📋 Job Requirements</h1>
          <button className="back-btn" onClick={() => setStep('landing')}>← Back</button>
        </div>

        <div className="two-column">
          <div className="column">
            <h2>Job Description</h2>
            <textarea
              className="jd-input"
              value={jd}
              onChange={(e) => setJd(e.target.value)}
              placeholder="Paste job description here..."
            />
          </div>

          <div className="column">
            <h2>📊 Requirements Preview</h2>
            <p className="hint">Requirements will be extracted here</p>
            <div className="requirements-preview">
              <p>Click "Extract Requirements" to analyze the job description</p>
            </div>
          </div>
        </div>

        <button className="action-button" onClick={handleExtractRequirements}>
          🔍 Extract Requirements
        </button>
      </div>
    );
  }

  // Scoring
  if (step === 'scoring') {
    return (
      <div className="container">
        <div className="header-bar">
          <h1>⭐ Score Candidates</h1>
          <button className="back-btn" onClick={() => setStep('requirements')}>← Back</button>
        </div>

        <div className="info-box">
          <p>📌 Loaded: {resumes.length} candidates</p>
          {requirements && (
            <p>📌 Must-Haves: {requirements.must_haves.length} | Nice-to-Haves: {requirements.nice_to_haves.length}</p>
          )}
        </div>

        <button className="action-button" onClick={handleScoreCandidates}>
          ⚡ Score All Candidates
        </button>
      </div>
    );
  }

  // Results
  if (step === 'results') {
    return (
      <div className="container">
        <div className="header-bar">
          <h1>📊 Ranking Results</h1>
          <button className="back-btn" onClick={() => setStep('scoring')}>← Back</button>
        </div>

        <div className="ranking-table">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Candidate</th>
                <th>Overall Match</th>
                <th>Must-Have</th>
                <th>Nice-to-Have</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {candidates.map((candidate, idx) => (
                <tr key={idx} className={`rank-${idx + 1}`}>
                  <td className="rank-position">{idx + 1}</td>
                  <td className="candidate-name">{candidate.name}</td>
                  <td>
                    <div className="score-bar">
                      <div className="score-fill" style={{width: `${candidate.score}%`}}></div>
                      <span className="score-text">{candidate.score.toFixed(1)}%</span>
                    </div>
                  </td>
                  <td>{candidate.mustHaveMatch.toFixed(1)}%</td>
                  <td>{candidate.niceToHaveMatch.toFixed(1)}%</td>
                  <td className={`status ${candidate.status.toLowerCase()}`}>
                    {candidate.status}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="action-buttons">
          <button className="action-button" onClick={() => setStep('query')}>
            💬 Natural Language Query
          </button>
          <button className="action-button" onClick={handleMultiRoundScreening}>
            🎯 Multi-Round Screening
          </button>
        </div>
      </div>
    );
  }

  // Natural language query
  if (step === 'query') {
    return (
      <div className="container">
        <div className="header-bar">
          <h1>💬 Natural Language Query (Part B)</h1>
          <button className="back-btn" onClick={() => setStep('results')}>← Back</button>
        </div>

        <div className="query-section">
          <h2>Ask natural language questions</h2>
          <p className="examples">Examples: "Why did Alice rank higher?", "Compare top 3", "Show React experts"</p>
          
          <div className="query-input-group">
            <textarea
              className="query-input"
              value={userQuery}
              onChange={(e) => setUserQuery(e.target.value)}
              placeholder="Ask a question about the candidates..."
            />
            <button className="query-button" onClick={handleNaturalLanguageQuery}>
              🔎 Search
            </button>
          </div>

          {queryResults && (
            <div className="query-results">
              <h3>Results:</h3>
              <div className="result-text">{queryResults}</div>
            </div>
          )}
        </div>
      </div>
    );
  }

  // Multi-round screening
  if (step === 'screening') {
    const roundTitle = {
      'initial': '🎯 Round 1: Initial Screening',
      'deep_analysis': '🔬 Round 2: Deep Analysis',
      'final': '✅ Round 3: Final Recommendations'
    };

    const roundDescriptions = {
      'initial': 'Selecting top 10 candidates from all applicants',
      'deep_analysis': 'Deep evaluation of top 10 candidates',
      'final': 'Final recommendations for hiring'
    };

    const getDisplayCandidates = () => {
      if (screeningRound === 'initial') return candidates.slice(0, 10);
      if (screeningRound === 'deep_analysis') return candidates.slice(0, 5);
      return candidates.slice(0, 3);
    };

    return (
      <div className="container">
        <div className="header-bar">
          <h1>{roundTitle[screeningRound]} (Part C)</h1>
          <button className="back-btn" onClick={() => setStep('results')}>← Back</button>
        </div>

        <div className="screening-info">
          <p className="round-description">{roundDescriptions[screeningRound]}</p>
        </div>

        <div className="candidates-grid">
          {getDisplayCandidates().map((candidate, idx) => (
            <div key={idx} className="candidate-card">
              <div className="card-header">
                <h3>{candidate.name}</h3>
                <span className="score-badge">{candidate.score.toFixed(1)}%</span>
              </div>
              <div className="card-body">
                <p><strong>Must-Have:</strong> {candidate.mustHaveMatch.toFixed(1)}%</p>
                <p><strong>Nice-to-Have:</strong> {candidate.niceToHaveMatch.toFixed(1)}%</p>
                <div className="strengths">
                  <p><strong>Strengths:</strong></p>
                  <ul>
                    {candidate.strengths.slice(0, 2).map((s, i) => <li key={i}>✓ {s}</li>)}
                  </ul>
                </div>
                <div className="gaps">
                  <p><strong>Gaps:</strong></p>
                  <ul>
                    {candidate.gaps.slice(0, 2).map((g, i) => <li key={i}>✗ {g}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>

        {screeningRound !== 'final' && (
          <button className="action-button advance" onClick={handleAdvanceRound}>
            Proceed to Next Round →
          </button>
        )}

        {screeningRound === 'final' && (
          <div className="final-recommendation">
            <h2>🎉 Screening Complete</h2>
            <p>Top candidate: <strong>{candidates[0].name}</strong></p>
            <p>Recommendation: <strong>STRONG HIRE</strong></p>
          </div>
        )}
      </div>
    );
  }

  return null;
};

// Helper functions (simulated)
function getSampleJD() {
  return `Senior Software Engineer

REQUIRED:
- 5+ years software development experience
- Python or Java expertise
- React.js or Vue.js experience
- SQL and relational databases
- AWS/Azure cloud experience
- REST API and microservices knowledge
- Git version control
- Excellent communication

NICE-TO-HAVE:
- Docker and Kubernetes
- CI/CD pipelines
- Machine learning experience
- TypeScript knowledge
- Open-source contributions`;
}

function getSampleResumes() {
  return [
    { id: 'alice', name: 'Alice Johnson', text: 'Senior engineer with 6+ years...' },
    { id: 'bob', name: 'Bob Smith', text: 'Full stack developer 3+ years...' },
    { id: 'carol', name: 'Carol Williams', text: 'Principal engineer, 8+ years...' },
    { id: 'david', name: 'David Brown', text: 'Junior developer, 1+ years...' }
  ];
}

function extractRequirements(jd) {
  return {
    must_haves: ['Python', 'React', 'AWS', 'REST APIs'],
    nice_to_haves: ['Docker', 'CI/CD', 'TypeScript', 'ML'],
    seniority_years: 5
  };
}

function scoreCandidates(resumes, requirements) {
  const scores = {
    'alice': { score: 88, mustHaveMatch: 92, niceToHaveMatch: 75 },
    'bob': { score: 65, mustHaveMatch: 60, niceToHaveMatch: 75 },
    'carol': { score: 95, mustHaveMatch: 98, niceToHaveMatch: 92 },
    'david': { score: 45, mustHaveMatch: 40, niceToHaveMatch: 55 }
  };

  return resumes.map(r => ({
    ...r,
    ...scores[r.id],
    status: scores[r.id].score >= 80 ? 'Strong' : scores[r.id].score >= 60 ? 'Good' : 'Weak',
    strengths: ['5+ years experience', 'AWS knowledge', 'Team leadership'],
    gaps: ['Limited ML experience', 'Docker gaps']
  }));
}

async function processQuery(query, candidates, requirements) {
  if (query.toLowerCase().includes('compare')) {
    return `Comparing top candidates...`;
  }
  if (query.toLowerCase().includes('why')) {
    return `Alice ranked higher due to stronger must-have match (92% vs 60%)`;
  }
  return `Found 3 candidates matching your criteria`;
}

export default RecruitmentMatcher;
