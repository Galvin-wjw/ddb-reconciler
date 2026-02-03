import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as events from 'aws-cdk-lib/aws-events';
import * as targets from 'aws-cdk-lib/aws-events-targets';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import { Construct } from 'constructs';

export class OrgReconcilerStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // Reference existing VPC
    const vpc = ec2.Vpc.fromLookup(this, 'ExistingVpc', {
      isDefault: true, // Change to vpcName: 'your-vpc-name' or vpcId: 'vpc-xxx'
    });

    // Reference existing DynamoDB table
    const table = dynamodb.Table.fromTableName(this, 'ExistingTable', 'org-accounts');
    // Alternative: lookup by table ARN
    // const table = dynamodb.Table.fromTableArn(this, 'ExistingTable', 'arn:aws:dynamodb:region:account:table/org-accounts');

    // Lambda function
    const reconcilerFunction = new lambda.Function(this, 'ReconcilerFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'reconciler.handler',
      code: lambda.Code.fromAsset('../lambda'),
      timeout: cdk.Duration.minutes(10),
      vpc: vpc,
      vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS },
      environment: {
        TABLE_NAME: table.tableName,
      },
    });

    // Permissions for existing table
    table.grantReadWriteData(reconcilerFunction);
    
    // Organizations permissions
    reconcilerFunction.addToRolePolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'organizations:ListAccounts',
          'organizations:DescribeAccount',
          'organizations:ListParents',
          'organizations:DescribeOrganizationalUnit',
        ],
        resources: ['*'],
      })
    );

    // Daily schedule
    new events.Rule(this, 'DailyRule', {
      schedule: events.Schedule.cron({ minute: '0', hour: '2' }),
      targets: [new targets.LambdaFunction(reconcilerFunction)],
    });

    // Outputs
    new cdk.CfnOutput(this, 'TableName', { value: table.tableName });
    new cdk.CfnOutput(this, 'FunctionName', { value: reconcilerFunction.functionName });
  }
}