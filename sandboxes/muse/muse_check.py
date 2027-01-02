"""One explicitly authorized, bounded Muse text inference smoke test."""
import http.client
import socket, ssl, math, re
from email.utils import parsedate_to_datetime
import argparse, json, os, sys, time, urllib.request, urllib.error
from http_diagnosis import diagnose
from datetime import datetime, timezone
MODEL = 'meta/muse-spark-open'
URL = 'https://ai-gateway.vercel.sh/v1/chat/completions'

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check(allow_metered=False, opener=None):
    simulated = opener is not None
    if opener is None:
        opener = urllib.request.build_opener(NoRedirect()).open
    result = {'model_requested': MODEL, 'timestamp': datetime.now(timezone.utc).isoformat(), 'live_request_attempted': False, 'execution_mode': 'simulated' if simulated else 'live'}
    if not allow_metered:
        return dict(result, status='blocked', reason='Explicit metered-request approval required')
    key = os.environ.get('AI_GATEWAY_API_KEY') or os.environ.get('VERCEL_OIDC_TOKEN')
    if not key:
        return dict(result, status='blocked', reason='Gateway credential missing')
    if not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        return dict(result, status='blocked', reason='Invalid credential format')
    data = {'model': MODEL, 'messages': [{'role':'user','content':'What is 7 times 8? Return only the integer.'}], 'max_tokens': 64}
    req = urllib.request.Request(URL, data=json.dumps(data).encode(), headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}, method='POST')
    start = time.monotonic()
    result['live_request_attempted'] = not simulated
    try:
        # Do not retry; a timed-out request may still be billable.
        with opener(req, timeout=30) as response:
            code = getattr(response, "status", 200)
            result.update(diagnose(code))
            if code != 200:
                return dict(result, status="unverified")
            raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise ValueError('Response too large')
            payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError('Invalid response object')
        actual = payload.get('model')
        answer = payload['choices'][0]['message'].get('content')
        usage = payload.get('usage')
        usage = {k: v for k, v in usage.items() if k in ('prompt_tokens', 'completion_tokens', 'total_tokens') and type(v) is int and v >= 0} if isinstance(usage, dict) else {}
        request_id = payload.get('id')
        valid_id = isinstance(request_id, str) and bool(re.fullmatch(r'[a-zA-Z0-9_.:/-]{1,256}', request_id)) and key not in request_id
        result.update(model_returned=actual if actual == MODEL else None, request_id=request_id if valid_id else None, usage=usage, elapsed_ms=round((time.monotonic()-start)*1000), response_matches= isinstance(answer,str) and answer.strip()=='56')
        result['status'] = 'passed' if actual==MODEL and result['response_matches'] and valid_id else 'unverified'
    except urllib.error.HTTPError as e:
        with e:
            if not 100 <= e.code <= 599:
                return dict(result, status='failed', reason='Invalid HTTP status')
            result.update(status='failed', **diagnose(e.code))
            delay = (e.headers or {}).get('Retry-After', '')
            if delay.isascii() and delay.isdigit() and len(delay) <= 9:
                result['retry_after_seconds'] = int(delay)
            elif delay and len(delay) <= 128:
                try:
                    retry = parsedate_to_datetime(delay)
                    if retry.tzinfo is not None:
                        result['retry_after_seconds'] = max(0, math.ceil((retry-datetime.now(timezone.utc)).total_seconds()))
                except (ValueError, OverflowError, TypeError, IndexError):
                    pass
            if e.code == 403:
                try:
                    body = e.read(16384).lower()
                except (OSError, http.client.HTTPException):
                    body = b""
                if b'add a credit card' in body and b'ai gateway' in body:
                    result['next_step'] = 'Vercel requires a payment card for Gateway credits.'
    except OSError as error:
        cause = getattr(error, 'reason', error)
        reason = 'Connection failure'
        if isinstance(cause, socket.gaierror):
            reason = 'DNS resolution failed'
        elif isinstance(cause, ssl.SSLError):
            reason = 'TLS handshake or certificate failure'
        elif isinstance(cause, TimeoutError):
            reason = 'Timeout. Check usage before any new request.'
        result.update(status='failed', reason=reason)
    except (http.client.HTTPException, RecursionError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        result.update(status='failed', reason='Transport or response validation failure')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--allow-metered',action='store_true'); a=p.parse_args()
    r=check(a.allow_metered); print(json.dumps(r,indent=2)); sys.exit(0 if r['status']=='passed' else 1)
