#!/usr/bin/env python3
"""Universal Downloader for Termux v2.0 - yt-dlp frontend with Deno support."""
from __future__ import annotations

import os
import sys
import json
import sqlite3
import subprocess
import shutil
import re
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.progress import Progress, BarColumn, TextColumn, TaskProgressColumn


console = Console()


BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = Path.home() / ".config" / "universal-downloader"
# Termux's shared Android Download directory (created by termux-setup-storage).
ROOT_DOWNLOAD_DIR = Path.home() / "storage" / "shared" / "UniversalDownloader"
DB_PATH = CONFIG_DIR / "history.sqlite3"
BATCH_PATH = BASE_DIR / "batch.txt"

RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"

PLATFORM_FOLDERS = [
    "YouTube", "Instagram", "Facebook", "TikTok",
    "Pinterest", "X", "Vimeo", "Dailymotion",
    "Reddit", "Twitch", "Threads", "Tumblr",
    "Flickr", "Pixiv", "DeviantArt", "ArtStation",
    "Behance", "Imgur", "Weibo", "Bilibili",
    "SoundCloud", "Bandcamp", "Giphy", "Tenor",
    "AniChin", "Other"
]

def ensure_dirs():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    ROOT_DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    for platform in PLATFORM_FOLDERS:
        for category in ("Videos", "Music", "Photos"):
            (ROOT_DOWNLOAD_DIR / platform / category).mkdir(
                parents=True, exist_ok=True
            )

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS downloads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            title TEXT,
            platform TEXT,
            media_type TEXT,
            quality TEXT,
            status TEXT NOT NULL,
            filepath TEXT,
            created_at TEXT NOT NULL
        )
    """)
    con.commit()
    return con

def record(url, title, platform, media_type, quality, status, filepath=""):
    with db() as con:
        con.execute(
            """INSERT INTO downloads
            (url,title,platform,media_type,quality,status,filepath,created_at)
            VALUES (?,?,?,?,?,?,?,?)""",
            (url, title, platform, media_type, quality, status, filepath,
             datetime.now().isoformat(timespec="seconds"))
        )

def clear():
    sys.stdout.write("\033[H\033[2J\033[3J")
    sys.stdout.flush()

def dashboard_details():
    try:
        today = datetime.now().date().isoformat()

        with db() as con:
            stats = con.execute("""
                SELECT COUNT(*),
                       COALESCE(SUM(CASE WHEN status='success' THEN 1 ELSE 0 END), 0),
                       COALESCE(SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END), 0),
                       COALESCE(SUM(CASE WHEN substr(created_at,1,10)=? THEN 1 ELSE 0 END), 0),
                       COUNT(DISTINCT platform)
                FROM downloads
            """, (today,)).fetchone()

            latest = con.execute("""
                SELECT title, platform, status, created_at
                FROM downloads
                ORDER BY id DESC
                LIMIT 5
            """).fetchall()

        total, success, failed, today_count, platforms = stats

        return {
            "total": total or 0,
            "success": success or 0,
            "failed": failed or 0,
            "today": today_count or 0,
            "platforms": platforms or 0,
            "latest": latest
        }

    except Exception:
        return {
            "total": 0,
            "success": 0,
            "failed": 0,
            "today": 0,
            "platforms": 0,
            "latest": []
        }


def dashboard_stats():
    data = dashboard_details()
    return data["total"], data["success"], data["failed"]


def banner():
    clear()

    data = dashboard_details()

    total = data["total"]
    success = data["success"]
    failed = data["failed"]
    today_count = data["today"]
    platforms = data["platforms"]
    latest = data["latest"]

    rate = (success / total * 100) if total else 0

    title = Text("UNIVERSAL DOWNLOADER", style="bold white")
    subtitle = Text("V3.1  |  ROYAL PURPLE EDITION", style="bold bright_magenta")

    header = Table.grid(expand=True)
    header.add_column(justify="center")
    header.add_row(title)
    header.add_row(subtitle)

    console.print(Panel(
        Align.center(header),
        border_style="bright_magenta",
        padding=(1, 2),
        title="[bold bright_magenta]✦ UD TERMINAL ✦[/bold bright_magenta]",
        subtitle="[italic purple]Your media download center[/italic purple]"
    ))

    stats = Table.grid(expand=True, padding=(0, 1))
    for _ in range(3):
        stats.add_column(justify="center")

    stats.add_row(
        f"[bold white]{total}[/bold white]\n[dim]TOTAL[/dim]",
        f"[bold green]{success}[/bold green]\n[dim]BERHASIL[/dim]",
        f"[bold red]{failed}[/bold red]\n[dim]GAGAL[/dim]"
    )
    stats.add_row(
        f"[bold bright_cyan]{rate:.1f}%[/bold bright_cyan]\n[dim]SUKSES[/dim]",
        f"[bold yellow]{today_count}[/bold yellow]\n[dim]HARI INI[/dim]",
        f"[bold bright_magenta]{platforms}[/bold bright_magenta]\n[dim]PLATFORM[/dim]"
    )

    console.print(Panel(
        stats,
        title="[bold bright_magenta]DASHBOARD STATISTIK[/bold bright_magenta]",
        border_style="purple"
    ))

    recent = Table(
        expand=True,
        border_style="purple",
        header_style="bold bright_magenta"
    )
    recent.add_column("JUDUL", ratio=3)
    recent.add_column("APP", ratio=1)
    recent.add_column("STATUS", justify="center")

    if latest:
        for title_text, platform, status, created_at in latest:
            if status == "success":
                status_text = "[green]OK[/green]"
            elif status == "failed":
                status_text = "[red]GAGAL[/red]"
            else:
                status_text = "[yellow]STOP[/yellow]"

            recent.add_row(
                (title_text or "Unknown")[:26],
                (platform or "Other")[:12],
                status_text
            )
    else:
        recent.add_row("[dim]Belum ada aktivitas[/dim]", "-", "-")

    console.print(Panel(
        recent,
        title="[bold bright_magenta]5 AKTIVITAS TERBARU[/bold bright_magenta]",
        border_style="purple"
    ))

    console.print(
        f"[bright_magenta]Folder unduhan:[/bright_magenta] "
        f"[white]{ROOT_DOWNLOAD_DIR}[/white]\n"
    )



def pause():
    input(f"\n{YELLOW}Tekan Enter untuk kembali...{RESET}")
    clear()

def has_deno():
    return shutil.which("deno") is not None

def ytdlp_base():
    cmd = ["yt-dlp"]
    # Enable YouTube's JavaScript challenge solver automatically when Deno exists.
    if has_deno():
        cmd += ["--js-runtimes", "deno"]
    return cmd

def check_dependencies():
    missing = [x for x in ("yt-dlp",) if shutil.which(x) is None]
    if missing:
        print(RED + "Dependensi belum terpasang: " + ", ".join(missing) + RESET)
        print("Jalankan: pkg install python ffmpeg deno -y && python -m pip install -U 'yt-dlp[default]'")
        return False
    if shutil.which("ffmpeg") is None:
        print(YELLOW + "Peringatan: FFmpeg tidak ditemukan. Konversi MP3/penggabungan video memerlukan FFmpeg." + RESET)
    if not has_deno():
        print(YELLOW + "Peringatan: Deno tidak ditemukan. YouTube mungkin gagal pada JavaScript challenge." + RESET)
        print("Pasang dengan: pkg install deno -y")
    return True

def valid_url(url):
    try:
        p = urlparse(url)
        return p.scheme in ("http", "https") and bool(p.netloc)
    except Exception:
        return False

def platform_guess(url):
    host = urlparse(url).netloc.lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    mapping = {
        "youtube.com": "YouTube", "youtu.be": "YouTube",
        "m.youtube.com": "YouTube", "music.youtube.com": "YouTube",
        "instagram.com": "Instagram", "facebook.com": "Facebook",
        "fb.watch": "Facebook", "tiktok.com": "TikTok",
        "vm.tiktok.com": "TikTok", "vt.tiktok.com": "TikTok",
        "pinterest.com": "Pinterest", "pin.it": "Pinterest",
        "x.com": "X", "twitter.com": "X", "vimeo.com": "Vimeo",
        "dailymotion.com": "Dailymotion", "reddit.com": "Reddit",
        "twitch.tv": "Twitch",
        "threads.net": "Threads", "threads.com": "Threads",
        "tumblr.com": "Tumblr", "flickr.com": "Flickr",
        "pixiv.net": "Pixiv", "deviantart.com": "DeviantArt",
        "artstation.com": "ArtStation", "behance.net": "Behance",
        "imgur.com": "Imgur", "weibo.com": "Weibo",
        "bilibili.com": "Bilibili", "soundcloud.com": "SoundCloud",
        "bandcamp.com": "Bandcamp", "giphy.com": "Giphy",
        "tenor.com": "Tenor",
        "anichin.care": "AniChin",
        "anichin.moe": "AniChin"
    }
    for domain, name in mapping.items():
        if host == domain or host.endswith("." + domain):
            return name
    return "Auto / situs lain (yt-dlp)"


def platform_folder(platform):
    name = "Other" if platform.startswith("Auto /") else platform
    safe = "".join(c for c in name if c.isalnum() or c in " -_").strip()
    return ROOT_DOWNLOAD_DIR / (safe or "Other")


def get_info(url):
    cmd = ytdlp_base() + [
        "--no-warnings", "--skip-download", "--dump-single-json",
        "--no-playlist", "--extractor-retries", "3", url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            print(RED + (result.stderr.strip() or "Gagal membaca informasi URL.") + RESET)
            return None
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        print(RED + "Waktu habis saat membaca informasi URL." + RESET)
    except Exception as e:
        print(RED + f"Kesalahan: {e}" + RESET)
    return None

def quality_format(choice):
    return {
        "1": ("bv*+ba/b", "Best available"),
        "2": ("bv*[height<=2160]+ba/b[height<=2160]", "Maksimum 4K"),
        "3": ("bv*[height<=1080]+ba/b[height<=1080]", "Maksimum 1080p"),
        "4": ("bv*[height<=720]+ba/b[height<=720]", "Maksimum 720p"),
        "5": ("bv*[height<=480]+ba/b[height<=480]", "Maksimum 480p"),
        "6": ("bv*[height<=360]+ba/b[height<=360]", "Maksimum 360p"),
    }.get(choice)

def output_template(folder):
    return str(folder / "%(title).180B [%(id)s].%(ext)s")



def scan_android_media(files):
    """Meminta Android memindai file unduhan."""
    scanner = shutil.which("termux-media-scan")

    if not scanner:
        print(YELLOW + "Termux:API tidak tersedia. Pemindaian dilewati." + RESET)
        return

    files = [str(f) for f in files if Path(f).is_file()]

    if not files:
        print(YELLOW + "Tidak ada file baru untuk dipindai." + RESET)
        return

    try:
        result = subprocess.run(
            [scanner, *files],
            capture_output=True,
            text=True,
            timeout=90
        )

        if result.returncode == 0:
            print(GREEN + f"Android selesai memindai {len(files)} file." + RESET)
        else:
            print(YELLOW + "Pemindaian Android belum berhasil." + RESET)
            if result.stderr.strip():
                print(result.stderr.strip())

    except subprocess.TimeoutExpired:
        print(YELLOW + "Pemindaian Android melewati batas waktu." + RESET)
    except Exception as e:
        print(YELLOW + f"Media scan: {e}" + RESET)


def run_download(url, fmt="bv*+ba/b", quality="Best available",
                 audio_only=False, thumbnail=False):
    if not valid_url(url):
        print(RED + "URL tidak valid. Gunakan tautan http:// atau https://." + RESET)
        return

    platform = platform_guess(url)
    print(f"\n{CYAN}Platform terdeteksi:{RESET} {platform}")
    info = get_info(url)
    title = info.get("title", "Unknown") if info else "Unknown"
    if info:
        print(f"{GREEN}Judul:{RESET} {title}")

    target_dir = platform_folder(platform) / ("Music" if audio_only else "Videos")
    target_dir.mkdir(parents=True, exist_ok=True)

    cmd = ytdlp_base() + [
        "--newline", "--progress", "--no-warnings",
        "--windows-filenames", "--continue",
        "--retries", "10", "--fragment-retries", "10",
        "--extractor-retries", "3",
        "--retry-sleep", "http:exp=1:10",
        "--retry-sleep", "fragment:exp=1:10",
        "-o", output_template(target_dir)
    ]

    if audio_only:
        cmd += ["-f", "bestaudio/best", "-x", "--audio-format", "mp3", "--audio-quality", "0"]
        media_type = "Audio MP3"
        quality = "MP3 kualitas terbaik"
    else:
        cmd += ["-f", fmt, "--merge-output-format", "mp4"]
        media_type = "Video"

    if thumbnail:
        cmd += ["--write-thumbnail", "--convert-thumbnails", "jpg"]

    cmd += [url]
    print(f"\n{YELLOW}Memulai unduhan...{RESET}")
    print(f"{MAGENTA}Deno:{RESET} {'aktif' if has_deno() else 'tidak tersedia'}")
    print(f"{MAGENTA}Retry:{RESET} hingga 10 kali untuk gangguan jaringan.\n")

    before_files = {
        f.resolve(): f.stat().st_mtime_ns
        for f in target_dir.rglob("*")
        if f.is_file()
    }

    try:
        log_tail = []

        with Progress(
            TextColumn("[bold bright_magenta]{task.description}"),
            BarColumn(bar_width=None, complete_style="bright_magenta"),
            TaskProgressColumn(),
            TextColumn("[cyan]{task.fields[speed]}"),
            TextColumn("[yellow]ETA {task.fields[eta]}"),
            console=console,
            transient=False
        ) as progress:

            task = progress.add_task(
                "Mengunduh",
                total=100,
                speed="—",
                eta="—"
            )

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )

            for line in process.stdout:
                line = line.strip()

                if not line:
                    continue

                log_tail.append(line)
                log_tail = log_tail[-15:]

                percent_match = re.search(r"(\d+(?:\.\d+)?)%", line)
                speed_match = re.search(
                    r"([\d.]+\s*[KMGTP]?i?B/s)",
                    line,
                    re.IGNORECASE
                )
                eta_match = re.search(r"ETA\s+([0-9:]+)", line)

                updates = {}

                if percent_match:
                    percent = min(100.0, float(percent_match.group(1)))
                    updates["completed"] = percent

                if speed_match:
                    updates["speed"] = speed_match.group(1).strip()

                if eta_match:
                    updates["eta"] = eta_match.group(1)

                if updates:
                    progress.update(task, **updates)

            return_code = process.wait()
            result = subprocess.CompletedProcess(cmd, return_code)

        if result.returncode != 0 and log_tail:
            console.print(Panel(
                "\n".join(log_tail[-10:]),
                title="[bold red]LOG DOWNLOAD[/bold red]",
                border_style="red"
            ))
        status = "success" if result.returncode == 0 else "failed"

        if status == "success":
            new_files = []
            for f in target_dir.rglob("*"):
                if not f.is_file():
                    continue
                old_mtime = before_files.get(f.resolve())
                if old_mtime is None or f.stat().st_mtime_ns != old_mtime:
                    new_files.append(f)
            scan_android_media(new_files)

        record(url, title, platform, media_type, quality, status, str(target_dir))
        if status == "success":
            print(GREEN + "\nUnduhan selesai." + RESET)
            print(f"Lokasi: {target_dir}")
        else:
            print(RED + "\nUnduhan gagal. Periksa URL, akses konten, atau versi yt-dlp." + RESET)
    except KeyboardInterrupt:
        if "process" in locals() and process is not None:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

            if process.stdout:
                process.stdout.close()

        record(url, title, platform, media_type, quality, "interrupted", str(target_dir))
        print(YELLOW + "\nUnduhan dihentikan pengguna." + RESET)

def choose_quality():
    print("\nPilih kualitas maksimum:")
    print("1. Terbaik yang tersedia")
    print("2. Maksimum 4K")
    print("3. Maksimum 1080p")
    print("4. Maksimum 720p")
    print("5. Maksimum 480p")
    print("6. Maksimum 360p")
    choice = input("Pilihan [1]: ").strip() or "1"
    return quality_format(choice) or quality_format("1")

def download_one(with_thumbnail=False):
    url = input("\nTempel URL: ").strip()
    fmt, label = choose_quality()
    run_download(url, fmt, label, thumbnail=with_thumbnail)
    pause()

def download_audio():
    url = input("\nTempel URL: ").strip()
    run_download(url, audio_only=True)
    pause()


VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".mov", ".m4v",
                    ".avi", ".flv", ".wmv", ".mpeg", ".mpg", ".3gp", ".ts"}

def download_gallery(url=None):
    if url is None:
        url = input("\nTempel URL foto/galeri: ").strip()

    if not valid_url(url):
        print(RED + "URL tidak valid." + RESET)
        pause()
        return

    if not shutil.which("gallery-dl"):
        print(RED + "gallery-dl belum terpasang." + RESET)
        pause()
        return

    platform = platform_guess(url)
    app_dir = platform_folder(platform)
    photos = app_dir / "Photos"
    videos = app_dir / "Videos"
    photos.mkdir(parents=True, exist_ok=True)
    videos.mkdir(parents=True, exist_ok=True)

    staging = Path(tempfile.mkdtemp(prefix="gallery_", dir=str(CONFIG_DIR)))

    try:
        print(f"Platform: {platform}")
        result = subprocess.run(["gallery-dl", "-D", str(staging), url])

        photo_count = 0
        video_count = 0
        moved_files = []

        for source in staging.rglob("*"):
            if not source.is_file():
                continue

            is_video = source.suffix.lower() in VIDEO_EXTENSIONS
            destination_root = videos if is_video else photos
            destination = destination_root / source.name

            index = 1
            while destination.exists():
                destination = destination_root / f"{source.stem}_{index}{source.suffix}"
                index += 1

            shutil.move(str(source), str(destination))
            moved_files.append(destination)

            if is_video:
                video_count += 1
            else:
                photo_count += 1

        status = "success" if result.returncode == 0 else "failed"

        if status == "success":
            scan_android_media(moved_files)

        record(url, "Gallery download", platform, "Foto/Video",
               "Original", status, str(app_dir))

        print(f"Foto: {photo_count}")
        print(f"Video: {video_count}")
        print(f"Lokasi: {app_dir}")

    except KeyboardInterrupt:
        print("Unduhan dihentikan.")
    except Exception as e:
        print(f"Kesalahan: {e}")
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        pause()


def show_formats():
    url = input("\nTempel URL: ").strip()
    if not valid_url(url):
        print(RED + "URL tidak valid." + RESET)
    else:
        subprocess.run(ytdlp_base() + ["-F", url])
    pause()

def batch_download():
    print(f"\nFile batch: {BATCH_PATH}")
    print("Isi satu URL per baris. Baris kosong dan baris diawali # akan dilewati.")
    if not BATCH_PATH.exists():
        BATCH_PATH.write_text("# Tempel satu URL per baris di bawah ini\n", encoding="utf-8")
    edit = input("Buka batch.txt sekarang dengan nano? [Y/n]: ").strip().lower()
    if edit != "n":
        editor = shutil.which("nano")
        if editor:
            subprocess.run([editor, str(BATCH_PATH)])
        else:
            print("nano tidak ditemukan. Edit file batch.txt secara manual.")
    urls = []
    for line in BATCH_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    if not urls:
        print(YELLOW + "Belum ada URL di batch.txt." + RESET)
        pause()
        return
    fmt, label = choose_quality()
    print(f"\nTotal URL: {len(urls)}")
    for i, url in enumerate(urls, 1):
        print(f"\n{BOLD}--- [{i}/{len(urls)}] ---{RESET}")
        run_download(url, fmt, label)
    pause()

def history():
    with db() as con:
        rows = con.execute(
            "SELECT id,title,platform,media_type,quality,status,created_at "
            "FROM downloads ORDER BY id DESC LIMIT 50"
        ).fetchall()

    console.print(Panel(
        "[bold white]RIWAYAT UNDUHAN[/bold white]\n"
        "[dim]50 aktivitas terakhir[/dim]",
        border_style="bright_magenta"
    ))

    table = Table(
        border_style="purple",
        header_style="bold bright_magenta",
        expand=True
    )
    table.add_column("ID", justify="center", width=5)
    table.add_column("JUDUL", ratio=3)
    table.add_column("PLATFORM", ratio=1)
    table.add_column("STATUS", justify="center")

    if not rows:
        console.print("[yellow]Belum ada riwayat unduhan.[/yellow]")
    else:
        for row in rows:
            id_, title, platform, media, quality, status, date = row

            if status == "success":
                status_text = "[bold green]BERHASIL[/bold green]"
            elif status == "failed":
                status_text = "[bold red]GAGAL[/bold red]"
            else:
                status_text = "[bold yellow]DIHENTIKAN[/bold yellow]"

            table.add_row(
                str(id_),
                (title or "Unknown")[:38],
                platform or "Other",
                status_text
            )

        console.print(table)

        console.print(
            "[dim]Detail: ID | Judul | Platform | Status[/dim]"
        )

    pause()

def open_folder():
    print(f"\\nFolder utama: {ROOT_DOWNLOAD_DIR}")
    if shutil.which("termux-open"):
        subprocess.run(["termux-open", str(ROOT_DOWNLOAD_DIR)])
    pause()


def settings():
    print("\nINFORMASI SISTEM")
    print("yt-dlp :", subprocess.getoutput("yt-dlp --version"))
    print("Deno   :", subprocess.getoutput("deno --version").splitlines()[0] if has_deno() else "Tidak tersedia")
    print("FFmpeg :", subprocess.getoutput("ffmpeg -version | head -n 1") if shutil.which("ffmpeg") else "Tidak tersedia")
    print("Python :", sys.version.split()[0])
    print("Folder :", ROOT_DOWNLOAD_DIR)
    print("Riwayat:", DB_PATH)
    pause()



def platform_action_menu(platform):
    while True:
        clear()

        console.print(Panel(
            f"[bold white]APLIKASI: {platform}[/bold white]\n"
            "[dim]Pilih jenis media yang ingin diunduh[/dim]",
            border_style="bright_magenta"
        ))

        menu = Table(
            border_style="purple",
            header_style="bold bright_magenta",
            expand=True
        )
        menu.add_column("NO", justify="center", width=5)
        menu.add_column("FITUR")

        menu.add_row("1", "Download video")
        menu.add_row("2", "Download audio MP3")
        menu.add_row("3", "Video + thumbnail")
        menu.add_row("4", "Foto / galeri")
        menu.add_row("5", "Format / resolusi")
        menu.add_row("0", "[bold red]Kembali[/bold red]")

        console.print(menu)

        choice = input("\nPilih fitur: ").strip()

        if choice == "0":
            clear()
            return

        if choice not in ("1", "2", "3", "4", "5"):
            console.print("[red]Pilihan tidak tersedia.[/red]")
            pause()
            continue

        url = input("\nTempel URL: ").strip()

        if not valid_url(url):
            console.print("[red]URL tidak valid.[/red]")
            pause()
            continue

        detected = platform_guess(url)
        is_other = platform == "Other" and detected.startswith("Auto /")

        if detected != platform and not is_other:
            console.print(Panel(
                f"[red]Platform tidak cocok![/red]\n"
                f"Dipilih: {platform}\n"
                f"URL terdeteksi: {detected}\n"
                "Unduhan dibatalkan agar folder tidak tertukar.",
                border_style="red"
            ))
            pause()
            continue

        if choice == "1":
            fmt, label = choose_quality()
            run_download(url, fmt, label)
            pause()

        elif choice == "2":
            run_download(url, audio_only=True)
            pause()

        elif choice == "3":
            fmt, label = choose_quality()
            run_download(url, fmt, label, thumbnail=True)
            pause()

        elif choice == "4":
            download_gallery(url)

        elif choice == "5":
            subprocess.run(ytdlp_base() + ["-F", url])
            pause()

def choose_platform():
    while True:
        clear()

        console.print(Panel(
            "[bold white]PILIH APLIKASI / PLATFORM[/bold white]\n"
            "[dim]26 platform yang didukung[/dim]",
            border_style="bright_magenta"
        ))

        table = Table(
            border_style="purple",
            header_style="bold bright_magenta",
            expand=True
        )
        table.add_column("NO", justify="center", width=5)
        table.add_column("PLATFORM")

        for index, platform in enumerate(PLATFORM_FOLDERS, 1):
            table.add_row(str(index), platform)

        console.print(table)
        console.print("[dim]Masukkan 0 untuk kembali.[/dim]")

        choice = input("\nPilih aplikasi: ").strip()

        if choice == "0":
            clear()
            return

        if not choice.isdigit():
            console.print("[red]Masukkan nomor yang benar.[/red]")
            pause()
            continue

        index = int(choice)

        if 1 <= index <= len(PLATFORM_FOLDERS):
            platform_action_menu(PLATFORM_FOLDERS[index - 1])
        else:
            console.print("[red]Nomor aplikasi tidak tersedia.[/red]")
            pause()

def main():
    ensure_dirs()
    if not check_dependencies():
        pause()
        return

    while True:
        banner()

        menu = Table(
            title="[bold bright_magenta]MENU UTAMA[/bold bright_magenta]",
            border_style="purple",
            header_style="bold bright_magenta",
            expand=True
        )
        menu.add_column("NO", justify="center", width=5)
        menu.add_column("FITUR", style="white")

        menu.add_row("1", "Download video")
        menu.add_row("2", "Download audio MP3")
        menu.add_row("3", "Download video + thumbnail")
        menu.add_row("4", "Lihat format / resolusi")
        menu.add_row("5", "Batch download")
        menu.add_row("6", "Riwayat unduhan")
        menu.add_row("7", "Buka folder Android")
        menu.add_row("8", "Informasi / pengaturan")
        menu.add_row("9", "Download foto / galeri")
        menu.add_row("10", "Pilih aplikasi / platform")
        menu.add_row("0", "[bold red]Keluar[/bold red]")

        console.print(menu)
        console.print(Align.center(Text("© 2026 UNWRITTWS", style="bold bright_magenta")))
        console.print(Align.center(Text("Developed by Unwrittws · MIT License", style="dim purple")))


        choice = input("\nPilih menu: ").strip()

        if choice == "1":
            download_one()
        elif choice == "2":
            download_audio()
        elif choice == "3":
            download_one(with_thumbnail=True)
        elif choice == "4":
            show_formats()
        elif choice == "5":
            batch_download()
        elif choice == "6":
            history()
        elif choice == "7":
            open_folder()
        elif choice == "8":
            settings()
        elif choice == "9":
            download_gallery()
        elif choice == "10":
            choose_platform()
        elif choice == "0":
            console.print("[bold bright_magenta]Sampai jumpa![/bold bright_magenta]")
            break
        else:
            console.print("[bold red]Pilihan tidak tersedia.[/bold red]")
            pause()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nKeluar.")
