# Quick Start Guide - FinOps Chatbot

## Quick Setup (3 Steps)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start vLLM Server (Terminal 1)
```bash
./start_vllm.sh
```

Wait for the model to load (first time may take a few minutes to download the model).

### 3. Start Streamlit Dashboard (Terminal 2)
```bash
./run_streamlit.sh
```

Then navigate to the **"🤖 FinOps Chatbot"** tab in your browser.

## That's it! 🎉

You can now ask questions like:
- "How many stopped instances do we have?"
- "What are the cost optimization opportunities?"
- "Show me instances without proper tags"

## Troubleshooting

**vLLM won't start?**
- Make sure you have a GPU: `nvidia-smi`
- Or use CPU mode: Edit `start_vllm.sh` and add `--device cpu` flag
- Try a smaller model: `export VLLM_MODEL="TinyLlama/TinyLlama-1.1B-Chat-v1.0"`

**Chatbot says vLLM not accessible?**
- Check if vLLM is running: `curl http://localhost:8000/health`
- Make sure port 8000 is not in use
- Check the vLLM server URL in Streamlit sidebar

**No data found?**
- Run the collection playbook first: `ansible-playbook playbooks/finops_collect.yml`
- Check if `data/aws_finops_data.json` exists

## Recommended Models (Smaller/Faster)

- `microsoft/Phi-3-mini-4k-instruct` (default) - Good balance
- `TinyLlama/TinyLlama-1.1B-Chat-v1.0` - Very fast, smaller
- `Qwen/Qwen2-0.5B-Instruct` - Very small

Change model: `export VLLM_MODEL="model-name"` before running `./start_vllm.sh`

