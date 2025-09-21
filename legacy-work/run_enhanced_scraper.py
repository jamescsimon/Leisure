#!/usr/bin/env python3
"""
Enhanced Career Scraper Runner
Usage: python run_enhanced_scraper.py
"""

import json
import time
from career_scraper_v3 import CareerScraperV3

def main():
    """Run the enhanced career scraper with your URLs"""
    
    # Load URLs from your existing file
    try:
        with open('test_career_urls.json', 'r') as f:
            data = json.load(f)
            urls = data.get('to_test_career_urls', [])
    except FileNotFoundError:
        # Fallback URLs if file doesn't exist
        urls = [
            "https://boards.greenhouse.io/stripe",
            "https://www.blueorigin.com/careers/search?employmentType=Intern",
            "https://www.epicgames.com/site/en-US/careers/jobs?type=Intern&page=1",
            "https://amazon.jobs/en/search?offset=0&result_limit=10&sort=relevant&category%5B%5D=software-development&job_type%5B%5D=Part-Time&country%5B%5D=USA&distanceType=Mi&radius=24km&latitude=&longitude=&loc_group_id=&loc_query=&base_query=&city=&country=&region=&county=&query_options=&"
        ]
    
    print(f"🚀 Starting Enhanced Career Scraper V3")
    print(f"📋 Found {len(urls)} URLs to scrape")
    print("=" * 50)
    
    scraper = CareerScraperV3()
    all_jobs = []
    
    for i, url in enumerate(urls, 1):
        print(f"\n🔍 [{i}/{len(urls)}] Scraping: {url}")
        print("-" * 30)
        
        try:
            jobs = scraper.scrape_career_url(url)
            all_jobs.extend(jobs)
            
            print(f"✅ Found {len(jobs)} jobs")
            
            # Show sample jobs
            for job in jobs[:3]:  # Show first 3 jobs
                print(f"   • {job.title} at {job.company} ({job.location}) [{job.source}]")
            
            if len(jobs) > 3:
                print(f"   ... and {len(jobs) - 3} more jobs")
                
        except Exception as e:
            print(f"❌ Error scraping {url}: {e}")
        
        # Be polite - wait between requests
        if i < len(urls):
            time.sleep(2)
    
    # Save results
    results = {
        "all_career_postings": [
            {
                "url": job.url,
                "job_title": job.title,
                "company": job.company,
                "location": job.location,
                "description": job.description,
                "employment_type": job.employment_type,
                "date_posted": job.date_posted,
                "apply_url": job.apply_url,
                "raw_content": job.raw_content,
                "source": job.source
            }
            for job in all_jobs
        ],
        "scraped_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "total_jobs": len(all_jobs),
        "scraper_version": "v3_enhanced"
    }
    
    # Save to file
    output_file = 'career_postings.json/enhanced_results.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print("\n" + "=" * 50)
    print(f"🎉 Scraping completed!")
    print(f"📊 Total jobs found: {len(all_jobs)}")
    print(f"💾 Results saved to: {output_file}")
    
    # Show summary by source
    sources = {}
    for job in all_jobs:
        source = job.source
        sources[source] = sources.get(source, 0) + 1
    
    print(f"\n📈 Jobs by source:")
    for source, count in sources.items():
        print(f"   • {source}: {count} jobs")
    
    scraper.close()

if __name__ == "__main__":
    main()
