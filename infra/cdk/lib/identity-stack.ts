import * as cdk from "aws-cdk-lib";
import * as cognito from "aws-cdk-lib/aws-cognito";
import { Construct } from "constructs";

interface IdentityStackProps extends cdk.StackProps {
  stage: string;
}

export class IdentityStack extends cdk.Stack {
  public readonly userPool: cognito.IUserPool;
  public readonly webClient: cognito.IUserPoolClient;
  public readonly coordinatorClient: cognito.IUserPoolClient;

  constructor(scope: Construct, id: string, props: IdentityStackProps) {
    super(scope, id, props);

    // Cognito User Pool (Req 10.3)
    const pool = new cognito.UserPool(this, "UserPool", {
      userPoolName: `timecanvas-${props.stage}`,
      selfSignUpEnabled: false,
      signInAliases: { email: true },
      autoVerify: { email: true },
      passwordPolicy: {
        minLength: 12,
        requireLowercase: true,
        requireUppercase: true,
        requireDigits: true,
        requireSymbols: true,
      },
      accountRecovery: cognito.AccountRecovery.EMAIL_ONLY,
      removalPolicy:
        props.stage === "prod"
          ? cdk.RemovalPolicy.RETAIN
          : cdk.RemovalPolicy.DESTROY,
    });
    this.userPool = pool;

    // Groups (Req 10.5 — RBAC with 4 roles)
    new cognito.CfnUserPoolGroup(this, "EmployeeGroup", {
      userPoolId: pool.userPoolId,
      groupName: "Employee",
      description: "Timesheet authors",
    });
    new cognito.CfnUserPoolGroup(this, "ProjectManagerGroup", {
      userPoolId: pool.userPoolId,
      groupName: "ProjectManager",
      description: "Approvers and SOW owners",
    });
    new cognito.CfnUserPoolGroup(this, "FinanceGroup", {
      userPoolId: pool.userPoolId,
      groupName: "Finance",
      description: "Billing finalizers",
    });
    new cognito.CfnUserPoolGroup(this, "AdministratorGroup", {
      userPoolId: pool.userPoolId,
      groupName: "Administrator",
      description: "System administrators",
    });

    // Domain for Hosted UI (Req 10.4 — SSO via SAML/OAuth)
    pool.addDomain("CognitoDomain", {
      cognitoDomain: {
        domainPrefix: `timecanvas-${props.stage}`,
      },
    });

    // Public PKCE client for Canvas Web App
    this.webClient = pool.addClient("CanvasWebClient", {
      userPoolClientName: "canvas-web",
      authFlows: { userSrp: true },
      oAuth: {
        flows: { authorizationCodeGrant: true },
        scopes: [
          cognito.OAuthScope.OPENID,
          cognito.OAuthScope.EMAIL,
          cognito.OAuthScope.PROFILE,
        ],
        callbackUrls: [
          `https://app.${props.stage}.timecanvas.example.com/auth/callback`,
          "http://localhost:3000/auth/callback",
        ],
        logoutUrls: [
          `https://app.${props.stage}.timecanvas.example.com`,
          "http://localhost:3000",
        ],
      },
      generateSecret: false, // PKCE — no secret
    });

    // Confidential client for Coordinator API (server-side)
    this.coordinatorClient = pool.addClient("CoordinatorClient", {
      userPoolClientName: "coordinator-api",
      authFlows: { userSrp: true },
      generateSecret: true,
    });

    // Outputs
    new cdk.CfnOutput(this, "UserPoolId", { value: pool.userPoolId });
    new cdk.CfnOutput(this, "WebClientId", {
      value: this.webClient.userPoolClientId,
    });
  }
}
