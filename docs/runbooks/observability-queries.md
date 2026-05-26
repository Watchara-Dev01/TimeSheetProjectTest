# CloudWatch Logs Insights Saved Queries (R-6 Mitigation)

## Agent Loop Reconstruction by Correlation ID

Compensates for missing X-Ray by reconstructing the full agent execution path.

```
fields @timestamp, agent, node, @message, userId
| filter correlationId = "${CORRELATION_ID}"
| sort @timestamp asc
| limit 500
```

## Bedrock Token Usage Per User (Daily)

```
fields @timestamp, userId, tokens_used
| filter @message like /bedrock.tokens/
| stats sum(tokens_used) as total_tokens by userId
| sort total_tokens desc
| limit 20
```

## HITL Approval Latency

```
fields @timestamp, entry_id, 
  dateDiff('minute', confirmed_at, approved_at) as approval_latency_min
| filter event_type = "entry.approved"
| stats avg(approval_latency_min), p95(approval_latency_min), max(approval_latency_min)
```

## Ingestion Events Per Run

```
fields @timestamp, userId, events_count, source
| filter @message like /ingestion.completed/
| stats avg(events_count), sum(events_count) by source
```

## Auditor Flags Per Draft

```
fields @timestamp, draftId, flags_count, flag_kinds
| filter @message like /audit.completed/
| stats avg(flags_count), count(*) as total_drafts by flag_kinds
```

## Error Rate by Service

```
fields @timestamp, @logStream, @message
| filter @message like /ERROR/
| stats count(*) as error_count by @logStream
| sort error_count desc
```

## P95 Latency by Endpoint

```
fields @timestamp, path, duration_ms
| filter @message like /request.completed/
| stats p95(duration_ms), avg(duration_ms), count(*) by path
| sort p95(duration_ms) desc
```
