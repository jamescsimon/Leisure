#!/usr/bin/env python3
"""
Career Postings Web Scraper V2
A comprehensive scraper that properly handles modern JavaScript-heavy career pages
"""

import json
import os
import time
import random
import logging
from typing import List, Dict, Optional, Any
from urllib.parse import urljoin, urlparse
import re
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_v2.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CareerScraperV2:
    """Improved scraper with better JavaScript handling and more accurate parsing"""
    
    def __init__(self, delay_range=(2, 5), max_retries=3):
        self.delay_range = delay_range
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.driver = None
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.driver:
            self.driver.quit()
    
    def _random_delay(self):
        """Add random delay to avoid being blocked"""
        delay = random.uniform(*self.delay_range)
        time.sleep(delay)
    
    def _get_company_name(self, url: str) -> str:
        """Extract company name from URL"""
        domain = urlparse(url).netloc
        if 'blueorigin' in domain:
            return 'blue_origin'
        elif 'lifeattiktok' in domain:
            return 'tiktok'
        elif 'epicgames' in domain:
            return 'epic_games'
        elif 'tesla' in domain:
            return 'tesla'
        elif 'amazon' in domain:
            return 'amazon'
        return domain.replace('www.', '').split('.')[0]
    
    def _setup_selenium(self):
        """Setup Selenium WebDriver with Chrome options"""
        if self.driver:
            return
            
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.set_page_load_timeout(60)
        except Exception as e:
            logger.error(f"Failed to setup Selenium: {e}")
            self.driver = None
    
    def scrape_with_selenium(self, url: str) -> Optional[BeautifulSoup]:
        """Scrape using Selenium with proper wait times for JavaScript"""
        try:
            logger.info(f"Scraping with Selenium: {url}")
            self._setup_selenium()
            
            if not self.driver:
                return None
                
            self.driver.get(url)
            
            # Wait for page to load and JavaScript to execute
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            time.sleep(5)
            
            # Try to wait for job listings to load
            try:
                # Look for common job listing indicators
                WebDriverWait(self.driver, 10).until(
                    EC.any_of(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='job']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='position']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='career']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='listing']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='job']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='career']"))
                    )
                )
            except TimeoutException:
                logger.warning(f"No job listings found on {url}, continuing anyway")
            
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            return soup
        except Exception as e:
            logger.error(f"Selenium scraping failed for {url}: {e}")
            return None
    
    def parse_blue_origin(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Parse Blue Origin career page with improved selectors"""
        jobs = []
        seen_jobs = set()  # Track seen jobs to avoid duplicates
        
        try:
            logger.info("Parsing Blue Origin jobs...")
            
            # Look for job links - Blue Origin uses workday URLs
            job_links = soup.find_all('a', href=re.compile(r'blueorigin\.wd5\.myworkdayjobs\.com|/careers/jobs/|/jobs/'))
            
            for link in job_links:
                try:
                    # Extract job URL first
                    job_url = urljoin(base_url, link['href'])
                    
                    # Skip duplicates
                    if job_url in seen_jobs:
                        continue
                    seen_jobs.add(job_url)
                    
                    # Extract job title from link text or nearby elements
                    title = link.get_text(strip=True)
                    if not title or len(title) < 10:  # Skip short/empty titles
                        continue
                    
                    # Clean up title - add spaces between concatenated words
                    title = re.sub(r'([a-z])([A-Z])', r'\1 \2', title)  # Add space between camelCase
                    title = re.sub(r'([A-Za-z])(\d)', r'\1 \2', title)  # Add space between letter and number
                    title = re.sub(r'(\d)([A-Za-z])', r'\1 \2', title)  # Add space between number and letter
                    title = re.sub(r'\s+', ' ', title).strip()  # Clean up multiple spaces
                    
                    # Remove extra metadata from title - be more specific
                    title = re.sub(r'\s+Location\s+\d+\s+Locations?.*', '', title)
                    title = re.sub(r'\s+Employment\s+Type.*', '', title)
                    title = re.sub(r'\s+Time\s+Type.*', '', title)
                    title = re.sub(r'\s+Category.*', '', title)
                    title = re.sub(r'\s+Requisition\s+ID.*', '', title)
                    title = re.sub(r'\s+', ' ', title).strip()  # Clean up spaces again
                    
                    # Skip navigation and non-job links
                    if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign']):
                        continue
                    
                    # Look for location in nearby elements
                    location = "N/A"
                    parent = link.parent
                    if parent:
                        location_text = parent.get_text(strip=True)
                        # Look for location patterns like "5 Locations" or specific cities
                        location_match = re.search(r'(\d+\s+Locations?|[A-Za-z\s]+,\s*[A-Z]{2})', location_text, re.I)
                        if location_match:
                            location = location_match.group(1).strip()
                    
                    # Get the full HTML content of the job element
                    job_element = link.parent
                    while job_element and job_element.name not in ['div', 'article', 'li', 'section']:
                        job_element = job_element.parent
                    
                    if job_element:
                        raw_content = str(job_element)
                    else:
                        raw_content = str(link.parent) if link.parent else link.get_text(strip=True)
                    
                    jobs.append({
                        "url": job_url,
                        "job_title": title,
                        "company": "Blue Origin",
                        "location": location,
                        "raw_content": raw_content
                    })
                    
                except Exception as e:
                    logger.error(f"Error parsing Blue Origin job link: {e}")
                    continue
            
            # If no job links found with workday pattern, try alternative approach
            if not jobs:
                logger.info("No workday job links found, trying alternative parsing...")
                # Look for any links that might contain job information
                all_links = soup.find_all('a', href=True)
                
                for link in all_links:
                    try:
                        href = link.get('href', '')
                        if 'job' in href.lower() or 'career' in href.lower():
                            job_url = urljoin(base_url, href)
                            
                            # Skip duplicates
                            if job_url in seen_jobs:
                                continue
                            seen_jobs.add(job_url)
                            
                            title = link.get_text(strip=True)
                            if not title or len(title) < 10:
                                continue
                            
                            # Clean up title - add spaces between concatenated words
                            title = re.sub(r'([a-z])([A-Z])', r'\1 \2', title)  # Add space between camelCase
                            title = re.sub(r'([A-Za-z])(\d)', r'\1 \2', title)  # Add space between letter and number
                            title = re.sub(r'(\d)([A-Za-z])', r'\1 \2', title)  # Add space between number and letter
                            title = re.sub(r'\s+', ' ', title).strip()  # Clean up multiple spaces
                            
                            # Remove extra metadata from title - be more specific
                            title = re.sub(r'\s+Location\s+\d+\s+Locations?.*', '', title)
                            title = re.sub(r'\s+Employment\s+Type.*', '', title)
                            title = re.sub(r'\s+Time\s+Type.*', '', title)
                            title = re.sub(r'\s+Category.*', '', title)
                            title = re.sub(r'\s+Requisition\s+ID.*', '', title)
                            title = re.sub(r'\s+', ' ', title).strip()  # Clean up spaces again
                            
                            # Skip navigation and non-job links
                            if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign']):
                                continue
                            
                            # Look for location
                            location = "N/A"
                            parent = link.parent
                            if parent:
                                location_text = parent.get_text(strip=True)
                                location_match = re.search(r'(\d+\s+Locations?|[A-Za-z\s]+,\s*[A-Z]{2})', location_text, re.I)
                                if location_match:
                                    location = location_match.group(1).strip()
                            
                            # Get the full HTML content of the job element
                            job_element = link.parent
                            while job_element and job_element.name not in ['div', 'article', 'li', 'section']:
                                job_element = job_element.parent
                            
                            if job_element:
                                raw_content = str(job_element)
                            else:
                                raw_content = str(link.parent) if link.parent else link.get_text(strip=True)
                            
                            jobs.append({
                                "url": job_url,
                                "job_title": title,
                                "company": "Blue Origin",
                                "location": location,
                                "raw_content": raw_content
                            })
                            
                    except Exception as e:
                        logger.error(f"Error parsing Blue Origin alternative link: {e}")
                        continue
            
            logger.info(f"Found {len(jobs)} Blue Origin jobs")
            
        except Exception as e:
            logger.error(f"Error parsing Blue Origin page: {e}")
        
        return jobs
    
    def parse_epic_games(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Parse Epic Games career page with improved selectors"""
        jobs = []
        seen_jobs = set()  # Track seen jobs to avoid duplicates
        
        try:
            logger.info("Parsing Epic Games jobs...")
            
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
                    
                    # Epic Games has a specific format: "JobTitleEpic GamesDepartmentLocation"
                    # We need to parse this carefully
                    
                    # Look for the pattern: JobTitle + Epic Games + Department + Location
                    # Example: "Concept Artist InternEpic GamesArt & AnimationLondon, United Kingdom"
                    
                    # First, try to find the job title by looking for text before "Epic Games"
                    # The pattern is: "JobTitleEpic GamesDepartmentLocation"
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
                    
                    # Extract location from the end of the raw text
                    location = "N/A"
                    # Look for location pattern at the end: "City, Country"
                    # The raw text format is: "JobTitleEpic GamesDepartmentLocation"
                    # We need to extract just the location part at the end
                    
                    # Try to find location patterns at the end
                    if "United Kingdom" in raw_text:
                        # Find the last occurrence of a city before "United Kingdom"
                        # The format is "City, United Kingdom" or "CityUnited Kingdom"
                        uk_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?United Kingdom$', raw_text)
                        if uk_match:
                            city = uk_match.group(1).strip()
                            # Extract just the city name - look for common city patterns
                            city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                            if city_match:
                                city = city_match.group(1)
                            location = f"{city}, United Kingdom"
                    elif "United States" in raw_text:
                        # Find the last occurrence of a city before "United States"
                        us_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?United States$', raw_text)
                        if us_match:
                            city = us_match.group(1).strip()
                            # Extract just the city name - look for common city patterns
                            city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                            if city_match:
                                city = city_match.group(1)
                            location = f"{city}, United States"
                    elif "Canada" in raw_text:
                        # Find the last occurrence of a city before "Canada"
                        ca_match = re.search(r'([A-Za-z\s]+)(?:,\s*)?Canada$', raw_text)
                        if ca_match:
                            city = ca_match.group(1).strip()
                            # Extract just the city name - look for common city patterns
                            city_match = re.search(r'(London|Cary|Bellevue|Vancouver|Seattle|New York|Los Angeles|San Francisco|Austin|Boston|Chicago|Denver|Detroit|Houston|Miami|Minneapolis|Nashville|Philadelphia|Phoenix|Portland|San Diego|San Jose|Tampa|Washington)$', city)
                            if city_match:
                                city = city_match.group(1)
                            location = f"{city}, Canada"
                    
                    # Get the full HTML content of the job element
                    # Find the parent container that contains the complete job information
                    job_element = link.parent
                    while job_element and job_element.name not in ['div', 'article', 'li', 'section']:
                        job_element = job_element.parent
                    
                    if job_element:
                        raw_content = str(job_element)
                    else:
                        raw_content = str(link.parent) if link.parent else raw_text
                    
                    jobs.append({
                        "url": job_url,
                        "job_title": title,
                        "company": "Epic Games",
                        "location": location,
                        "raw_content": raw_content
                    })
                    
                except Exception as e:
                    logger.error(f"Error parsing Epic Games job link: {e}")
                    continue
            
            logger.info(f"Found {len(jobs)} Epic Games jobs")
            
        except Exception as e:
            logger.error(f"Error parsing Epic Games page: {e}")
        
        return jobs
    
    def parse_tesla(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Parse Tesla career page"""
        jobs = []
        try:
            logger.info("Parsing Tesla jobs...")
            
            # Tesla uses a different structure, look for job listings
            job_elements = soup.find_all(['div', 'article'], class_=re.compile(r'job|position|listing|card', re.I))
            
            for element in job_elements:
                try:
                    # Look for job title
                    title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'], class_=re.compile(r'title|heading|job', re.I))
                    if not title_elem:
                        title_elem = element.find('a', href=True)
                    
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    if not title or len(title) < 5:
                        continue
                    
                    # Skip navigation
                    if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign']):
                        continue
                    
                    job_url = ""
                    if title_elem.name == 'a':
                        job_url = urljoin(base_url, title_elem['href'])
                    else:
                        link = element.find('a', href=True)
                        if link:
                            job_url = urljoin(base_url, link['href'])
                    
                    # Look for location
                    location = "N/A"
                    location_elem = element.find(text=re.compile(r'location|city|state', re.I))
                    if location_elem:
                        location = location_elem.strip()
                    
                    jobs.append({
                        "url": job_url,
                        "job_title": title,
                        "company": "Tesla",
                        "location": location,
                        "raw_content": element.get_text(strip=True)
                    })
                    
                except Exception as e:
                    logger.error(f"Error parsing Tesla job element: {e}")
                    continue
            
            logger.info(f"Found {len(jobs)} Tesla jobs")
            
        except Exception as e:
            logger.error(f"Error parsing Tesla page: {e}")
        
        return jobs
    
    def parse_amazon(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Parse Amazon career page"""
        jobs = []
        seen_jobs = set()  # Track seen jobs to avoid duplicates
        
        try:
            logger.info("Parsing Amazon jobs...")
            
            # Look for job links specifically - Amazon uses specific job URLs
            job_links = soup.find_all('a', href=re.compile(r'/jobs/\d+/'))
            
            for link in job_links:
                try:
                    job_url = urljoin(base_url, link['href'])
                    
                    # Skip duplicates
                    if job_url in seen_jobs:
                        continue
                    seen_jobs.add(job_url)
                    
                    # Extract job title from link text or nearby elements
                    title = link.get_text(strip=True)
                    if not title or len(title) < 10:
                        continue
                    
                    # Clean up title
                    title = re.sub(r'\s+', ' ', title).strip()
                    
                    # Skip navigation and non-job content
                    if any(skip in title.lower() for skip in ['filter', 'search', 'home', 'teams', 'locations', 'job categories', 'my career', 'my applications', 'account security', 'settings', 'sign out', 'resources', 'disability accommodations', 'benefits', 'inclusive experiences', 'interview tips', 'leadership principles', 'working at amazon', 'faq', 'privacy and data', 'impressum']):
                        continue
                    
                    # Look for location in the parent container
                    location = "N/A"
                    parent = link.parent
                    
                    # First try to find location in the immediate parent's text
                    if parent:
                        parent_text = parent.get_text(strip=True)
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?', parent_text)
                        if location_match:
                            location = location_match.group(1).strip()
                    
                    # If no location found, look in the full text of the link
                    if location == "N/A":
                        full_text = link.get_text(strip=True)
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?', full_text)
                        if location_match:
                            location = location_match.group(1).strip()
                    
                    # If still no location found, try looking in the raw HTML content
                    if location == "N/A" and parent:
                        html_content = str(parent)
                        # Try multiple patterns to find the location
                        patterns = [
                            r'<li[^>]*>([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?</li>',
                            r'>([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?<',
                            r'([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?'
                        ]
                        
                        for pattern in patterns:
                            location_match = re.search(pattern, html_content)
                            if location_match:
                                location = location_match.group(1).strip()
                                break
                    
                    # If still no location, try looking in the grandparent container
                    if location == "N/A" and parent and parent.parent:
                        grandparent = parent.parent
                        grandparent_text = grandparent.get_text(strip=True)
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?', grandparent_text)
                        if location_match:
                            location = location_match.group(1).strip()
                    
                    # If still no location, try looking in the grandparent's HTML
                    if location == "N/A" and parent and parent.parent:
                        grandparent_html = str(parent.parent)
                        location_match = re.search(r'<li[^>]*>([A-Za-z\s]+,\s*[A-Z]{2})(?:,\s*[A-Za-z\s]+)?</li>', grandparent_html)
                        if location_match:
                            location = location_match.group(1).strip()
                    
                    # Clean up the location if it contains extra text
                    if location != "N/A":
                        # Remove any extra text that might have been captured
                        location = re.sub(r'Locations.*', '', location)
                        location = re.sub(r'^[^A-Za-z]*', '', location)  # Remove leading non-letters
                        location = re.sub(r'[^A-Za-z\s,]*$', '', location)  # Remove trailing non-letters
                        location = location.strip()
                        
                        # If the location is too long or contains multiple locations, try to extract just the first one
                        if len(location) > 50 or ',' in location and location.count(',') > 1:
                            # Look for the first "City, State" pattern
                            first_location = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', location)
                            if first_location:
                                location = first_location.group(1).strip()
                        
                        # If location doesn't have a state, try to find it in the original text
                        if location != "N/A" and ',' not in location:
                            # Look for "City, State" pattern in the original HTML
                            if parent and parent.parent:
                                grandparent_html = str(parent.parent)
                                state_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2})', grandparent_html)
                                if state_match:
                                    location = state_match.group(1).strip()
                    
                    # Get the full HTML content of the job element
                    job_element = link.parent
                    while job_element and job_element.name not in ['div', 'article', 'li', 'section']:
                        job_element = job_element.parent
                    
                    if job_element:
                        raw_content = str(job_element)
                    else:
                        raw_content = str(link.parent) if link.parent else link.get_text(strip=True)
                    
                    jobs.append({
                        "url": job_url,
                        "job_title": title,
                        "company": "Amazon",
                        "location": location,
                        "raw_content": raw_content
                    })
                    
                except Exception as e:
                    logger.error(f"Error parsing Amazon job link: {e}")
                    continue
            
            # If no job links found, try alternative approach
            if not jobs:
                logger.info("No job links found, trying alternative parsing...")
                job_elements = soup.find_all(['div', 'article'], class_=re.compile(r'job|position|listing|result|card', re.I))
                
                for element in job_elements:
                    try:
                        # Look for job title
                        title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'a'], class_=re.compile(r'title|heading|job', re.I))
                        if not title_elem:
                            title_elem = element.find('a', href=True)
                        
                        if not title_elem:
                            continue
                        
                        title = title_elem.get_text(strip=True)
                        if not title or len(title) < 10:
                            continue
                        
                        # Skip navigation and non-job content
                        if any(skip in title.lower() for skip in ['filter', 'search', 'home', 'teams', 'locations', 'job categories', 'my career', 'my applications', 'account security', 'settings', 'sign out', 'resources', 'disability accommodations', 'benefits', 'inclusive experiences', 'interview tips', 'leadership principles', 'working at amazon', 'faq', 'privacy and data', 'impressum']):
                            continue
                        
                        job_url = ""
                        if title_elem.name == 'a':
                            job_url = urljoin(base_url, title_elem['href'])
                        else:
                            link = element.find('a', href=True)
                            if link:
                                job_url = urljoin(base_url, link['href'])
                        
                        # Skip if no valid URL
                        if not job_url or 'javascript:' in job_url:
                            continue
                        
                        # Skip duplicates
                        if job_url in seen_jobs:
                            continue
                        seen_jobs.add(job_url)
                        
                        # Look for location
                        location = "N/A"
                        element_text = element.get_text(strip=True)
                        location_match = re.search(r'([A-Za-z\s]+,\s*[A-Z]{2}(?:,\s*[A-Za-z\s]+)?)', element_text)
                        if location_match:
                            location = location_match.group(1).strip()
                        
                        # Get the full HTML content of the job element
                        raw_content = str(element)
                        
                        jobs.append({
                            "url": job_url,
                            "job_title": title,
                            "company": "Amazon",
                            "location": location,
                            "raw_content": raw_content
                        })
                        
                    except Exception as e:
                        logger.error(f"Error parsing Amazon job element: {e}")
                        continue
            
            logger.info(f"Found {len(jobs)} Amazon jobs")
            
        except Exception as e:
            logger.error(f"Error parsing Amazon page: {e}")
        
        return jobs
    
    def parse_tiktok(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Parse TikTok career page"""
        jobs = []
        try:
            logger.info("Parsing TikTok jobs...")
            
            # TikTok uses dynamic content, look for job listings
            job_elements = soup.find_all(['div', 'li'], class_=re.compile(r'job|position|item|card', re.I))
            
            for element in job_elements:
                try:
                    title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'span', 'a'], class_=re.compile(r'title|name|heading', re.I))
                    if not title_elem:
                        title_elem = element.find('a', href=True)
                    
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    if not title or len(title) < 5:
                        continue
                    
                    job_url = ""
                    if title_elem.name == 'a':
                        job_url = urljoin(base_url, title_elem['href'])
                    else:
                        link = element.find('a', href=True)
                        if link:
                            job_url = urljoin(base_url, link['href'])
                    
                    # Skip navigation and non-job content
                    if any(skip in title.lower() for skip in ['home', 'careers', 'about', 'contact', 'login', 'sign', 'early careers', 'apply', 'cookies policy', 'privacy policy', 'legal']):
                        continue
                    
                    # Skip if URL doesn't look like a job posting
                    if 'legal' in job_url or 'privacy' in job_url or 'cookies' in job_url:
                        continue
                    
                    # Look for location
                    location = "N/A"
                    location_elem = element.find(text=re.compile(r'location|city|state', re.I))
                    if location_elem:
                        location = location_elem.strip()
                    
                    jobs.append({
                        "url": job_url,
                        "job_title": title,
                        "company": "TikTok",
                        "location": location,
                        "raw_content": element.get_text(strip=True)
                    })
                    
                except Exception as e:
                    logger.error(f"Error parsing TikTok job element: {e}")
                    continue
            
            logger.info(f"Found {len(jobs)} TikTok jobs")
            
        except Exception as e:
            logger.error(f"Error parsing TikTok page: {e}")
        
        return jobs
    
    def parse_jobs(self, url: str, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Route to appropriate parser based on URL"""
        if 'blueorigin' in url:
            return self.parse_blue_origin(soup, url)
        elif 'tiktok' in url:
            return self.parse_tiktok(soup, url)
        elif 'epicgames' in url:
            return self.parse_epic_games(soup, url)
        elif 'tesla' in url:
            return self.parse_tesla(soup, url)
        elif 'amazon' in url:
            return self.parse_amazon(soup, url)
        else:
            logger.warning(f"No specific parser for {url}")
            return []
    
    def save_jobs_to_file(self, company_name: str, jobs: List[Dict[str, str]]):
        """Save scraped jobs to JSON file"""
        try:
            # Ensure directory exists
            os.makedirs('career_postings.json', exist_ok=True)
            
            # Create filename
            filename = f"career_postings.json/{company_name}.json"
            
            # Prepare data in template format
            data = {
                "all_career_postings": jobs,
                "scraped_at": datetime.now().isoformat(),
                "total_jobs": len(jobs)
            }
            
            # Save to file
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved {len(jobs)} jobs to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving jobs to file: {e}")
    
    def scrape_all_urls(self, urls: List[str]):
        """Main method to scrape all URLs"""
        logger.info(f"Starting to scrape {len(urls)} URLs")
        
        for i, url in enumerate(urls, 1):
            try:
                logger.info(f"Scraping URL {i}/{len(urls)}: {url}")
                
                # Use Selenium for all sites since they're JavaScript-heavy
                soup = self.scrape_with_selenium(url)
                if not soup:
                    logger.error(f"Failed to scrape {url}")
                    continue
                
                # Parse jobs from the page
                jobs = self.parse_jobs(url, soup)
                logger.info(f"Found {len(jobs)} jobs on {url}")
                
                # Check if this is Blue Origin and has pagination
                if 'blueorigin' in url and 'page=' not in url:
                    # Try to get page 2 as well
                    page2_url = url + "&page=2"
                    logger.info(f"Checking for page 2: {page2_url}")
                    
                    page2_soup = self.scrape_with_selenium(page2_url)
                    if page2_soup:
                        page2_jobs = self.parse_jobs(page2_url, page2_soup)
                        logger.info(f"Found {len(page2_jobs)} additional jobs on page 2")
                        jobs.extend(page2_jobs)
                
                # Save jobs to file
                company_name = self._get_company_name(url)
                self.save_jobs_to_file(company_name, jobs)
                
                # Add delay between requests
                self._random_delay()
                
            except Exception as e:
                logger.error(f"Error processing {url}: {e}")
                continue
        
        logger.info("Scraping completed!")

def load_urls_from_file(filename: str) -> List[str]:
    """Load URLs from the test file"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Extract URLs from the Python list format
        urls = []
        for line in content.split('\n'):
            if 'https://' in line:
                # Extract URL from the line
                url_match = re.search(r'https://[^\s"\']+', line)
                if url_match:
                    urls.append(url_match.group())
        
        return urls
    except Exception as e:
        logger.error(f"Error loading URLs from {filename}: {e}")
        return []

def main():
    """Main execution function"""
    logger.info("Starting Career Scraper V2")
    
    # Load URLs
    urls = load_urls_from_file('test_career_urls.json')
    if not urls:
        logger.error("No URLs found to scrape")
        return
    
    logger.info(f"Loaded {len(urls)} URLs to scrape")
    
    # Initialize and run scraper
    with CareerScraperV2() as scraper:
        scraper.scrape_all_urls(urls)

if __name__ == "__main__":
    main()
