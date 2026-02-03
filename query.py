#!/usr/bin/env python3
"""Simple CLI to query account data"""

import boto3
import sys
import os
import json

def main():
    if len(sys.argv) < 2:
        print("Usage: python query.py <command> [args]")
        print("Commands: all, active, suspended, deleted, account <id>")
        return
    
    table_name = os.environ.get('TABLE_NAME', 'org-accounts')
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    
    command = sys.argv[1]
    
    try:
        if command == 'all':
            items = scan_table(table)
            print_accounts(items)
            
        elif command in ['active', 'suspended', 'deleted']:
            items = query_by_status(table, command.upper())
            print_accounts(items)
            
        elif command == 'account' and len(sys.argv) > 2:
            account_id = sys.argv[2]
            item = table.get_item(Key={'accountId': account_id}).get('Item')
            if item:
                print(json.dumps(item, indent=2, default=str))
            else:
                print("Account not found")
        else:
            print("Invalid command")
            
    except Exception as e:
        print(f"Error: {e}")

def scan_table(table):
    """Scan entire table"""
    items = []
    response = table.scan()
    items.extend(response.get('Items', []))
    
    while 'LastEvaluatedKey' in response:
        response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        items.extend(response.get('Items', []))
    
    return items

def query_by_status(table, status):
    """Query by status using GSI"""
    response = table.query(
        IndexName='status-index',
        KeyConditionExpression='#status = :status',
        ExpressionAttributeNames={'#status': 'status'},
        ExpressionAttributeValues={':status': status}
    )
    return response.get('Items', [])

def print_accounts(accounts):
    """Print accounts in table format"""
    if not accounts:
        print("No accounts found")
        return
    
    print(f"{'ID':<15} {'Name':<25} {'Status':<12} {'OU':<20}")
    print("-" * 72)
    
    for acc in accounts:
        print(f"{acc.get('accountId', ''):<15} "
              f"{acc.get('name', '')[:24]:<25} "
              f"{acc.get('status', ''):<12} "
              f"{acc.get('ouName', '')[:19]:<20}")

if __name__ == '__main__':
    main()