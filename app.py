#!/usr/bin/env python3
"""
Final YouTube Downloader - Optimized with all features
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import os
import sys
import json
import webbrowser
from datetime import datetime
import re

# Check for yt-dlp
try:
    import yt_dlp
    YTDLP_AVAILABLE = True
except ImportError:
    YTDLP_AVAILABLE = False

class YouTubeDownloader:
    """Core downloader with playlist support"""

    def __init__(self):
        self.history_file = "data/download_history.json"
        self.ensure_data_dir()

    def ensure_data_dir(self):
        """Ensure data directory exists"""
        os.makedirs("data", exist_ok=True)

    def validate_url(self, url):
        """Validate YouTube URL"""
        if not url:
            return False

        youtube_patterns = [
            'youtube.com/watch',
            'youtu.be/',
            'youtube.com/playlist',
            'youtube.com/shorts'
        ]

        url_lower = url.lower()
        return any(pattern in url_lower for pattern in youtube_patterns)

    def get_video_info(self, url):
        """Get video information"""
        if not YTDLP_AVAILABLE:
            return {"error": "Install yt-dlp: pip install yt-dlp", "success": False}

        try:
            ydl_opts = {'quiet': True, 'no_warnings': True}

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                # Check if it's a playlist
                if '_type' in info and info['_type'] == 'playlist':
                    return self._get_playlist_info(info)
                else:
                    return self._get_single_video_info(info, url)

        except Exception as e:
            return {"error": f"Error: {str(e)[:100]}", "success": False}

    def _get_single_video_info(self, info, url):
        """Get single video information"""
        return {
            'type': 'video',
            'title': info.get('title', 'Unknown'),
            'duration': info.get('duration', 0),
            'uploader': info.get('uploader', 'Unknown'),
            'view_count': info.get('view_count', 0),
            'url': url,
            'video_id': info.get('id', ''),
            'success': True
        }

    def _get_playlist_info(self, info):
        """Get playlist information"""
        videos = []
        if 'entries' in info:
            for entry in info['entries'][:50]:  # Limit to 50 videos
                if entry:
                    videos.append({
                        'title': entry.get('title', f'Video {len(videos)+1}'),
                        'url': entry.get('url') or f"https://www.youtube.com/watch?v={entry.get('id')}",
                        'duration': entry.get('duration', 0),
                        'uploader': entry.get('uploader', 'Unknown'),
                        'selected': True  # Selected by default
                    })

        return {
            'type': 'playlist',
            'title': info.get('title', 'Playlist'),
            'uploader': info.get('uploader', 'Unknown'),
            'video_count': len(videos),
            'videos': videos,
            'success': True
        }

    def download_video(self, url, quality, output_dir, progress_callback=None):
        """Download video with multiple fallback strategies"""
        if not YTDLP_AVAILABLE:
            return {"error": "Install yt-dlp: pip install yt-dlp", "success": False}

        try:
            # Try different format strategies
            format_strategies = [
                'best[ext=mp4]/best',
                'best[height<=720]/best',
                'best',
                'worst'
            ]

            for format_str in format_strategies:
                try:
                    ydl_opts = {
                        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
                        'quiet': True,
                        'no_warnings': True,
                        'progress_hooks': [progress_callback] if progress_callback else [],
                        'format': format_str,
                        'retries': 3,
                    }

                    # Audio formats
                    if quality == 'mp3':
                        ydl_opts.update({
                            'format': 'bestaudio/best',
                            'postprocessors': [{
                                'key': 'FFmpegExtractAudio',
                                'preferredcodec': 'mp3',
                                'preferredquality': '192',
                            }],
                        })
                    elif quality == 'm4a':
                        ydl_opts.update({
                            'format': 'bestaudio/best',
                            'postprocessors': [{
                                'key': 'FFmpegExtractAudio',
                                'preferredcodec': 'm4a',
                                'preferredquality': '192',
                            }],
                        })
                    elif quality != 'best':
                        ydl_opts['format'] = f'best[height<={quality}]/{format_str}'

                    os.makedirs(output_dir, exist_ok=True)

                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(url, download=True)

                        # Save to history
                        entry = {
                            'title': info.get('title', 'Unknown'),
                            'url': url,
                            'quality': quality,
                            'timestamp': datetime.now().isoformat(),
                            'success': True
                        }
                        self.save_to_history(entry)

                        return entry

                except:
                    continue  # Try next format strategy

            return {"error": "All download attempts failed", "success": False}

        except Exception as e:
            return {"error": f"Download failed: {str(e)[:100]}", "success": False}

    def save_to_history(self, entry):
        """Save download to history"""
        try:
            history = self.load_history()
            history.append(entry)

            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, indent=2)
        except:
            pass

    def load_history(self):
        """Load download history"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except:
            pass
        return []

