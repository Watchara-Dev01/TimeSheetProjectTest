# Security & Compliance Checklist

## Pre-Production Verification

### Authentication & Authorization
- [ ] Cognito JWT verification on all endpoints (except /healthz, /readyz)
- [ ] RBAC enforced: Employee, PM, Finance, Admin roles
- [ ] No endpoint accessible without valid token
- [ ] HITL bypass test: verify no agent/admin can finalize without PM approval

### Encryption
- [ ] TLS 1.2+ enforced at ALB (Req 10.2)
- [ ] RDS encrypted at rest with KMS CMK (Req 10.1)
- [ ] S3 buckets encrypted with KMS
- [ ] OAuth tokens in Secrets Manager (not env vars)

### Privacy Mode
- [ ] Default ON for new users (DB column default)
- [ ] Private calendar events excluded when ON
- [ ] No private event content stored (only exclusion fact)
- [ ] LLMs never receive private event data

### HITL State Machine
- [ ] CHECK constraint on entries table prevents illegal transitions
- [ ] PostgreSQL trigger prevents UPDATE on finalized entries
- [ ] Application-level state machine rejects invalid transitions
- [ ] No admin override possible (Req 8.6)

### GDPR/PDPA
- [ ] Data export returns all user data in JSON
- [ ] Data deletion soft-deletes immediately, hard-deletes in 30 days
- [ ] Audit logs retained 7 years (not deleted with user)
- [ ] Right to portability: complete data export available

### Audit Log
- [ ] Immutable: REVOKE UPDATE/DELETE on audit_logs for app role
- [ ] Every status transition logged with timestamp, actor, previous/new state
- [ ] Correlation ID present in all log entries

## Pen-Test Focus Areas (Task 9.9)
1. Auth bypass: try accessing endpoints without token, with expired token, with wrong role
2. RBAC bypass: Employee trying PM-only endpoints
3. HITL bypass: attempt to finalize without PM approval via direct DB or API manipulation
4. Privacy Mode leak: verify private events don't appear in drafts or LLM calls
5. IDOR: access other users' drafts/entries by guessing UUIDs
