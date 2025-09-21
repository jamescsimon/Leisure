#!/usr/bin/env python3
"""
Career Investigation Toolkit
A comprehensive Python investigation toolkit for scraping company career pages.

This toolkit implements a discovery-first approach with detailed logging and investigation reporting.
Each strategy is tested in order, with comprehensive step-by-step documentation of what was tried,
what was found, and why it succeeded or failed.

Strategies (tested in order):
1. ATS API Detection (Lever, Greenhouse, Ashby, SmartRecruiters, Workday)
2. JSON-LD JobPosting Schema
3. Inline JSON Extraction (__NEXT_DATA__, __INITIAL_STATE__, etc.)
4. Static HTML Parsing (job cards via BeautifulSoup)
5. JavaScript Rendering (Playwright fallback)
"""

import requests
import json
import re
import time
import csv
import logging
from datetime import datetime
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from typing import List, Dict, Optional, Any, Union
from dataclasses import dataclass, asdict
from playwright.sync_api import sync_playwright
import traceback

# Configure detailed logging with custom formatter
class DetailedFormatter(logging.Formatter):
    """Custom formatter for detailed step-by-step logging"""
    
    def format(self, record):
        timestamp = datetime.fromtimestamp(record.created).strftime('%H:%M:%S')
        level_emoji = {
            'INFO': 'ℹ️',
            'DEBUG': '🔍', 
            'WARNING': '⚠️',
            'ERROR': '❌',
            'SUCCESS': '✅'
        }.get(record.levelname, '📝')
        
        # Add indentation for sub-steps
        indent = "  " * getattr(record, 'indent_level', 0)
        return f"{timestamp} {level_emoji} {indent}{record.getMessage()}"

# Set up logger with detailed formatter
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create handlers
console_handler = logging.StreamHandler()
file_handler = logging.FileHandler(f'investigation_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8')

# Set formatters
detailed_formatter = DetailedFormatter()
console_handler.setFormatter(detailed_formatter)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

# Add handlers
logger.addHandler(console_handler)
logger.addHandler(file_handler)

@dataclass
class JobPosting:
    """Normalized job posting schema"""
    company: str
    title: str
    location: str
    employment_type: str = ""
    description_html: str = ""
    apply_url: str = ""
    date_posted: str = ""
    job_id: str = ""
    source_url: str = ""
    extraction_method: str = ""  # Which strategy found this job
    raw_data: Dict = None  # Original raw data for investigation

