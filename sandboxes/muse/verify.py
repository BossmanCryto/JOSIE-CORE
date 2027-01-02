"""Reload the packaged model and exhaustively check all eight held-out patterns."""
import hashlib, json
from pathlib import Path
import torch
from run import TinyLM, VOCAB, LENGTH
base=Path(__file__).resolve().parent
torch.set_num_threads(1)
raw=(base/'tiny-lm.pt').read_bytes()
receipt=json.loads((base/'receipt.json').read_text())
if hashlib.sha256(raw).hexdigest()!=receipt['runs'][0]['checkpoint_sha256']:
    raise ValueError('Checkpoint hash mismatch')
m=TinyLM(); m.load_state_dict(torch.load(base/'tiny-lm.pt',weights_only=True,map_location='cpu')); m.eval()
x=torch.tensor([(a,(a+3)%VOCAB) for a in range(VOCAB)])
expected=x.repeat(1,LENGTH//2)
with torch.inference_mode():
    for _ in range(LENGTH-2): x=torch.cat([x,m(x)[:,-1].argmax(-1,keepdim=True)],dim=1)
if not torch.equal(x,expected):
    raise ValueError('Held-out generation mismatch')
r={'status':'passed','checkpoint_hash_matches':True,'heldout_sequences_passed':int((x==expected).all(-1).sum()),'heldout_sequences_total':len(expected),'generated_sequences':x.tolist()}
(base/'reload-receipt.json').write_text(json.dumps(r,indent=2)+'\n'); print(json.dumps(r))
