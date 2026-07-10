export default function StatsCards({ stats }) {
  if (!stats) return null;

  const cards = [
    {
      label: 'Total Tickets',
      value: stats.total_tickets,
      sub: 'All time',
      icon: '🎫',
      color: '#3b82f6',
    },
    {
      label: 'Open',
      value: stats.open_tickets,
      sub: `${((stats.open_tickets / stats.total_tickets) * 100).toFixed(1)}% of total`,
      icon: '🔓',
      color: '#f59e0b',
    },
    {
      label: 'Resolved',
      value: stats.resolved_tickets,
      sub: `${((stats.resolved_tickets / stats.total_tickets) * 100).toFixed(1)}% resolution rate`,
      icon: '✅',
      color: '#10b981',
    },
    {
      label: 'Escalated',
      value: stats.escalated_tickets,
      sub: 'Needs attention',
      icon: '⚠️',
      color: '#ef4444',
    },
    {
      label: 'Avg Resolution',
      value: stats.avg_resolution_time_hrs != null ? `${stats.avg_resolution_time_hrs}h` : '—',
      sub: 'Hours to resolve',
      icon: '⏱',
      color: '#8b5cf6',
    },
    {
      label: 'Avg Rating',
      value: stats.avg_customer_rating != null ? `${stats.avg_customer_rating}/5` : '—',
      sub: 'Customer satisfaction',
      icon: '⭐',
      color: '#f59e0b',
    },
    {
      label: 'Avg Response',
      value: stats.avg_response_time_hrs != null ? `${stats.avg_response_time_hrs}h` : '—',
      sub: 'First response time',
      icon: '💬',
      color: '#06b6d4',
    },
  ];

  return (
    <div className="stats-grid">
      {cards.map((c) => (
        <div key={c.label} className="stat-card" style={{ '--accent-color': c.color }}>
          <div className="stat-icon">{c.icon}</div>
          <div className="stat-label">{c.label}</div>
          <div className="stat-value" style={{ color: c.color }}>{c.value}</div>
          <div className="stat-sub">{c.sub}</div>
        </div>
      ))}
    </div>
  );
}
