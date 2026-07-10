import { useState, useEffect } from 'react';
import './index.css';
import { api } from './api';

import NLQueryPanel from './components/NLQueryPanel';
import StatsCards from './components/StatsCards';
import AgentLeaderboard from './components/AgentLeaderboard';
import AnomalyPanel from './components/AnomalyPanel';
import TicketsTable from './components/TicketsTable';
import {
  TicketsOverTimeChart,
  StatusPieChart,
  CategoryBarChart,
  PriorityBarChart,
} from './components/Charts';

const TABS = [
  { id: 'dashboard', label: 'Dashboard', icon: '📊' },
  { id: 'query', label: 'AI Query', icon: '🤖' },
  { id: 'anomalies', label: 'Anomalies', icon: '🚨' },
  { id: 'tickets', label: 'Tickets', icon: '🎫' },
];

function Topbar({ tab, setTab, health }) {
  return (
    <header className="topbar">
      <div className="topbar-brand">
        <div className="topbar-logo">⚡</div>
        <div>
          <div className="topbar-title">TicketIQ</div>
          <div className="topbar-subtitle">AI Support Analytics</div>
        </div>
      </div>
      <nav className="topbar-nav">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`nav-btn ${tab === t.id ? 'active' : ''}`}
            onClick={() => setTab(t.id)}
            id={`nav-${t.id}`}
          >
            <span>{t.icon}</span> {t.label}
          </button>
        ))}
      </nav>
      <div className="topbar-status">
        <div className={`status-dot ${health?.status === 'ok' ? '' : 'offline'}`} />
        {health ? (
          <>
            <span>{health.total_records} records</span>
            <span style={{ color: 'var(--border-bright)' }}>|</span>
            <span style={{ color: health.groq_configured ? 'var(--accent-green)' : 'var(--accent-amber)' }}>
              {health.groq_configured ? '🟢 LLM Active' : '🟡 LLM Offline'}
            </span>
          </>
        ) : (
          <span>Connecting…</span>
        )}
      </div>
    </header>
  );
}

function DashboardPage({ stats, health }) {
  return (
    <div className="fade-in">
      <div className="page-header">
        <h1>Overview Dashboard</h1>
        <p>Real-time analytics across all 500 support tickets</p>
      </div>

      <StatsCards stats={stats} />

      <NLQueryPanel />

      <div className="dashboard-grid" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <div className="card-title"><span>📈</span> Tickets Over Time</div>
          </div>
          <TicketsOverTimeChart data={stats?.tickets_over_time} />
        </div>
        <div className="card">
          <div className="card-header">
            <div className="card-title"><span>🥧</span> Status Distribution</div>
          </div>
          <StatusPieChart data={stats?.by_status} />
        </div>
      </div>

      <div className="dashboard-grid">
        <div className="card">
          <div className="card-header">
            <div className="card-title"><span>📁</span> By Category</div>
          </div>
          <CategoryBarChart data={stats?.by_category} />
        </div>
        <div className="card">
          <div className="card-header">
            <div className="card-title"><span>⚡</span> By Priority</div>
          </div>
          <PriorityBarChart data={stats?.by_priority} />
        </div>
      </div>
    </div>
  );
}

function LeaderboardPage({ stats }) {
  return (
    <div className="fade-in">
      <div className="page-header">
        <h1>Agent Leaderboard</h1>
        <p>Ranked by average customer satisfaction rating</p>
      </div>
      <div className="card">
        <AgentLeaderboard agents={stats?.agent_leaderboard} />
      </div>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState('dashboard');
  const [stats, setStats] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.health().then(setHealth).catch(console.error);
    api.stats().then(setStats).catch(console.error);
  }, []);

  const renderPage = () => {
    switch (tab) {
      case 'dashboard': return <DashboardPage stats={stats} health={health} />;
      case 'query':     return (
        <div className="fade-in">
          <div className="page-header">
            <h1>AI-Powered Query</h1>
            <p>Ask any question about the ticket data in plain English</p>
          </div>
          <NLQueryPanel />
          <div className="card" style={{ marginTop: 20 }}>
            <div className="card-header">
              <div className="card-title"><span>🏆</span> Agent Leaderboard</div>
            </div>
            <AgentLeaderboard agents={stats?.agent_leaderboard} />
          </div>
        </div>
      );
      case 'anomalies': return (
        <div className="fade-in">
          <div className="page-header">
            <h1>Anomaly Detection</h1>
            <p>Automated flagging of abnormal patterns using rule-based and IQR statistical methods</p>
          </div>
          <AnomalyPanel />
        </div>
      );
      case 'tickets':   return (
        <div className="fade-in">
          <div className="page-header">
            <h1>Ticket Explorer</h1>
            <p>Browse, filter, and export the full support ticket dataset</p>
          </div>
          <TicketsTable />
        </div>
      );
      default: return null;
    }
  };

  return (
    <div className="app">
      <Topbar tab={tab} setTab={setTab} health={health} />
      <main className="main-content">
        {renderPage()}
      </main>
      <footer style={{
        textAlign: 'center',
        padding: '16px',
        borderTop: '1px solid var(--border)',
        fontSize: 12,
        color: 'var(--text-muted)',
      }}>
        TicketIQ — AI Engineer Assessment · DOTMappers IT Pvt. Ltd.
      </footer>
    </div>
  );
}
