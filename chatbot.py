"""
Chatbot module that integrates vLLM and RAG for FinOps data analysis.
"""

import os
import requests
from typing import List, Dict, Optional
from rag_system import FinOpsRAG


class FinOpsChatbot:
    """Chatbot that uses vLLM and RAG to answer questions about FinOps data."""
    
    def __init__(
        self,
        vllm_url: str = "http://localhost:8000",
        rag_system: Optional[FinOpsRAG] = None
    ):
        """
        Initialize the chatbot.
        
        Args:
            vllm_url: URL of the vLLM server
            rag_system: Optional RAG system instance (creates one if not provided)
        """
        self.vllm_url = vllm_url
        self.rag_system = rag_system or FinOpsRAG()
        self.conversation_history: List[Dict[str, str]] = []
    
    def _check_vllm_connection(self) -> bool:
        """Check if vLLM server is accessible."""
        try:
            response = requests.get(f"{self.vllm_url}/health", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def _call_vllm(self, prompt: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        """
        Call the vLLM API to generate a response.
        
        Args:
            prompt: The prompt to send to the model
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated response text
        """
        try:
            response = requests.post(
                f"{self.vllm_url}/v1/completions",
                json={
                    "model": "default",  # vLLM uses the model loaded at startup
                    "prompt": prompt,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "stop": ["\n\nHuman:", "\n\nUser:", "\n\n---"]
                },
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            return result['choices'][0]['text'].strip()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error calling vLLM: {e}")
    
    def _call_vllm_chat(self, messages: List[Dict[str, str]], max_tokens: int = 512, temperature: float = 0.7) -> str:
        """
        Call the vLLM chat API (for chat models).
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Generated response text
        """
        try:
            response = requests.post(
                f"{self.vllm_url}/v1/chat/completions",
                json={
                    "model": "default",
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "stop": ["\n\nHuman:", "\n\nUser:", "\n\n---"]
                },
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            if 'choices' in result and len(result['choices']) > 0:
                if 'message' in result['choices'][0]:
                    return result['choices'][0]['message']['content'].strip()
                elif 'text' in result['choices'][0]:
                    return result['choices'][0]['text'].strip()
            raise Exception("Unexpected response format from vLLM")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error calling vLLM: {e}")
    
    def _build_prompt(self, user_query: str, context: str) -> str:
        """
        Build a prompt with context from RAG.
        
        Args:
            user_query: The user's question
            context: Context retrieved from RAG
            
        Returns:
            Formatted prompt
        """
        system_prompt = """You are a helpful FinOps analyst assistant. Your role is to analyze AWS FinOps data and provide insights, recommendations, and answers based on the provided context.

When answering questions:
1. Use the provided context to give accurate, specific answers
2. Provide actionable recommendations when discussing cost optimization
3. Be concise but thorough
4. If the context doesn't contain enough information, say so clearly
5. Format your responses in a clear, readable manner

Context from FinOps data:
{context}

User Question: {query}

Please provide a helpful analysis and answer:"""
        
        return system_prompt.format(context=context, query=user_query)
    
    def _build_chat_messages(self, user_query: str, context: str) -> List[Dict[str, str]]:
        """
        Build chat messages for chat-based models.
        
        Args:
            user_query: The user's question
            context: Context retrieved from RAG
            
        Returns:
            List of message dictionaries
        """
        system_message = """You are a helpful FinOps analyst assistant. Your role is to analyze AWS FinOps data and provide insights, recommendations, and answers based on the provided context.

When answering questions:
1. Use the provided context to give accurate, specific answers
2. Provide actionable recommendations when discussing cost optimization
3. Be concise but thorough
4. If the context doesn't contain enough information, say so clearly
5. Format your responses in a clear, readable manner"""
        
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": f"Context from FinOps data:\n\n{context}\n\nUser Question: {user_query}\n\nPlease provide a helpful analysis and answer:"}
        ]
        
        # Add conversation history
        for msg in self.conversation_history[-6:]:  # Keep last 6 messages for context
            messages.insert(-1, msg)
        
        return messages
    
    def chat(self, user_query: str, use_chat_format: bool = True) -> str:
        """
        Process a user query and return a response.
        
        Args:
            user_query: The user's question
            use_chat_format: Whether to use chat format (for chat models)
            
        Returns:
            The chatbot's response
        """
        # Check vLLM connection
        if not self._check_vllm_connection():
            return "❌ Error: vLLM server is not accessible. Please make sure the server is running.\n\nStart it with: ./start_vllm.sh"
        
        # Retrieve relevant context from RAG
        try:
            context = self.rag_system.get_context_for_query(user_query)
        except Exception as e:
            return f"❌ Error retrieving context: {e}"
        
        if not context:
            return "⚠️ No relevant context found in the FinOps data. Please try rephrasing your question or ensure data has been collected."
        
        # Generate response using vLLM
        try:
            if use_chat_format:
                try:
                    messages = self._build_chat_messages(user_query, context)
                    response = self._call_vllm_chat(messages)
                except Exception as e:
                    # Fallback to completion API if chat API fails
                    prompt = self._build_prompt(user_query, context)
                    response = self._call_vllm(prompt)
            else:
                prompt = self._build_prompt(user_query, context)
                response = self._call_vllm(prompt)
            
            # Update conversation history
            self.conversation_history.append({"role": "user", "content": user_query})
            self.conversation_history.append({"role": "assistant", "content": response})
            
            return response
        except Exception as e:
            return f"❌ Error generating response: {e}"
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []

