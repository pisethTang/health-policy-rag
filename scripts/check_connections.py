"""Check that the code can reach the embedding model, the chat model and the search service."""
import os

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes import SearchIndexClient
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# One client for both models: they live in the same Foundry resource
openai_client = OpenAI(
    base_url=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
)

# 1. Embedding model: turn a sentence into numbers
emb = openai_client.embeddings.create(
    model=os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"],
    input="Can I use ChatGPT at work?",
)
vector = emb.data[0].embedding
print(f"1. Embedding model OK: {len(vector)} numbers, first 3 = {vector[:3]}")

# 2. Chat model: ask for a one-word reply
chat = openai_client.chat.completions.create(
    model=os.environ["AZURE_OPENAI_CHAT_DEPLOYMENT"],
    messages=[{"role": "user", "content": "Reply with the single word OK."}],
)
reply = chat.choices[0].message.content
tokens = chat.usage.total_tokens if chat.usage else 0 
print(f"2. Chat model OK: replied {reply!r}, used {tokens} tokens")

# 3. Search service: list the indexes it holds (none yet)
search_client = SearchIndexClient(
    endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
    credential=AzureKeyCredential(os.environ["AZURE_SEARCH_API_KEY"]),
)
names = list(search_client.list_index_names())
print(f"3. Search service OK: {len(names)} indexes {names}")