class CareerInvestigationToolkit:
    """Main investigation toolkit class"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # ATS API patterns
        self.ats_patterns = {
            'lever': {
                'detect': r'lever\.co|api\.lever\.co',
                'api_template': 'https://api.lever.co/v0/postings/{company}?mode=json'
            },
            'greenhouse': {
                'detect': r'greenhouse\.io|boards-api\.greenhouse\.io',
                'api_template': 'https://boards-api.greenhouse.io/v1/boards/{company}/jobs'
            },
            'ashby': {
                'detect': r'ashbyhq\.com|jobs\.ashbyhq\.com',
                'api_template': 'https://jobs.ashbyhq.com/{company}.json'
            },
            'smartrecruiters': {
                'detect': r'smartrecruiters\.com',
                'api_template': 'https://api.smartrecruiters.com/v1/companies/{company}/postings'
            },
            'workday': {
                'detect': r'myworkdayjobs\.com',
                'api_template': 'https://{company}.myworkdayjobs.com/wday/cxs/{company}/jobs'
            }
        }
        
        # JSON extraction patterns
        self.json_patterns = [
            r'__NEXT_DATA__\s*=\s*({.+?});',
            r'__INITIAL_STATE__\s*=\s*({.+?});',
            r'"jobs"\s*:\s*(\[.+?\])',
            r'window\.__INITIAL_DATA__\s*=\s*({.+?});',
            r'window\.jobsData\s*=\s*({.+?});'
        ]
        
        # Initialize detailed logging
        self._setup_detailed_logging()

    def _setup_detailed_logging(self):
        """Set up detailed logging configuration"""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.logger.setLevel(logging.INFO)

    def _log_step(self, message: str, level: int = 0):
        """Log a step with proper indentation"""
        record = logging.LogRecord(
            name=self.logger.name,
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=message,
            args=(),
            exc_info=None
        )
        record.indent_level = level
        self.logger.handle(record)

    def _log_success(self, message: str, level: int = 0):
        """Log a success message"""
        record = logging.LogRecord(
            name=self.logger.name,
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=message,
            args=(),
            exc_info=None
        )
        record.levelname = 'SUCCESS'
        record.indent_level = level
        self.logger.handle(record)

    def _log_error(self, message: str, level: int = 0):
        """Log an error message"""
        record = logging.LogRecord(
            name=self.logger.name,
            level=logging.ERROR,
            pathname="",
            lineno=0,
            msg=message,
            args=(),
            exc_info=None
        )
        record.indent_level = level
        self.logger.handle(record)

    def _log_debug(self, message: str, level: int = 0):
        """Log a debug message"""
        record = logging.LogRecord(
            name=self.logger.name,
            level=logging.DEBUG,
            pathname="",
            lineno=0,
            msg=message,
            args=(),
            exc_info=None
        )
        record.indent_level = level
        self.logger.handle(record)

    def print_header(self, message: str, char: str = "="):
        """Print a formatted header for investigation sections"""
        print(f"\n{char * 80}")
        print(f" {message}")
        print(f"{char * 80}")

    def print_step(self, step_num: int, description: str):
        """Print a formatted step in the investigation"""
        print(f"\n🔍 STEP {step_num}: {description}")
        print("-" * 60)

    def print_result(self, success: bool, message: str, details: str = ""):
        """Print formatted results"""
        icon = "✅" if success else "❌"
        print(f"{icon} {message}")
        if details:
            print(f"   Details: {details}")

    def fetch_from_vendor(self, url: str) -> List[JobPosting]:
        """
        Strategy 1: ATS API Detection
        Attempts to detect and fetch from vendor APIs (Lever, Greenhouse, etc.)
        """
        self._log_step("=" * 80, 0)
        self._log_step("STRATEGY 1: ATS API DETECTION", 0)
        self._log_step("=" * 80, 0)
        self._log_step("Starting ATS API detection process...", 0)
        self._log_step(f"Target URL: {url}", 1)
        
        jobs = []
        detected_vendor = None
        
        # Step 1: Check URL for ATS patterns
        self._log_step("Step 1.1: Analyzing URL for known ATS vendor patterns", 1)
        self._log_step(f"Checking against {len(self.ats_patterns)} known ATS patterns:", 2)
        
        for vendor, config in self.ats_patterns.items():
            self._log_step(f"Checking {vendor.upper()} pattern: {config['detect']}", 2)
            if re.search(config['detect'], url, re.IGNORECASE):
                detected_vendor = vendor
                self._log_success(f"MATCH FOUND: {vendor.upper()} vendor detected in URL", 2)
                break
            else:
                self._log_step(f"No match for {vendor.upper()}", 2)
        
        if not detected_vendor:
            self._log_error("No ATS vendor patterns matched in URL", 1)
            self._log_step("URL does not contain known ATS system indicators", 2)
            self._log_step("This means the site likely uses a custom job board or different ATS", 2)
            return jobs
        
        # Step 2: Extract company identifier
        self._log_step(f"Step 1.2: Extracting company identifier for {detected_vendor.upper()}", 1)
        self._log_step(f"Using extraction logic for {detected_vendor} vendor", 2)
        
        company_id = self._extract_company_id(url, detected_vendor)
        if not company_id:
            self._log_error(f"Could not extract company ID for {detected_vendor}", 1)
            self._log_step(f"URL pattern did not match expected format for {detected_vendor}", 2)
            return jobs
        
        self._log_success(f"Company ID extracted: '{company_id}'", 1)
        self._log_step(f"Extracted from URL using {detected_vendor} pattern matching", 2)
        
        # Step 3: Build API URL
        self._log_step("Step 1.3: Constructing ATS API endpoint URL", 1)
        api_url = self.ats_patterns[detected_vendor]['api_template'].format(company=company_id)
        self._log_step(f"Template: {self.ats_patterns[detected_vendor]['api_template']}", 2)
        self._log_step(f"Constructed API URL: {api_url}", 2)
        
        # Step 4: Make API request
        self._log_step("Step 1.4: Making API request to ATS endpoint", 1)
        self._log_step(f"Request URL: {api_url}", 2)
        self._log_step(f"Request method: GET", 2)
        self._log_step(f"Timeout: 30 seconds", 2)
        self._log_step(f"User-Agent: {self.session.headers['User-Agent'][:50]}...", 2)
        
        try:
            response = self.session.get(api_url, timeout=30)
            
            self._log_step(f"Response received with status code: {response.status_code}", 2)
            self._log_step(f"Response headers: {dict(response.headers)}", 2)
            self._log_step(f"Response size: {len(response.content)} bytes", 2)
            self._log_step(f"Response encoding: {response.encoding}", 2)
            
            response.raise_for_status()
            
            # Step 5: Parse JSON response
            self._log_step("Step 1.5: Parsing JSON response from ATS API", 1)
            self._log_step("Attempting to decode JSON data...", 2)
            
            data = response.json()
            self._log_success("JSON parsing successful", 2)
            self._log_step(f"JSON data type: {type(data)}", 2)
            
            if isinstance(data, dict):
                self._log_step(f"JSON contains {len(data)} top-level keys: {list(data.keys())}", 2)
            elif isinstance(data, list):
                self._log_step(f"JSON contains {len(data)} array items", 2)
            
            self._log_step(f"Full response size: {len(str(data))} characters", 2)
            
            # Step 6: Parse job data
            self._log_step(f"Step 1.6: Parsing job data using {detected_vendor.upper()} format", 1)
            self._log_step(f"Calling _parse_ats_response() with vendor='{detected_vendor}'", 2)
            
            jobs = self._parse_ats_response(data, detected_vendor, url)
            
            if jobs:
                self._log_success(f"SUCCESS: Extracted {len(jobs)} jobs from {detected_vendor.upper()} API", 1)
                self._log_step("Job extraction breakdown:", 2)
                for i, job in enumerate(jobs[:5], 1):  # Show first 5 jobs
                    self._log_step(f"  Job {i}: {job.title} - {job.location}", 2)
                    self._log_step(f"    URL: {job.apply_url}", 3)
                    self._log_step(f"    Company: {job.company}", 3)
                    self._log_step(f"    Employment Type: {job.employment_type}", 3)
                
                if len(jobs) > 5:
                    self._log_step(f"  ... and {len(jobs) - 5} more jobs", 2)
                
                self._log_step(f"All jobs extracted using method: ats_api_{detected_vendor}", 2)
            else:
                self._log_error("API responded but no jobs found in response", 1)
                self._log_step("This could mean:", 2)
                self._log_step("- The API endpoint is correct but contains no job listings", 2)
                self._log_step("- The response format is different than expected", 2)
                self._log_step("- The company ID extraction was incorrect", 2)
                
        except requests.exceptions.Timeout:
            self._log_error("API request timed out after 30 seconds", 1)
            self._log_step("This could mean the API is slow or unresponsive", 2)
        except requests.exceptions.ConnectionError as e:
            self._log_error(f"Connection error: {str(e)}", 1)
            self._log_step("This could mean the API endpoint is unreachable", 2)
        except requests.exceptions.HTTPError as e:
            self._log_error(f"HTTP error: {str(e)}", 1)
            self._log_step(f"Status code: {response.status_code}", 2)
            if response.status_code == 404:
                self._log_step("This usually means the company ID was incorrect", 2)
            elif response.status_code == 403:
                self._log_step("This usually means the API requires authentication or blocks automated requests", 2)
            elif response.status_code == 429:
                self._log_step("This means the API rate limit was exceeded", 2)
        except json.JSONDecodeError as e:
            self._log_error(f"Invalid JSON response: {str(e)}", 1)
            self._log_step("The API returned non-JSON data (possibly HTML error page)", 2)
            self._log_step(f"Response content preview: {response.text[:200]}...", 2)
        except Exception as e:
            self._log_error(f"Unexpected error: {str(e)}", 1)
            self._log_step("This indicates an unexpected issue in the parsing logic", 2)
            self._log_step(f"Error type: {type(e).__name__}", 2)
        
        self._log_step(f"ATS API detection completed. Jobs found: {len(jobs)}", 0)
        return jobs

    def extract_jsonld(self, url: str) -> List[JobPosting]:
        """
        Strategy 2: JSON-LD JobPosting Schema
        Looks for structured data in <script type="application/ld+json"> tags
        """
        self._log_step("=" * 80, 0)
        self._log_step("STRATEGY 2: JSON-LD JOBPOSTING SCHEMA DETECTION", 0)
        self._log_step("=" * 80, 0)
        self._log_step("Starting JSON-LD structured data detection...", 0)
        self._log_step(f"Target URL: {url}", 1)
        self._log_step("Looking for <script type='application/ld+json'> tags with JobPosting data", 1)
        
        jobs = []
        
        try:
            # Step 1: Fetch page HTML
            self._log_step("Step 2.1: Fetching page HTML content", 1)
            self._log_step(f"Making GET request to: {url}", 2)
            self._log_step("Timeout: 30 seconds", 2)
            
            response = self.session.get(url, timeout=30)
            
            self._log_step(f"Response received with status code: {response.status_code}", 2)
            self._log_step(f"Response size: {len(response.content)} bytes", 2)
            self._log_step(f"Content-Type: {response.headers.get('content-type', 'Unknown')}", 2)
            
            response.raise_for_status()
            
            # Step 2: Parse HTML and find JSON-LD scripts
            self._log_step("Step 2.2: Parsing HTML and searching for JSON-LD script tags", 1)
            self._log_step("Creating BeautifulSoup parser...", 2)
            
            soup = BeautifulSoup(response.text, 'html.parser')
            self._log_step(f"HTML parsed successfully. Total elements: {len(soup.find_all())}", 2)
            
            self._log_step("Searching for <script type='application/ld+json'> tags...", 2)
            scripts = soup.find_all('script', {'type': 'application/ld+json'})
            
            self._log_step(f"Found {len(scripts)} JSON-LD script tags", 1)
            
            if not scripts:
                self._log_error("No JSON-LD script tags found in page", 1)
                self._log_step("This means the site does not use JSON-LD structured data", 2)
                self._log_step("JSON-LD is a standard way to mark up job postings with structured data", 2)
                return jobs
            
            self._log_step("JSON-LD script tags found! Analyzing content...", 2)
            
            # Step 3: Analyze each script tag
            job_postings_found = 0
            valid_jobs_extracted = 0
            
            for i, script in enumerate(scripts):
                self._log_step(f"Step 2.3.{i+1}: Analyzing JSON-LD script tag {i+1}/{len(scripts)}", 1)
                self._log_step(f"Script content length: {len(script.string) if script.string else 0} characters", 2)
                
                if not script.string:
                    self._log_step("Script tag is empty, skipping", 2)
                    continue
                
                self._log_step("Attempting to parse JSON content...", 2)
                
                try:
                    # Parse JSON content
                    data = json.loads(script.string)
                    self._log_success("JSON parsing successful", 2)
                    
                    # Handle different data structures
                    if isinstance(data, dict):
                        self._log_step(f"Script contains single JSON object with keys: {list(data.keys())}", 2)
                        data_list = [data]
                    elif isinstance(data, list):
                        self._log_step(f"Script contains JSON array with {len(data)} items", 2)
                        data_list = data
                    else:
                        self._log_step(f"Script contains unexpected data type: {type(data)}", 2)
                        continue
                    
                    # Look for JobPosting objects
                    self._log_step(f"Searching for JobPosting objects in {len(data_list)} items...", 2)
                    
                    for j, item in enumerate(data_list):
                        if isinstance(item, dict):
                            item_type = item.get('@type', 'Unknown')
                            self._log_step(f"  Item {j+1}: @type = '{item_type}'", 3)
                            
                            if item.get('@type') == 'JobPosting':
                                job_postings_found += 1
                                self._log_success(f"Found JobPosting object #{job_postings_found}!", 3)
                                
                                # Extract job data
                                self._log_step("Extracting job data from JobPosting object...", 3)
                                job = self._parse_jsonld_job(item, url)
                                
                                if job:
                                    jobs.append(job)
                                    valid_jobs_extracted += 1
                                    self._log_success(f"Successfully extracted job: {job.title}", 3)
                                    self._log_step(f"  Location: {job.location}", 4)
                                    self._log_step(f"  Company: {job.company}", 4)
                                    self._log_step(f"  Apply URL: {job.apply_url}", 4)
                                else:
                                    self._log_step("JobPosting object found but failed to extract valid job data", 3)
                        else:
                            self._log_step(f"  Item {j+1}: Not a JSON object (type: {type(item)})", 3)
                                
                except json.JSONDecodeError as e:
                    self._log_error(f"Invalid JSON in script tag {i+1}: {str(e)}", 2)
                    self._log_step("This could mean the script contains malformed JSON", 3)
                    self._log_step(f"Script content preview: {script.string[:100]}...", 3)
                except Exception as e:
                    self._log_error(f"Error parsing script tag {i+1}: {str(e)}", 2)
                    self._log_step(f"Error type: {type(e).__name__}", 3)
            
            # Step 4: Report results
            self._log_step("Step 2.4: JSON-LD analysis complete", 1)
            self._log_step(f"Total JobPosting objects found: {job_postings_found}", 2)
            self._log_step(f"Valid jobs extracted: {valid_jobs_extracted}", 2)
            
            if jobs:
                self._log_success(f"SUCCESS: Found {job_postings_found} JobPosting objects, extracted {len(jobs)} valid jobs", 1)
                self._log_step("Job extraction summary:", 2)
                for i, job in enumerate(jobs[:3], 1):  # Show first 3 jobs
                    self._log_step(f"  Job {i}: {job.title} - {job.location}", 2)
                    self._log_step(f"    Company: {job.company}", 3)
                    self._log_step(f"    Apply URL: {job.apply_url}", 3)
                
                if len(jobs) > 3:
                    self._log_step(f"  ... and {len(jobs) - 3} more jobs", 2)
                
                self._log_step("All jobs extracted using method: json_ld", 2)
            else:
                if job_postings_found > 0:
                    self._log_error(f"Found {job_postings_found} JobPosting objects but failed to extract valid jobs", 1)
                    self._log_step("This could mean:", 2)
                    self._log_step("- The JobPosting objects are missing required fields", 2)
                    self._log_step("- The data structure is different than expected", 2)
                    self._log_step("- There are parsing errors in the extraction logic", 2)
                else:
                    self._log_error("No JobPosting objects found in JSON-LD scripts", 1)
                    self._log_step("This means the site uses JSON-LD but not for job postings", 2)
                    self._log_step("JSON-LD might be used for other structured data (Organization, etc.)", 2)
                    
        except requests.exceptions.RequestException as e:
            self._log_error(f"Failed to fetch page: {str(e)}", 1)
            self._log_step("This could mean the URL is unreachable or the site is down", 2)
        except Exception as e:
            self._log_error(f"Unexpected error: {str(e)}", 1)
            self._log_step("This indicates an unexpected issue in the JSON-LD detection logic", 2)
            self._log_step(f"Error type: {type(e).__name__}", 2)
        
        self._log_step(f"JSON-LD detection completed. Jobs found: {len(jobs)}", 0)
        return jobs

    def extract_inline_json(self, url: str) -> List[JobPosting]:
        """
        Strategy 3: Inline JSON Extraction
        Looks for JavaScript variables containing job data
        """
        self._log_step("=" * 80, 0)
        self._log_step("STRATEGY 3: INLINE JSON BLOB DETECTION", 0)
        self._log_step("=" * 80, 0)
        self._log_step("Starting inline JSON blob detection...", 0)
        self._log_step(f"Target URL: {url}", 1)
        self._log_step("Looking for JavaScript variables containing job data", 1)
        self._log_step("Common patterns: __NEXT_DATA__, __INITIAL_STATE__, window.jobsData, etc.", 1)
        
        jobs = []
        
        try:
            # Step 1: Fetch page HTML
            self._log_step("Step 3.1: Fetching page HTML content", 1)
            self._log_step(f"Making GET request to: {url}", 2)
            self._log_step("Timeout: 30 seconds", 2)
            
            response = self.session.get(url, timeout=30)
            
            self._log_step(f"Response received with status code: {response.status_code}", 2)
            self._log_step(f"Response size: {len(response.content)} bytes", 2)
            self._log_step(f"Content-Type: {response.headers.get('content-type', 'Unknown')}", 2)
            
            response.raise_for_status()
            
            html = response.text
            self._log_step(f"Page HTML fetched successfully. Size: {len(html)} characters", 1)
            
            # Step 2: Search for JSON patterns
            self._log_step("Step 3.2: Searching for known JSON blob patterns", 1)
            self._log_step(f"Testing {len(self.json_patterns)} common JavaScript variable patterns:", 2)
            
            patterns_found = []
            
            for i, pattern in enumerate(self.json_patterns):
                pattern_name = self._get_pattern_name(pattern)
                self._log_step(f"Pattern {i+1}: {pattern_name}", 2)
                self._log_step(f"  Regex: {pattern}", 3)
                
                try:
                    matches = re.findall(pattern, html, re.DOTALL)
                    if matches:
                        patterns_found.append((pattern, matches, pattern_name))
                        self._log_success(f"  Found {len(matches)} matches for {pattern_name}", 3)
                        
                        # Log sample of first match
                        first_match = matches[0]
                        self._log_step(f"  First match preview: {first_match[:100]}...", 3)
                    else:
                        self._log_step(f"  No matches found for {pattern_name}", 3)
                except re.error as e:
                    self._log_error(f"  Regex error in pattern {i+1}: {str(e)}", 3)
            
            self._log_step(f"Pattern search complete. {len(patterns_found)} patterns found matches", 1)
            
            if not patterns_found:
                self._log_error("No inline JSON patterns found in page", 1)
                self._log_step("This means the site doesn't use common JavaScript data patterns", 2)
                self._log_step("The site might use different variable names or load data via AJAX", 2)
                return jobs
            
            # Step 3: Parse found JSON blobs
            self._log_step("Step 3.3: Parsing JSON blobs and extracting job data", 1)
            total_matches = sum(len(matches) for _, matches, _ in patterns_found)
            self._log_step(f"Processing {total_matches} total JSON matches across {len(patterns_found)} patterns", 2)
            
            successful_parses = 0
            job_objects_found = 0
            
            for pattern_idx, (pattern, matches, pattern_name) in enumerate(patterns_found):
                self._log_step(f"Processing pattern {pattern_idx+1}: {pattern_name} ({len(matches)} matches)", 2)
                
                for match_idx, match in enumerate(matches):
                    self._log_step(f"  Parsing match {match_idx+1}/{len(matches)} from {pattern_name}", 3)
                    self._log_step(f"  Match size: {len(match)} characters", 3)
                    
                    try:
                        # Parse JSON
                        self._log_step("  Attempting to parse JSON...", 3)
                        data = json.loads(match)
                        successful_parses += 1
                        self._log_success("  JSON parsing successful", 3)
                        
                        # Log data structure
                        if isinstance(data, dict):
                            self._log_step(f"  JSON object with {len(data)} keys: {list(data.keys())[:10]}", 3)
                        elif isinstance(data, list):
                            self._log_step(f"  JSON array with {len(data)} items", 3)
                        else:
                            self._log_step(f"  JSON data type: {type(data)}", 3)
                        
                        # Extract job-related data
                        self._log_step("  Searching for job-related data...", 3)
                        job_data = self._extract_jobs_from_json(data)
                        
                        if job_data:
                            job_objects_found += len(job_data)
                            self._log_success(f"  Found {len(job_data)} job objects!", 3)
                            
                            # Parse each job
                            for job_idx, job_info in enumerate(job_data):
                                self._log_step(f"    Processing job {job_idx+1}/{len(job_data)}", 4)
                                job = self._parse_inline_job(job_info, url)
                                
                                if job:
                                    jobs.append(job)
                                    self._log_success(f"    Extracted: {job.title} - {job.location}", 4)
                                else:
                                    self._log_step("    Failed to extract valid job data", 4)
                        else:
                            self._log_step("  No job-related data found in this JSON blob", 3)
                                    
                    except json.JSONDecodeError as e:
                        self._log_error(f"  Invalid JSON in match {match_idx+1}: {str(e)[:100]}", 3)
                        self._log_step("  This could mean the regex captured incomplete JSON", 4)
                        self._log_step(f"  Match preview: {match[:200]}...", 4)
                    except Exception as e:
                        self._log_error(f"  Error parsing match {match_idx+1}: {str(e)}", 3)
                        self._log_step(f"  Error type: {type(e).__name__}", 4)
            
            # Step 4: Report results
            self._log_step("Step 3.4: Inline JSON analysis complete", 1)
            self._log_step(f"Total JSON blobs parsed: {successful_parses}/{total_matches}", 2)
            self._log_step(f"Job objects found in JSON: {job_objects_found}", 2)
            self._log_step(f"Valid jobs extracted: {len(jobs)}", 2)
            
            if jobs:
                self._log_success(f"SUCCESS: Extracted {len(jobs)} jobs from inline JSON blobs", 1)
                self._log_step("Job extraction summary:", 2)
                for i, job in enumerate(jobs[:3], 1):  # Show first 3 jobs
                    self._log_step(f"  Job {i}: {job.title} - {job.location}", 2)
                    self._log_step(f"    Company: {job.company}", 3)
                    self._log_step(f"    Apply URL: {job.apply_url}", 3)
                
                if len(jobs) > 3:
                    self._log_step(f"  ... and {len(jobs) - 3} more jobs", 2)
                
                self._log_step("All jobs extracted using method: inline_json", 2)
            else:
                self._log_error("Found JSON blobs but no job data extracted", 1)
                self._log_step("This could mean:", 2)
                self._log_step("- The JSON contains data but not in expected job format", 2)
                self._log_step("- The job data is nested deeper than expected", 2)
                self._log_step("- The parsing logic needs adjustment for this site's format", 2)
                self._log_step("- The JSON contains partial data that needs JavaScript execution", 2)
                
        except requests.exceptions.RequestException as e:
            self._log_error(f"Failed to fetch page: {str(e)}", 1)
            self._log_step("This could mean the URL is unreachable or the site is down", 2)
        except Exception as e:
            self._log_error(f"Unexpected error: {str(e)}", 1)
            self._log_step("This indicates an unexpected issue in the inline JSON detection logic", 2)
            self._log_step(f"Error type: {type(e).__name__}", 2)
        
        self._log_step(f"Inline JSON detection completed. Jobs found: {len(jobs)}", 0)
        return jobs

    def _get_pattern_name(self, pattern: str) -> str:
        """Get a human-readable name for a regex pattern"""
        if '__NEXT_DATA__' in pattern:
            return 'Next.js __NEXT_DATA__'
        elif '__INITIAL_STATE__' in pattern:
            return 'React __INITIAL_STATE__'
        elif '"jobs"' in pattern:
            return 'Generic jobs array'
        elif '__INITIAL_DATA__' in pattern:
            return 'Custom __INITIAL_DATA__'
        elif 'jobsData' in pattern:
            return 'Custom jobsData variable'
        else:
            return 'Unknown pattern'

    def extract_html_cards(self, url: str) -> List[JobPosting]:
        """
        Strategy 4: Static HTML Parsing
        Identifies repeating job cards via BeautifulSoup
        """
        self.print_step(4, "Static HTML Job Card Detection")
        
        jobs = []
        
        try:
            print("🌐 Fetching page HTML...")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            print(f"📄 Parsed HTML with {len(soup.find_all())} total elements")
            
            # Common job link patterns
            job_link_patterns = [
                {'selector': 'a[href*="/job"]', 'description': 'Links containing "/job"'},
                {'selector': 'a[href*="/career"]', 'description': 'Links containing "/career"'},
                {'selector': 'a[href*="/position"]', 'description': 'Links containing "/position"'},
                {'selector': 'a[href*="/opening"]', 'description': 'Links containing "/opening"'},
                {'selector': 'a[href*="jobs"]', 'description': 'Links containing "jobs"'},
            ]
            
            all_job_links = []
            
            for pattern in job_link_patterns:
                links = soup.select(pattern['selector'])
                if links:
                    print(f"   ✅ {pattern['description']}: {len(links)} links found")
                    all_job_links.extend(links)
                else:
                    print(f"   ❌ {pattern['description']}: No links found")
            
            # Remove duplicates
            unique_links = []
            seen_urls = set()
            
            for link in all_job_links:
                href = link.get('href')
                if href and href not in seen_urls:
                    seen_urls.add(href)
                    unique_links.append(link)
            
            print(f"\n📊 Total unique job links found: {len(unique_links)}")
            
            if not unique_links:
                self.print_result(False, "No job links found with common patterns")
                return jobs
            
            # Extract job information
            for i, link in enumerate(unique_links):
                try:
                    job = self._parse_html_job_link(link, url, soup)
                    if job:
                        jobs.append(job)
                        
                except Exception as e:
                    print(f"   ❌ Error parsing link {i+1}: {str(e)}")
            
            if jobs:
                self.print_result(True, f"Successfully extracted {len(jobs)} jobs from HTML parsing")
                self._print_sample_jobs(jobs[:3])
            else:
                self.print_result(False, "Found job links but failed to extract valid job data")
                
        except requests.exceptions.RequestException as e:
            self.print_result(False, f"Failed to fetch page: {str(e)}")
        except Exception as e:
            self.print_result(False, f"Unexpected error: {str(e)}")
        
        return jobs

    def extract_with_playwright(self, url: str) -> List[JobPosting]:
        """
        Strategy 5: JavaScript Rendering with Playwright
        Renders the page and waits for dynamic content to load
        """
        self.print_step(5, "JavaScript Rendering (Playwright)")
        
        jobs = []
        
        try:
            print("🎭 Starting Playwright browser...")
            
            with sync_playwright() as p:
                # Use stealth mode similar to V2 scraper
                browser = p.chromium.launch(
                    headless=True,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--disable-dev-shm-usage',
                        '--no-sandbox',
                        '--disable-gpu',
                        '--window-size=1920,1080'
                    ]
                )
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    viewport={'width': 1920, 'height': 1080}
                )
                page = context.new_page()
                
                # Add stealth script to hide automation (same as V2)
                page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                    Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                    Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                """)
                
                print(f"🌐 Navigating to: {url}")
                page.goto(url, wait_until='networkidle', timeout=30000)
                
                print("⏳ Waiting for page to fully load...")
                page.wait_for_timeout(3000)  # Wait 3 seconds for dynamic content
                
                # Try to find job elements - Epic Games specific selectors
                job_selectors = [
                    'a[href*="/careers/jobs/"]',  # Epic Games specific pattern
                    'a[href*="/jobs/"]',          # Generic job pattern
                    'a[href*="job"]',
                    'a[href*="career"]',
                    'a[href*="position"]',
                    '.job-card',
                    '.job-item',
                    '.position',
                    '[data-job-id]'
                ]
                
                all_elements = []
                
                for selector in job_selectors:
                    try:
                        elements = page.query_selector_all(selector)
                        if elements:
                            print(f"   ✅ Selector '{selector}': {len(elements)} elements found")
                            all_elements.extend(elements)
                        else:
                            print(f"   ❌ Selector '{selector}': No elements found")
                    except Exception as e:
                        print(f"   ❌ Error with selector '{selector}': {str(e)}")
                
                print(f"\n📊 Total elements found: {len(all_elements)}")
                
                if not all_elements:
                    self.print_result(False, "No job elements found with JavaScript rendering")
                    browser.close()
                    return jobs
                
                # Debug: Show first few elements for Epic Games
                if 'epicgames' in url:
                    print(f"🔍 DEBUG: Processing {len(all_elements)} elements for Epic Games...")
                
                # Extract job information from elements
                processed_count = 0
                for i, element in enumerate(all_elements):
                    try:
                        processed_count += 1
                        # Debug: print element details for Epic Games
                        if 'epicgames' in url and i < 5:  # Only show first 5 for debugging
                            link = element.query_selector('a')
                            if link:
                                href = link.get_attribute('href')
                                text = link.inner_text().strip()
                                print(f"   🔍 Element {i+1}: href='{href}', text='{text[:100]}...'")
                            else:
                                print(f"   🔍 Element {i+1}: No link found")
                        
                        job = self._parse_playwright_job_element(element, url, page)
                        if job:
                            jobs.append(job)
                            print(f"   ✅ Successfully parsed job: {job.title}")
                    except Exception as e:
                        print(f"   ❌ Error parsing element {i+1}: {str(e)}")
                
                if 'epicgames' in url:
                    print(f"🔍 DEBUG: Processed {processed_count} elements total")
                
                browser.close()
                
                if jobs:
                    self.print_result(True, f"Successfully extracted {len(jobs)} jobs with Playwright")
                    self._print_sample_jobs(jobs[:3])
                else:
                    self.print_result(False, "Found elements but failed to extract valid job data")
                    
        except Exception as e:
            self.print_result(False, f"Playwright rendering failed: {str(e)}")
            
        return jobs

    def investigate_url(self, url: str) -> Dict[str, Any]:
        """
        Main orchestration function that runs all strategies on a URL
        Returns detailed investigation report
        """
        company_name = self._extract_company_name(url)
        
        self.print_header(f"INVESTIGATING: {company_name} ({url})")
        
        report = {
            'url': url,
            'company': company_name,
            'timestamp': datetime.now().isoformat(),
            'strategies': {},
            'total_jobs': 0,
            'successful_strategies': [],
            'failed_strategies': [],
            'jobs': []
        }
        
        # Strategy 1: ATS API
        try:
            jobs_ats = self.fetch_from_vendor(url)
            report['strategies']['ats_api'] = {
                'attempted': True,
                'successful': len(jobs_ats) > 0,
                'jobs_found': len(jobs_ats),
                'error': None
            }
            if jobs_ats:
                report['jobs'].extend(jobs_ats)
                report['successful_strategies'].append('ats_api')
                # If ATS API works, we can skip other strategies
                report['total_jobs'] = len(jobs_ats)
                self.print_header(f"INVESTIGATION COMPLETE - ATS API SUCCESS", "=")
                return report
            else:
                report['failed_strategies'].append('ats_api')
        except Exception as e:
            report['strategies']['ats_api'] = {
                'attempted': True,
                'successful': False,
                'jobs_found': 0,
                'error': str(e)
            }
            report['failed_strategies'].append('ats_api')
        
        # Strategy 2: JSON-LD
        try:
            jobs_jsonld = self.extract_jsonld(url)
            report['strategies']['json_ld'] = {
                'attempted': True,
                'successful': len(jobs_jsonld) > 0,
                'jobs_found': len(jobs_jsonld),
                'error': None
            }
            if jobs_jsonld:
                report['jobs'].extend(jobs_jsonld)
                report['successful_strategies'].append('json_ld')
            else:
                report['failed_strategies'].append('json_ld')
        except Exception as e:
            report['strategies']['json_ld'] = {
                'attempted': True,
                'successful': False,
                'jobs_found': 0,
                'error': str(e)
            }
            report['failed_strategies'].append('json_ld')
        
        # Strategy 3: Inline JSON
        try:
            jobs_inline = self.extract_inline_json(url)
            report['strategies']['inline_json'] = {
                'attempted': True,
                'successful': len(jobs_inline) > 0,
                'jobs_found': len(jobs_inline),
                'error': None
            }
            if jobs_inline:
                report['jobs'].extend(jobs_inline)
                report['successful_strategies'].append('inline_json')
            else:
                report['failed_strategies'].append('inline_json')
        except Exception as e:
            report['strategies']['inline_json'] = {
                'attempted': True,
                'successful': False,
                'jobs_found': 0,
                'error': str(e)
            }
            report['failed_strategies'].append('inline_json')
        
        # Strategy 4: HTML Parsing
        try:
            jobs_html = self.extract_html_cards(url)
            report['strategies']['html_parsing'] = {
                'attempted': True,
                'successful': len(jobs_html) > 0,
                'jobs_found': len(jobs_html),
                'error': None
            }
            if jobs_html:
                report['jobs'].extend(jobs_html)
                report['successful_strategies'].append('html_parsing')
            else:
                report['failed_strategies'].append('html_parsing')
        except Exception as e:
            report['strategies']['html_parsing'] = {
                'attempted': True,
                'successful': False,
                'jobs_found': 0,
                'error': str(e)
            }
            report['failed_strategies'].append('html_parsing')
        
        # Strategy 5: JavaScript Rendering (only if no jobs found yet)
        if not report['jobs']:
            try:
                jobs_js = self.extract_with_playwright(url)
                report['strategies']['javascript_rendering'] = {
                    'attempted': True,
                    'successful': len(jobs_js) > 0,
                    'jobs_found': len(jobs_js),
                    'error': None
                }
                if jobs_js:
                    report['jobs'].extend(jobs_js)
                    report['successful_strategies'].append('javascript_rendering')
                else:
                    report['failed_strategies'].append('javascript_rendering')
            except Exception as e:
                report['strategies']['javascript_rendering'] = {
                    'attempted': True,
                    'successful': False,
                    'jobs_found': 0,
                    'error': str(e)
                }
                report['failed_strategies'].append('javascript_rendering')
        
        report['total_jobs'] = len(report['jobs'])
        
        # Print summary
        self._print_investigation_summary(report)
        
        return report

    def investigate_all(self, urls: Union[str, List[str]]) -> Dict[str, Any]:
        """
        Investigate multiple URLs and provide comprehensive report
        """
        if isinstance(urls, str):
            urls = [urls]
        
        self.print_header(f"MASS INVESTIGATION: {len(urls)} URLs", "=")
        
        overall_report = {
            'timestamp': datetime.now().isoformat(),
            'total_urls': len(urls),
            'url_reports': [],
            'summary': {
                'total_jobs': 0,
                'successful_urls': 0,
                'failed_urls': 0,
                'strategy_success_rates': {}
            }
        }
        
        for i, url in enumerate(urls):
            print(f"\n{'='*20} URL {i+1}/{len(urls)} {'='*20}")
            
            try:
                report = self.investigate_url(url)
                overall_report['url_reports'].append(report)
                
                if report['total_jobs'] > 0:
                    overall_report['summary']['successful_urls'] += 1
                else:
                    overall_report['summary']['failed_urls'] += 1
                    
                overall_report['summary']['total_jobs'] += report['total_jobs']
                
            except Exception as e:
                print(f"❌ CRITICAL ERROR investigating {url}: {str(e)}")
                overall_report['url_reports'].append({
                    'url': url,
                    'error': str(e),
                    'total_jobs': 0
                })
                overall_report['summary']['failed_urls'] += 1
        
        # Calculate strategy success rates
        strategy_stats = {}
        for report in overall_report['url_reports']:
            if 'strategies' in report:
                for strategy, stats in report['strategies'].items():
                    if strategy not in strategy_stats:
                        strategy_stats[strategy] = {'attempted': 0, 'successful': 0}
                    
                    strategy_stats[strategy]['attempted'] += 1
                    if stats['successful']:
                        strategy_stats[strategy]['successful'] += 1
        
        for strategy, stats in strategy_stats.items():
            success_rate = (stats['successful'] / stats['attempted']) * 100 if stats['attempted'] > 0 else 0
            overall_report['summary']['strategy_success_rates'][strategy] = {
                'success_rate': round(success_rate, 1),
                'successful': stats['successful'],
                'attempted': stats['attempted']
            }
        
        # Print overall summary
        self._print_overall_summary(overall_report)
        
        return overall_report

    def normalize_job(self, raw_job_data: Dict, vendor: str = None) -> JobPosting:
        """
        Helper function to normalize job data into standard schema
        """
        # This would contain the normalization logic
        # For now, return a basic normalized job
        return JobPosting(
            company=raw_job_data.get('company', ''),
            title=raw_job_data.get('title', ''),
            location=raw_job_data.get('location', ''),
            employment_type=raw_job_data.get('employment_type', ''),
            description_html=raw_job_data.get('description', ''),
            apply_url=raw_job_data.get('apply_url', ''),
            date_posted=raw_job_data.get('date_posted', ''),
            job_id=raw_job_data.get('job_id', ''),
            source_url=raw_job_data.get('source_url', ''),
            extraction_method=vendor or 'unknown',
            raw_data=raw_job_data
        )

    def save_results(self, report: Dict, save_csv: bool = True, save_json: bool = True):
        """
        Save investigation results to CSV and JSON files
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if save_json:
            json_filename = f"investigation_report_{timestamp}.json"
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False, default=str)
            print(f"📄 Saved JSON report: {json_filename}")
        
        if save_csv and 'url_reports' in report:
            csv_filename = f"jobs_{timestamp}.csv"
            with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Company', 'Title', 'Location', 'Employment Type', 'Apply URL', 'Date Posted', 'Job ID', 'Source URL', 'Extraction Method'])
                
                for url_report in report['url_reports']:
                    if 'jobs' in url_report:
                        for job in url_report['jobs']:
                            if isinstance(job, JobPosting):
                                writer.writerow([
                                    job.company, job.title, job.location, job.employment_type,
                                    job.apply_url, job.date_posted, job.job_id, job.source_url, job.extraction_method
                                ])
            print(f"📊 Saved CSV file: {csv_filename}")

    # Helper methods (implementation details)
    def _extract_company_id(self, url: str, vendor: str) -> Optional[str]:
        """Extract company identifier from URL based on vendor"""
        # Implementation would vary by vendor
        if vendor == 'greenhouse':
            match = re.search(r'boards\.greenhouse\.io/([^/]+)', url)
            return match.group(1) if match else None
        elif vendor == 'lever':
            match = re.search(r'jobs\.lever\.co/([^/]+)', url)
            return match.group(1) if match else None
        # Add other vendors...
        return None

    def _extract_company_name(self, url: str) -> str:
        """Extract company name from URL"""
        domain = urlparse(url).netloc
        # Remove common prefixes
        domain = re.sub(r'^(www\.|jobs\.|careers\.|boards\.)', '', domain)
        # Extract main domain name
        parts = domain.split('.')
        return parts[0].title() if parts else 'Unknown'

    def _parse_ats_response(self, data: Dict, vendor: str, source_url: str) -> List[JobPosting]:
        """Parse ATS API response based on vendor"""
        jobs = []
        # Implementation would vary by vendor
        if vendor == 'greenhouse' and 'jobs' in data:
            for job_data in data['jobs']:
                job = JobPosting(
                    company=job_data.get('company', {}).get('name', ''),
                    title=job_data.get('title', ''),
                    location=job_data.get('location', {}).get('name', '') if job_data.get('location') else '',
                    employment_type=job_data.get('type', ''),
                    description_html=job_data.get('content', ''),
                    apply_url=job_data.get('absolute_url', ''),
                    date_posted=job_data.get('created_at', ''),
                    job_id=str(job_data.get('id', '')),
                    source_url=source_url,
                    extraction_method='ats_api_greenhouse',
                    raw_data=job_data
                )
                jobs.append(job)
        return jobs

    def _parse_jsonld_job(self, job_data: Dict, source_url: str) -> Optional[JobPosting]:
        """Parse JSON-LD JobPosting object"""
        try:
            return JobPosting(
                company=job_data.get('hiringOrganization', {}).get('name', ''),
                title=job_data.get('title', ''),
                location=self._extract_location_from_jsonld(job_data.get('jobLocation', {})),
                employment_type=job_data.get('employmentType', ''),
                description_html=job_data.get('description', ''),
                apply_url=job_data.get('url', ''),
                date_posted=job_data.get('datePosted', ''),
                job_id=job_data.get('identifier', {}).get('value', '') if isinstance(job_data.get('identifier'), dict) else str(job_data.get('identifier', '')),
                source_url=source_url,
                extraction_method='json_ld',
                raw_data=job_data
            )
        except Exception:
            return None

    def _extract_location_from_jsonld(self, location_data: Dict) -> str:
        """Extract location string from JSON-LD location object"""
        if isinstance(location_data, dict):
            if 'address' in location_data:
                addr = location_data['address']
                if isinstance(addr, dict):
                    city = addr.get('addressLocality', '')
                    state = addr.get('addressRegion', '')
                    return f"{city}, {state}".strip(', ')
            return location_data.get('name', '')
        return str(location_data) if location_data else ''

    def _extract_jobs_from_json(self, data: Any) -> List[Dict]:
        """Recursively search for job-like data in JSON"""
        jobs = []
        
        if isinstance(data, dict):
            # Look for job-related keys
            for key in ['jobs', 'positions', 'openings', 'careers', 'postings']:
                if key in data and isinstance(data[key], list):
                    jobs.extend(data[key])
            
            # Recursively search nested objects
            for value in data.values():
                jobs.extend(self._extract_jobs_from_json(value))
                
        elif isinstance(data, list):
            for item in data:
                jobs.extend(self._extract_jobs_from_json(item))
        
        return jobs

    def _parse_inline_job(self, job_data: Dict, source_url: str) -> Optional[JobPosting]:
        """Parse job from inline JSON data"""
        # This would contain logic to extract job fields from various JSON structures
        return None  # Placeholder

    def _parse_html_job_link(self, link_element, source_url: str, soup) -> Optional[JobPosting]:
        """Parse job information from HTML link element"""
        try:
            href = link_element.get('href', '')
            if not href:
                return None
            
            # Make URL absolute
            job_url = urljoin(source_url, href)
            
            # Extract title from link text
            title = link_element.get_text(strip=True)
            if not title or len(title) < 3:
                return None
            
            # Extract location from parent elements
            location = ""
            parent = link_element.parent
            if parent:
                # Look for location in nearby elements
                location_elem = parent.find(['span', 'div', 'p'], string=re.compile(r'[A-Za-z\s]+,\s*[A-Z]{2}'))
                if location_elem:
                    location = location_elem.get_text(strip=True)
                else:
                    # Try to extract from parent text
                    parent_text = parent.get_text(strip=True)
                    location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', parent_text)
                    if location_match:
                        location = location_match.group(1)
            
            # Extract company from URL or page
            company = self._extract_company_name(source_url)
            
            return JobPosting(
                company=company,
                title=title,
                location=location,
                apply_url=job_url,
                source_url=source_url,
                extraction_method='html_parsing',
                raw_data={'href': href, 'parent_text': parent.get_text(strip=True) if parent else ''}
            )
            
        except Exception as e:
            self._log_debug(f"Error parsing HTML job link: {str(e)}", 4)
            return None

    def _parse_playwright_job_element(self, element, source_url: str, page) -> Optional[JobPosting]:
        """Parse job information from Playwright element"""
        try:
            # Check if element is a link itself or contains a link
            href = element.get_attribute('href')
            if href:
                # Element is a link itself
                link = element
            else:
                # Try to find a link within the element
                link = element.query_selector('a')
                if not link:
                    return None
                href = link.get_attribute('href')
            
            if not href:
                return None
            
            # Make URL absolute
            job_url = urljoin(source_url, href)
            
            # Get title from link text
            title = link.inner_text().strip()
            if not title or len(title) < 3:
                return None
            
            # Epic Games specific parsing (from V2)
            if 'epicgames' in source_url:
                # Epic Games format: "JobTitleEpic GamesDepartmentLocation"
                # The raw text format is: "JobTitleEpic GamesDepartmentLocation"
                raw_text = title
                
                # First, try to find the job title by looking for text before "Epic Games"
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
                    return None
                
                # Skip if title is too short or empty
                if not title or len(title) < 5:
                    return None
                
                # Extract location from Epic Games format
                location = "N/A"
                # Use the original raw_text for location extraction, not the cleaned title
                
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
            else:
                # Generic location extraction for other sites
                location = ""
                try:
                    # Try different selectors for location
                    location_selectors = [
                        '[class*="location"]',
                        '[class*="city"]',
                        '[class*="address"]',
                        'span:contains("CA"), span:contains("NY"), span:contains("TX")',
                        'div:contains(",")'
                    ]
                    
                    for selector in location_selectors:
                        location_elem = element.query_selector(selector)
                        if location_elem:
                            location_text = location_elem.inner_text().strip()
                            if location_text and len(location_text) < 100:  # Reasonable location length
                                location = location_text
                                break
                    
                    # If no specific location element, try to extract from element text
                    if not location:
                        element_text = element.inner_text()
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', element_text)
                        if location_match:
                            location = location_match.group(1)
                            
                except Exception:
                    location = ""
            
            # Extract company from URL
            company = self._extract_company_name(source_url)
            
            return JobPosting(
                company=company,
                title=title,
                location=location,
                apply_url=job_url,
                source_url=source_url,
                extraction_method='javascript_rendering',
                raw_data={'href': href, 'element_text': element.inner_text()}
            )
            
        except Exception as e:
            self._log_debug(f"Error parsing Playwright element: {str(e)}", 4)
            return None

    def _print_sample_jobs(self, jobs: List[JobPosting]):
        """Print sample job titles and URLs for verification"""
        print("📋 Sample jobs found:")
        for i, job in enumerate(jobs[:3], 1):
            print(f"   {i}. {job.title} - {job.location}")
            if job.apply_url:
                print(f"      URL: {job.apply_url}")

    def _print_investigation_summary(self, report: Dict):
        """Print summary of investigation for a single URL"""
        self.print_header("INVESTIGATION SUMMARY", "-")
        
        print(f"🏢 Company: {report['company']}")
        print(f"🔗 URL: {report['url']}")
        print(f"📊 Total Jobs Found: {report['total_jobs']}")
        print(f"✅ Successful Strategies: {', '.join(report['successful_strategies']) if report['successful_strategies'] else 'None'}")
        print(f"❌ Failed Strategies: {', '.join(report['failed_strategies']) if report['failed_strategies'] else 'None'}")
        
        print("\n📈 Strategy Details:")
        for strategy, stats in report['strategies'].items():
            status = "✅ SUCCESS" if stats['successful'] else "❌ FAILED"
            print(f"   {strategy.replace('_', ' ').title()}: {status} ({stats['jobs_found']} jobs)")
            if stats['error']:
                print(f"      Error: {stats['error']}")

    def _print_overall_summary(self, report: Dict):
        """Print overall summary for multiple URLs"""
        self.print_header("OVERALL INVESTIGATION SUMMARY", "=")
        
        print(f"📊 URLs Investigated: {report['summary']['total_urls']}")
        print(f"✅ Successful URLs: {report['summary']['successful_urls']}")
        print(f"❌ Failed URLs: {report['summary']['failed_urls']}")
        print(f"🎯 Total Jobs Found: {report['summary']['total_jobs']}")
        
        print("\n📈 Strategy Success Rates:")
        for strategy, stats in report['summary']['strategy_success_rates'].items():
            print(f"   {strategy.replace('_', ' ').title()}: {stats['success_rate']}% ({stats['successful']}/{stats['attempted']})")


def main():
    """Main function for command-line usage"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python career_investigation_toolkit.py <url1> [url2] [url3] ...")
        print("Example: python career_investigation_toolkit.py https://jobs.stripe.com")
        return
    
    urls = sys.argv[1:]
    
    toolkit = CareerInvestigationToolkit()
    
    if len(urls) == 1:
        # Single URL investigation
        report = toolkit.investigate_url(urls[0])
        toolkit.save_results({'url_reports': [report]})
    else:
        # Multiple URL investigation
        report = toolkit.investigate_all(urls)
        toolkit.save_results(report)


if __name__ == "__main__":
    main()
