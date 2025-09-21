#!/usr/bin/env python3
"""
Example usage of the Career Investigation Toolkit

This script demonstrates how to use the toolkit for various investigation scenarios.
"""

from career_investigation_toolkit import CareerInvestigationToolkit

def example_single_url():
    """Example: Investigate a single company career page"""
    print("=== SINGLE URL INVESTIGATION ===")
    
    toolkit = CareerInvestigationToolkit()
    
    # Investigate Stripe's career page
    url = "https://jobs.stripe.com"
    report = toolkit.investigate_url(url)
    
    # Save results
    toolkit.save_results({'url_reports': [report]})
    
    print(f"Investigation complete! Found {report['total_jobs']} jobs.")
    return report

def example_multiple_urls():
    """Example: Investigate multiple company career pages"""
    print("\n=== MULTIPLE URL INVESTIGATION ===")
    
    toolkit = CareerInvestigationToolkit()
    
    # List of companies to investigate
    urls = [
        "https://jobs.stripe.com",
        "https://careers.google.com",
        "https://jobs.netflix.com",
        "https://careers.spotify.com",
        "https://jobs.lever.co/github"
    ]
    
    # Investigate all URLs
    overall_report = toolkit.investigate_all(urls)
    
    # Save comprehensive results
    toolkit.save_results(overall_report)
    
    print(f"Mass investigation complete!")
    print(f"Total URLs: {overall_report['summary']['total_urls']}")
    print(f"Successful: {overall_report['summary']['successful_urls']}")
    print(f"Total Jobs: {overall_report['summary']['total_jobs']}")
    
    return overall_report

def example_custom_investigation():
    """Example: Custom investigation with specific analysis"""
    print("\n=== CUSTOM INVESTIGATION ===")
    
    toolkit = CareerInvestigationToolkit()
    
    # URLs from your existing project
    test_urls = [
        "https://www.blueorigin.com/careers/search?employmentType=Intern",
        "https://www.epicgames.com/site/en-US/careers/jobs?type=Intern&page=1",
        "https://www.tesla.com/careers/search/?site=US&department=ai-robotics&type=intern",
        "https://amazon.jobs/en/search?offset=0&result_limit=10&sort=relevant&category%5B%5D=software-development"
    ]
    
    results = []
    
    for url in test_urls:
        print(f"\n--- Investigating: {url} ---")
        try:
            report = toolkit.investigate_url(url)
            results.append(report)
            
            # Print quick summary
            print(f"✅ {report['company']}: {report['total_jobs']} jobs found")
            if report['successful_strategies']:
                print(f"   Working strategies: {', '.join(report['successful_strategies'])}")
            if report['failed_strategies']:
                print(f"   Failed strategies: {', '.join(report['failed_strategies'])}")
                
        except Exception as e:
            print(f"❌ Error investigating {url}: {str(e)}")
    
    # Create overall report
    overall_report = {
        'timestamp': toolkit._get_timestamp(),
        'total_urls': len(test_urls),
        'url_reports': results,
        'summary': {
            'total_jobs': sum(r['total_jobs'] for r in results),
            'successful_urls': len([r for r in results if r['total_jobs'] > 0]),
            'failed_urls': len([r for r in results if r['total_jobs'] == 0])
        }
    }
    
    toolkit.save_results(overall_report)
    return overall_report

def example_strategy_testing():
    """Example: Test specific strategies on known URLs"""
    print("\n=== STRATEGY TESTING ===")
    
    toolkit = CareerInvestigationToolkit()
    
    # Test ATS API detection
    print("Testing ATS API detection:")
    ats_urls = [
        "https://jobs.stripe.com",  # Greenhouse
        "https://jobs.lever.co/github",  # Lever
        "https://jobs.ashbyhq.com/notion",  # Ashby
    ]
    
    for url in ats_urls:
        print(f"\n🔍 Testing: {url}")
        jobs = toolkit.fetch_from_vendor(url)
        print(f"   Result: {len(jobs)} jobs found via ATS API")
    
    # Test JSON-LD detection
    print("\n\nTesting JSON-LD detection:")
    jsonld_urls = [
        "https://careers.google.com",
        "https://jobs.netflix.com"
    ]
    
    for url in jsonld_urls:
        print(f"\n🔍 Testing: {url}")
        jobs = toolkit.extract_jsonld(url)
        print(f"   Result: {len(jobs)} jobs found via JSON-LD")

def main():
    """Run all examples"""
    print("Career Investigation Toolkit - Example Usage")
    print("=" * 50)
    
    # Run examples
    try:
        # Single URL example
        single_report = example_single_url()
        
        # Multiple URLs example
        multi_report = example_multiple_urls()
        
        # Custom investigation
        custom_report = example_custom_investigation()
        
        # Strategy testing
        example_strategy_testing()
        
        print("\n" + "=" * 50)
        print("All examples completed successfully!")
        print("Check the generated files for detailed results:")
        print("- investigation_*.log (detailed logs)")
        print("- investigation_report_*.json (complete data)")
        print("- jobs_*.csv (job listings)")
        
    except Exception as e:
        print(f"Error running examples: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
