"""Repeat offline tests and local inference in clean temporary copies."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent

def check_once():
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('auto_check.py','test_http.py','test_transport.py','test_muse_check.py',
                     'http_diagnosis.py','status.csv','muse_check.py','verify.py','run.py',
                     'tiny-lm.pt','receipt.json'):
            shutil.copyfile(BASE / name, Path(tmp) / name)
        proc = subprocess.run([sys.executable,'auto_check.py'],cwd=tmp,timeout=90,
                              capture_output=True,text=True)
        if proc.returncode:
            log = Path(tmp) / 'muse-test-log.txt'
            if log.exists():
                print(log.read_text(),file=sys.stderr)
            raise RuntimeError('Offline checks failed. Check PyTorch and checkpoint integrity.')
        data = json.loads(proc.stdout)
        local = data['local_result']
        if not (data['offline_adapter_tests_passed'] and data['local_checkpoint_inference_passed']
                and local['checkpoint_hash_matches'] and local['heldout_sequences_passed']
                == local['heldout_sequences_total'] == 8):
            raise RuntimeError('Incomplete test result')
        return local['generated_sequences'], round(time.monotonic()-start,3)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, default=3)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error('Expected a positive run count')
    baseline = None
    for index in range(args.runs):
        sequences, seconds = check_once()
        if baseline is not None and baseline != sequences:
            raise RuntimeError('Generation changed across runs')
        baseline = sequences
        print(json.dumps(dict(run=index+1,seconds=seconds,offline_tests='passed',
                              sequences_passed=8,live_muse_verified=False)),flush=True)