class FinalYouTubeDownloader:
    """Main application - optimized and simplified"""

    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.downloader = YouTubeDownloader()
        self.playlist_videos = []
        self.setup_ui()

        if not YTDLP_AVAILABLE:
            self.show_warning()

    def setup_window(self):
        """Setup main window"""
        self.root.title("YouTube Downloader Pro")
        self.root.geometry("1000x650")

        # Center window
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

        # Set icon
        try:
            self.root.iconbitmap("assets/icon.ico")
        except:
            pass

    def setup_ui(self):
        """Setup user interface"""
        # Create notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=5, pady=5)

        # Create tabs
        self.create_download_tab()
        self.create_history_tab()

    def create_download_tab(self):
        """Create main download tab"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Download")

        # Main container with two panels
        main_paned = ttk.PanedWindow(tab, orient=tk.HORIZONTAL)
        main_paned.pack(fill='both', expand=True)

        # Left panel - Controls
        left_frame = ttk.LabelFrame(main_paned, text="Controls", padding="10")
        main_paned.add(left_frame, weight=1)

        # Right panel - Preview
        right_frame = ttk.LabelFrame(main_paned, text="Preview", padding="10")
        main_paned.add(right_frame, weight=1)

        # ===== LEFT PANEL =====

        # URL section
        ttk.Label(left_frame, text="YouTube URL:").pack(anchor='w', pady=(0, 5))

        url_frame = ttk.Frame(left_frame)
        url_frame.pack(fill='x', pady=(0, 10))

        self.url_var = tk.StringVar()
        url_entry = ttk.Entry(url_frame, textvariable=self.url_var, font=('Arial', 10))
        url_entry.pack(side='left', fill='x', expand=True, padx=(0, 10))

        ttk.Button(url_frame, text="Paste", width=8,
                   command=self.paste_url).pack(side='left', padx=(0, 5))
        ttk.Button(url_frame, text="Clear", width=8,
                   command=self.clear_url).pack(side='left')

        # Quality selection
        ttk.Label(left_frame, text="Quality:").pack(anchor='w', pady=(0, 5))

        self.quality_var = tk.StringVar(value="best")

        qualities_frame = ttk.Frame(left_frame)
        qualities_frame.pack(fill='x', pady=(0, 10))

        qualities = ["best", "1080", "720", "480", "360", "mp3", "m4a"]
        for i, quality in enumerate(qualities):
            rb = ttk.Radiobutton(qualities_frame, text=quality,
                                 variable=self.quality_var, value=quality)
            rb.grid(row=0, column=i, padx=5, pady=2)

        # Output directory
        ttk.Label(left_frame, text="Save to:").pack(anchor='w', pady=(0, 5))

        output_frame = ttk.Frame(left_frame)
        output_frame.pack(fill='x', pady=(0, 10))

        self.output_var = tk.StringVar(value=os.path.expanduser("~/Downloads"))
        output_entry = ttk.Entry(output_frame, textvariable=self.output_var)
        output_entry.pack(side='left', fill='x', expand=True, padx=(0, 10))

        ttk.Button(output_frame, text="Browse",
                   command=self.browse_directory).pack(side='left')

        # Playlist selection (hidden by default)
        self.playlist_frame = ttk.LabelFrame(left_frame, text="Playlist Selection", padding="5")
        self.playlist_frame.pack_forget()

        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(left_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill='x', pady=(10, 5))

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(left_frame, textvariable=self.status_var).pack(pady=(0, 10))

        # Buttons
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill='x')

        ttk.Button(button_frame, text="Get Info",
                   command=self.get_info).pack(side='left', padx=(0, 10))
        ttk.Button(button_frame, text="Download",
                   command=self.start_download,
                   style='Accent.TButton').pack(side='left')

        # Configure style
        style = ttk.Style()
        style.configure('Accent.TButton', font=('Arial', 10, 'bold'))

        # ===== RIGHT PANEL =====

        # Video info
        self.info_text = scrolledtext.ScrolledText(right_frame, height=10,
                                                   wrap=tk.WORD, font=('Arial', 9))
        self.info_text.pack(fill='both', expand=True, pady=(0, 10))
        self.info_text.config(state='disabled')

        # Video player simulation
        player_frame = ttk.LabelFrame(right_frame, text="Video Player", padding="5")
        player_frame.pack(fill='both', expand=True)

        # Player controls
        controls_frame = ttk.Frame(player_frame)
        controls_frame.pack(fill='x', pady=5)

        ttk.Button(controls_frame, text="▶ Play in Browser",
                   command=self.play_video).pack(side='left', padx=5)
        ttk.Button(controls_frame, text="🔄 Refresh",
                   command=self.refresh_info).pack(side='left', padx=5)

        # Player display area
        self.player_display = ttk.Label(player_frame,
                                        text="Video will play here\n\n"
                                             "For best experience, click\n"
                                             "'Play in Browser'",
                                        justify='center')
        self.player_display.pack(expand=True, pady=20)

    def create_history_tab(self):
        """Create history tab"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="History")

        # Toolbar
        toolbar = ttk.Frame(tab, padding="5")
        toolbar.pack(fill='x')

        ttk.Button(toolbar, text="Refresh",
                   command=self.load_history).pack(side='left', padx=(0, 10))
        ttk.Button(toolbar, text="Clear All",
                   command=self.clear_history).pack(side='left')

        # History list
        columns = ('date', 'title', 'quality', 'status')
        self.history_tree = ttk.Treeview(tab, columns=columns, show='headings', height=20)

        # Define headings
        for col in columns:
            self.history_tree.heading(col, text=col.capitalize())
            self.history_tree.column(col, width=150)

        self.history_tree.column('title', width=300)

        # Scrollbar
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)

        self.history_tree.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        scrollbar.pack(side='right', fill='y', pady=5)

        # Load initial history
        self.load_history()

    def show_warning(self):
        """Show yt-dlp warning"""
        messagebox.showwarning("Required",
                               "yt-dlp not found!\n\n"
                               "Please install:\n"
                               "pip install yt-dlp")

    def paste_url(self):
        """Paste URL from clipboard"""
        try:
            clipboard = self.root.clipboard_get()
            if clipboard:
                self.url_var.set(clipboard)
        except:
            pass

    def clear_url(self):
        """Clear URL field"""
        self.url_var.set("")
        self.playlist_frame.pack_forget()

    def browse_directory(self):
        """Browse for output directory"""
        directory = filedialog.askdirectory(initialdir=self.output_var.get())
        if directory:
            self.output_var.set(directory)

    def get_info(self):
        """Get video information"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Input", "Please enter a YouTube URL")
            return

        def fetch_info():
            self.status_var.set("Getting info...")
            info = self.downloader.get_video_info(url)

            self.root.after(0, lambda: self.display_info(info))
            self.root.after(0, lambda: self.status_var.set("Ready"))

        threading.Thread(target=fetch_info, daemon=True).start()

    def display_info(self, info):
        """Display video information"""
        self.info_text.config(state='normal')
        self.info_text.delete(1.0, tk.END)

        if 'error' in info:
            self.info_text.insert(1.0, f"Error: {info['error']}")
            self.playlist_frame.pack_forget()
        elif info.get('success'):
            if info.get('type') == 'playlist':
                self.display_playlist(info)
            else:
                self.display_video(info)
        else:
            self.info_text.insert(1.0, "Failed to get information")

        self.info_text.config(state='disabled')

    def display_video(self, info):
        """Display single video info"""
        text = f"""📹 {info.get('title', 'Unknown')}

