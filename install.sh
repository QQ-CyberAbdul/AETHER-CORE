#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$DIR"/modules/*.py
sudo rm -f /usr/local/bin/aether
printf "#!/usr/bin/env bash
exec python3 \"/modules/m10_tui_command_center.py\" \"\$@\"
" "$DIR" | sudo tee /usr/local/bin/aether > /dev/null
sudo chmod +x /usr/local/bin/aether
echo "[OK] AETHER-CORE installed! Run: aether"
