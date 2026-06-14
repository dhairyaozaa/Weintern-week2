#!/usr/bin/env python3
"""
Directory Organizer – Soft Dark Theme with Roboto Fonts.
"""

import os
import shutil
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import platform

# Category configuration
CATEGORIES = {
    'Images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.tiff', '.ico'],
    'Documents': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.xls', '.xlsx', '.ppt', '.pptx', '.md'],
    'Videos': ['.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm'],
    'Music': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'],
    'Code': ['.py', '.js', '.html', '.css', '.cpp', '.c', '.java', '.go', '.rs', '.json', '.xml', '.yaml', '.yml', '.sh', '.bat', '.ps1', '.rb', '.php'],
}

def get_category(ext: str) -> str:
    ext = ext.lower()
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return 'Others'

def get_unique_filename(dest_dir: str, filename: str) -> str:
    base, ext = os.path.splitext(filename)
    counter = 1
    new_name = filename
    dest_path = os.path.join(dest_dir, new_name)
    while os.path.exists(dest_path):
        new_name = f"{base}_{counter}{ext}"
        dest_path = os.path.join(dest_dir, new_name)
        counter += 1
    return dest_path

class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind('<Enter>', self.show)
        widget.bind('<Leave>', self.hide)

    def show(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1)
        label.pack()

    def hide(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None

class OrganizerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Directory Organizer")
        self.root.geometry("850x700")
        self.root.minsize(750, 600)
        self.root.configure(bg='#1e1e1e')

        self.source_dir = tk.StringVar()
        self.dry_run = tk.BooleanVar(value=False)
        self.running = False
        self.stop_requested = False

        # Platform-specific fonts (no fallback list – just one family)
        if platform.system() == 'Windows':
            regular_family = 'Segoe UI'
            mono_family = 'Consolas'
        elif platform.system() == 'Darwin':  # macOS
            regular_family = 'Helvetica Neue'
            mono_family = 'Menlo'
        else:  # Linux and others
            regular_family = 'Arial'
            mono_family = 'Courier New'

        self.regular_font = (regular_family, 10)
        self.bold_font = (regular_family, 10, 'bold')
        self.mono_font = (mono_family, 9)

        # Soft color palette
        self.bg_dark = '#1e1e1e'
        self.bg_medium = '#2d2d2d'
        self.bg_light = '#3d3d3d'
        self.fg_muted = "#c48b37"      
        self.fg_text = "#d19351"
        self.log_bg = '#e0a96d'        
        self.log_fg = '#1e1e1e'
        self.accent = "#e9b074"    

        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Base widget styles
        self.style.configure('TFrame', background=self.bg_dark)
        self.style.configure('TLabelframe', background=self.bg_dark, foreground=self.fg_muted)
        self.style.configure('TLabelframe.Label', background=self.bg_dark, foreground=self.fg_muted,
                             font=self.bold_font)  # Bold for all LabelFrame titles
        self.style.configure('TLabel', background=self.bg_dark, foreground=self.fg_muted,
                             font=self.regular_font)
        self.style.configure('TEntry', fieldbackground=self.bg_medium, foreground=self.fg_text,
                             font=self.regular_font)
        self.style.configure('TButton', background=self.bg_medium, foreground=self.fg_muted,
                             font=self.regular_font)
        self.style.map('TButton', background=[('active', self.bg_light)])
        
        # Accent button (Start)
        self.style.configure('Accent.TButton', background=self.bg_light, foreground=self.fg_muted,
                             font=self.bold_font)
        self.style.map('Accent.TButton', background=[('active', '#4a4a4a')])
        
        # Danger button (Stop)
        self.style.configure('Danger.TButton', background='#7a2e2e', foreground='#ffb3b3',
                             font=self.regular_font)
        self.style.map('Danger.TButton', background=[('active', '#8a3e3e')])
        
        # Progress bar
        self.style.configure('TProgressbar', thickness=12, troughcolor=self.bg_medium,
                             background=self.accent)
        
        # Checkbutton
        self.style.configure('TCheckbutton', background=self.bg_dark, foreground=self.fg_muted,
                             font=self.regular_font)
        self.style.map('TCheckbutton', background=[('active', self.bg_dark)])

        self.create_widgets()
        self.center_window()

    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f'{w}x{h}+{x}+{y}')

    def create_widgets(self):
        main = ttk.Frame(self.root, padding="10")
        main.pack(fill=tk.BOTH, expand=True)
        main.grid_rowconfigure(0, weight=0)
        main.grid_rowconfigure(1, weight=0)
        main.grid_rowconfigure(2, weight=0)
        main.grid_rowconfigure(3, weight=0)
        main.grid_rowconfigure(4, weight=1)   # Activity log
        main.grid_rowconfigure(5, weight=2)   # Summary report (bigger)
        main.grid_columnconfigure(0, weight=1)

        # --- Directory selection ---
        dir_frame = ttk.LabelFrame(main, text="📁 Target Directory", padding="5")
        dir_frame.grid(row=0, column=0, sticky="ew", pady=(0,10))
        dir_frame.columnconfigure(0, weight=1)
        ttk.Entry(dir_frame, textvariable=self.source_dir).grid(row=0, column=0, sticky="ew", padx=(0,5))
        btn_browse = ttk.Button(dir_frame, text="Browse", command=self.browse_dir)
        btn_browse.grid(row=0, column=1)
        ToolTip(btn_browse, "Select the folder to organize")

        # --- Options ---
        opts_frame = ttk.LabelFrame(main, text="⚙️ Options", padding="5")
        opts_frame.grid(row=1, column=0, sticky="ew", pady=(0,10))
        self.dry_run_cb = ttk.Checkbutton(opts_frame, text="Dry Run (preview only, no changes)", variable=self.dry_run)
        self.dry_run_cb.pack(anchor=tk.W)
        ToolTip(self.dry_run_cb, "Simulate organization without moving any files")

        # --- Progress bar ---
        self.progress = ttk.Progressbar(main, orient=tk.HORIZONTAL, mode='determinate')
        self.progress.grid(row=2, column=0, sticky="ew", pady=(0,10))

        # --- Control buttons ---
        btn_frame = ttk.Frame(main)
        btn_frame.grid(row=3, column=0, sticky="ew", pady=(0,10))
        self.btn_start = ttk.Button(btn_frame, text="▶ Start Organizing", command=self.start_organizing, style='Accent.TButton')
        self.btn_start.pack(side=tk.LEFT, padx=(0,5))
        self.btn_stop = ttk.Button(btn_frame, text="■ Stop", command=self.stop_organizing, style='Danger.TButton', state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT)

        # --- Activity Log (soft peach background) ---
        log_frame = ttk.LabelFrame(main, text="📋 Activity Log", padding="5")
        log_frame.grid(row=4, column=0, sticky="nsew", pady=(0,5))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        self.log_area = tk.Text(log_frame, wrap=tk.WORD, bg=self.log_bg, fg=self.log_fg,
                                font=self.mono_font, relief=tk.FLAT, borderwidth=0)
        scroll_log = ttk.Scrollbar(log_frame, command=self.log_area.yview)
        self.log_area.configure(yscrollcommand=scroll_log.set)
        scroll_log.grid(row=0, column=1, sticky="ns")
        self.log_area.grid(row=0, column=0, sticky="nsew")

        # --- Summary Report (soft peach background) ---
        preview_frame = ttk.LabelFrame(main, text="📊 Summary Report", padding="5")
        preview_frame.grid(row=5, column=0, sticky="nsew")
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)

        self.summary_text = tk.Text(preview_frame, wrap=tk.WORD, bg=self.log_bg, fg=self.log_fg,
                                    font=self.regular_font, relief=tk.FLAT, borderwidth=0)
        scroll_sum = ttk.Scrollbar(preview_frame, command=self.summary_text.yview)
        self.summary_text.configure(yscrollcommand=scroll_sum.set)
        scroll_sum.grid(row=0, column=1, sticky="ns")
        self.summary_text.grid(row=0, column=0, sticky="nsew")
        self.summary_text.config(state=tk.DISABLED)

        # --- Status bar ---
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=6, column=0, sticky="ew", pady=(5,0))
        status_bar.configure(background=self.bg_medium, foreground=self.fg_muted,
                             font=self.regular_font)

    def browse_dir(self):
        d = filedialog.askdirectory(title="Select Directory to Organize")
        if d:
            self.source_dir.set(d)

    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_area.insert(tk.END, f"[{timestamp}] ", ('bold',))
        self.log_area.insert(tk.END, f"{message}\n")
        self.log_area.see(tk.END)
        self.log_area.tag_configure('bold', font=(self.mono_font[0], self.mono_font[1], 'bold'))
        self.root.update_idletasks()

    def clear_log(self):
        self.log_area.delete(1.0, tk.END)

    def update_summary(self, text):
        self.summary_text.config(state=tk.NORMAL)
        self.summary_text.delete(1.0, tk.END)
        self.summary_text.insert(tk.END, text)
        self.summary_text.config(state=tk.DISABLED)
        self.root.update_idletasks()

    def update_progress(self, current, total):
        if total > 0:
            self.progress['value'] = (current / total) * 100
        self.root.update_idletasks()

    def start_organizing(self):
        src = self.source_dir.get().strip()
        if not src:
            messagebox.showerror("Error", "Please select a source directory.")
            return
        if not os.path.isdir(src):
            messagebox.showerror("Error", "Directory does not exist.")
            return

        self.running = True
        self.stop_requested = False
        self.btn_start.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.dry_run_cb.config(state=tk.DISABLED)
        self.clear_log()
        self.update_summary("")
        self.progress['value'] = 0
        self.status_var.set("Scanning...")

        thread = threading.Thread(target=self.run_organizer, args=(src, self.dry_run.get()))
        thread.daemon = True
        thread.start()

    def stop_organizing(self):
        self.stop_requested = True
        self.status_var.set("Stopping after current operation...")

    def run_organizer(self, source_dir, dry_run):
        files = []
        with os.scandir(source_dir) as entries:
            for entry in entries:
                if entry.is_file() and not entry.name.startswith('.'):
                    files.append(entry.path)
        total = len(files)
        if total == 0:
            self.log("No files to organize (skipping subdirectories and hidden files).")
            self.finish_organization({'total_files':0, 'moved':0, 'categories':{c:0 for c in CATEGORIES}}, dry_run)
            return

        summary = {'total_files': total, 'moved': 0, 'categories': {c:0 for c in CATEGORIES}}
        summary['categories']['Others'] = 0

        self.log(f"{'DRY RUN: ' if dry_run else ''}Organizing {total} files...")
        processed = 0
        for file_path in files:
            if self.stop_requested:
                self.log("Operation cancelled by user.")
                break
            filename = os.path.basename(file_path)
            ext = os.path.splitext(filename)[1]
            category = get_category(ext)
            target_dir = os.path.join(source_dir, category)

            if not dry_run and not os.path.exists(target_dir):
                os.makedirs(target_dir, exist_ok=True)

            success = self.move_file(file_path, target_dir, dry_run)
            processed += 1
            self.update_progress(processed, total)
            if success:
                summary['moved'] += 1
                summary['categories'][category] += 1

        self.finish_organization(summary, dry_run)

    def move_file(self, src, dst_dir, dry_run):
        filename = os.path.basename(src)
        dst_path = get_unique_filename(dst_dir, filename)
        if dry_run:
            self.log(f"[DRY RUN] {filename} → {os.path.basename(dst_dir)}/{os.path.basename(dst_path)}")
            return True
        try:
            shutil.move(src, dst_path)
            self.log(f"Moved: {filename} → {os.path.basename(dst_dir)}/")
            return True
        except Exception as e:
            self.log(f"ERROR moving {filename}: {e}", level="ERROR")
            return False

    def finish_organization(self, summary, dry_run):
        self.running = False
        self.status_var.set("Done.")
        self.btn_start.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)
        self.dry_run_cb.config(state=tk.NORMAL)
        self.progress['value'] = 100

        lines = []
        lines.append("=" * 55)
        lines.append(f"{'PREVIEW' if dry_run else 'SUMMARY'}")
        lines.append("=" * 55)
        lines.append(f"Directory: {self.source_dir.get()}")
        lines.append(f"Files found: {summary['total_files']}")
        lines.append(f"Files {'to be moved' if dry_run else 'moved'}: {summary['moved']}")
        lines.append("\nCategory breakdown:")
        for cat, cnt in summary['categories'].items():
            if cnt:
                lines.append(f"  {cat}: {cnt}")
        if not dry_run and not self.stop_requested:
            lines.append("\n✓ Organization complete.")
        elif dry_run:
            lines.append("\nℹ Dry run – no files were moved.")
        if self.stop_requested:
            lines.append("\n⚠ Operation stopped before completion.")

        self.update_summary("\n".join(lines))

def main():
    root = tk.Tk()
    app = OrganizerGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()