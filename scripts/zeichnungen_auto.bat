@echo off
rem Laptop-Aufgabe "VideoBuero Zeichnungen": neue Folgen der Warteschlange bekommen Zeichentrick-Szenen (Composio/Gemini)
cd /d "%USERPROFILE%\VideoBuero"
git pull -q
python scripts\zeichnungen.py >> "%USERPROFILE%\VideoBuero\zeichnungen_log.txt" 2>&1
git add episoden\warteschlange episoden\zeichnungen
git diff --cached --quiet || (git commit -q -m "Zeichnungen fuer neue Folgen (automatisch)" && git push -q)
