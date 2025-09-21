#!/usr/bin/env python3
"""
Test script to demonstrate the enhanced detailed logging functionality
"""

from career_investigation_toolkit import CareerInvestigationToolkit

def test_detailed_logging():
    """Test the enhanced logging with a sample URL"""
    print("Testing Enhanced Detailed Logging")
    print("=" * 50)
    
    # Initialize toolkit
    toolkit = CareerInvestigationToolkit()
    
    # Test URL (Stripe uses Greenhouse ATS)
    test_url = "https://jobs.stripe.com"
    
    print(f"\nTesting with URL: {test_url}")
    print("This should demonstrate detailed step-by-step logging...")
    
    # Run investigation
    try:
        # Test just the ATS API detection to show detailed logs
        jobs = toolkit.fetch_from_vendor(test_url)
        
        print(f"\n" + "="*50)
        print("ATS API TEST COMPLETE")
        print(f"Jobs found: {len(jobs)}")
        print("="*50)
        
        if jobs:
            print("\nSample jobs found:")
            for i, job in enumerate(jobs[:3], 1):
                print(f"{i}. {job.title} - {job.location}")
        
    except Exception as e:
        print(f"Error during test: {str(e)}")
        import traceback
        traceback.print_exc()

def test_multiple_strategies():
    """Test multiple strategies to show different logging patterns"""
    print("\n\nTesting Multiple Strategies")
    print("=" * 50)
    
    toolkit = CareerInvestigationToolkit()
    
    # Test with a URL that doesn't have ATS API
    test_url = "https://careers.google.com"
    
    print(f"\nTesting with URL: {test_url}")
    print("This should show ATS detection failing and moving to other strategies...")
    
    try:
        # Test ATS API (should fail)
        print("\n" + "="*30)
        print("TESTING ATS API DETECTION")
        print("="*30)
        jobs_ats = toolkit.fetch_from_vendor(test_url)
        
        # Test JSON-LD (might find something)
        print("\n" + "="*30)
        print("TESTING JSON-LD DETECTION")
        print("="*30)
        jobs_jsonld = toolkit.extract_jsonld(test_url)
        
        # Test inline JSON
        print("\n" + "="*30)
        print("TESTING INLINE JSON DETECTION")
        print("="*30)
        jobs_inline = toolkit.extract_inline_json(test_url)
        
        print(f"\n" + "="*50)
        print("MULTI-STRATEGY TEST COMPLETE")
        print(f"ATS API jobs: {len(jobs_ats)}")
        print(f"JSON-LD jobs: {len(jobs_jsonld)}")
        print(f"Inline JSON jobs: {len(jobs_inline)}")
        print(f"Total jobs: {len(jobs_ats) + len(jobs_jsonld) + len(jobs_inline)}")
        print("="*50)
        
    except Exception as e:
        print(f"Error during multi-strategy test: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Test detailed logging
    test_detailed_logging()
    
    # Test multiple strategies
    test_multiple_strategies()
    
    print("\n" + "="*60)
    print("DETAILED LOGGING TEST COMPLETE")
    print("Check the generated log file for complete investigation details!")
    print("="*60)
