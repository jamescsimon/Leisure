#!/usr/bin/env python3
"""
Enhanced Career Scraper V3 - Multi-Step Discovery Approach
Following the comprehensive guide in updates.md

This scraper implements a discovery-first approach:
1. ATS API Detection (Lever, Greenhouse, Workday, etc.)
2. JSON-LD JobPosting Schema
3. Inline JSON Extraction
4. Static HTML Parsing
5. JavaScript Rendering (Playwright)
"""

import requests
import json
import re
import time
import logging
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class JobPosting:
    """Standardized job posting schema"""
    url: str
    title: str
    company: str
    location: str
    description: str = ""
    employment_type: str = ""
    date_posted: str = ""
    apply_url: str = ""
    raw_content: str = ""
    source: str = ""  # 'ats_api', 'json_ld', 'inline_json', 'html', 'playwright'

class CareerScraperV3:
    """Enhanced career scraper with discovery-first approach"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.driver = None
        
        # ATS API patterns
        self.ats_patterns = {
            'lever': {
                'pattern': r'jobs\.lever\.co/([^/]+)',
                'api_url': 'https://api.lever.co/v0/postings/{company}?mode=json',
                'headers': {}
            },
            'greenhouse': {
                'pattern': r'boards\.greenhouse\.io/([^/]+)',
                'api_url': 'https://boards-api.greenhouse.io/v1/boards/{company}/jobs',
                'headers': {}
            },
            'ashby': {
                'pattern': r'jobs\.ashbyhq\.com/([^/]+)',
                'api_url': 'https://jobs.ashbyhq.com/{company}.json',
                'headers': {}
            },
            'smartrecruiters': {
                'pattern': r'careers\.smartrecruiters\.com/([^/]+)',
                'api_url': 'https://api.smartrecruiters.com/v1/companies/{company}/postings',
                'headers': {}
            },
            'workday': {
                'pattern': r'([^/]+)\.myworkdayjobs\.com',
                'api_url': 'https://{company}.myworkdayjobs.com/wday/cxs/{company}/jobs',
                'headers': {'Accept': 'application/json'}
            },
            'icims': {
                'pattern': r'([^/]+)\.icims\.com',
                'api_url': 'https://{company}.icims.com/jobs/search',
                'headers': {'Accept': 'application/json'}
            },
            'bamboohr': {
                'pattern': r'([^/]+)\.bamboohr\.com',
                'api_url': 'https://{company}.bamboohr.com/careers/',
                'headers': {}
            }
        }
    
    def scrape_career_url(self, url: str) -> List[JobPosting]:
        """
        Main scraping method that follows the discovery-first approach
        """
        logger.info(f"Starting discovery phase for: {url}")
        
        # Step 1: Check for ATS API
        jobs = self._check_ats_api(url)
        if jobs:
            logger.info(f"Found {len(jobs)} jobs via ATS API")
            return jobs
        
        # Step 2: Fetch HTML and check for JSON-LD
        html = ""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            html = response.text
        except Exception as e:
            logger.warning(f"Failed to fetch HTML for {url}: {e}")
            # If we get a 403 or other error, skip to JavaScript rendering
            if "403" in str(e) or "Forbidden" in str(e):
                logger.info("Skipping to JavaScript rendering due to 403 error")
                jobs = self._parse_with_playwright(url)
                if jobs:
                    logger.info(f"Found {len(jobs)} jobs via JavaScript rendering")
                    return jobs
            return []
        
        # Step 3: Check for JSON-LD JobPosting schema
        jobs = self._parse_json_ld(html, url)
        if jobs:
            logger.info(f"Found {len(jobs)} jobs via JSON-LD")
            return jobs
        
        # Step 4: Check for inline JSON
        jobs = self._parse_inline_json(html, url)
        if jobs:
            logger.info(f"Found {len(jobs)} jobs via inline JSON")
            return jobs
        
        # Step 5: Static HTML parsing
        jobs = self._parse_static_html(html, url)
        if jobs:
            logger.info(f"Found {len(jobs)} jobs via static HTML")
            return jobs
        
        # Step 6: JavaScript rendering fallback
        jobs = self._parse_with_playwright(url)
        if jobs:
            logger.info(f"Found {len(jobs)} jobs via JavaScript rendering")
            return jobs
        
        # Step 7: Force JavaScript for known JS-heavy sites
        company = self._extract_company_from_url(url).lower()
        if any(js_site in company for js_site in ['amazon', 'epic', 'tiktok', 'tesla']):
            logger.info(f"Force JavaScript rendering for {company}")
            jobs = self._parse_with_playwright(url)
            if jobs:
                logger.info(f"Found {len(jobs)} jobs via forced JavaScript")
                return jobs
        
        logger.warning(f"No jobs found for {url}")
        return []
    
    def _check_ats_api(self, url: str) -> List[JobPosting]:
        """Check if URL matches known ATS patterns and fetch from API"""
        for ats_name, config in self.ats_patterns.items():
            match = re.search(config['pattern'], url)
            if match:
                company = match.group(1)
                api_url = config['api_url'].format(company=company)
                
                try:
                    logger.info(f"Trying {ats_name} API: {api_url}")
                    
                    # Use custom headers if specified
                    headers = self.session.headers.copy()
                    headers.update(config.get('headers', {}))
                    
                    response = self.session.get(api_url, headers=headers, timeout=10)
                    response.raise_for_status()
                    data = response.json()
                    
                    return self._parse_ats_data(data, ats_name, url)
                    
                except Exception as e:
                    logger.warning(f"ATS API {ats_name} failed: {e}")
                    continue
        
        return []
    
    def _parse_ats_data(self, data: Dict, ats_name: str, base_url: str) -> List[JobPosting]:
        """Parse ATS API response data"""
        jobs = []
        
        if ats_name == 'lever':
            for job in data:
                jobs.append(JobPosting(
                    url=job.get('hostedUrl', ''),
                    title=job.get('text', ''),
                    company=job.get('categories', {}).get('team', ''),
                    location=job.get('categories', {}).get('location', ''),
                    description=job.get('description', ''),
                    employment_type=job.get('categories', {}).get('commitment', ''),
                    date_posted=job.get('createdAt', ''),
                    apply_url=job.get('applyUrl', ''),
                    source='ats_api'
                ))
        
        elif ats_name == 'greenhouse':
            for job in data.get('jobs', []):
                jobs.append(JobPosting(
                    url=job.get('absolute_url', ''),
                    title=job.get('title', ''),
                    company=job.get('company', {}).get('name', ''),
                    location=job.get('location', {}).get('name', ''),
                    description=job.get('content', ''),
                    employment_type=job.get('type', ''),
                    date_posted=job.get('created_at', ''),
                    apply_url=job.get('absolute_url', ''),
                    source='ats_api'
                ))
        
        elif ats_name == 'ashby':
            for job in data.get('jobs', []):
                jobs.append(JobPosting(
                    url=job.get('url', ''),
                    title=job.get('title', ''),
                    company=job.get('company', {}).get('name', ''),
                    location=job.get('location', ''),
                    description=job.get('description', ''),
                    employment_type=job.get('employmentType', ''),
                    date_posted=job.get('createdAt', ''),
                    apply_url=job.get('url', ''),
                    source='ats_api'
                ))
        
        elif ats_name == 'smartrecruiters':
            for job in data.get('content', []):
                jobs.append(JobPosting(
                    url=job.get('refNumber', ''),
                    title=job.get('name', ''),
                    company=job.get('company', {}).get('name', ''),
                    location=job.get('location', {}).get('city', ''),
                    description=job.get('jobAd', {}).get('sections', {}).get('jobDescription', {}).get('text', ''),
                    employment_type=job.get('typeOfEmployment', ''),
                    date_posted=job.get('createdOn', ''),
                    apply_url=job.get('refNumber', ''),
                    source='ats_api'
                ))
        
        elif ats_name == 'workday':
            # Workday has a complex structure, this is a simplified parser
            for job in data.get('jobPostings', []):
                jobs.append(JobPosting(
                    url=job.get('externalPath', ''),
                    title=job.get('title', ''),
                    company=job.get('company', ''),
                    location=job.get('locationsText', ''),
                    description=job.get('jobDescription', ''),
                    employment_type=job.get('employmentType', ''),
                    date_posted=job.get('postedOn', ''),
                    apply_url=job.get('externalPath', ''),
                    source='ats_api'
                ))
        
        return jobs
    
    def _parse_json_ld(self, html: str, base_url: str) -> List[JobPosting]:
        """Parse JSON-LD JobPosting schema from HTML"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        for script in soup.find_all('script', {'type': 'application/ld+json'}):
            try:
                data = json.loads(script.string)
                
                # Handle both single objects and arrays
                if isinstance(data, list):
                    for item in data:
                        if item.get('@type') == 'JobPosting':
                            jobs.append(self._extract_jobposting_data(item, base_url))
                elif data.get('@type') == 'JobPosting':
                    jobs.append(self._extract_jobposting_data(data, base_url))
                    
            except (json.JSONDecodeError, KeyError) as e:
                logger.debug(f"Failed to parse JSON-LD: {e}")
                continue
        
        return jobs
    
    def _extract_jobposting_data(self, data: Dict, base_url: str) -> JobPosting:
        """Extract job data from JSON-LD JobPosting schema"""
        return JobPosting(
            url=data.get('url', ''),
            title=data.get('title', ''),
            company=data.get('hiringOrganization', {}).get('name', ''),
            location=data.get('jobLocation', {}).get('address', {}).get('addressLocality', ''),
            description=data.get('description', ''),
            employment_type=data.get('employmentType', ''),
            date_posted=data.get('datePosted', ''),
            apply_url=data.get('url', ''),
            source='json_ld'
        )
    
    def _parse_inline_json(self, html: str, base_url: str) -> List[JobPosting]:
        """Parse inline JSON data from HTML"""
        jobs = []
        
        # Common patterns for inline job data
        patterns = [
            r'__NEXT_DATA__\s*=\s*({.+?});',
            r'__INITIAL_STATE__\s*=\s*({.+?});',
            r'"jobs"\s*:\s*(\[.+?\])',
            r'window\.__JOBS__\s*=\s*(\[.+?\])'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, html, re.DOTALL)
            for match in matches:
                try:
                    data = json.loads(match)
                    jobs.extend(self._extract_jobs_from_json(data, base_url))
                except json.JSONDecodeError:
                    continue
        
        return jobs
    
    def _extract_jobs_from_json(self, data: Dict, base_url: str) -> List[JobPosting]:
        """Extract jobs from various JSON structures"""
        jobs = []
        
        # Handle different JSON structures
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and any(key in item for key in ['title', 'jobTitle', 'name']):
                    jobs.append(self._create_job_from_dict(item, base_url))
        elif isinstance(data, dict):
            # Look for jobs array in the data
            for key in ['jobs', 'jobListings', 'positions', 'openings']:
                if key in data and isinstance(data[key], list):
                    for item in data[key]:
                        if isinstance(item, dict):
                            jobs.append(self._create_job_from_dict(item, base_url))
        
        return jobs
    
    def _create_job_from_dict(self, data: Dict, base_url: str) -> JobPosting:
        """Create JobPosting from dictionary data"""
        return JobPosting(
            url=data.get('url', data.get('link', data.get('applyUrl', ''))),
            title=data.get('title', data.get('jobTitle', data.get('name', ''))),
            company=data.get('company', data.get('organization', '')),
            location=data.get('location', data.get('city', '')),
            description=data.get('description', data.get('summary', '')),
            employment_type=data.get('employmentType', data.get('type', '')),
            date_posted=data.get('datePosted', data.get('createdAt', '')),
            apply_url=data.get('applyUrl', data.get('url', '')),
            source='inline_json'
        )
    
    def _parse_static_html(self, html: str, base_url: str) -> List[JobPosting]:
        """Parse job listings from static HTML"""
        jobs = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Try company-specific parsing first
        company = self._extract_company_from_url(base_url).lower()
        
        if 'blueorigin' in company or 'blue origin' in base_url.lower():
            jobs = self._parse_blue_origin_html(soup, base_url)
        elif 'epic' in company or 'epicgames' in base_url.lower():
            jobs = self._parse_epic_games_html(soup, base_url)
        elif 'amazon' in company or 'amazon' in base_url.lower():
            jobs = self._parse_amazon_html(soup, base_url)
        elif 'tiktok' in company or 'tiktok' in base_url.lower():
            jobs = self._parse_tiktok_html(soup, base_url)
        else:
            # Generic parsing for unknown sites
            job_selectors = [
                'a[href*="/jobs/"]',
                'a[href*="/careers/"]',
                '.job-listing',
                '.job-card',
                '.position',
                '[data-job]'
            ]
            
            for selector in job_selectors:
                elements = soup.select(selector)
                for element in elements:
                    job = self._extract_job_from_element(element, base_url)
                    if job:
                        jobs.append(job)
        
        return jobs
    
    def _parse_blue_origin_html(self, soup: BeautifulSoup, base_url: str) -> List[JobPosting]:
        """Parse Blue Origin specific HTML structure"""
        jobs = []
        seen_jobs = set()
        
        # Look for job links with Workday pattern
        job_links = soup.find_all('a', href=re.compile(r'blueorigin\.wd5\.myworkdayjobs\.com'))
        
        for link in job_links:
            try:
                job_url = urljoin(base_url, link['href'])
                
                # Skip duplicates
                if job_url in seen_jobs:
                    continue
                seen_jobs.add(job_url)
                
                # Extract job title
                title_elem = link.find('span', class_=re.compile(r'title'))
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    # Clean up title
                    title = re.sub(r'\s+', ' ', title).strip()
                    
                    # Skip navigation links
                    if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign']):
                        continue
                    
                    # Extract location
                    location = "N/A"
                    location_elem = link.find('dd', class_=re.compile(r'fieldDefinition'))
                    if location_elem:
                        location_text = location_elem.get_text(strip=True)
                        # Look for location patterns
                        location_match = re.search(r'(\d+\s+Locations?|[A-Za-z\s]+,\s*[A-Z]{2})', location_text, re.I)
                        if location_match:
                            location = location_match.group(1).strip()
                    
                    jobs.append(JobPosting(
                        url=job_url,
                        title=title,
                        company="Blue Origin",
                        location=location,
                        raw_content=str(link),
                        source='html'
                    ))
                    
            except Exception as e:
                logger.debug(f"Error parsing Blue Origin job link: {e}")
                continue
        
        # Check for page 2 if we found jobs on page 1
        if jobs and 'page=2' not in base_url:
            page2_url = base_url + '&page=2' if '?' in base_url else base_url + '?page=2'
            logger.info(f"Checking for page 2: {page2_url}")
            
            try:
                response = self.session.get(page2_url, timeout=10)
                response.raise_for_status()
                page2_soup = BeautifulSoup(response.text, 'html.parser')
                page2_jobs = self._parse_blue_origin_html(page2_soup, page2_url)
                jobs.extend(page2_jobs)
                logger.info(f"Found {len(page2_jobs)} additional jobs on page 2")
            except Exception as e:
                logger.debug(f"Failed to fetch page 2: {e}")
        
        return jobs
    
    def _parse_epic_games_html(self, soup: BeautifulSoup, base_url: str) -> List[JobPosting]:
        """Parse Epic Games specific HTML structure"""
        jobs = []
        seen_jobs = set()
        
        # Look for job links
        job_links = soup.find_all('a', href=re.compile(r'/careers/jobs/|/jobs/'))
        
        for link in job_links:
            try:
                job_url = urljoin(base_url, link['href'])
                
                # Skip duplicates
                if job_url in seen_jobs:
                    continue
                seen_jobs.add(job_url)
                
                # Get the raw text from the link
                raw_text = link.get_text(strip=True)
                if not raw_text or len(raw_text) < 5:
                    continue
                
                # Extract job title
                title_match = re.search(r'^(.+?)(?=Epic Games)', raw_text)
                if title_match:
                    title = title_match.group(1).strip()
                else:
                    # Fallback: take everything before the first location pattern
                    location_pattern = r'([A-Za-z\s]+,\s*[A-Za-z\s]+)$'
                    title = re.sub(location_pattern, '', raw_text)
                    title = re.sub(r'Epic Games[A-Za-z\s&]*', '', title).strip()
                
                # Clean up title
                title = re.sub(r'\s+', ' ', title).strip()
                
                # Skip navigation links
                if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign', 'join the metaverse']):
                    continue
                
                # Extract location
                location = "N/A"
                if "United Kingdom" in raw_text:
                    uk_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?United Kingdom$', raw_text)
                    if uk_match:
                        city = uk_match.group(1).strip()
                        city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                        if city_match:
                            city = city_match.group(1)
                        location = f"{city}, United Kingdom"
                elif "United States" in raw_text:
                    us_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?United States$', raw_text)
                    if us_match:
                        city = us_match.group(1).strip()
                        city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                        if city_match:
                            city = city_match.group(1)
                        location = f"{city}, United States"
                elif "Canada" in raw_text:
                    ca_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?Canada$', raw_text)
                    if ca_match:
                        city = ca_match.group(1).strip()
                        city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                        if city_match:
                            city = city_match.group(1)
                        location = f"{city}, Canada"
                
                jobs.append(JobPosting(
                    url=job_url,
                    title=title,
                    company="Epic Games",
                    location=location,
                    raw_content=str(link),
                    source='html'
                ))
                
            except Exception as e:
                logger.debug(f"Error parsing Epic Games job link: {e}")
                continue
        
        return jobs
    
    def _parse_amazon_html(self, soup: BeautifulSoup, base_url: str) -> List[JobPosting]:
        """Parse Amazon specific HTML structure"""
        jobs = []
        seen_jobs = set()
        
        # Look for job links with specific pattern
        job_links = soup.find_all('a', href=re.compile(r'/en/jobs/\d+'))
        
        for link in job_links:
            try:
                job_url = link['href']
                if not job_url.startswith('http'):
                    job_url = urljoin(base_url, job_url)
                
                # Skip duplicates
                if job_url in seen_jobs:
                    continue
                seen_jobs.add(job_url)
                
                # Extract job title
                title = link.get_text(strip=True)
                if not title or len(title) < 5:
                    continue
                
                # Skip navigation and non-job content
                if any(skip in title.lower() for skip in ['filter', 'search', 'home', 'teams', 'locations', 'job categories', 'my career', 'my applications', 'account security', 'settings', 'sign out', 'resources', 'disability accommodations', 'benefits', 'inclusive experiences', 'interview tips', 'leadership principles', 'working at amazon', 'faq', 'privacy and data', 'impressum', 'review application status']):
                    continue
                
                # Extract location
                location = "N/A"
                parent = link.parent
                if parent:
                    parent_text = parent.get_text(strip=True)
                    location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?', parent_text)
                    if location_match:
                        location = location_match.group(1).strip()
                
                jobs.append(JobPosting(
                    url=job_url,
                    title=title,
                    company="Amazon",
                    location=location,
                    raw_content=str(link),
                    source='html'
                ))
                
            except Exception as e:
                logger.debug(f"Error parsing Amazon job link: {e}")
                continue
        
        # If no jobs found with specific pattern, return empty list to trigger JavaScript fallback
        if not jobs:
            logger.debug("No Amazon jobs found in static HTML, will try JavaScript")
        
        return jobs
    
    def _parse_tiktok_html(self, soup: BeautifulSoup, base_url: str) -> List[JobPosting]:
        """Parse TikTok specific HTML structure"""
        jobs = []
        seen_jobs = set()
        
        # Look for job elements
        job_elements = soup.find_all(['div', 'article'], class_=re.compile(r'job|position|opening', re.I))
        
        for element in job_elements:
            try:
                # Look for job link
                link = element.find('a', href=True)
                if not link:
                    continue
                
                job_url = urljoin(base_url, link['href'])
                
                # Skip duplicates
                if job_url in seen_jobs:
                    continue
                seen_jobs.add(job_url)
                
                # Extract job title
                title = link.get_text(strip=True)
                if not title or len(title) < 5:
                    continue
                
                # Skip non-job content
                if any(skip in title.lower() for skip in ['cookies', 'privacy', 'legal', 'policy', 'terms']):
                    continue
                
                # Extract location
                location = "N/A"
                location_elem = element.find(text=re.compile(r'location|city|state', re.I))
                if location_elem:
                    location_text = location_elem.strip()
                    location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', location_text)
                    if location_match:
                        location = location_match.group(1).strip()
                
                jobs.append(JobPosting(
                    url=job_url,
                    title=title,
                    company="TikTok",
                    location=location,
                    raw_content=str(element),
                    source='html'
                ))
                
            except Exception as e:
                logger.debug(f"Error parsing TikTok job element: {e}")
                continue
        
        return jobs
    
    def _extract_job_from_element(self, element, base_url: str) -> Optional[JobPosting]:
        """Extract job data from HTML element"""
        try:
            # Get URL
            url = element.get('href', '')
            if url and not url.startswith('http'):
                url = urljoin(base_url, url)
            
            # Get title
            title = element.get_text(strip=True)
            if not title or len(title) < 5:
                return None
            
            # Skip navigation elements
            if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign']):
                return None
            
            # Extract location from parent or sibling elements
            location = self._extract_location_from_element(element)
            
            return JobPosting(
                url=url,
                title=title,
                company=self._extract_company_from_url(base_url),
                location=location,
                raw_content=str(element),
                source='html'
            )
            
        except Exception as e:
            logger.debug(f"Failed to extract job from element: {e}")
            return None
    
    def _extract_location_from_element(self, element) -> str:
        """Extract location from element or its parents"""
        # Look for location in the element itself
        location_text = element.get_text(strip=True)
        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', location_text)
        if location_match:
            return location_match.group(1).strip()
        
        # Look in parent elements
        parent = element.parent
        for _ in range(3):  # Check up to 3 levels up
            if parent:
                parent_text = parent.get_text(strip=True)
                location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', parent_text)
                if location_match:
                    return location_match.group(1).strip()
                parent = parent.parent
        
        return "N/A"
    
    def _extract_company_from_url(self, url: str) -> str:
        """Extract company name from URL"""
        domain = urlparse(url).netloc
        # Remove common prefixes
        company = domain.replace('www.', '').replace('careers.', '').replace('jobs.', '')
        # Take the first part before the first dot
        company = company.split('.')[0]
        return company.title()
    
    def _parse_with_playwright(self, url: str) -> List[JobPosting]:
        """Fallback to Playwright for JavaScript-heavy sites"""
        # For now, we'll use Selenium as we don't have Playwright installed
        return self._parse_with_selenium(url)
    
    def _parse_with_selenium(self, url: str) -> List[JobPosting]:
        """Use Selenium for JavaScript rendering"""
        jobs = []
        
        try:
            if not self.driver:
                self._init_selenium()
            
            self.driver.get(url)
            time.sleep(5)  # Wait for page to load
            
            # Try company-specific Selenium parsing
            company = self._extract_company_from_url(url).lower()
            
            if 'epic' in company or 'epicgames' in url.lower():
                jobs = self._parse_epic_games_selenium()
            elif 'amazon' in company or 'amazon' in url.lower():
                jobs = self._parse_amazon_selenium()
            elif 'tiktok' in company or 'tiktok' in url.lower():
                jobs = self._parse_tiktok_selenium()
            else:
                # Generic Selenium parsing
                job_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/jobs/"], a[href*="/careers/"], .job-listing, .job-card')
                
                for element in job_elements:
                    try:
                        job_url = element.get_attribute('href') or ''
                        title = element.text.strip()
                        
                        if title and len(title) > 5:
                            jobs.append(JobPosting(
                                url=job_url,
                                title=title,
                                company=self._extract_company_from_url(job_url),
                                location=self._extract_location_from_selenium_element(element),
                                raw_content=element.get_attribute('outerHTML'),
                                source='playwright'
                            ))
                    except Exception as e:
                        logger.debug(f"Failed to extract job from Selenium element: {e}")
                        continue
                    
        except Exception as e:
            logger.error(f"Selenium parsing failed for {url}: {e}")
        
        return jobs
    
    def _parse_epic_games_selenium(self) -> List[JobPosting]:
        """Parse Epic Games with Selenium"""
        jobs = []
        seen_jobs = set()
        
        try:
            # Wait for job elements to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href*="/careers/jobs/"]'))
            )
            
            job_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/careers/jobs/"]')
            
            for link in job_links:
                try:
                    job_url = link.get_attribute('href')
                    if not job_url or job_url in seen_jobs:
                        continue
                    seen_jobs.add(job_url)
                    
                    # Get the raw text from the link
                    raw_text = link.text.strip()
                    if not raw_text or len(raw_text) < 5:
                        continue
                    
                    # Extract job title
                    title_match = re.search(r'^(.+?)(?=Epic Games)', raw_text)
                    if title_match:
                        title = title_match.group(1).strip()
                    else:
                        title = raw_text
                    
                    # Skip navigation links
                    if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign']):
                        continue
                    
                    # Extract location
                    location = "N/A"
                    if "United Kingdom" in raw_text:
                        uk_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?United Kingdom$', raw_text)
                        if uk_match:
                            city = uk_match.group(1).strip()
                            city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                            if city_match:
                                city = city_match.group(1)
                            location = f"{city}, United Kingdom"
                    elif "United States" in raw_text:
                        us_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?United States$', raw_text)
                        if us_match:
                            city = us_match.group(1).strip()
                            city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                            if city_match:
                                city = city_match.group(1)
                            location = f"{city}, United States"
                    elif "Canada" in raw_text:
                        ca_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?Canada$', raw_text)
                        if ca_match:
                            city = ca_match.group(1).strip()
                            city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                            if city_match:
                                city = city_match.group(1)
                            location = f"{city}, Canada"
                    
                    jobs.append(JobPosting(
                        url=job_url,
                        title=title,
                        company="Epic Games",
                        location=location,
                        raw_content=link.get_attribute('outerHTML'),
                        source='playwright'
                    ))
                    
                except Exception as e:
                    logger.debug(f"Error parsing Epic Games Selenium job: {e}")
                    continue
                    
        except TimeoutException:
            logger.warning("Timeout waiting for Epic Games job elements to load")
        except Exception as e:
            logger.error(f"Error in Epic Games Selenium parsing: {e}")
        
        return jobs
    
    def _parse_amazon_selenium(self) -> List[JobPosting]:
        """Parse Amazon with Selenium"""
        jobs = []
        seen_jobs = set()
        
        try:
            # Wait for job elements to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href*="amazon.jobs"]'))
            )
            
            job_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="amazon.jobs"]')
            
            for link in job_links:
                try:
                    job_url = link.get_attribute('href')
                    if not job_url or job_url in seen_jobs:
                        continue
                    seen_jobs.add(job_url)
                    
                    title = link.text.strip()
                    if not title or len(title) < 5:
                        continue
                    
                    # Skip navigation and non-job content
                    if any(skip in title.lower() for skip in ['filter', 'search', 'home', 'teams', 'locations', 'job categories', 'my career', 'my applications', 'account security', 'settings', 'sign out', 'resources', 'disability accommodations', 'benefits', 'inclusive experiences', 'interview tips', 'leadership principles', 'working at amazon', 'faq', 'privacy and data', 'impressum']):
                        continue
                    
                    # Extract location
                    location = "N/A"
                    try:
                        parent = link.find_element(By.XPATH, '..')
                        parent_text = parent.text
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?', parent_text)
                        if location_match:
                            location = location_match.group(1).strip()
                    except:
                        pass
                    
                    jobs.append(JobPosting(
                        url=job_url,
                        title=title,
                        company="Amazon",
                        location=location,
                        raw_content=link.get_attribute('outerHTML'),
                        source='playwright'
                    ))
                    
                except Exception as e:
                    logger.debug(f"Error parsing Amazon Selenium job: {e}")
                    continue
                    
        except TimeoutException:
            logger.warning("Timeout waiting for Amazon job elements to load")
        except Exception as e:
            logger.error(f"Error in Amazon Selenium parsing: {e}")
        
        return jobs
    
    def _parse_tiktok_selenium(self) -> List[JobPosting]:
        """Parse TikTok with Selenium"""
        jobs = []
        seen_jobs = set()
        
        try:
            # Wait for job elements to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href*="/jobs/"]'))
            )
            
            job_elements = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="job"], article[class*="job"], div[class*="position"]')
            
            for element in job_elements:
                try:
                    link = element.find_element(By.CSS_SELECTOR, 'a[href*="/jobs/"]')
                    job_url = link.get_attribute('href')
                    
                    if not job_url or job_url in seen_jobs:
                        continue
                    seen_jobs.add(job_url)
                    
                    title = link.text.strip()
                    if not title or len(title) < 5:
                        continue
                    
                    # Skip non-job content
                    if any(skip in title.lower() for skip in ['cookies', 'privacy', 'legal', 'policy', 'terms']):
                        continue
                    
                    # Extract location
                    location = "N/A"
                    try:
                        location_elem = element.find_element(By.XPATH, './/*[contains(text(), "location") or contains(text(), "city") or contains(text(), "state")]')
                        location_text = location_elem.text.strip()
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', location_text)
                        if location_match:
                            location = location_match.group(1).strip()
                    except:
                        pass
                    
                    jobs.append(JobPosting(
                        url=job_url,
                        title=title,
                        company="TikTok",
                        location=location,
                        raw_content=element.get_attribute('outerHTML'),
                        source='playwright'
                    ))
                    
                except Exception as e:
                    logger.debug(f"Error parsing TikTok Selenium job: {e}")
                    continue
                    
        except TimeoutException:
            logger.warning("Timeout waiting for TikTok job elements to load")
        except Exception as e:
            logger.error(f"Error in TikTok Selenium parsing: {e}")
        
        return jobs
    
    def _extract_location_from_selenium_element(self, element) -> str:
        """Extract location from Selenium element"""
        try:
            # Look for location in the element's text
            text = element.text
            location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', text)
            if location_match:
                return location_match.group(1).strip()
            
            # Look in parent elements
            parent = element.find_element(By.XPATH, '..')
            for _ in range(3):
                try:
                    parent_text = parent.text
                    location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', parent_text)
                    if location_match:
                        return location_match.group(1).strip()
                    parent = parent.find_element(By.XPATH, '..')
                except:
                    break
        except:
            pass
        
        return "N/A"
    
    def _init_selenium(self):
        """Initialize Selenium WebDriver"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        
        self.driver = webdriver.Chrome(options=chrome_options)
    
    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

def main():
    """Main function to test the enhanced scraper"""
    scraper = CareerScraperV3()
    
    # Test URLs
    test_urls = [
        "https://jobs.lever.co/openai",
        "https://boards.greenhouse.io/stripe", 
        "https://www.blueorigin.com/careers/search?employmentType=Intern",
        "https://www.epicgames.com/site/en-US/careers/jobs?type=Intern&page=1",
        "https://amazon.jobs/en/search?offset=0&result_limit=10&sort=relevant&category%5B%5D=software-development&job_type%5B%5D=Part-Time&country%5B%5D=USA&distanceType=Mi&radius=24km&latitude=&longitude=&loc_group_id=&loc_query=&base_query=&city=&country=&region=&county=&query_options=&"
    ]
    
    all_jobs = []
    
    for url in test_urls:
        logger.info(f"Scraping: {url}")
        jobs = scraper.scrape_career_url(url)
        all_jobs.extend(jobs)
        logger.info(f"Found {len(jobs)} jobs")
        time.sleep(2)  # Be polite
    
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
        "total_jobs": len(all_jobs)
    }
    
    with open('career_postings.json/enhanced_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Scraping completed! Found {len(all_jobs)} total jobs")
    scraper.close()

if __name__ == "__main__":
    main()
