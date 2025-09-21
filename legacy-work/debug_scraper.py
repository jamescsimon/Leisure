#!/usr/bin/env python3
"""
Debug Career Scraper - Sequential Processing with Detailed Output
This script processes jobs one company at a time with extensive logging and debugging information.
"""

import json
import time
import logging
import re
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from career_scraper_v3 import CareerScraperV3, JobPosting

# Configure detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('debug_scraper.log')
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ScrapingResult:
    """Result of scraping a single company"""
    company: str
    url: str
    strategy_used: str
    jobs_found: int
    jobs: List[Dict]
    processing_time: float
    errors: List[str]
    debug_info: Dict

class DebugScraper:
    """Debug scraper with detailed output and strategy analysis"""
    
    def __init__(self):
        self.scraper = CareerScraperV3()
        self.results = []
        
        # Company-specific test URLs
        self.test_companies = {
            "Blue Origin": "https://www.blueorigin.com/careers/search?employmentType=Intern",
            "Epic Games": "https://www.epicgames.com/site/en-US/careers/jobs?type=Intern&page=1",
            "Amazon": "https://amazon.jobs/en/search?offset=0&result_limit=10&sort=relevant&category%5B%5D=software-development&job_type%5B%5D=Part-Time&country%5B%5D=USA&distanceType=Mi&radius=24km&latitude=&longitude=&loc_group_id=&loc_query=&base_query=&city=&country=&region=&county=&query_options=&",
            "TikTok": "https://lifeattiktok.com/search?recruitment_id_list=202%2C301&job_category_id_list=&subject_id_list=7391494724038953254&location_code_list=CT_247%2CCT_221%2CCT_94%2CCT_104%2CCT_114%2CCT_75%2CCT_1103355%2CCT_130%2CCT_157%2CCT_233&keyword=&limit=12&offset=0",
            "Tesla": "https://www.tesla.com/careers/search/?site=US&department=ai-robotics&type=intern",
            "Stripe": "https://boards.greenhouse.io/stripe"
        }
    
    def debug_company(self, company_name: str, url: str) -> ScrapingResult:
        """Debug a single company with detailed analysis"""
        print(f"\n{'='*80}")
        print(f"🔍 DEBUGGING: {company_name}")
        print(f"🌐 URL: {url}")
        print(f"{'='*80}")
        
        start_time = time.time()
        errors = []
        debug_info = {}
        
        try:
            # Step 1: ATS API Detection
            print(f"\n📡 Step 1: Checking ATS API...")
            ats_jobs = self.scraper._check_ats_api(url)
            debug_info['ats_api_jobs'] = len(ats_jobs)
            if ats_jobs:
                print(f"✅ Found {len(ats_jobs)} jobs via ATS API")
                for job in ats_jobs[:3]:
                    print(f"   • {job.title} at {job.company} ({job.location})")
                return self._create_result(company_name, url, "ats_api", ats_jobs, time.time() - start_time, errors, debug_info)
            else:
                print(f"❌ No ATS API found")
            
            # Step 2: HTML Fetching
            print(f"\n🌐 Step 2: Fetching HTML...")
            try:
                response = self.scraper.session.get(url, timeout=10)
                response.raise_for_status()
                html = response.text
                debug_info['html_length'] = len(html)
                debug_info['response_status'] = response.status_code
                print(f"✅ HTML fetched successfully ({len(html)} characters)")
            except Exception as e:
                print(f"❌ HTML fetch failed: {e}")
                errors.append(f"HTML fetch failed: {e}")
                if "403" in str(e) or "Forbidden" in str(e):
                    print(f"🔄 Skipping to JavaScript rendering due to 403 error")
                    js_jobs = self.scraper._parse_with_playwright(url)
                    debug_info['javascript_jobs'] = len(js_jobs)
                    if js_jobs:
                        print(f"✅ Found {len(js_jobs)} jobs via JavaScript")
                        for job in js_jobs[:3]:
                            print(f"   • {job.title} at {job.company} ({job.location})")
                        return self._create_result(company_name, url, "javascript", js_jobs, time.time() - start_time, errors, debug_info)
                return self._create_result(company_name, url, "failed", [], time.time() - start_time, errors, debug_info)
            
            # Step 3: JSON-LD Detection
            print(f"\n📋 Step 3: Checking JSON-LD...")
            jsonld_jobs = self.scraper._parse_json_ld(html, url)
            debug_info['jsonld_jobs'] = len(jsonld_jobs)
            if jsonld_jobs:
                print(f"✅ Found {len(jsonld_jobs)} jobs via JSON-LD")
                for job in jsonld_jobs[:3]:
                    print(f"   • {job.title} at {job.company} ({job.location})")
                return self._create_result(company_name, url, "jsonld", jsonld_jobs, time.time() - start_time, errors, debug_info)
            else:
                print(f"❌ No JSON-LD found")
            
            # Step 4: Inline JSON Detection
            print(f"\n🔍 Step 4: Checking inline JSON...")
            inline_jobs = self.scraper._parse_inline_json(html, url)
            debug_info['inline_json_jobs'] = len(inline_jobs)
            if inline_jobs:
                print(f"✅ Found {len(inline_jobs)} jobs via inline JSON")
                for job in inline_jobs[:3]:
                    print(f"   • {job.title} at {job.company} ({job.location})")
                return self._create_result(company_name, url, "inline_json", inline_jobs, time.time() - start_time, errors, debug_info)
            else:
                print(f"❌ No inline JSON found")
            
            # Step 5: Static HTML Parsing
            print(f"\n🏗️ Step 5: Static HTML parsing...")
            html_jobs = self.scraper._parse_static_html(html, url)
            debug_info['static_html_jobs'] = len(html_jobs)
            if html_jobs:
                print(f"✅ Found {len(html_jobs)} jobs via static HTML")
                for job in html_jobs[:3]:
                    print(f"   • {job.title} at {job.company} ({job.location})")
                return self._create_result(company_name, url, "static_html", html_jobs, time.time() - start_time, errors, debug_info)
            else:
                print(f"❌ No jobs found in static HTML")
            
            # Step 6: JavaScript Rendering
            print(f"\n🤖 Step 6: JavaScript rendering...")
            js_jobs = self.scraper._parse_with_playwright(url)
            debug_info['javascript_jobs'] = len(js_jobs)
            if js_jobs:
                print(f"✅ Found {len(js_jobs)} jobs via JavaScript")
                for job in js_jobs[:3]:
                    print(f"   • {job.title} at {job.company} ({job.location})")
                return self._create_result(company_name, url, "javascript", js_jobs, time.time() - start_time, errors, debug_info)
            else:
                print(f"❌ No jobs found via JavaScript")
            
            return self._create_result(company_name, url, "none", [], time.time() - start_time, errors, debug_info)
            
        except Exception as e:
            errors.append(f"Unexpected error: {e}")
            logger.error(f"Error debugging {company_name}: {e}", exc_info=True)
            return self._create_result(company_name, url, "error", [], time.time() - start_time, errors, debug_info)
    
    def _create_result(self, company: str, url: str, strategy: str, jobs: List[JobPosting], 
                      processing_time: float, errors: List[str], debug_info: Dict) -> ScrapingResult:
        """Create a ScrapingResult object"""
        return ScrapingResult(
            company=company,
            url=url,
            strategy_used=strategy,
            jobs_found=len(jobs),
            jobs=[asdict(job) for job in jobs],
            processing_time=processing_time,
            errors=errors,
            debug_info=debug_info
        )
    
    def analyze_html_structure(self, company_name: str, url: str):
        """Analyze HTML structure for debugging"""
        print(f"\n🔬 HTML Structure Analysis for {company_name}")
        print(f"{'='*60}")
        
        try:
            response = self.scraper.session.get(url, timeout=10)
            response.raise_for_status()
            html = response.text
            
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Look for common job-related patterns
            patterns = {
                'job_links': soup.find_all('a', href=re.compile(r'/jobs/|/careers/')),
                'job_cards': soup.find_all(['div', 'article'], class_=re.compile(r'job|position|opening', re.I)),
                'json_ld': soup.find_all('script', {'type': 'application/ld+json'}),
                'inline_json': soup.find_all('script', string=re.compile(r'__NEXT_DATA__|__INITIAL_STATE__|"jobs"')),
                'workday_links': soup.find_all('a', href=re.compile(r'workdayjobs\.com')),
                'greenhouse_links': soup.find_all('a', href=re.compile(r'greenhouse\.io')),
                'lever_links': soup.find_all('a', href=re.compile(r'lever\.co'))
            }
            
            for pattern_name, elements in patterns.items():
                print(f"\n📊 {pattern_name.replace('_', ' ').title()}: {len(elements)} found")
                if elements:
                    for i, elem in enumerate(elements[:3]):
                        if hasattr(elem, 'get_text'):
                            text = elem.get_text(strip=True)[:100]
                        else:
                            text = str(elem)[:100]
                        print(f"   {i+1}. {text}...")
            
            # Check for specific company patterns
            if 'blueorigin' in url.lower():
                workday_links = soup.find_all('a', href=re.compile(r'blueorigin\.wd5\.myworkdayjobs\.com'))
                print(f"\n🔵 Blue Origin Workday Links: {len(workday_links)}")
                for link in workday_links[:3]:
                    title_elem = link.find('span', class_=re.compile(r'title'))
                    if title_elem:
                        print(f"   • {title_elem.get_text(strip=True)}")
            
            elif 'epicgames' in url.lower():
                epic_links = soup.find_all('a', href=re.compile(r'/careers/jobs/'))
                print(f"\n🎮 Epic Games Job Links: {len(epic_links)}")
                for link in epic_links[:3]:
                    print(f"   • {link.get_text(strip=True)}")
            
            elif 'amazon' in url.lower():
                amazon_links = soup.find_all('a', href=re.compile(r'amazon\.jobs'))
                print(f"\n📦 Amazon Job Links: {len(amazon_links)}")
                for link in amazon_links[:3]:
                    print(f"   • {link.get_text(strip=True)}")
            
        except Exception as e:
            print(f"❌ HTML analysis failed: {e}")
    
    def run_debug_session(self, company_name: Optional[str] = None):
        """Run a debug session for one or all companies"""
        if company_name:
            if company_name in self.test_companies:
                url = self.test_companies[company_name]
                print(f"🎯 Debugging specific company: {company_name}")
                
                # HTML Structure Analysis
                self.analyze_html_structure(company_name, url)
                
                # Debug scraping
                result = self.debug_company(company_name, url)
                self.results.append(result)
                
                # Summary
                self.print_summary([result])
            else:
                print(f"❌ Company '{company_name}' not found. Available: {list(self.test_companies.keys())}")
        else:
            print(f"🚀 Running debug session for all companies")
            for company, url in self.test_companies.items():
                result = self.debug_company(company, url)
                self.results.append(result)
                time.sleep(2)  # Be polite
            
            self.print_summary(self.results)
    
    def print_summary(self, results: List[ScrapingResult]):
        """Print a summary of results"""
        print(f"\n{'='*80}")
        print(f"📊 DEBUG SESSION SUMMARY")
        print(f"{'='*80}")
        
        total_jobs = sum(r.jobs_found for r in results)
        successful_companies = [r for r in results if r.jobs_found > 0]
        
        print(f"\n📈 Overall Results:")
        print(f"   • Total companies tested: {len(results)}")
        print(f"   • Successful companies: {len(successful_companies)}")
        print(f"   • Total jobs found: {total_jobs}")
        
        print(f"\n🏢 Company Breakdown:")
        for result in results:
            status = "✅" if result.jobs_found > 0 else "❌"
            print(f"   {status} {result.company}: {result.jobs_found} jobs via {result.strategy_used} ({result.processing_time:.2f}s)")
            if result.errors:
                print(f"      Errors: {', '.join(result.errors)}")
        
        print(f"\n🔧 Strategy Analysis:")
        strategies = {}
        for result in results:
            strategy = result.strategy_used
            if strategy not in strategies:
                strategies[strategy] = {'count': 0, 'jobs': 0}
            strategies[strategy]['count'] += 1
            strategies[strategy]['jobs'] += result.jobs_found
        
        for strategy, data in strategies.items():
            print(f"   • {strategy}: {data['count']} companies, {data['jobs']} total jobs")
        
        # Save detailed results
        self.save_debug_results()
    
    def save_debug_results(self):
        """Save debug results to file"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"debug_results_{timestamp}.json"
        
        results_data = {
            "timestamp": timestamp,
            "total_companies": len(self.results),
            "total_jobs": sum(r.jobs_found for r in self.results),
            "results": [asdict(result) for result in self.results]
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Detailed results saved to: {filename}")

def main():
    """Main function"""
    import sys
    import re
    
    debug_scraper = DebugScraper()
    
    if len(sys.argv) > 1:
        company_name = sys.argv[1]
        debug_scraper.run_debug_session(company_name)
    else:
        print("🔍 Debug Career Scraper - Running All Companies")
        debug_scraper.run_debug_session()

if __name__ == "__main__":
    main()
