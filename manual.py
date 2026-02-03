#!/usr/bin/env python3
"""Manual reconciliation script"""

import os
import sys
sys.path.append('lambda')

from lambda.reconciler import handler

def main():
    if len(sys.argv) < 2 or sys.argv[1] != 'reconcile':
        print("Usage: python manual.py reconcile")
        return
    
    # Set table name
    os.environ['TABLE_NAME'] = os.environ.get('TABLE_NAME', 'org-accounts')
    
    print("Starting manual reconciliation...")
    
    try:
        result = handler({}, None)
        print("Success!")
        print(result['body'])
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == '__main__':
    main()