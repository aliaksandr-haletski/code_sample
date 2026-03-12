#!/usr/bin/env python3
"""
Utility script to manually calculate session daily statistics.

Usage:
    python scripts/calculate_session_stats.py [date]
    
    date: Optional date in YYYY-MM-DD format. If not provided, calculates for yesterday.

Examples:
    python scripts/calculate_session_stats.py                    # Calculate for yesterday
    python scripts/calculate_session_stats.py 2024-01-15        # Calculate for specific date
"""

import sys
import os
from datetime import date, datetime, timedelta

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from server.core.celery.tasks import calculate_session_daily_stats


def main():
    """Main function to run the session statistics calculation."""
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        target_date_str = sys.argv[1]
        
        # Validate date format
        try:
            datetime.strptime(target_date_str, "%Y-%m-%d")
        except ValueError:
            print(f"Error: Invalid date format '{target_date_str}'. Use YYYY-MM-DD format.")
            sys.exit(1)
            
        # Check if date is in the future
        target_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        if target_date > date.today():
            print(f"Error: Cannot calculate statistics for future date: {target_date}")
            sys.exit(1)
    else:
        target_date_str = None
    
    print(f"Calculating session statistics for {target_date_str or 'yesterday'}...")
    
    try:
        # Run the Celery task
        result = calculate_session_daily_stats(target_date_str)
        
        if isinstance(result, dict):
            print("✅ Statistics calculated successfully!")
            print(f"📅 Date: {result['date']}")
            print(f"📊 Total sessions: {result['total_sessions']}")
            print(f"✅ Completed sessions: {result['completed_sessions']}")
            print(f"👥 Unique users: {result['unique_users']}")
            if result['avg_duration_minutes']:
                print(f"⏱️  Average duration: {result['avg_duration_minutes']} minutes")
            if result['median_duration_minutes']:
                print(f"⏱️  Median duration: {result['median_duration_minutes']} minutes")
        else:
            print(f"❌ Error: {result}")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
