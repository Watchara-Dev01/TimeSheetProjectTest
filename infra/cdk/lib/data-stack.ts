import * as cdk from "aws-cdk-lib";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as rds from "aws-cdk-lib/aws-rds";
import * as s3 from "aws-cdk-lib/aws-s3";
import * as kms from "aws-cdk-lib/aws-kms";
import * as secretsmanager from "aws-cdk-lib/aws-secretsmanager";
import { Construct } from "constructs";

interface DataStackProps extends cdk.StackProps {
  stage: string;
  vpc: ec2.IVpc;
  dbSecurityGroup: ec2.ISecurityGroup;
}

export class DataStack extends cdk.Stack {
  public readonly dbCluster: rds.IDatabaseInstance;
  public readonly uploadsBucket: s3.IBucket;
  public readonly exportsBucket: s3.IBucket;
  public readonly cmk: kms.IKey;

  constructor(scope: Construct, id: string, props: DataStackProps) {
    super(scope, id, props);

    // KMS Customer-Managed Key (Req 10.1)
    this.cmk = new kms.Key(this, "Cmk", {
      alias: `timecanvas-${props.stage}`,
      description: "TimeCanvas CMK for RDS + S3 + Secrets encryption",
      enableKeyRotation: true,
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
    });

    // RDS PostgreSQL 16 Multi-AZ (Req 9.4)
    const dbCredentials = new secretsmanager.Secret(this, "DbCredentials", {
      secretName: `timecanvas/${props.stage}/db-credentials`,
      generateSecretString: {
        secretStringTemplate: JSON.stringify({ username: "timecanvas" }),
        generateStringKey: "password",
        excludePunctuation: true,
        passwordLength: 32,
      },
      encryptionKey: this.cmk,
    });

    this.dbCluster = new rds.DatabaseInstance(this, "Postgres", {
      engine: rds.DatabaseInstanceEngine.postgres({
        version: rds.PostgresEngineVersion.VER_16,
      }),
      instanceType: ec2.InstanceType.of(
        ec2.InstanceClass.R6G,
        ec2.InstanceSize.LARGE
      ),
      vpc: props.vpc,
      vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_ISOLATED },
      securityGroups: [props.dbSecurityGroup],
      multiAz: true,
      databaseName: "timecanvas",
      credentials: rds.Credentials.fromSecret(dbCredentials),
      storageEncrypted: true,
      storageEncryptionKey: this.cmk,
      backupRetention: cdk.Duration.days(props.stage === "prod" ? 35 : 7),
      deletionProtection: props.stage === "prod",
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
    });

    // S3 Buckets (Req 9.6)
    this.uploadsBucket = new s3.Bucket(this, "UploadsBucket", {
      bucketName: `tc-uploads-${props.stage}`,
      encryption: s3.BucketEncryption.KMS,
      encryptionKey: this.cmk,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      versioned: true,
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: props.stage !== "prod",
    });

    this.exportsBucket = new s3.Bucket(this, "ExportsBucket", {
      bucketName: `tc-exports-${props.stage}`,
      encryption: s3.BucketEncryption.KMS,
      encryptionKey: this.cmk,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      lifecycleRules: [
        { expiration: cdk.Duration.days(90), prefix: "exports/" },
      ],
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: props.stage !== "prod",
    });

    // Outputs
    new cdk.CfnOutput(this, "DbEndpoint", {
      value: this.dbCluster.dbInstanceEndpointAddress,
    });
    new cdk.CfnOutput(this, "UploadsBucketName", {
      value: this.uploadsBucket.bucketName,
    });
  }
}
