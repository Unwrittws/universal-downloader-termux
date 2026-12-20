#!/data/data/com.termux/files/usr/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "======================================"
echo "     UNIVERSAL DOWNLOADER V3"
echo "          TERMUX INSTALLER"
echo "======================================"

if ! command -v pkg >/dev/null 2>&1; then
    echo "[ERROR] Installer ini khusus Termux."
    exit 1
fi

echo ""
echo "[1/5] Memperbarui daftar paket..."
pkg update -y

echo ""
echo "[2/5] Memasang dependensi sistem..."
pkg install -y python ffmpeg deno termux-api termux-tools nano

echo ""
echo "[3/5] Memasang dependensi Python..."
python -m pip install --upgrade -r "$PROJECT_DIR/requirements.txt"

echo ""
echo "[4/5] Menyiapkan penyimpanan Android..."
if [ ! -d "$HOME/storage/shared" ]; then
    termux-setup-storage
    echo "Jika muncul permintaan izin, izinkan akses penyimpanan."
fi

mkdir -p "$HOME/storage/shared/UniversalDownloader"

echo ""
echo "[5/5] Menyiapkan perintah ud..."
touch "$HOME/.bashrc"

ALIAS_LINE="alias ud=\"python $PROJECT_DIR/main.py\""

if ! grep -Fqx "$ALIAS_LINE" "$HOME/.bashrc"; then
    printf '\n%s\n' "$ALIAS_LINE" >> "$HOME/.bashrc"
fi

chmod +x "$PROJECT_DIR/main.py"

echo ""
echo "======================================"
echo "       INSTALASI SELESAI"
echo "======================================"
echo "Folder unduhan:"
echo "$HOME/storage/shared/UniversalDownloader"
echo ""
echo "Jalankan:"
echo "source ~/.bashrc"
echo "ud"
echo "======================================"
