"""Build the offline viewer from reviewable source. Standard library only."""
import argparse
import base64
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def assemble(root=ROOT):
    manifest = json.loads((root / 'src/build-manifest.json').read_text())
    replacements = {k: (root / v).read_text() for k, v in manifest['fragments'].items()}
    replacements.update({k: base64.b64encode((root / v).read_bytes()).decode()
                         for k, v in manifest['binary'].items()})
    def expand(text, stack=()):
        def replace(match):
            token = match[0]
            if token not in replacements:
                raise ValueError(f'Unknown build token: {token}')
            if token in stack:
                raise ValueError(f'Cyclic build token: {token}')
            return expand(replacements[token], stack + (token,))
        return re.sub(r'@@(?:FILE|BASE64):[^@]+@@', replace, text)
    return expand((root / 'src/index.html').read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--verify-baseline', action='store_true',
                        help='Require byte-identical migration of Step 13 (optional regression check).')
    args = parser.parse_args()
    html = assemble()
    digest = hashlib.sha256(html.encode()).hexdigest()
    if args.verify_baseline:
        baseline = ROOT / 'terrain-step13.html'
        if html.encode() != baseline.read_bytes():
            raise SystemExit('Build differs from preserved Step 13 baseline')
        print('PASS: byte-identical Step 13 baseline')
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'index.html').write_text(html, encoding='utf-8', newline='\n')
    target = args.output / 'source-docs'
    target.mkdir(exist_ok=True)
    for name in ['permit-summary.pdf', 'engineer-letter.pdf', 'kahlua-approval.pdf']:
        shutil.copyfile(ROOT / 'source-docs' / name, target / name)
    print(f'Built {args.output / "index.html"}\nSHA256 {digest}')


if __name__ == '__main__':
    main()
