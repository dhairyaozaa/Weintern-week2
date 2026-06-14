# Books to Scrape Web Scraper

A Python web scraper that extracts book data (title, price, rating, URL) from [Books to Scrape](http://books.toscrape.com) and saves it to a clean CSV file. The scraper handles pagination, respects `robots.txt`, and gracefully deals with missing data and HTTP errors.

---

## Features

-  Scrapes **title, price, rating, and URL** for each book  
-  Follows **pagination** across multiple pages (configurable)  
-  **Respects** the site's `robots.txt` and includes a **request delay**  
-  Handles missing fields, timeouts, and HTTP errors without crashing  
-  Outputs a well‑structured **CSV file** ready for analysis  
-  All dependencies are plain Python (`requests`, `BeautifulSoup4`) – no heavy frameworks
-  Basic GUI


---
(image.png)
(image-1.png)