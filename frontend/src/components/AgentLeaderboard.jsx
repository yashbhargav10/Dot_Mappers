function Stars({ rating }) {
  if (rating == null) return <span style={{ color: 'var(--text-muted)', fontSize: 12 }}>—</span>;
  return (
    <div className="leaderboard-stars">
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={`star ${i <= Math.round(rating) ? '' : 'empty'}`}>★</span>
      ))}
    </div>
  );
}

const RANK_CLASS = ['gold', 'silver', 'bronze'];

export default function AgentLeaderboard({ agents }) {
  if (!agents?.length) return <div className="empty-state"><div className="empty-state-icon">🏆</div>No agent data</div>;

  return (
    <div className="leaderboard">
      {agents.slice(0, 10).map((agent, i) => (
        <div key={agent.agent_id} className="leaderboard-item">
          <div className={`leaderboard-rank ${RANK_CLASS[i] || ''}`}>
            {i < 3 ? ['🥇', '🥈', '🥉'][i] : `#${i + 1}`}
          </div>
          <div className="leaderboard-agent">{agent.agent_id}</div>
          <Stars rating={agent.avg_customer_rating} />
          <div className="leaderboard-stats">
            <div>{agent.tickets_resolved}/{agent.tickets_handled} resolved</div>
            <div style={{ marginTop: 4 }}>
              <div className="progress-bar-wrap" style={{ width: 80 }}>
                <div
                  className="progress-bar-fill"
                  style={{
                    width: `${agent.resolution_rate}%`,
                    background: agent.resolution_rate > 80
                      ? 'linear-gradient(90deg, #10b981, #06b6d4)'
                      : agent.resolution_rate > 60
                        ? 'linear-gradient(90deg, #3b82f6, #8b5cf6)'
                        : 'linear-gradient(90deg, #f59e0b, #ef4444)',
                  }}
                />
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
