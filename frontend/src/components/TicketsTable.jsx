import { useState, useEffect, useCallback } from 'react';
import { api } from '../api';

const PRIORITY_ORDER = { Critical: 0, High: 1, Medium: 2, Low: 3 };

function Badge({ value, type }) {
  if (!value) return null;
  const cls = `badge badge-${value.toLowerCase()}`;
  return <span className={cls}>{value}</span>;
}

function exportCSV(tickets) {
  const headers = ['ticket_id', 'created_at', 'category', 'priority', 'status',
    'response_time_hrs', 'resolution_time_hrs', 'agent_id', 'customer_rating', 'issue_summary'];
  const rows = tickets.map((t) =>
    headers.map((h) => (t[h] != null ? `"${String(t[h]).replace(/"/g, '""')}"` : '')).join(',')
  );
  const csv = [headers.join(','), ...rows].join('\n');
  const blob = new Blob([csv], { type: 'text/csv' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'tickets_export.csv';
  a.click();
  URL.revokeObjectURL(url);
}

export default function TicketsTable() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ status: '', priority: '', category: '', search: '' });
  const [sortCol, setSortCol] = useState(null);
  const PAGE_SIZE = 20;

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const result = await api.tickets({ page, page_size: PAGE_SIZE, ...filters });
      setData(result);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => { load(); }, [load]);

  const updateFilter = (key, val) => {
    setPage(1);
    setFilters((f) => ({ ...f, [key]: val }));
  };

  const totalPages = data ? Math.ceil(data.total / PAGE_SIZE) : 1;

  return (
    <div className="card fade-in">
      <div className="card-header">
        <div className="card-title">
          <span>🎫</span> Ticket Explorer
        </div>
        <button
          className="btn btn-ghost btn-sm"
          onClick={() => data?.tickets && exportCSV(data.tickets)}
          title="Export current page to CSV"
        >
          ⬇ Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="filters-row">
        <input
          className="search-input"
          placeholder="🔍 Search tickets, agents..."
          value={filters.search}
          onChange={(e) => updateFilter('search', e.target.value)}
        />
        <select className="filter-select" value={filters.status} onChange={(e) => updateFilter('status', e.target.value)}>
          <option value="">All Status</option>
          <option value="Open">Open</option>
          <option value="Resolved">Resolved</option>
          <option value="Escalated">Escalated</option>
        </select>
        <select className="filter-select" value={filters.priority} onChange={(e) => updateFilter('priority', e.target.value)}>
          <option value="">All Priority</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
        <select className="filter-select" value={filters.category} onChange={(e) => updateFilter('category', e.target.value)}>
          <option value="">All Category</option>
          <option value="Billing">Billing</option>
          <option value="Technical">Technical</option>
          <option value="General">General</option>
        </select>
        <span style={{ fontSize: 12, color: 'var(--text-muted)', marginLeft: 'auto' }}>
          {data ? `${data.total} tickets` : '…'}
        </span>
      </div>

      {loading ? (
        <div className="empty-state">
          <div className="spinner" style={{ width: 28, height: 28, margin: '0 auto 10px' }} />
          Loading tickets…
        </div>
      ) : (
        <>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Ticket ID</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Agent</th>
                  <th>Resp (hrs)</th>
                  <th>Resol (hrs)</th>
                  <th>Rating</th>
                  <th>Summary</th>
                </tr>
              </thead>
              <tbody>
                {data?.tickets?.length ? data.tickets.map((t) => (
                  <tr key={t.ticket_id}>
                    <td>{t.ticket_id}</td>
                    <td>{t.category}</td>
                    <td><Badge value={t.priority} /></td>
                    <td><Badge value={t.status} /></td>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: 'var(--text-secondary)' }}>{t.agent_id}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{t.response_time_hrs?.toFixed(1) ?? '—'}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{t.resolution_time_hrs?.toFixed(1) ?? '—'}</td>
                    <td style={{ color: t.customer_rating <= 2 ? 'var(--accent-red)' : 'var(--text-secondary)' }}>
                      {t.customer_rating != null ? `${t.customer_rating}/5` : '—'}
                    </td>
                    <td style={{
                      color: 'var(--text-secondary)',
                      maxWidth: 240,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                    }} title={t.issue_summary}>
                      {t.issue_summary}
                    </td>
                  </tr>
                )) : (
                  <tr>
                    <td colSpan={9}>
                      <div className="empty-state">No tickets match the current filters.</div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="pagination">
            <span className="page-info">Page {page} of {totalPages} ({data?.total} total)</span>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              ← Prev
            </button>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
            >
              Next →
            </button>
          </div>
        </>
      )}
    </div>
  );
}
