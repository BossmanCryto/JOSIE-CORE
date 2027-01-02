"""Run offline diagnostics and actual local checkpoint inference; never spend credits."""
import json, os, subprocess, sys
from pathlib import Path
base = Path(__file__).resolve().parent

def run():
    tests = subprocess.run([sys.executable, '-m', 'unittest', '-v', 'test_muse_check', 'test_http', 'test_transport'], cwd=base, capture_output=True, text=True, timeout=30)
    (base/'muse-test-log.txt').write_text(tests.stdout+tests.stderr)
    local = subprocess.run([sys.executable, '-O', 'verify.py'], cwd=base, capture_output=True, text=True, timeout=30)
    configured = bool(os.getenv('AI_GATEWAY_API_KEY') or os.getenv('VERCEL_OIDC_TOKEN'))
    result = {'offline_adapter_tests_passed':tests.returncode==0,'local_checkpoint_inference_passed':local.returncode==0,'local_result':json.loads(local.stdout) if local.returncode==0 else None,'local_gateway_configuration':'credential_present_unverified' if configured else 'credential_missing','live_muse_verified':False,'external_inference_requests':0}
    (base/'auto-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    return 0 if tests.returncode==0 and local.returncode==0 else 1

if __name__=='__main__':
    sys.exit(run())
