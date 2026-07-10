import sys
sys.path.insert(0, '.')
from data_engine import DataEngine
from anomaly_engine import detect_anomalies, build_anomaly_summary

de = DataEngine()
print('Loaded rows:', len(de.df))
print('Columns:', list(de.df.columns))

# Test stats
stats = de.aggregate_stats()
print('total:', stats['total_tickets'])
print('open:', stats['open_tickets'])
print('resolved:', stats['resolved_tickets'])
print('escalated:', stats['escalated_tickets'])
print('avg_rating:', stats['avg_customer_rating'])
print('agents:', len(stats['agent_leaderboard']))

# Test anomalies
anomalies = detect_anomalies(de.df)
print('Anomalies detected:', len(anomalies))
summary = build_anomaly_summary(anomalies)
print('Summary:', summary)

# Test SQL
result = de.run_sql("SELECT COUNT(*) as cnt FROM tickets WHERE status='Open'")
print('Open tickets from SQL:', result.iloc[0,0])

result2 = de.run_sql("SELECT agent_id, COUNT(*) as c FROM tickets WHERE status='Resolved' GROUP BY agent_id ORDER BY c DESC LIMIT 3")
print('Top agents:')
print(result2.to_string(index=False))

# Test pagination
page = de.get_tickets_paginated(page=1, page_size=5, priority='Critical')
print('Critical tickets (page 1):', page['total'])
print('ALL TESTS PASSED')
