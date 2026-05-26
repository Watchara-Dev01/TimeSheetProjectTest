import * as cdk from "aws-cdk-lib";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as ecs from "aws-cdk-lib/aws-ecs";
import * as ecr from "aws-cdk-lib/aws-ecr";
import * as iam from "aws-cdk-lib/aws-iam";
import * as logs from "aws-cdk-lib/aws-logs";
import { Construct } from "constructs";

interface ComputeStackProps extends cdk.StackProps {
  stage: string;
  vpc: ec2.IVpc;
  serviceSecurityGroup: ec2.ISecurityGroup;
}

export class ComputeStack extends cdk.Stack {
  public readonly cluster: ecs.ICluster;
  public readonly coordinatorService: ecs.FargateService;

  constructor(scope: Construct, id: string, props: ComputeStackProps) {
    super(scope, id, props);

    // ECS Cluster (Req 9.1)
    this.cluster = new ecs.Cluster(this, "Cluster", {
      vpc: props.vpc,
      clusterName: `timecanvas-${props.stage}`,
      containerInsights: true,
    });

    // ECR Repository for Coordinator
    const coordinatorRepo = new ecr.Repository(this, "CoordinatorRepo", {
      repositoryName: `timecanvas-coordinator-${props.stage}`,
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
      emptyOnDelete: props.stage !== "prod",
    });

    // Task Definition — Coordinator
    const taskDef = new ecs.FargateTaskDefinition(this, "CoordinatorTask", {
      memoryLimitMiB: 2048,
      cpu: 1024,
    });

    taskDef.addContainer("coordinator", {
      image: ecs.ContainerImage.fromEcrRepository(coordinatorRepo, "latest"),
      portMappings: [{ containerPort: 8000 }],
      logging: ecs.LogDrivers.awsLogs({
        streamPrefix: "coordinator",
        logRetention: logs.RetentionDays.ONE_MONTH,
      }),
      environment: {
        STAGE: props.stage,
      },
      healthCheck: {
        command: [
          "CMD-SHELL",
          "curl -f http://localhost:8000/healthz || exit 1",
        ],
        interval: cdk.Duration.seconds(30),
        timeout: cdk.Duration.seconds(5),
        retries: 3,
      },
    });

    // Fargate Service (Req 9.2 — Auto Scaling CPU > 70%)
    this.coordinatorService = new ecs.FargateService(
      this,
      "CoordinatorService",
      {
        cluster: this.cluster,
        taskDefinition: taskDef,
        desiredCount: 2,
        securityGroups: [props.serviceSecurityGroup],
        vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS },
        circuitBreaker: { rollback: true },
      }
    );

    // Auto Scaling (Req 9.2)
    const scaling = this.coordinatorService.autoScaleTaskCount({
      minCapacity: 2,
      maxCapacity: 50,
    });
    scaling.scaleOnCpuUtilization("CpuScaling", {
      targetUtilizationPercent: 70,
      scaleInCooldown: cdk.Duration.seconds(300),
      scaleOutCooldown: cdk.Duration.seconds(60),
    });

    // Worker Task Definition (for ECS Scheduled Tasks)
    const workerRepo = new ecr.Repository(this, "WorkerRepo", {
      repositoryName: `timecanvas-worker-${props.stage}`,
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
      emptyOnDelete: props.stage !== "prod",
    });

    const workerTaskDef = new ecs.FargateTaskDefinition(this, "WorkerTask", {
      memoryLimitMiB: 1024,
      cpu: 512,
    });

    workerTaskDef.addContainer("worker", {
      image: ecs.ContainerImage.fromEcrRepository(workerRepo, "latest"),
      logging: ecs.LogDrivers.awsLogs({
        streamPrefix: "worker",
        logRetention: logs.RetentionDays.ONE_MONTH,
      }),
      environment: {
        STAGE: props.stage,
      },
    });

    // Outputs
    new cdk.CfnOutput(this, "ClusterArn", {
      value: this.cluster.clusterArn,
    });
    new cdk.CfnOutput(this, "CoordinatorRepoUri", {
      value: coordinatorRepo.repositoryUri,
    });
  }
}
