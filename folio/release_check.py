"""Fail closed when a Folio checkout lacks release inputs or tests fail."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REQUIRED = frozenset('index.html style.css app.js engine.js evidence.js verify-evidence.js audit.js audit-ui.js server.py semantic.py requirements.txt README.md engine.test.js audit.test.js benchmark.test.js calibration.test.js evidence.test.js verify-evidence.test.js benchmark.js calibration.js test_pdf.py test_semantic.py test_http.py test_pdf_workflow.py test_pdf_limits.py test_static_security.py requirements-semantic.txt ROADMAP.md DECISIONS.md CHANGELOG.md DAILY-LOG.md'.split())

def missing_files(root):
    return sorted(name for name in REQUIRED if not (root / name).is_file())

def main():
    missing = missing_files(ROOT)
    if missing:
        print('Incomplete checkout: ' + ', '.join(missing), file=sys.stderr)
        return 1
    commands = [['node', '--test', *sorted(p.name for p in ROOT.glob('*.test.js'))], [sys.executable, '-m', 'unittest', 'discover', '-v']]
    for command in commands:
        try:
            subprocess.run(command, cwd=ROOT, check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f'Release check failed: {exc}', file=sys.stderr)
            return 1
    print('Local release checks passed; browser and deployment checks are separate.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
