"""
RAG (Retrieval-Augmented Generation) system for FinOps data analysis.
This module handles document embedding, vector storage, and retrieval.
"""

import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
import hashlib


class FinOpsRAG:
    """RAG system for querying FinOps data."""
    
    def __init__(self, data_path: Optional[str] = None, persist_directory: str = "./chroma_db"):
        """
        Initialize the RAG system.
        
        Args:
            data_path: Path to the finops JSON data file
            persist_directory: Directory to persist the vector database
        """
        self.persist_directory = persist_directory
        self.data_path = data_path or self._find_data_file()
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Use default embedding function (sentence-transformers)
        self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="finops_data",
            embedding_function=self.embedding_function
        )
        
        # Load and index data if needed
        self._load_and_index_data()
    
    def _find_data_file(self) -> str:
        """Find the finops data file."""
        possible_paths = [
            Path(__file__).parent / "data" / "aws_finops_data.json",
            Path("/opt/finops/data/aws_finops_data.json"),
            Path("./data/aws_finops_data.json"),
        ]
        
        for path in possible_paths:
            if path.exists():
                return str(path)
        
        raise FileNotFoundError(
            "FinOps data file not found. Please run the collection playbook first."
        )
    
    def _create_document_id(self, content: str) -> str:
        """Create a unique document ID from content."""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _chunk_finops_data(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Chunk the finops data into smaller, queryable documents.
        
        Args:
            data: The finops JSON data
            
        Returns:
            List of document dictionaries with content and metadata
        """
        documents = []
        
        # Account-level summary
        account_summary = f"""
        AWS Account Information:
        - Account ID: {data.get('account_id', 'N/A')}
        - Account Alias: {data.get('account_alias', 'N/A')}
        - User ARN: {data.get('user_arn', 'N/A')}
        - Collection Timestamp: {data.get('collection_timestamp', 'N/A')}
        """
        documents.append({
            'content': account_summary.strip(),
            'metadata': {'type': 'account_summary', 'region': 'all'}
        })
        
        # Process each region
        for region_data in data.get('regions', []):
            region = region_data.get('region', 'unknown')
            
            # Region summary
            instances = region_data.get('instances', {})
            region_summary = f"""
            Region: {region}
            Total Instances: {instances.get('total', 0)}
            Running Instances: {instances.get('running', 0)}
            Stopped Instances: {instances.get('stopped', 0)}
            Untagged Resources: {len(region_data.get('untagged_resources', {}).get('instances', []))}
            Unused Volumes: {region_data.get('unused_volumes', {}).get('count', 0)}
            Unused EIPs: {region_data.get('unused_eips', {}).get('count', 0)}
            """
            documents.append({
                'content': region_summary.strip(),
                'metadata': {'type': 'region_summary', 'region': region}
            })
            
            # Individual instances
            for instance in instances.get('details', []):
                instance_doc = f"""
                Instance Details:
                - Instance ID: {instance.get('instance_id', 'N/A')}
                - Name: {instance.get('name', 'N/A')}
                - Region: {region}
                - State: {instance.get('state', 'N/A')}
                - Instance Type: {instance.get('instance_type', 'N/A')}
                - OS: {instance.get('os', instance.get('platform', 'N/A'))}
                - Owner: {instance.get('owner', 'N/A')}
                - Cost Center: {instance.get('cost_center', 'N/A')}
                - Environment: {instance.get('environment', 'N/A')}
                - VPC ID: {instance.get('vpc_id', 'N/A')}
                - Private IP: {instance.get('private_ip', 'N/A')}
                - Public IP: {instance.get('public_ip', 'N/A')}
                - Launch Time: {instance.get('launch_time', 'N/A')}
                """
                documents.append({
                    'content': instance_doc.strip(),
                    'metadata': {
                        'type': 'instance',
                        'region': region,
                        'instance_id': instance.get('instance_id', ''),
                        'state': instance.get('state', ''),
                        'instance_type': instance.get('instance_type', ''),
                        'owner': instance.get('owner', ''),
                        'cost_center': instance.get('cost_center', ''),
                        'environment': instance.get('environment', '')
                    }
                })
            
            # Unused volumes
            for volume in region_data.get('unused_volumes', {}).get('details', []):
                volume_doc = f"""
                Unused Volume:
                - Volume ID: {volume.get('volume_id', 'N/A')}
                - Region: {region}
                - Size: {volume.get('size', 0)} GB
                - Type: {volume.get('volume_type', 'N/A')}
                - Created: {volume.get('create_time', 'N/A')}
                """
                documents.append({
                    'content': volume_doc.strip(),
                    'metadata': {
                        'type': 'unused_volume',
                        'region': region,
                        'volume_id': volume.get('volume_id', '')
                    }
                })
            
            # Unused EIPs
            for eip in region_data.get('unused_eips', {}).get('details', []):
                eip_doc = f"""
                Unused Elastic IP:
                - Allocation ID: {eip.get('allocation_id', 'N/A')}
                - Public IP: {eip.get('public_ip', 'N/A')}
                - Region: {region}
                """
                documents.append({
                    'content': eip_doc.strip(),
                    'metadata': {
                        'type': 'unused_eip',
                        'region': region,
                        'allocation_id': eip.get('allocation_id', '')
                    }
                })
        
        return documents
    
    def _load_and_index_data(self):
        """Load finops data and index it in the vector database."""
        if not os.path.exists(self.data_path):
            print(f"Warning: Data file not found at {self.data_path}")
            return
        
        # Check if data has changed
        data_hash = self._get_file_hash(self.data_path)
        stored_hash = self.collection.get(ids=['data_hash']) if self.collection.count() > 0 else None
        
        if stored_hash and stored_hash.get('ids') and stored_hash['ids'][0] == 'data_hash':
            # Data already indexed, check if it's the same
            return
        
        print(f"Loading and indexing FinOps data from {self.data_path}...")
        
        with open(self.data_path, 'r') as f:
            data = json.load(f)
        
        # Chunk the data
        documents = self._chunk_finops_data(data)
        
        # Prepare data for ChromaDB
        ids = []
        contents = []
        metadatas = []
        
        for doc in documents:
            doc_id = self._create_document_id(doc['content'])
            ids.append(doc_id)
            contents.append(doc['content'])
            metadatas.append(doc['metadata'])
        
        # Add data hash as a special document
        ids.append('data_hash')
        contents.append(f"Data hash: {data_hash}")
        metadatas.append({'type': 'data_hash'})
        
        # Clear existing collection and add new documents
        self.collection.delete()
        self.collection = self.client.get_or_create_collection(
            name="finops_data",
            embedding_function=self.embedding_function
        )
        
        self.collection.add(
            ids=ids,
            documents=contents,
            metadatas=metadatas
        )
        
        print(f"Indexed {len(documents)} documents into vector database.")
    
    def _get_file_hash(self, filepath: str) -> str:
        """Get MD5 hash of a file."""
        hash_md5 = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def query(self, query_text: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """
        Query the RAG system for relevant finops information.
        
        Args:
            query_text: The user's query
            n_results: Number of results to return
            
        Returns:
            List of relevant documents with metadata
        """
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        
        # Format results
        formatted_results = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else None
                })
        
        return formatted_results
    
    def get_context_for_query(self, query_text: str, max_chars: int = 2000) -> str:
        """
        Get formatted context from RAG for a query.
        
        Args:
            query_text: The user's query
            max_chars: Maximum characters in the context
            
        Returns:
            Formatted context string
        """
        results = self.query(query_text, n_results=10)
        
        context_parts = []
        current_length = 0
        
        for result in results:
            content = result['content']
            if current_length + len(content) <= max_chars:
                context_parts.append(content)
                current_length += len(content)
            else:
                break
        
        return "\n\n---\n\n".join(context_parts)

