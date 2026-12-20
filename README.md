# Universal Downloader V3 — Termux

CLI downloader berbasis Python dan Rich untuk Android Termux.

## Fitur
- Download video dengan pilihan kualitas.
- Ekstrak audio MP3.
- Download video beserta thumbnail.
- Pemeriksaan format dan resolusi.
- Batch download.
- Riwayat lokal SQLite.
- Download foto dan galeri melalui gallery-dl.
- Pemilihan 26 platform.
- Dashboard statistik dan progress.
- Folder terpisah untuk Videos, Music, dan Photos.
- Integrasi FFmpeg, Deno, dan pemindaian media Android.

## Persyaratan
- Android dengan Termux dari F-Droid atau sumber resmi Termux.
- Koneksi internet.
- Izin akses penyimpanan Android.

## Instalasi

Clone repository:

    pkg update -y
    pkg install git -y
    git clone https://github.com/Unwrittws/universal-downloader-termux.git
    cd universal-downloader-termux

Jalankan installer:

    chmod +x install.sh
    ./install.sh

Muat alias:

    source ~/.bashrc

Jalankan:

    down

Repository resmi: https://github.com/Unwrittws/universal-downloader-termux

## Lokasi unduhan

    ~/storage/shared/UniversalDownloader

Hasil unduhan dipisahkan berdasarkan platform dan kategori media.

## Data pengguna
Database riwayat disimpan di:

    ~/.config/universal-downloader/history.sqlite3

Database, batch.txt, cookies, dan konfigurasi pribadi tidak disertakan dalam repository publik.

## Dependensi
Python, Rich, yt-dlp, gallery-dl, FFmpeg, dan Deno.

Termux:API digunakan untuk pemindaian media Android jika tersedia.

## Catatan penggunaan
Gunakan aplikasi hanya untuk mengunduh konten yang kamu miliki atau yang pemiliknya mengizinkan. Patuhi hak cipta dan ketentuan layanan platform. Aplikasi tidak dirancang untuk mengakali DRM, paywall, atau akses privat.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
