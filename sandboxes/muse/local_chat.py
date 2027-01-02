"""Offline CPU chat. Install transformers==4.57.3 and CPU PyTorch.

Tested with Qwen/Qwen2.5-0.5B-Instruct. Supply the local folder containing
config.json, tokenizer.json, tokenizer_config.json and model.safetensors,
then one or more quoted prompts. Weights are not bundled.
"""
import argparse
import json
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('prompts', nargs='+')
    args = parser.parse_args()
    torch.set_num_threads(2)
    tokenizer = AutoTokenizer.from_pretrained(args.directory, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.directory, local_files_only=True,
                                                use_safetensors=True).eval()
    for question in args.prompts:
        inputs = tokenizer.apply_chat_template([dict(role='user',content=question)],
            tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=64, do_sample=False,
                                    pad_token_id=tokenizer.eos_token_id)
        reply = tokenizer.decode(output[0,inputs.input_ids.shape[1]:],skip_special_tokens=True).strip()
        if not reply:
            raise RuntimeError('Empty reply')
        print(json.dumps(dict(runtime='local CPU',model_type=model.config.model_type,model_directory=args.directory.name,
                              prompt=question,answer=reply,live_muse_verified=False)))

if __name__=='__main__':
    main()
