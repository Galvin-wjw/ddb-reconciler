import json
import boto3
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# AWS clients
orgs = boto3.client('organizations')
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

def handler(event, context):
    """Main Lambda handler"""
    logger.info('Starting reconciliation')
    
    try:
        result = reconcile_accounts()
        logger.info(f'Reconciliation completed: {result}')
        return {'statusCode': 200, 'body': json.dumps(result)}
    except Exception as e:
        logger.error(f'Reconciliation failed: {e}')
        raise

def reconcile_accounts():
    """Reconcile Organizations accounts with DynamoDB"""
    stats = {'processed': 0, 'created': 0, 'updated': 0, 'deleted': 0}
    
    # Get all accounts from Organizations
    org_accounts = get_org_accounts()
    existing_accounts = get_existing_accounts()
    existing_ids = {acc['accountId'] for acc in existing_accounts}
    
    # Process each Organizations account
    for org_acc in org_accounts:
        stats['processed'] += 1
        account_id = org_acc['Id']
        
        # Build account record
        record = build_account_record(org_acc)
        
        if account_id in existing_ids:
            update_account(record)
            stats['updated'] += 1
        else:
            create_account(record)
            stats['created'] += 1
        
        existing_ids.discard(account_id)
    
    # Mark remaining accounts as deleted
    for existing_acc in existing_accounts:
        if existing_acc['accountId'] in existing_ids:
            mark_deleted(existing_acc['accountId'])
            stats['deleted'] += 1
    
    return stats

def get_org_accounts():
    """Get all accounts from Organizations"""
    accounts = []
    paginator = orgs.get_paginator('list_accounts')
    
    for page in paginator.paginate():
        accounts.extend(page.get('Accounts', []))
    
    return accounts

def get_existing_accounts():
    """Get all accounts from DynamoDB"""
    accounts = []
    response = table.scan()
    accounts.extend(response.get('Items', []))
    
    while 'LastEvaluatedKey' in response:
        response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        accounts.extend(response.get('Items', []))
    
    return accounts

def build_account_record(org_acc):
    """Build DynamoDB record from Organizations account"""
    account_id = org_acc['Id']
    
    # Get OU info
    ou_info = get_ou_info(account_id)
    
    # Determine status
    status = determine_status(org_acc.get('Status', 'ACTIVE'), ou_info.get('name'))
    
    return {
        'accountId': account_id,
        'name': org_acc.get('Name', ''),
        'email': org_acc.get('Email', ''),
        'status': status,
        'ouId': ou_info.get('id', ''),
        'ouName': ou_info.get('name', ''),
        'joinedMethod': org_acc.get('JoinedMethod', ''),
        'joinedDate': org_acc.get('JoinedTimestamp', '').isoformat() if org_acc.get('JoinedTimestamp') else '',
        'lastUpdated': datetime.utcnow().isoformat()
    }

def get_ou_info(account_id):
    """Get OU information for account"""
    try:
        response = orgs.list_parents(ChildId=account_id)
        parents = response.get('Parents', [])
        
        if parents and parents[0].get('Type') == 'ORGANIZATIONAL_UNIT':
            ou_id = parents[0]['Id']
            ou_response = orgs.describe_organizational_unit(OrganizationalUnitId=ou_id)
            ou_name = ou_response['OrganizationalUnit'].get('Name', '')
            
            return {'id': ou_id, 'name': ou_name}
    except Exception as e:
        logger.warning(f'Failed to get OU info for {account_id}: {e}')
    
    return {}

def determine_status(org_status, ou_name):
    """Determine account status based on Organizations status and OU"""
    # Check if in suspended OU
    if ou_name and ('suspend' in ou_name.lower() or 'terminated' in ou_name.lower()):
        return 'SUSPENDED'
    
    # Map Organizations status
    status_map = {
        'ACTIVE': 'ACTIVE',
        'SUSPENDED': 'SUSPENDED',
        'PENDING_CLOSURE': 'PENDING_CLOSURE'
    }
    
    return status_map.get(org_status, 'ACTIVE')

def create_account(record):
    """Create new account in DynamoDB"""
    table.put_item(Item=record)
    logger.info(f'Created account: {record["accountId"]}')

def update_account(record):
    """Update existing account in DynamoDB"""
    table.put_item(Item=record)
    logger.info(f'Updated account: {record["accountId"]}')

def mark_deleted(account_id):
    """Mark account as deleted"""
    table.update_item(
        Key={'accountId': account_id},
        UpdateExpression='SET #status = :status, lastUpdated = :updated',
        ExpressionAttributeNames={'#status': 'status'},
        ExpressionAttributeValues={
            ':status': 'DELETED',
            ':updated': datetime.utcnow().isoformat()
        }
    )
    logger.info(f'Marked account as deleted: {account_id}')