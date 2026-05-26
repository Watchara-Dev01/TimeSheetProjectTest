# Incident Response Runbook

## Severity Levels

| Level | Description | Response Time | Example |
|-------|-------------|---------------|---------|
| P1 | Service down, all users affected | 15 min | Coordinator crash loop, RDS down |
| P2 | Degraded, partial impact | 30 min | Bedrock timeout, one AZ down |
| P3 | Minor, workaround available | 4 hours | Export job failing, DLQ messages |

## On-Call Playbook

### 1. Acknowledge
- Check PagerDuty/CloudWatch alarm
- Acknowledge within response time

### 2. Assess
- Check CloudWatch dashboard: `TimeCanvas-{env}-Overview`
- Run correlation-id query (see below)
- Check ECS service health: `aws ecs describe-services --cluster timecanvas-{env}`

### 3. Mitigate
- **Coordinator crash loop**: Check recent deployment, rollback if needed
  ```bash
  aws ecs update-service --cluster timecanvas-{env} --service coordinator --task-definition <previous-td>
  ```
- **RDS issues**: Check Multi-AZ failover status
- **Bedrock timeout**: Check Bedrock service health, fall back to mock mode

### 4. Resolve & Document
- Write post-mortem within 48h for P1/P2
- Update this runbook with new learnings

## CloudWatch Logs Insights Queries

### Reconstruct agent loop by correlation-id (R-6 mitigation)
```
fields @timestamp, agent, node, @message
| filter correlationId = "YOUR-CORRELATION-ID"
| sort @timestamp asc
| limit 200
```

### Find all errors in last hour
```
fields @timestamp, @message, correlationId
| filter @message like /ERROR/
| sort @timestamp desc
| limit 50
```

### HITL state transitions for an entry
```
fields @timestamp, event_type, previous_state, new_state, actor_kind
| filter target_id = "ENTRY-UUID"
| sort @timestamp asc
```

## Rollback Procedure

1. Identify the previous task definition: `aws ecs list-task-definitions --family-prefix timecanvas-coordinator`
2. Update service: `aws ecs update-service --cluster timecanvas-{env} --service coordinator --task-definition <N-1>`
3. For frontend: restore previous S3 bundle and invalidate CloudFront
4. Verify health: check `/healthz` and `/readyz`

## DLQ Triage

1. Check DLQ depth: `aws sqs get-queue-attributes --queue-url <dlq-url> --attribute-names ApproximateNumberOfMessagesVisible`
2. Sample messages: `aws sqs receive-message --queue-url <dlq-url> --max-number-of-messages 5`
3. Identify root cause (auth error? timeout? data issue?)
4. Fix and replay: move messages back to source queue or re-trigger job

## Integration Re-auth Procedure

1. User receives in-app notification + email
2. User clicks re-auth link → redirected to OAuth flow
3. New tokens stored in Secrets Manager
4. Ingestion resumes on next scheduled run
