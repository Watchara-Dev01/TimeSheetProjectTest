import * as cdk from "aws-cdk-lib";
import * as cloudwatch from "aws-cdk-lib/aws-cloudwatch";
import { Construct } from "constructs";

interface ObservabilityStackProps extends cdk.StackProps {
  stage: string;
}

export class ObservabilityStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: ObservabilityStackProps) {
    super(scope, id, props);

    // Platform Overview Dashboard
    const dashboard = new cloudwatch.Dashboard(this, "PlatformDashboard", {
      dashboardName: `TimeCanvas-${props.stage}-Overview`,
    });

    // p95 Latency Alarm (Req 7.6 — ≤ 5s)
    const latencyAlarm = new cloudwatch.Alarm(this, "P95LatencyAlarm", {
      alarmName: `tc-${props.stage}-p95-latency`,
      metric: new cloudwatch.Metric({
        namespace: "TimeCanvas",
        metricName: "CoordinatorLatencyMs",
        statistic: "p95",
        period: cdk.Duration.minutes(5),
      }),
      threshold: 5000,
      evaluationPeriods: 1,
      comparisonOperator:
        cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
      alarmDescription: "P95 latency exceeds 5s SLO",
    });

    // 5xx Error Rate Alarm
    const errorAlarm = new cloudwatch.Alarm(this, "5xxRateAlarm", {
      alarmName: `tc-${props.stage}-5xx-rate`,
      metric: new cloudwatch.Metric({
        namespace: "TimeCanvas",
        metricName: "Http5xxCount",
        statistic: "Sum",
        period: cdk.Duration.minutes(5),
      }),
      threshold: 10,
      evaluationPeriods: 2,
      comparisonOperator:
        cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
      alarmDescription: "5xx error rate spike",
    });

    // DLQ Depth Alarm
    const dlqAlarm = new cloudwatch.Alarm(this, "DlqDepthAlarm", {
      alarmName: `tc-${props.stage}-dlq-depth`,
      metric: new cloudwatch.Metric({
        namespace: "AWS/SQS",
        metricName: "ApproximateNumberOfMessagesVisible",
        dimensionsMap: {
          QueueName: `tc-ingestion-dlq-${props.stage}`,
        },
        statistic: "Maximum",
        period: cdk.Duration.minutes(5),
      }),
      threshold: 0,
      evaluationPeriods: 1,
      comparisonOperator:
        cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
      alarmDescription: "Messages in DLQ — ingestion failures",
    });

    // Add widgets to dashboard
    dashboard.addWidgets(
      new cloudwatch.AlarmWidget({
        title: "P95 Latency",
        alarm: latencyAlarm,
        width: 8,
      }),
      new cloudwatch.AlarmWidget({
        title: "5xx Errors",
        alarm: errorAlarm,
        width: 8,
      }),
      new cloudwatch.AlarmWidget({
        title: "DLQ Depth",
        alarm: dlqAlarm,
        width: 8,
      })
    );
  }
}
