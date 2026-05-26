#!/usr/bin/env node
import "source-map-support/register";
import * as cdk from "aws-cdk-lib";
import { NetworkStack } from "../lib/network-stack";
import { DataStack } from "../lib/data-stack";
import { IdentityStack } from "../lib/identity-stack";
import { ComputeStack } from "../lib/compute-stack";
import { SchedulerStack } from "../lib/scheduler-stack";
import { ObservabilityStack } from "../lib/observability-stack";
import { FrontendStack } from "../lib/frontend-stack";

const app = new cdk.App();

const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: process.env.CDK_DEFAULT_REGION ?? "ap-southeast-1",
};

const stage = app.node.tryGetContext("stage") ?? "dev";

const network = new NetworkStack(app, `TimeCanvas-Network-${stage}`, {
  env,
  stage,
});

const data = new DataStack(app, `TimeCanvas-Data-${stage}`, {
  env,
  stage,
  vpc: network.vpc,
  dbSecurityGroup: network.dbSecurityGroup,
});

const identity = new IdentityStack(app, `TimeCanvas-Identity-${stage}`, {
  env,
  stage,
});

const compute = new ComputeStack(app, `TimeCanvas-Compute-${stage}`, {
  env,
  stage,
  vpc: network.vpc,
  serviceSecurityGroup: network.serviceSecurityGroup,
});

const scheduler = new SchedulerStack(app, `TimeCanvas-Scheduler-${stage}`, {
  env,
  stage,
});

const observability = new ObservabilityStack(
  app,
  `TimeCanvas-Observability-${stage}`,
  { env, stage }
);

const frontend = new FrontendStack(app, `TimeCanvas-Frontend-${stage}`, {
  env,
  stage,
});

// Dependency ordering
data.addDependency(network);
identity.addDependency(network);
compute.addDependency(network);
compute.addDependency(data);
scheduler.addDependency(compute);
observability.addDependency(compute);
frontend.addDependency(network);
