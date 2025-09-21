# Career Investigation Toolkit

A comprehensive Python investigation toolkit for scraping company career pages with detailed logging and step-by-step analysis.

## Overview

This toolkit implements a **discovery-first approach** where Python doesn't just scrape, but also explains step-by-step what it tried, what it found, and why it failed. The logs are rich, so after running the script you understand exactly what happened for each strategy.

## Key Features

### 🔍 Investigation-First Approach
- **Detailed Step-by-Step Logging**: Every action is documented with comprehensive explanations
- **Hierarchical Log Structure**: Organized logs with indentation levels for easy reading
- **Strategy Analysis**: Shows which methods work and which fail for each site with detailed reasons
- **Sample Output**: Displays job titles and URLs for easy verification
- **Comprehensive Reports**: Per-URL and overall investigation summaries
- **Real-time Progress**: Live logging with timestamps and status indicators
- **Error Analysis**: Detailed error explanations with troubleshooting suggestions

### 🛠️ Multi-Strategy Detection

The toolkit tests strategies in order of reliability:

1. **ATS API Detection** - Detects and uses vendor APIs (Lever, Greenhouse, Ashby, SmartRecruiters, Workday)
2. **JSON-LD JobPosting** - Parses structured data from `<script type="application/ld+json">`
3. **Inline JSON Extraction** - Finds job data in `__NEXT_DATA__`, `__INITIAL_STATE__`, etc.
4. **Static HTML Parsing** - Identifies repeating job cards via BeautifulSoup
5. **JavaScript Rendering** - Uses Playwright for dynamic content as fallback

### 📊 Comprehensive Output

- **Console Logs**: Real-time investigation progress with detailed explanations
- **JSON Reports**: Complete investigation data with raw responses
- **CSV Export**: Clean job listings for analysis
- **Success Metrics**: Strategy effectiveness and success rates

## Installation

1. Clone or download the toolkit:
```bash
cd investigation_toolkit
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

## Usage

### Single URL Investigation
```bash
python career_investigation_toolkit.py https://jobs.stripe.com
```

### Multiple URLs Investigation
```bash
python career_investigation_toolkit.py https://jobs.stripe.com https://careers.google.com https://jobs.netflix.com
```

### Programmatic Usage
```python
from career_investigation_toolkit import CareerInvestigationToolkit

toolkit = CareerInvestigationToolkit()

# Single URL
report = toolkit.investigate_url("https://jobs.stripe.com")

# Multiple URLs
urls = ["https://jobs.stripe.com", "https://careers.google.com"]
overall_report = toolkit.investigate_all(urls)

# Save results
toolkit.save_results(overall_report, save_csv=True, save_json=True)
```

## Sample Output

The enhanced logging provides detailed step-by-step explanations:

```
================================================================================
 STRATEGY 1: ATS API DETECTION
