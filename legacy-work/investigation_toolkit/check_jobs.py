#!/usr/bin/env python3
"""
Quick check to see what jobs the investigation toolkit is actually finding
"""

from career_investigation_toolkit import CareerInvestigationToolkit

def check_blue_origin():
    """Check Blue Origin jobs"""
    print("=== BLUE ORIGIN CHECK ===")
    toolkit = CareerInvestigationToolkit()
    report = toolkit.investigate_url('https://www.blueorigin.com/careers/search?employmentType=Intern')
    
    print(f"Total jobs found: {len(report['jobs'])}")
    print("\nFirst 10 jobs:")
    for i, job in enumerate(report['jobs'][:10], 1):
        print(f"{i}. {job.title}")
        print(f"   Location: {job.location}")
        print(f"   URL: {job.apply_url}")
        print()

def check_epic_games():
    """Check Epic Games jobs"""
    print("=== EPIC GAMES CHECK ===")
    toolkit = CareerInvestigationToolkit()
    report = toolkit.investigate_url('https://www.epicgames.com/site/en-US/careers/jobs?type=Intern&page=1')
    
    print(f"Total jobs found: {len(report['jobs'])}")
    print("\nFirst 10 jobs:")
    for i, job in enumerate(report['jobs'][:10], 1):
        print(f"{i}. {job.title}")
        print(f"   Location: {job.location}")
        print(f"   URL: {job.apply_url}")
        print()

if __name__ == "__main__":
    check_blue_origin()
    check_epic_games()
