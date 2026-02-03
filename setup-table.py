#!/usr/bin/env python3
"""
Script to create the required DynamoDB table structure if it doesn't exist
Run this before deploying the CDK stack if you need to create the table
"""

import boto3
import sys

def create_table():
    """Create DynamoDB table with required structure"""
    dynamodb = boto3.client('dynamodb')
    table_name = 'org-accounts'
    
    try:
        # Check if table exists
        dynamodb.describe_table(TableName=table_name)
        print(f"Table '{table_name}' already exists")
        return
    except dynamodb.exceptions.ResourceNotFoundException:
        pass
    
    print(f"Creating table '{table_name}'...")
    
    # Create table
    response = dynamodb.create_table(
        TableName=table_name,
        KeySchema=[
            {
                'AttributeName': 'accountId',
                'KeyType': 'HASH'
            }
        ],
        AttributeDefinitions=[
            {
                'AttributeName': 'accountId',
                'AttributeType': 'S'
            },
            {
                'AttributeName': 'status',
                'AttributeType': 'S'
            }
        ],
        BillingMode='PAY_PER_REQUEST',
        GlobalSecondaryIndexes=[
            {
                'IndexName': 'status-index',
                'KeySchema': [
                    {
                        'AttributeName': 'status',
                        'KeyType': 'HASH'
                    }
                ],
                'Projection': {
                    'ProjectionType': 'ALL'
                }
            }
        ]
    )
    
    print(f"Table creation initiated. ARN: {response['TableDescription']['TableArn']}")
    print("Wait for table to become ACTIVE before deploying CDK stack")

def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'create':
        create_table()
    else:
        print("Usage:")
        print("  python setup-table.py create    # Create the DynamoDB table")
        print("")
        print("Note: Only run this if you need to create a new table.")
        print("If you have an existing table, update the table name in cdk/stack.ts")

if __name__ == '__main__':
    main()