================================================================================
16:43:21 ℹ️ Starting ATS API detection process...
16:43:21 ℹ️   Target URL: https://jobs.stripe.com
16:43:21 ℹ️ Step 1.1: Analyzing URL for known ATS vendor patterns
16:43:21 ℹ️     Checking against 5 known ATS patterns:
16:43:21 ℹ️     Checking LEVER pattern: lever\.co|api\.lever\.co
16:43:21 ℹ️     No match for LEVER
16:43:21 ℹ️     Checking GREENHOUSE pattern: greenhouse\.io|boards-api\.greenhouse\.io
16:43:21 ✅ MATCH FOUND: GREENHOUSE vendor detected in URL
16:43:21 ℹ️ Step 1.2: Extracting company identifier for GREENHOUSE
16:43:21 ℹ️     Using extraction logic for greenhouse vendor
16:43:21 ✅ Company ID extracted: 'stripe'
16:43:21 ℹ️     Extracted from URL using greenhouse pattern matching
16:43:21 ℹ️ Step 1.3: Constructing ATS API endpoint URL
16:43:21 ℹ️     Template: https://boards-api.greenhouse.io/v1/boards/{company}/jobs
16:43:21 ℹ️     Constructed API URL: https://boards-api.greenhouse.io/v1/boards/stripe/jobs
16:43:21 ℹ️ Step 1.4: Making API request to ATS endpoint
16:43:21 ℹ️     Request URL: https://boards-api.greenhouse.io/v1/boards/stripe/jobs
16:43:21 ℹ️     Request method: GET
16:43:21 ℹ️     Timeout: 30 seconds
16:43:21 ℹ️     User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537...
16:43:22 ℹ️     Response received with status code: 200
16:43:22 ℹ️     Response headers: {'content-type': 'application/json', 'content-length': '125847'}
16:43:22 ℹ️     Response size: 125847 bytes
16:43:22 ℹ️     Response encoding: utf-8
16:43:22 ℹ️ Step 1.5: Parsing JSON response from ATS API
16:43:22 ℹ️     Attempting to decode JSON data...
16:43:22 ✅ JSON parsing successful
16:43:22 ℹ️     JSON data type: <class 'dict'>
16:43:22 ℹ️     JSON contains 2 top-level keys: ['jobs', 'meta']
16:43:22 ℹ️     Full response size: 125847 characters
16:43:22 ℹ️ Step 1.6: Parsing job data using GREENHOUSE format
16:43:22 ℹ️     Calling _parse_ats_response() with vendor='greenhouse'
16:43:22 ✅ SUCCESS: Extracted 439 jobs from GREENHOUSE API
16:43:22 ℹ️     Job extraction breakdown:
16:43:22 ℹ️       Job 1: Software Engineer - Backend - San Francisco, CA
16:43:22 ℹ️         URL: https://jobs.lever.co/stripe/abc123
16:43:22 ℹ️         Company: Stripe
16:43:22 ℹ️         Employment Type: Full-time
16:43:22 ℹ️       Job 2: Product Manager - Growth - New York, NY
16:43:22 ℹ️         URL: https://jobs.lever.co/stripe/def456
16:43:22 ℹ️         Company: Stripe
16:43:22 ℹ️         Employment Type: Full-time
16:43:22 ℹ️       ... and 437 more jobs
16:43:22 ℹ️     All jobs extracted using method: ats_api_greenhouse
16:43:22 ℹ️ ATS API detection completed. Jobs found: 439
```

### Detailed Error Logging

When strategies fail, you get comprehensive explanations:

```
================================================================================
 STRATEGY 2: JSON-LD JOBPOSTING SCHEMA DETECTION
