@echo off
rem Daily CAN SLIM scan (scheduled 18:30 IST). Research only.
cd /d C:\Project\asd

rem Screener + Fyers login run through the debuggable Chrome profile; start it if it is not up.
curl -s http://127.0.0.1:9222/json/version >nul 2>&1
if errorlevel 1 (
  start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir=C:\Project\asd\.browser_profile https://www.screener.in/
  ping -n 16 127.0.0.1 >nul
)

rem 1) prices, rules, report, database, paper portfolio (Fyers logs in by TOTP if .env has it, else in Chrome)
python -u -m canslim.daily >> data\daily_console.log 2>&1
if errorlevel 1 (
  echo Scan failed - see C:\Project\asd\data\daily.log
  start "" notepad C:\Project\asd\data\daily.log
  exit /b 1
)

rem 1b) database (without your own holdings, decisions, conviction) and price files -> GitHub release "data-latest";
rem     the website picks them up by itself within 30 minutes. A failure here never affects the scan above.
python -u -m canslim.datapack publish >> data\daily_console.log 2>&1

rem 2) research briefs for new / stale names on the list (Claude Code headless, max 3 a day).
rem    A failure here never affects the scan above.
python -u -m canslim.autobrief >> data\autobrief_console.log 2>&1

rem 2b) briefs people asked for on the site (also checked every 15 min by the task "CANSLIM Brief Requests")
python -u -m canslim.briefreq work >> data\autobrief_console.log 2>&1

rem 3) Saturdays: refresh the comparison of other frameworks (app page "Other frameworks"; ~15 min).
for /f %%d in ('powershell -NoProfile -Command "(Get-Date).DayOfWeek"') do set DOW=%%d
if "%DOW%"=="Saturday" python -u -m canslim.fwtest > data\tune\frameworks\run.log 2>&1

rem 3b) Saturdays: fill holes in quarterly history (Screener standalone, then NSE result filings; only new holes
rem     are fetched, see canslim/fillgaps.py). Before the reconcile, so the backtest data includes them.
if "%DOW%"=="Saturday" python -u -m canslim.fillgaps >> data\daily.log 2>&1
if "%DOW%"=="Saturday" python -u -m canslim.fillgaps --nse >> data\daily.log 2>&1

rem 4) Saturdays: does the backtest still match the live system scan by scan and trade by trade? Rebuilds the daily
rem    backtest data first. Result in data\tune\reconcile\latest.json and a line in data\daily.log.
if "%DOW%"=="Saturday" python -u -m canslim.reconcile >> data\daily.log 2>&1

start "" C:\Project\asd\data\reports\latest.html
