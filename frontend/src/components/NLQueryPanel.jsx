import { useState, useEffect, useRef } from 'react';
import { api } from '../api';

const SUGGESTIONS = [
  'How many tickets are currently open?',
  'Which agent resolved the most tickets?',
  'What is the average customer rating for Technical tickets?',
  'Show me all Critical tickets not resolved within 12 hours.',
  'Which agent has the lowest average customer rating?',
  'How many escalated tickets are older than 48 hours?',
  'What is the most common ticket category?',
  'How many tickets were created in January 2024?',
];

export default function NLQueryPanel() {
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState([]);
  const [showSQL, setShowSQL] = useState(false);
  const inputRef = useRef(null);

  const handleQuery = async (q) => {
    const text = (q || question).trim();
    if (!text) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await api.query(text);
      setResult(data);
      setHistory((h) => [text, ...h.filter((x) => x !== text)].slice(0, 8));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleQuery();
    }
  };

  const handleSuggestion = (s) => {
    setQuestion(s);
    handleQuery(s);
    inputRef.current?.focus();
  };

  return (
    <div className="query-box fade-in">
      <div className="query-box-title">
        <span style={{ fontSize: 20 }}>🤖</span>
        Ask Anything
      </div>
      <div className="query-box-sub">
        Use natural language to query the support ticket data. The AI will generate SQL and return a human-readable answer.
      </div>

      {/* Suggestions */}
      <div className="suggestion-chips">
        {SUGGESTIONS.map((s) => (
          <button key={s} className="chip" onClick={() => handleSuggestion(s)}>
            {s}
          </button>
        ))}
      </div>

      {/* Input */}
      <div className="query-input-row">
        <input
          ref={inputRef}
          className="query-input"
          placeholder='e.g. "How many critical tickets are unresolved?"'
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
          id="nl-query-input"
        />
        <button
          className="btn btn-primary"
          onClick={() => handleQuery()}
          disabled={loading || !question.trim()}
          id="nl-query-submit"
        >
          {loading ? <span className="spinner" /> : '⚡ Ask'}
        </button>
      </div>

      {/* Loading state */}
      {loading && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 0', color: 'var(--text-secondary)', fontSize: 13 }}>
          <div className="thinking-dots">
            <span /><span /><span />
          </div>
          Generating SQL and synthesizing answer…
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="error-box">
          ⚠️ {error}
        </div>
      )}

      {/* Result */}
      {result && !loading && (
        <div className="query-result">
          <div className="query-result-answer">{result.answer}</div>
          <div className="query-result-meta">
            {result.rows_returned != null && (
              <span>📊 {result.rows_returned} row{result.rows_returned !== 1 ? 's' : ''} returned</span>
            )}
            <span>⏱ {result.execution_time_ms.toFixed(0)} ms</span>
            {result.sql_used && (
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setShowSQL(!showSQL)}
                style={{ marginLeft: 'auto' }}
              >
                {showSQL ? 'Hide SQL' : 'Show SQL'}
              </button>
            )}
          </div>
          {showSQL && result.sql_used && (
            <div className="query-sql-block">{result.sql_used}</div>
          )}
        </div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="query-history">
          <div className="history-label">Recent Queries</div>
          {history.map((h, i) => (
            <div key={i} className="history-item" onClick={() => { setQuestion(h); handleQuery(h); }}>
              <span style={{ color: 'var(--text-muted)', fontSize: 11 }}>↑</span>
              {h}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
