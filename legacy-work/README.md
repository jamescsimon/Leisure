# Career Postings Web Scraper

A comprehensive web scraper that extracts job postings from various company career pages with multiple fallback methods and robust error handling.

## Features

- **Multiple Scraping Methods**: Uses requests+BeautifulSoup as primary method with Selenium as fallback
- **Company-Specific Parsers**: Custom parsers for Blue Origin, TikTok, Epic Games, Tesla, and Amazon
- **Robust Error Handling**: Retry mechanisms, random delays, and comprehensive logging
- **Flexible Data Storage**: Saves scraped data in JSON format matching your template structure
- **Rate Limiting**: Built-in delays to avoid being blocked by websites

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Install ChromeDriver** (for Selenium fallback):
   - Download ChromeDriver from https://chromedriver.chromium.org/
   - Add it to your system PATH or place it in the project directory

## Usage

### Basic Usage
```bash
python run_scraper.py
```

### Direct Usage
```bash
python career_scraper.py
```

## How It Works

1. **Load URLs**: Reads URLs from `test_career_urls.json`
2. **Scrape Pages**: Attempts to scrape each URL using multiple methods
3. **Parse Jobs**: Extracts job information using company-specific parsers
4. **Save Data**: Stores results in `career_postings.json/{company_name}.json`

## Output Format

Each company's data is saved as:
```json
{
  "all_career_postings": [
    {
      "url": "https://example.com/job/123",
      "job_title": "Software Engineer Intern",
      "company": "Company Name",
      "location": "City, State",
      "raw_content": "Full job description text..."
    }
  ],
  "scraped_at": "2024-01-01T12:00:00",
  "total_jobs": 5
}
```

## Error Handling

- **Retry Logic**: Up to 3 attempts per URL
- **Fallback Methods**: Switches from requests to Selenium if needed
- **Rate Limiting**: Random delays between requests (1-3 seconds)
- **Logging**: Comprehensive logs saved to `scraper.log`

## Customization

### Adding New Companies
1. Add URL to `test_career_urls.json`
2. Create a new parser method in `CareerScraper` class
3. Add the company to the `parse_jobs` method routing

### Modifying Parsers
Each company parser can be customized in the respective `parse_{company}` method to handle specific HTML structures.

## Troubleshooting

- **ChromeDriver Issues**: Ensure ChromeDriver is installed and in PATH
- **Blocked Requests**: Increase delay range in `CareerScraper` constructor
- **Parsing Issues**: Check logs for specific error messages and adjust selectors

## Logs

All scraping activity is logged to `scraper.log` with timestamps and error details.
