import { useState, useEffect } from 'react';
import { api } from '../api';

const TYPE_LABELS = {
  UNRESOLVED_CRITICAL: { label: 'Unresolved Critical', color: '#ef4444' },
  UNRESOLVED_HIGH_PRIORITY: { label: 'Unresolved High', color: '#f59e0b' },
  SLOW_RESOLUTION: { label: 'Slow Resolution', color: '#8b5cf6' },
  SLOW_RESPONSE: { label: 'Slow Response', color: '#06b6d4' },
  LOW_RATING_HIGH_PRIORITY: { label: 'Low Rating', color: '#f59e0b' },
  STALE_ESCALATED: { label: 'Stale Escalated', color: '#ef4444' },
};

function SeverityBadge({ score }) {
  let cls = 'severity-medium';
  if (score >= 8) cls = 'severity-critical';
  else if (score >= 5) cls = 'severity-high';
  return <div className={`anomaly-severity ${cls}`}>{score.toFixed(1)}</div>;
}

function SummaryBox({ summary, total }) {
  if (!summary) return null;
  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(3, 1fr)',
      gap: 12,
      marginBottom: 20,
    }}>
      {[
        { label: 'Critical Severity (≥8)', value: summary.critical_severity, color: '#ef4444' },
        { label: 'High Severity (5–7)', value: summary.high_severity, color: '#f59e0b' },
        { label: 'Medium Severity (<5)', value: summary.medium_severity, color: '#3b82f6' },
      ].map((s) => (
        <div key={s.label} style={{
          background: 'var(--bg-surface)',
          border: '1px solid var(--border)',
          borderRadius: 'var(--radius-md)',
          padding: '12px 16px',
          borderTop: `2px solid ${s.color}`,
        }}>
          <div style={{ fontSize: 24, fontWeight: 700, color: s.color }}>{s.value}</div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>{s.label}</div>
        </div>
      ))}
    </div>
  );
}

export default function AnomalyPanel() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [minSeverity, setMinSeverity] = useState(0);
  const [typeFilter, setTypeFilter] = useState('');

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = {};
      if (minSeverity > 0) params.min_severity = minSeverity;
      if (typeFilter) params.anomaly_type = typeFilter;
      const result = await api.anomalies(params);
      setData(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [minSeverity, typeFilter]);

  return (
    <div className="card fade-in">
      <div className="card-header">
        <div className="card-title">
          <span>🚨</span> Anomaly Detection
        </div>
        <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
          {data ? `${data.total_anomalies} anomalies detected` : '…'}
        </span>
      </div>

      {/* Filters */}
      <div className="filters-row" style={{ marginBottom: 16 }}>
        <select
          className="filter-select"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
        >
          <option value="">All Types</option>
          {Object.entries(TYPE_LABELS).map(([k, v]) => (
            <option key={k} value={k}>{v.label}</option>
          ))}
        </select>
        <select
          className="filter-select"
          value={minSeverity}
          onChange={(e) => setMinSeverity(Number(e.target.value))}
        >
          <option value={0}>All Severity</option>
          <option value={5}>≥ 5 (High+)</option>
          <option value={8}>≥ 8 (Critical)</option>
        </select>
      </div>

      {data?.summary && <SummaryBox summary={data.summary} total={data.total_anomalies} />}

      {error && <div className="error-box">⚠️ {error}</div>}

      {loading ? (
        <div className="empty-state">
          <div className="spinner" style={{ width: 28, height: 28, margin: '0 auto 10px' }} />
          Running anomaly detection…
        </div>
      ) : (
        <div className="anomaly-list">
          {data?.anomalies?.length ? data.anomalies.map((a, i) => {
            const typeInfo = TYPE_LABELS[a.anomaly_type] || { label: a.anomaly_type, color: '#94a3b8' };
            return (
              <div key={`${a.ticket_id}-${i}`} className="anomaly-item">
                <SeverityBadge score={a.severity_score} />
                <div className="anomaly-content">
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                    <span className="anomaly-ticket-id">{a.ticket_id}</span>
                    <span className="type-tag">{typeInfo.label}</span>
                  </div>
                  <div className="anomaly-reason">{a.anomaly_reason}</div>
                  <div className="anomaly-meta">
                    <span>📁 {a.category}</span>
                    <span style={{ color: typeInfo.color }}>⚡ {a.priority}</span>
                    <span>👤 {a.agent_id}</span>
                    {a.customer_rating != null && (
                      <span>⭐ {a.customer_rating}/5</span>
                    )}
                    <span style={{ color: 'var(--text-muted)', fontSize: 10, marginLeft: 'auto' }}>
                      Created: {a.created_at?.slice(0, 10)}
                    </span>
                  </div>
                </div>
              </div>
            );
          }) : (
            <div className="empty-state">
              <div className="empty-state-icon">✅</div>
              No anomalies matching the current filters.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
