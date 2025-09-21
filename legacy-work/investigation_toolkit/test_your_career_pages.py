#!/usr/bin/env python3
"""
Test script using the user's actual 5 career pages from test_career_urls.json
"""

from career_investigation_toolkit import CareerInvestigationToolkit

def test_your_career_pages():
    """Test the investigation toolkit with the user's 5 career pages"""
    
    # Your actual career page URLs
    career_urls = [
        "https://www.blueorigin.com/careers/search?employmentType=Intern",
        "https://lifeattiktok.com/search?recruitment_id_list=202%2C301&job_category_id_list=&subject_id_list=7391494724038953254&location_code_list=CT_247%2CCT_221%2CCT_94%2CCT_104%2CCT_114%2CCT_75%2CCT_1103355%2CCT_130%2CCT_157%2CCT_233&keyword=&limit=12&offset=0",
        "https://www.epicgames.com/site/en-US/careers/jobs?type=Intern&page=1",
        "https://www.tesla.com/careers/search/?site=US&department=ai-robotics&type=intern",
        "https://amazon.jobs/en/search?offset=0&result_limit=10&sort=relevant&category%5B%5D=software-development&job_type%5B%5D=Part-Time&country%5B%5D=USA&distanceType=Mi&radius=24km&latitude=&longitude=&loc_group_id=&loc_query=&base_query=&city=&country=&region=&county=&query_options=&"
    ]
    
    print("Testing Investigation Toolkit with Your 5 Career Pages")
    print("=" * 60)
    
    toolkit = CareerInvestigationToolkit()
    
    # Test each URL individually
    for i, url in enumerate(career_urls, 1):
        company_name = url.split('/')[2].replace('www.', '').split('.')[0].title()
        
        print(f"\n{'='*20} COMPANY {i}/5: {company_name} {'='*20}")
        print(f"URL: {url}")
        
        try:
            # Run full investigation
            report = toolkit.investigate_url(url)
            
            print(f"\n🎯 INVESTIGATION RESULTS FOR {company_name.upper()}:")
            print(f"   Total Jobs Found: {report['total_jobs']}")
            print(f"   Successful Strategies: {', '.join(report['successful_strategies']) if report['successful_strategies'] else 'None'}")
            print(f"   Failed Strategies: {', '.join(report['failed_strategies']) if report['failed_strategies'] else 'None'}")
            
            # Show strategy details
            print(f"\n📊 Strategy Breakdown:")
            for strategy, stats in report['strategies'].items():
                status = "✅ SUCCESS" if stats['successful'] else "❌ FAILED"
                print(f"   {strategy.replace('_', ' ').title()}: {status} ({stats['jobs_found']} jobs)")
                if stats['error']:
                    print(f"      Error: {stats['error']}")
            
            # Show sample jobs if found
            if report['jobs']:
                print(f"\n📋 Sample Jobs Found:")
                for j, job in enumerate(report['jobs'][:3], 1):
                    print(f"   {j}. {job.title} - {job.location}")
                    if hasattr(job, 'apply_url') and job.apply_url:
                        print(f"      URL: {job.apply_url}")
            
        except Exception as e:
            print(f"❌ ERROR investigating {company_name}: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'='*60}")
    print("INVESTIGATION OF YOUR 5 CAREER PAGES COMPLETE")
    print("Check the generated log file for detailed step-by-step analysis!")
    print("="*60)

if __name__ == "__main__":
    test_your_career_pages()
