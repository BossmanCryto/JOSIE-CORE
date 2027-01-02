"""Read the public model catalog without sending credentials or running inference."""
import json
import urllib.request
from muse_check import MODEL, NoRedirect

def catalog():
    with urllib.request.build_opener(NoRedirect()).open(
        'https://ai-gateway.vercel.sh/v1/models', timeout=20
    ) as response:
        data = response.read(8_000_001)
        if len(data)>8_000_000:
            raise ValueError("Catalog exceeds size limit")
        listed = any(m.get('id') == MODEL for m in json.loads(data)['data'])
        return dict(http_status=response.status, model=MODEL, listed=listed,
                    inference_verified=False)

if __name__ == '__main__':
    result = catalog()
    print(json.dumps(result))
    raise SystemExit(0 if result['listed'] else 1)
