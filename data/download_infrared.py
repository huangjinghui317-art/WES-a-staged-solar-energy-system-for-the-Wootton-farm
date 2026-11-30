"""Download and verify the exact official archive used for the released experiment."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen, Request
import argparse

COMMIT = '88e2d1febbcefe401c17ec80b8973f36a02a1653'
URL = f'https://raw.githubusercontent.com/RaptorMaps/InfraredSolarModules/{COMMIT}/2020-02-14_InfraredSolarModules.zip'
EXPECTED = 'b82c706bc719b045ac4f8930570d81767a8a170d0998ca3e09283b585db05b5e'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1]/'cv/infrared.zip')
    args = parser.parse_args()
    if args.output.exists() and sha256(args.output.read_bytes()).hexdigest() == EXPECTED:
        print(f'Already verified: {args.output}')
        return
    request = Request(URL, headers={'User-Agent': 'WES-reproducible-research/1.0'})
    with urlopen(request, timeout=120) as response:
        raw = response.read()
    if sha256(raw).hexdigest() != EXPECTED:
        raise RuntimeError('Archive hash mismatch; no dataset file was replaced.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(raw)
    print(f'Verified {len(raw):,} bytes: {args.output}')

if __name__ == '__main__':
    main()
