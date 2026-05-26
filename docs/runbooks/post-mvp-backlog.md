# Post-MVP Backlog (R-7, R-9, R-6, R-3, R-4)

## Priority Items

### 1. PBT for sow-rules + HITL state machine (R-7, R-9)
- **Effort**: ~2 person-days
- **Tool**: Hypothesis (Python property-based testing)
- **Targets**:
  - `packages/sow-rules/budget.py` — fuzz budget boundaries
  - `packages/sow-rules/anomalies.py` — fuzz time overlaps and edge cases
  - `services/coordinator/state_machine/hitl.py` — verify no illegal transitions possible
  - Dedup logic in `services/ingestor/pipeline/dedup.py`
- **Why**: These are the highest-risk correctness layers. Manual testing covers happy paths but misses edge cases.

### 2. X-Ray Opt-in (R-6)
- **Effort**: ~1 person-day
- **Action**: Enable AWS X-Ray on ECS tasks + Lambda
- **Benefit**: Full distributed tracing across agent loop without relying on log correlation
- **Trigger**: After first production incident where log-based tracing is insufficient

### 3. S3 Corpus Archive (R-3)
- **Effort**: ~1 person-day
- **Action**: Archive AuditorMemoryRecords older than 90 days to S3 (Parquet format)
- **Benefit**: Prevents DB growth; enables versioned corpus for future fine-tuning
- **Trigger**: When `auditor_memory_records` table exceeds 10GB

### 4. Auditor Fine-tune on SageMaker (R-4)
- **Effort**: ~5 person-days
- **Action**: Fine-tune Llama 3.1 8B on category mapping corpus from AuditorMemory
- **Benefit**: Satisfies Req 7.7 "fine-tuned SLM" literally; reduces Haiku costs
- **Trigger**: When category suggestion accuracy drops below 80% or Haiku costs exceed budget
- **Alternative**: Amend Req 7.7 to "compact LLM" and keep Haiku

## Phase 2 Integrations
- Jira adapter
- GitHub adapter
- Microsoft Teams adapter
- Slack adapter

## Phase 2 Features
- Native mobile apps (iOS/Android)
- Offline mode with sync
- Custom SOW builder UI
- Multi-language NLP beyond EN/TH
- Direct ERP integration (SAP, Oracle)