👤 {info.get('uploader', 'Unknown')}
⏱️ {self.format_duration(info.get('duration', 0))}
👁️ {info.get('view_count', 0):,} views

Ready to download!"""

        self.info_text.insert(1.0, text)
        self.playlist_frame.pack_forget()

    def display_playlist(self, info):
        """Display playlist info"""
        self.playlist_videos = info.get('videos', [])

        text = f"""📁 {info.get('title', 'Playlist')}

👤 {info.get('uploader', 'Unknown')}
🎬 {len(self.playlist_videos)} videos

Select videos to download:"""

        self.info_text.insert(1.0, text)

        # Show playlist selection
        self.playlist_frame.pack(fill='both', expand=True, pady=(10, 0))

        # Clear previous widgets
        for widget in self.playlist_frame.winfo_children():
            widget.destroy()

        # Create checklist
        for i, video in enumerate(self.playlist_videos[:20]):  # Limit to 20
            var = tk.BooleanVar(value=video.get('selected', True))
            cb = ttk.Checkbutton(self.playlist_frame,
                                 text=f"{i+1}. {video.get('title', 'Video')[:50]}",
                                 variable=var)
            cb.pack(anchor='w', padx=5, pady=2)
            video['var'] = var

        # Selection buttons
        select_frame = ttk.Frame(self.playlist_frame)
        select_frame.pack(fill='x', pady=5)

        ttk.Button(select_frame, text="Select All",
                   command=self.select_all).pack(side='left', padx=5)
        ttk.Button(select_frame, text="Select None",
                   command=self.select_none).pack(side='left', padx=5)

    def select_all(self):
        """Select all playlist videos"""
        for video in self.playlist_videos:
            if 'var' in video:
                video['var'].set(True)

    def select_none(self):
        """Deselect all playlist videos"""
        for video in self.playlist_videos:
            if 'var' in video:
                video['var'].set(False)

    def format_duration(self, seconds):
        """Format duration"""
        if not seconds:
            return "0:00"

        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)

        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"

    def play_video(self):
        """Play video in browser"""
        url = self.url_var.get().strip()
        if url:
            try:
                webbrowser.open(url)
            except:
                messagebox.showinfo("Open", f"URL: {url}")

    def refresh_info(self):
        """Refresh video info"""
        if self.url_var.get().strip():
            self.get_info()

    def start_download(self):
        """Start download process"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL")
            return

        if not YTDLP_AVAILABLE:
            messagebox.showerror("Error", "yt-dlp not installed")
            return

        # Check if playlist with selected videos
        if self.playlist_videos and self.playlist_frame.winfo_ismapped():
            selected_videos = [v for v in self.playlist_videos if 'var' in v and v['var'].get()]
            if not selected_videos:
                messagebox.showwarning("Warning", "Please select videos from playlist")
                return

            self.download_playlist(selected_videos)
            return

        # Single video download
        output_dir = self.output_var.get()
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir)
            except:
                messagebox.showerror("Error", f"Cannot create: {output_dir}")
                return

        # Disable buttons during download
        for child in self.root.winfo_children():
            if isinstance(child, ttk.Notebook):
                for tab in child.winfo_children():
                    for widget in tab.winfo_children():
                        if isinstance(widget, ttk.Button):
                            widget.config(state='disabled')

        self.status_var.set("Starting...")
        self.progress_var.set(0)

        def download():
            def progress_hook(d):
                if d['status'] == 'downloading':
                    if 'total_bytes' in d and d['total_bytes']:
                        percent = (d['downloaded_bytes'] / d['total_bytes']) * 100
                        self.root.after(0, lambda: self.progress_var.set(percent))

                        # Update status
                        total_mb = d['total_bytes'] / (1024 * 1024)
                        downloaded_mb = d['downloaded_bytes'] / (1024 * 1024)
                        speed = d.get('speed', 0) / 1024

                        status = f"{downloaded_mb:.1f}MB / {total_mb:.1f}MB"
                        if speed > 0:
                            status += f" ({speed:.0f}KB/s)"

                        self.root.after(0, lambda: self.status_var.set(status))

                elif d['status'] == 'finished':
                    self.root.after(0, lambda: self.status_var.set("Processing..."))

            result = self.downloader.download_video(
                url=url,
                quality=self.quality_var.get(),
                output_dir=output_dir,
                progress_callback=progress_hook
            )

            # Re-enable buttons
            self.root.after(0, self.enable_buttons)

            if result.get('success'):
                self.root.after(0, lambda: messagebox.showinfo("Success",
                                                               f"Downloaded:\n{result.get('title', 'Unknown')}"))
                self.root.after(0, self.load_history)
            else:
                self.root.after(0, lambda: messagebox.showerror("Error",
                                                                f"Failed:\n{result.get('error', 'Unknown')}"))

            self.root.after(0, lambda: self.status_var.set("Ready"))
            self.root.after(0, lambda: self.progress_var.set(0))

        threading.Thread(target=download, daemon=True).start()

    def download_playlist(self, videos):
        """Download selected playlist videos"""
        output_dir = self.output_var.get()
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir)
            except:
                messagebox.showerror("Error", f"Cannot create: {output_dir}")
                return

        # Disable buttons
        self.enable_buttons(False)

        def download_all():
            total = len(videos)
            for i, video in enumerate(videos, 1):
                try:
                    self.status_var.set(f"{i}/{total}: {video.get('title', 'Video')[:30]}")
                    self.progress_var.set((i-1) / total * 100)

                    result = self.downloader.download_video(
                        url=video.get('url'),
                        quality=self.quality_var.get(),
                        output_dir=output_dir
                    )

                    if not result.get('success'):
                        print(f"Failed: {video.get('title')}")

                except Exception as e:
                    print(f"Error: {e}")

            # Re-enable buttons
            self.root.after(0, lambda: self.enable_buttons(True))
            self.root.after(0, lambda: self.status_var.set(f"Downloaded {total} videos"))
            self.root.after(0, lambda: self.progress_var.set(100))
            self.root.after(0, self.load_history)

            messagebox.showinfo("Complete", f"Downloaded {total} videos")

        threading.Thread(target=download_all, daemon=True).start()

    def enable_buttons(self, enable=True):
        """Enable or disable all buttons"""
        state = 'normal' if enable else 'disabled'

        for child in self.root.winfo_children():
            if isinstance(child, ttk.Notebook):
                for tab in child.winfo_children():
                    for widget in tab.winfo_children():
                        if isinstance(widget, ttk.Button):
                            widget.config(state=state)

    def load_history(self):
        """Load download history"""
        history = self.downloader.load_history()

        # Clear tree
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        # Add items (newest first)
        for entry in reversed(history):
            if entry.get('success', True):
                status = "✓"
            else:
                status = "✗"

            # Format date
            timestamp = entry.get('timestamp', '')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    date_str = dt.strftime("%m/%d %H:%M")
                except:
                    date_str = timestamp
            else:
                date_str = ""

            values = (
                date_str,
                entry.get('title', 'Unknown')[:50],
                entry.get('quality', ''),
                status
            )

            self.history_tree.insert('', 'end', values=values)

    def clear_history(self):
        """Clear download history"""
        if messagebox.askyesno("Confirm", "Clear all history?"):
            try:
                with open(self.downloader.history_file, 'w') as f:
                    json.dump([], f)
                self.load_history()
                messagebox.showinfo("Success", "History cleared")
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {e}")

    def run(self):
        """Run the application"""
        self.root.mainloop()

def main():
    """Main entry point"""
    print("=" * 60)
    print("YouTube Downloader Pro")
    print("=" * 60)

    if not YTDLP_AVAILABLE:
        print("\n⚠️  Install: pip install yt-dlp")
        print("=" * 60 + "\n")

    print("Starting...")

    try:
        app = FinalYouTubeDownloader()
        app.run()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()