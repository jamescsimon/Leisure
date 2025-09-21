Perfect ✅ — you want an investigation toolkit where Python doesn’t just scrape, but also explains step-by-step what it tried, what it found, and why it failed. The logs should be rich, so after running the script you understand exactly what happened for each strategy.

Here’s the updated prompt you can paste into ChatGPT (or similar) to generate that kind of tool:

⸻

Prompt:

I want you to build me a Python investigation toolkit for scraping company career pages.

Key Requirements
	1.	Input
	•	The script should accept either:
	•	A single company career page URL, or
	•	A list of multiple URLs.
	•	It should loop through each URL.
	2.	Strategies (tested in order, but each also callable individually)
	•	ATS API detection: If URL belongs to Lever, Greenhouse, Ashby, SmartRecruiters (or Workday stub), attempt vendor API fetch.
	•	JSON-LD JobPosting: Parse <script type="application/ld+json"> and check for @type: "JobPosting".
	•	Inline JSON blobs: Look for __NEXT_DATA__, __INITIAL_STATE__, "jobs": in page source and attempt JSON parsing.
	•	Static HTML parsing: Identify repeating job cards via BeautifulSoup (titles, links, locations).
	•	JavaScript fallback (Playwright): Render the page, wait for jobs, then scrape DOM elements.
	3.	Logging / Investigation mode (very detailed)
	•	For each URL and strategy, print step-by-step logs:
	•	What strategy was attempted.
	•	What indicators were detected (e.g. “Found <script type=ld+json> with 2 JSON objects”).
	•	Success or failure (with reason).
	•	How many jobs were extracted.
	•	If failed, why (e.g. “No JobPosting objects found”, “JSON blob not parseable”, “No matching selectors found in DOM”).
	•	If jobs are found, print a few sample job titles + URLs so I can verify easily.
	•	At the end of each URL, print a summary report showing which strategies succeeded and which failed.
	4.	Normalization
	•	Include a helper normalize_job(raw, vendor=None) to unify output into this schema:

{
  "company": "<company>",
  "title": "<job title>",
  "location": "<location>",
  "employment_type": "<employment type>",
  "description_html": "<description>",
  "apply_url": "<application link>",
  "date_posted": "<date if available>",
  "job_id": "<unique ID if available>",
  "source_url": "<page where found>"
}

	•	But also allow me to view raw extracted data during investigation.

	5.	Output
	•	Print detailed logs to the console (main investigation output).
	•	Optionally, save successful results to CSV and JSON (jobs.csv, jobs.json).
	•	Include a per-URL investigation report with counts and reasons for failure/success.
	6.	Code requirements
	•	Use requests, BeautifulSoup, json, re, and playwright.
	•	Organize strategies into modular functions:
	•	fetch_from_vendor(url)
	•	extract_jsonld(url)
	•	extract_inline_json(url)
	•	extract_html_cards(url)
	•	extract_with_playwright(url)
	•	Add an orchestration function investigate_url(url) that runs all strategies on a URL and logs results.
	•	Add investigate_all(urls) to loop over multiple companies.
	•	Code must be beginner-friendly, with clear comments.

Goal

This is not just about scraping — it’s about investigating and documenting. The output should make it crystal clear which strategy works on a given site, which fails, and why.
