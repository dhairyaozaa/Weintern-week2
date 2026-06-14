import csv
import time
import threading
import tkinter as tk
from tkinter import ttk
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup


class ScraperGUI:
    # ---------- Configuration ----------
    BASE_URL = "http://books.toscrape.com/"
    CATALOGUE_PATH = "/catalogue/page-{}.html"
    MAX_PAGES = 2                 # Set to None to scrape all pages
    REQUEST_DELAY = 1             # Seconds between requests
    USER_AGENT = "Mozilla/5.0 (compatible; EducationalScraper/1.0)"
    CSV_FILENAME = "books_scraped.csv"

    def __init__(self, root):
        self.root = root
        self.root.title("Book Scraper – Books to Scrape")
        self.root.geometry("900x500")
        self.root.configure(bg="#000000")

        # Style configuration – dark theme with pink accents
        style = ttk.Style()
        style.theme_use("clam")   # clam theme supports custom colours well
        style.configure(".", background="#000000", foreground="#FF69B4",
                        font=("Segoe UI", 10, "bold"))
        style.configure("TLabel", background="#000000", foreground="#FF69B4",
                        font=("Segoe UI", 10, "bold"))
        style.configure("TButton", background="#1a1a1a", foreground="#FF69B4",
                        font=("Segoe UI", 11, "bold"), borderwidth=0)
        style.map("TButton", background=[("active", "#330033")])
        style.configure("Treeview", background="#000000", fieldbackground="#000000",
                        foreground="#FFB6C1", font=("Segoe UI", 9, "bold"))
        style.configure("Treeview.Heading", background="#1a0000", foreground="#FF1493",
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#4B0082")])
        # Increase row height for readability
        style.configure("Treeview", rowheight=25)

        # Title label
        title_label = ttk.Label(root, text="Books to Scrape – Extracted Data",
                                font=("Segoe UI", 16, "bold"),
                                foreground="#FF69B4", background="#000000")
        title_label.pack(pady=10)

        # Table frame
        table_frame = ttk.Frame(root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Treeview (table)
        columns = ("title", "price", "rating", "url")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                 selectmode="browse")
        self.tree.heading("title", text="Title")
        self.tree.heading("price", text="Price")
        self.tree.heading("rating", text="Rating")
        self.tree.heading("url", text="URL")
        self.tree.column("title", width=250)
        self.tree.column("price", width=80, anchor="center")
        self.tree.column("rating", width=80, anchor="center")
        self.tree.column("url", width=400)

        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        # Control panel
        control_frame = ttk.Frame(root)
        control_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.scrape_button = ttk.Button(control_frame, text="Start Scraping",
                                        command=self.start_scraping)
        self.scrape_button.pack(side=tk.LEFT, padx=5)
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(control_frame, textvariable=self.status_var,
                                 background="#000000", foreground="#FFB6C1",
                                 font=("Segoe UI", 9, "bold"))
        status_label.pack(side=tk.LEFT, padx=10)

    # ---------- Scraping methods (moved into the class) ----------
    @staticmethod
    def allowed_by_robots(url, user_agent=USER_AGENT):
        """Check if the path is allowed in robots.txt."""
        rp = RobotFileParser()
        rp.set_url(urljoin(url, "/robots.txt"))
        try:
            rp.read()
        except Exception:
            return True
        return rp.can_fetch(user_agent, url)

    @staticmethod
    def extract_book_data(book_soup, base_url):
        data = {"title": "N/A", "price": "N/A", "rating": "N/A", "url": "N/A"}
        title_tag = book_soup.h3.a
        if title_tag:
            data["title"] = title_tag.get("title", "N/A").strip()
        price_tag = book_soup.find("p", class_="price_color")
        if price_tag:
            data["price"] = price_tag.text.strip()
        rating_tag = book_soup.find("p", class_="star-rating")
        if rating_tag:
            classes = rating_tag.get("class", [])
            if len(classes) > 1:
                data["rating"] = classes[1]
        link_tag = title_tag
        if link_tag and link_tag.get("href"):
            data["url"] = urljoin(base_url, link_tag["href"])
        return data

    def scrape_page(self, page_url):
        try:
            response = requests.get(page_url,
                                    headers={"User-Agent": self.USER_AGENT},
                                    timeout=10)
            response.raise_for_status()
        except requests.exceptions.RequestException:
            return []
        soup = BeautifulSoup(response.text, "html.parser")
        book_containers = soup.find_all("article", class_="product_pod")
        return [self.extract_book_data(book, page_url) for book in book_containers]

    def get_all_books(self):
        books = []
        page = 1
        if not self.allowed_by_robots(self.BASE_URL):
            return books
        while True:
            if self.MAX_PAGES is not None and page > self.MAX_PAGES:
                break
            page_url = self.BASE_URL if page == 1 else urljoin(self.BASE_URL,
                                                               self.CATALOGUE_PATH.format(page))
            page_books = self.scrape_page(page_url)
            if not page_books:
                break
            books.extend(page_books)
            # Check for next page link
            try:
                soup = BeautifulSoup(requests.get(page_url,
                                                  headers={"User-Agent": self.USER_AGENT}).text,
                                     "html.parser")
            except Exception:
                break
            if not soup.find("li", class_="next"):
                break
            page += 1
            time.sleep(self.REQUEST_DELAY)
        return books

    def save_csv(self, data):
        with open(self.CSV_FILENAME, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "price", "rating", "url"])
            writer.writeheader()
            writer.writerows(data)

    # ---------- GUI update thread‑safe methods ----------
    def _do_scrape(self):
        """Runs in a separate thread, then schedules GUI update."""
        self.status_var.set("Scraping in progress...")
        self.scrape_button.config(state=tk.DISABLED)
        books = self.get_all_books()
        if books:
            self.save_csv(books)
        # Schedule GUI update in the main thread
        self.root.after(0, self._update_gui, books)

    def _update_gui(self, books):
        """Update treeview and status (runs in main thread)."""
        self.tree.delete(*self.tree.get_children())
        for book in books:
            self.tree.insert("", tk.END, values=(
                book["title"], book["price"], book["rating"], book["url"]
            ))
        self.status_var.set(f"Done. {len(books)} books scraped & saved to {self.CSV_FILENAME}.")
        self.scrape_button.config(state=tk.NORMAL)

    def start_scraping(self):
        """Launch the scraping thread."""
        threading.Thread(target=self._do_scrape, daemon=True).start()


if __name__ == "__main__":
    root = tk.Tk()
    app = ScraperGUI(root)
    root.mainloop()