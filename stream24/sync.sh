#!/bin/bash
# The Archivist 24/7: neue GitHub-Artefakte (videos/doku/kompilation/hoerserie) auf den Stream-Server holen.
# Laeuft auf dem PC (gh ist dort angemeldet); der Server bekommt nur kurzlebige Download-Links, nie einen Schluessel.
SSH="ssh -n -o ServerAliveInterval=30 -o ConnectTimeout=20 -i $HOME/.ssh/twitchplays_ed25519 root@46.224.210.119"
REPO=ONLYDEV101/video-buero
LOG="$HOME/VideoBuero/stream24/sync.log"
schon=$($SSH 'cat /opt/archivist/geholt.txt 2>/dev/null') || exit 1
gh api "repos/$REPO/actions/artifacts?per_page=100" -q '.artifacts[] | select(.expired==false and (.name=="videos" or .name=="doku" or .name=="kompilation" or .name=="hoerserie")) | [.id,.name] | @tsv' |
while IFS=$'\t' read -r id name; do
  grep -qx "$id" <<<"$schon" && continue
  url=$(curl -s -o /dev/null -w "%{redirect_url}" -H "Authorization: Bearer $(gh auth token)" "https://api.github.com/repos/$REPO/actions/artifacts/$id/zip")
  [ -z "$url" ] && continue
  if $SSH "cd /opt/archivist && curl -sfL '$url' -o tmp/$id.zip && mkdir -p tmp/x$id && unzip -o -q tmp/$id.zip -d tmp/x$id -x '*_story.mp4' '*intro.mp4'; for f in tmp/x$id/*; do b=\$(basename \$f); case \$b in kompilation.*) b=${id}_\$b;; esac; mv -f \$f $name/\$b; done; rm -rf tmp/$id.zip tmp/x$id; chown -R stream:stream $name; echo $id >> geholt.txt"; then
    echo "$(date '+%d.%m. %H:%M') geholt $id $name" >> "$LOG"
  fi
done

# gesprochene Ansagen fuer neue Akten erzeugen
python "$HOME/VideoBuero/stream24/ansagen.py" >> "$LOG" 2>&1
