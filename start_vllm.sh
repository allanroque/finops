#!/bin/bash
# Script to start vLLM server with a simpler model
# This script starts a vLLM server that can be used for the RAG chatbot

# Default model - using a smaller, efficient model
MODEL="${VLLM_MODEL:-microsoft/Phi-3-mini-4k-instruct}"
HOST="${VLLM_HOST:-0.0.0.0}"
PORT="${VLLM_PORT:-8000}"
GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY:-0.9}"

echo "🚀 Starting vLLM server..."
echo "📦 Model: $MODEL"
echo "🌐 Host: $HOST"
echo "🔌 Port: $PORT"
echo "💾 GPU Memory Utilization: $GPU_MEMORY_UTILIZATION"
echo ""

# Check if vllm is installed
if ! command -v vllm &> /dev/null; then
    echo "❌ vLLM is not installed. Installing..."
    pip install vllm
fi

# Start vLLM server
# Note: If you don't have a GPU, add --device cpu flag
vllm serve "$MODEL" \
    --host "$HOST" \
    --port "$PORT" \
    --gpu-memory-utilization "$GPU_MEMORY_UTILIZATION" \
    --trust-remote-code \
    --api-key "optional-api-key"

