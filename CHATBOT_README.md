# FinOps Chatbot with vLLM + RAG

This project includes an AI-powered chatbot that uses vLLM (for LLM inference) and RAG (Retrieval-Augmented Generation) to analyze and answer questions about your AWS FinOps data.

## Features

- **RAG System**: Automatically indexes your FinOps data into a vector database for semantic search
- **vLLM Integration**: Uses vLLM for fast, efficient LLM inference
- **Streamlit Interface**: Integrated chatbot tab in the main dashboard
- **Context-Aware**: Retrieves relevant FinOps data context before generating answers
- **Cost Analysis**: Provides insights and recommendations for cost optimization

## Prerequisites

1. **Python 3.8+**
2. **CUDA-capable GPU** (recommended for vLLM, though CPU mode is possible)
3. **FinOps data collected** (run `ansible-playbook playbooks/finops_collect.yml` first)

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. The RAG system uses ChromaDB and sentence-transformers, which will be automatically installed.

## Usage

### Step 1: Start the vLLM Server

Start the vLLM server with a simpler model:

```bash
./start_vllm.sh
```

Or customize the model and settings:

```bash
export VLLM_MODEL="microsoft/Phi-3-mini-4k-instruct"
export VLLM_PORT=8000
export VLLM_GPU_MEMORY=0.9
./start_vllm.sh
```

**Available Models** (recommended simpler models):
- `microsoft/Phi-3-mini-4k-instruct` (default) - Small, efficient
- `microsoft/Phi-3-medium-4k-instruct` - Medium size
- `Qwen/Qwen2-0.5B-Instruct` - Very small
- `TinyLlama/TinyLlama-1.1B-Chat-v1.0` - Small chat model

**Note**: For the first run, the model will be downloaded automatically (may take time depending on model size).

### Step 2: Start the Streamlit Dashboard

In a separate terminal:

```bash
./run_streamlit.sh
```

Or directly:

```bash
streamlit run streamlit_app.py
```

### Step 3: Use the Chatbot

1. Navigate to the **"🤖 FinOps Chatbot"** tab in the Streamlit dashboard
2. Ask questions about your FinOps data, for example:
   - "How many stopped instances do we have?"
   - "What are the cost optimization opportunities?"
   - "Show me instances without proper tags"
   - "Which region has the most instances?"
   - "What unused resources can we clean up?"

## How It Works

1. **Data Indexing**: When you first use the chatbot, it automatically:
   - Loads your FinOps JSON data
   - Chunks it into smaller documents
   - Creates embeddings using sentence-transformers
   - Stores them in ChromaDB vector database

2. **Query Processing**:
   - User asks a question
   - RAG system retrieves relevant context from the vector database
   - Context is sent to vLLM along with the question
   - vLLM generates an answer based on the context

3. **Response Generation**:
   - The chatbot provides context-aware answers
   - Includes specific data from your FinOps collection
   - Offers actionable recommendations

## Configuration

### vLLM Server Settings

Edit `start_vllm.sh` or use environment variables:

- `VLLM_MODEL`: Model to use (default: `microsoft/Phi-3-mini-4k-instruct`)
- `VLLM_HOST`: Server host (default: `0.0.0.0`)
- `VLLM_PORT`: Server port (default: `8000`)
- `VLLM_GPU_MEMORY`: GPU memory utilization (default: `0.9`)

### Chatbot Settings

In the Streamlit sidebar, you can:
- Change the vLLM server URL
- Clear chat history
- See example questions

## Troubleshooting

### vLLM Server Not Starting

- **Check GPU availability**: `nvidia-smi`
- **Try CPU mode**: Modify `start_vllm.sh` to add `--device cpu` (slower)
- **Check model name**: Ensure the model name is correct and accessible
- **Memory issues**: Reduce `VLLM_GPU_MEMORY` or use a smaller model

### Chatbot Not Responding

- **Check vLLM connection**: Ensure the server is running and accessible
- **Check data file**: Ensure `data/aws_finops_data.json` exists
- **Check dependencies**: Run `pip install -r requirements.txt`
- **Check logs**: Look for error messages in the Streamlit interface

### RAG Not Finding Context

- **Re-index data**: Delete `chroma_db` directory and restart
- **Check data format**: Ensure the JSON file is valid
- **Check file path**: Verify the data file location

## Architecture

```
┌─────────────────┐
│  Streamlit App  │
│   (Chatbot UI)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│  Chatbot Module │◄─────│  RAG System  │
│   (chatbot.py)  │      │ (rag_system) │
└────────┬────────┘      └──────┬───────┘
         │                       │
         │                       ▼
         │              ┌──────────────┐
         │              │  ChromaDB    │
         │              │ (Vector DB)  │
         │              └──────────────┘
         │
         ▼
┌─────────────────┐
│  vLLM Server    │
│  (start_vllm.sh)│
└─────────────────┘
```

## Files

- `start_vllm.sh`: Script to start the vLLM server
- `rag_system.py`: RAG system implementation with ChromaDB
- `chatbot.py`: Chatbot module that integrates vLLM and RAG
- `streamlit_app.py`: Main Streamlit app with chatbot tab
- `requirements.txt`: Python dependencies

## Example Questions

- "How many stopped instances are there?"
- "What instances are missing tags?"
- "Which cost center has the most instances?"
- "Show me unused volumes"
- "What are the cost optimization opportunities?"
- "Analyze our tagging compliance"
- "Which region has the most resources?"
- "What instances are running in production?"

## Notes

- The RAG system automatically re-indexes when data changes
- Chat history is maintained during the session
- The system works best with recent FinOps data
- For production use, consider using a more powerful model or GPU

