import * as cdk from "aws-cdk-lib";
import * as events from "aws-cdk-lib/aws-events";
import * as targets from "aws-cdk-lib/aws-events-targets";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as sqs from "aws-cdk-lib/aws-sqs";
import * as iam from "aws-cdk-lib/aws-iam";
import { Construct } from "constructs";

interface SchedulerStackProps extends cdk.StackProps {
  stage: string;
}

export class SchedulerStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: SchedulerStackProps) {
    super(scope, id, props);

    // DLQs
    const ingestionDlq = new sqs.Queue(this, "IngestionDlq", {
      queueName: `tc-ingestion-dlq-${props.stage}`,
      retentionPeriod: cdk.Duration.days(14),
    });

    const retrainDlq = new sqs.Queue(this, "RetrainDlq", {
      queueName: `tc-retrain-dlq-${props.stage}`,
      retentionPeriod: cdk.Duration.days(14),
    });

    // Daily Ingestion Lambda (Req 1.1 — 17:00 local, < 15 min)
    const ingestionLambda = new lambda.DockerImageFunction(
      this,
      "IngestionLambda",
      {
        functionName: `tc-daily-ingestion-${props.stage}`,
        code: lambda.DockerImageCode.fromImageAsset("../../services/ingestor"),
        timeout: cdk.Duration.minutes(15),
        memorySize: 512,
        environment: {
          STAGE: props.stage,
        },
        deadLetterQueue: ingestionDlq,
      }
    );

    // EventBridge: Daily 17:00 UTC (adjust per user timezone in Lambda)
    new events.Rule(this, "DailyIngestionRule", {
      ruleName: `tc-daily-ingestion-${props.stage}`,
      schedule: events.Schedule.cron({ hour: "10", minute: "0" }), // 17:00 ICT = 10:00 UTC
      targets: [new targets.LambdaFunction(ingestionLambda)],
    });

    // Hourly burn-rate refresh
    new events.Rule(this, "HourlyBurnRateRule", {
      ruleName: `tc-hourly-burn-rate-${props.stage}`,
      schedule: events.Schedule.rate(cdk.Duration.hours(1)),
      targets: [new targets.LambdaFunction(ingestionLambda)], // TODO: separate Lambda or reuse
    });

    // Daily retrain — ECS Scheduled Task (02:00 UTC, may exceed 15 min)
    // NOTE: ECS Scheduled Task is configured via ECS + EventBridge rule targeting ECS RunTask
    // Implementation requires cluster ARN from compute-stack — wired in bin/cdk.ts

    // Outputs
    new cdk.CfnOutput(this, "IngestionLambdaArn", {
      value: ingestionLambda.functionArn,
    });
  }
}