================================================================================
16:43:25 ℹ️ Starting JSON-LD structured data detection...
16:43:25 ℹ️   Target URL: https://example-careers.com
16:43:25 ℹ️   Looking for <script type='application/ld+json'> tags with JobPosting data
16:43:25 ℹ️ Step 2.1: Fetching page HTML content
16:43:25 ℹ️     Making GET request to: https://example-careers.com
16:43:25 ℹ️     Timeout: 30 seconds
16:43:26 ℹ️     Response received with status code: 200
16:43:26 ℹ️     Response size: 45231 bytes
16:43:26 ℹ️     Content-Type: text/html; charset=utf-8
16:43:26 ℹ️ Step 2.2: Parsing HTML and searching for JSON-LD script tags
16:43:26 ℹ️     Creating BeautifulSoup parser...
16:43:26 ℹ️     HTML parsed successfully. Total elements: 1247
16:43:26 ℹ️     Searching for <script type='application/ld+json'> tags...
16:43:26 ℹ️ Found 2 JSON-LD script tags
16:43:26 ℹ️     JSON-LD script tags found! Analyzing content...
16:43:26 ℹ️ Step 2.3.1: Analyzing JSON-LD script tag 1/2
16:43:26 ℹ️     Script content length: 1024 characters
16:43:26 ℹ️     Attempting to parse JSON content...
16:43:26 ✅ JSON parsing successful
16:43:26 ℹ️     Script contains single JSON object with keys: ['@context', '@type', 'name']
16:43:26 ℹ️     Searching for JobPosting objects in 1 items...
16:43:26 ℹ️       Item 1: @type = 'Organization'
16:43:26 ℹ️ Step 2.3.2: Analyzing JSON-LD script tag 2/2
16:43:26 ℹ️     Script content length: 2048 characters
16:43:26 ℹ️     Attempting to parse JSON content...
16:43:26 ✅ JSON parsing successful
16:43:26 ℹ️     Script contains JSON array with 3 items
16:43:26 ℹ️     Searching for JobPosting objects in 3 items...
16:43:26 ℹ️       Item 1: @type = 'WebSite'
16:43:26 ℹ️       Item 2: @type = 'BreadcrumbList'
16:43:26 ℹ️       Item 3: @type = 'LocalBusiness'
16:43:26 ℹ️ Step 2.4: JSON-LD analysis complete
16:43:26 ℹ️     Total JobPosting objects found: 0
16:43:26 ℹ️     Valid jobs extracted: 0
16:43:26 ❌ No JobPosting objects found in JSON-LD scripts
16:43:26 ℹ️     This means the site uses JSON-LD but not for job postings
16:43:26 ℹ️     JSON-LD might be used for other structured data (Organization, etc.)
16:43:26 ℹ️ JSON-LD detection completed. Jobs found: 0
```

## Job Data Schema

Each job is normalized to this standard format:

```python
{
  "company": "<company>",
  "title": "<job title>",
  "location": "<location>",
  "employment_type": "<employment type>",
  "description_html": "<description>",
  "apply_url": "<application link>",
  "date_posted": "<date if available>",
  "job_id": "<unique ID if available>",
  "source_url": "<page where found>",
  "extraction_method": "<strategy used>",
  "raw_data": "<original raw data for investigation>"
}
```

## Investigation Reports

### Per-URL Report
- Strategy-by-strategy breakdown
- Success/failure reasons
- Job counts and sample listings
- Error details and debugging info

### Overall Report
- Multi-URL summary statistics
- Strategy success rates across all sites
- Total job counts
- Performance metrics

## Supported ATS Systems

- **Greenhouse** (`boards-api.greenhouse.io`)
- **Lever** (`api.lever.co`)
- **Ashby** (`jobs.ashbyhq.com`)
- **SmartRecruiters** (`api.smartrecruiters.com`)
- **Workday** (`*.myworkdayjobs.com`)

## Advanced Features

### Raw Data Investigation
All extracted data includes the original raw response for debugging:
```python
job.raw_data  # Original API/HTML response
job.extraction_method  # Which strategy found this job
```

### Detailed Error Reporting
Every failure includes:
- What was attempted
- What indicators were detected
- Why it failed
- Suggestions for debugging

### Modular Architecture
Each strategy is implemented as a separate function:
- `fetch_from_vendor(url)` - ATS API detection
- `extract_jsonld(url)` - JSON-LD parsing
- `extract_inline_json(url)` - Inline JSON extraction
- `extract_html_cards(url)` - HTML parsing
- `extract_with_playwright(url)` - JavaScript rendering

## Files Generated

- `investigation_YYYYMMDD_HHMMSS.log` - Detailed investigation log
- `investigation_report_YYYYMMDD_HHMMSS.json` - Complete investigation data
- `jobs_YYYYMMDD_HHMMSS.csv` - Clean job listings

## Troubleshooting

### Common Issues

1. **403 Errors**: Some sites block automated requests
   - The toolkit automatically falls back to JavaScript rendering
   - Consider adding delays or rotating user agents

2. **Timeout Errors**: JavaScript rendering takes time
   - Increase timeout values in Playwright configuration
   - Check if site requires specific interactions

3. **No Jobs Found**: Site structure may be unique
   - Check the detailed logs to see what was detected
   - Add custom selectors for specific sites

### Debug Mode
Enable verbose logging:
```python
import logging
logging.getLogger().setLevel(logging.DEBUG)
```

## Contributing

This toolkit is designed to be beginner-friendly with clear comments and modular functions. To add support for new sites:

1. Add ATS patterns to `ats_patterns` dictionary
2. Extend JSON extraction patterns in `json_patterns`
3. Add site-specific HTML selectors
4. Update normalization logic for new data formats

## License

This project is for educational and research purposes. Please respect website terms of service and rate limits when using this toolkit.
