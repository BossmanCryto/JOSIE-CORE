#!/usr/bin/env python3
"""Bounded, offline CPU training and validation of a tiny synthetic language model."""
import argparse, hashlib, io, json, platform, time
from pathlib import Path
import torch
from torch import nn

VOCAB, LENGTH = 8, 8
class TinyLM(nn.Module):
    def __init__(self):
        super().__init__()
        self.token = nn.Embedding(VOCAB, 32)
        self.pos = nn.Embedding(LENGTH, 32)
        self.layer = nn.TransformerEncoderLayer(32, 4, 64, dropout=0., batch_first=True, activation='gelu')
        self.head = nn.Linear(32, VOCAB)
    def forward(self, x):
        n=x.shape[1]
        h=self.token(x)+self.pos(torch.arange(n,device=x.device))
        mask=torch.ones(n,n,dtype=torch.bool,device=x.device).triu(1)
        return self.head(self.layer(h,src_mask=mask))

def batch(g, n, heldout=False):
    # Reserve one ordered pair per first symbol; validation patterns never occur in training.
    pairs=torch.tensor([(a,b) for a in range(VOCAB) for b in range(VOCAB) if ((b==(a+3)%VOCAB)==heldout)])
    return pairs[torch.randint(len(pairs),(n,),generator=g)].repeat(1,LENGTH//2)

def scores(model, data):
    logits=model(data[:,:-1])[:,1:]
    targets=data[:,2:]
    return nn.functional.cross_entropy(logits.reshape(-1,VOCAB),targets.reshape(-1)), (logits.argmax(-1)==targets).float().mean()

def run(seed, steps, checkpoint=None):
    torch.manual_seed(seed)
    g=torch.Generator().manual_seed(seed+10000)
    val=batch(torch.Generator().manual_seed(seed+20000),256,heldout=True)
    model=TinyLM(); opt=torch.optim.AdamW(model.parameters(),lr=.003)
    model.eval()
    with torch.no_grad(): initial=float(scores(model,val)[0])
    checks={}; started=time.perf_counter(); model.train()
    for step in range(steps):
        opt.zero_grad(set_to_none=True); loss,_=scores(model,batch(g,32)); loss.backward()
        if not all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()): raise RuntimeError('invalid gradient')
        opt.step()
    checks['finite_gradients']=True
    model.eval()
    with torch.no_grad():
        final,acc=scores(model,val); final=float(final); acc=float(acc)
        x=val[:8,:-1]; a=model(x); changed=x.clone(); changed[:,4:]=(changed[:,4:]+1)%VOCAB
        torch.testing.assert_close(a[:,:4],model(changed)[:,:4],rtol=1e-6,atol=1e-6)
        checks['causal_mask']=True
        # Compare framework loss to a separately expressed log-sum-exp calculation.
        logits=model(x)[:,1:]; target=val[:8,2:]
        independent=(torch.logsumexp(logits,dim=-1)-logits.gather(-1,target.unsqueeze(-1)).squeeze(-1)).mean()
        torch.testing.assert_close(scores(model,val[:8])[0],independent,rtol=1e-5,atol=1e-6)
        checks['loss_crosscheck']=True
        buf=io.BytesIO(); torch.save(model.state_dict(),buf); raw=buf.getvalue(); buf.seek(0)
        if checkpoint is not None: checkpoint.write_bytes(raw)
        restored=TinyLM(); restored.load_state_dict(torch.load(buf,weights_only=True,map_location='cpu')); restored.eval()
        torch.testing.assert_close(a,restored(x),rtol=0,atol=0); checks['checkpoint_roundtrip']=True
        # Autoregressive generation, not teacher forcing.
        generated=val[:64,:2].clone()
        for _ in range(LENGTH-2): generated=torch.cat([generated,restored(generated)[:,-1].argmax(-1,keepdim=True)],dim=1)
        exact=float((generated==val[:64]).all(-1).float().mean())
    checks['loss_reduced']=final<initial*.25
    checks['validation_accuracy']=acc>=.95
    checks['generation_exact']=exact>=.90
    if not all(checks.values()): raise RuntimeError(f'validation failure seed={seed}: {checks}, loss={final}, acc={acc}, generation={exact}')
    # Hash raw parameter bytes in a stable order, not serialization metadata.
    digest=hashlib.sha256(b''.join(p.detach().contiguous().numpy().tobytes() for p in model.parameters())).hexdigest()
    return {'seed':seed,'steps':steps,'parameters':sum(p.numel() for p in model.parameters()),'initial_loss':initial,'final_loss':final,'validation_accuracy':acc,'generation_exact':exact,'checks':checks,'weights_sha256':digest,'checkpoint_sha256':hashlib.sha256(raw).hexdigest(),'elapsed_seconds':time.perf_counter()-started}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--steps',type=int,default=180,choices=range(100,501),metavar='100..500'); p.add_argument('--runs',type=int,default=3,choices=range(1,9),metavar='1..8'); p.add_argument('--output',type=Path,default=Path('receipt.json')); a=p.parse_args()
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    results=[run(s,a.steps,a.output.with_name("tiny-lm.pt") if s==0 else None) for s in range(a.runs)]
    replay=run(0,a.steps); reproducible=results[0]['weights_sha256']==replay['weights_sha256']
    if not reproducible: raise RuntimeError('replay mismatch')
    receipt={'status':'passed','runtime':'PyTorch CPU','torch':str(torch.__version__),'python':platform.python_version(),'task':'synthetic next-token prediction on alternating symbol pairs; validation uses eight ordered pairs excluded from training','pretrained_llm':False,'external_requests':0,'runs':results,'replay':replay,'reproducible':reproducible,'checks_passed':sum(len(r['checks']) for r in results+[replay])+1}
    a.output.write_text(json.dumps(receipt,indent=2)+'\n'); print(json.dumps({'checks':receipt['checks_passed'],'runs':len(results)+1,'parameters':results[0]['parameters'],'accuracy':[r['validation_accuracy'] for r in results],'generation':[r['generation_exact'] for r in results],'loss':[r['final_loss'] for r in results],'reproducible':reproducible,'seconds':sum(r['elapsed_seconds'] for r in results+[replay])},indent=2))
if __name__=='__main__': main()
