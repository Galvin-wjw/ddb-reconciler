# AWS Organizations DynamoDB Reconciler

Simple CDK solution to sync AWS Organizations account data with existing DynamoDB table daily.

## Features

- Daily reconciliation at 2 AM UTC
- Uses existing DynamoDB table
- Tracks account status changes (active, suspended, deleted)
- Detects accounts in suspended OUs
- Python Lambda in VPC
- Simple DynamoDB schema

## Project Structure

```
├── cdk/
│   ├── app.ts          # CDK app entry point
│   └── stack.ts        # CDK stack definition
├── lambda/
│   ├── reconciler.py   # Lambda function
│   └── requirements.txt
├── query.py            # Query CLI tool
├── manual.py           # Manual reconciliation
├── setup-table.py      # DynamoDB table setup (optional)
└── README.md
```

## Quick Start

1. **Configure existing table** (edit `cdk/stack.ts`):
```typescript
// Option 1: Reference by table name
const table = dynamodb.Table.fromTableName(this, 'ExistingTable', 'your-table-name');

// Option 2: Reference by table ARN
const table = dynamodb.Table.fromTableArn(this, 'ExistingTable', 
  'arn:aws:dynamodb:region:account:table/your-table-name');
```

2. **Configure VPC** (edit `cdk/stack.ts`):
```typescript
const vpc = ec2.Vpc.fromLookup(this, 'ExistingVpc', {
  vpcName: 'your-vpc-name', // or vpcId: 'vpc-xxx' or isDefault: true
});
```

3. **Create table if needed** (optional):
```bash
# Only if you need to create a new table
python setup-table.py create
```

4. **Deploy**:
```bash
npm install
cdk bootstrap  # first time only
cdk deploy
```

5. **Test**:
```bash
# Set table name to match your existing table
export TABLE_NAME=your-table-name

# Manual reconciliation
npm run reconcile

# Query accounts
npm run query all
npm run query active
npm run query account 123456789012
```

## Account Status Logic

- **ACTIVE**: Normal accounts
- **SUSPENDED**: Accounts in OUs with "suspend" or "terminated" in name
- **DELETED**: Accounts no longer in Organizations
- **PENDING_CLOSURE**: Accounts being closed

## Required DynamoDB Table Schema

Your existing table must have:
- **Primary Key**: `accountId` (String)
- **GSI**: `status-index` with partition key `status` (String)

If your table doesn't have the GSI, you can add it via AWS Console or CLI:
```bash
aws dynamodb update-table \
  --table-name your-table-name \
  --attribute-definitions AttributeName=status,AttributeType=S \
  --global-secondary-index-updates '[{
    "Create": {
      "IndexName": "status-index",
      "KeySchema": [{"AttributeName": "status", "KeyType": "HASH"}],
      "Projection": {"ProjectionType": "ALL"}
    }
  }]'
```

## Customization

Edit `lambda/reconciler.py` to change suspended OU detection:
```python
if ou_name and ('suspend' in ou_name.lower() or 'terminated' in ou_name.lower()):
    return 'SUSPENDED'
```

## Files

- `cdk/app.ts` - CDK app entry point
- `cdk/stack.ts` - CDK stack definition (references existing table)
- `lambda/reconciler.py` - Reconciliation logic
- `query.py` - Query CLI tool
- `manual.py` - Manual reconciliation tool
- `setup-table.py` - Optional table creation script