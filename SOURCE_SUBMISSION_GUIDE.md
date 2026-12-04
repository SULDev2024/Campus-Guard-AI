# Source submission and reproduction

Extract submission/source-code.zip into a new directory. It contains source, tests, configuration, scripts, documentation and all 72 frozen scientific artifacts. No public source repository URL was supplied. Python 3.12, Node 22 and a WebGL browser were used. Browser tests additionally require installed Chrome and lockfile Playwright dependencies.

Install once while online, from the extracted root:

```powershell
py -3.12 -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

From that root use `.\scripts\start_demo.ps1`, `.\scripts\check_demo.ps1` and `.\scripts\stop_demo.ps1`. Open http://127.0.0.1:5182. Scripts resolve their own root. The archive excludes dependencies, runtime databases, generated models, caches and build outputs; it is not an offline dependency installer. Default demonstration works offline after installation.

Regression:

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q . ../scripts
cd ../frontend
npm run build
# With isolated demo running:
node verify-stage8-4.mjs
node rehearse-stage8-4.mjs
```

Run browser checks sequentially against an isolated demonstration. For scientific reproduction use a separate extracted copy: from backend run `.\.venv\Scripts\python.exe -m evaluation.run_all --mode full`. This overwrites evaluation outputs, so never run it over frozen delivery evidence. Read EVALUATION_REPORT.md for methods. Plain raw-data paths in copied documents refer to this extracted source root. No external upload occurred.
