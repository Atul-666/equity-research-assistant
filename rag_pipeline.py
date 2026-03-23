import json
import os
import time
from dotenv import load_dotenv
import chromadb
from google import genai

load_dotenv()

print("Initializing ChromaDB...")
chroma_client = chromadb.PersistentClient(path="./chroma_db")

print("Initializing Gemini...")
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("All initialized! ✅")


def load_chunks(ticker):
    """Load chunks from JSON file created in Phase 2"""
    
    filename = f"{ticker}_chunks.json"
    with open(filename, "r") as f:
        data = json.load(f)
    
    print(f"Loaded {len(data['chunks'])} chunks for {data['company']}")
    return data['chunks'], data['company']


def get_embeddings(texts):
    """Get embeddings using Gemini"""
    
    result = gemini_client.models.embed_content(
        model="models/gemini-embedding-001",
        contents=texts
    )
    return [e.values for e in result.embeddings]


def store_in_vectordb(chunks, company_name, ticker):
    """Embed chunks and store in ChromaDB"""
    
    collection_name = f"{ticker}_10k"
    
    try:
        chroma_client.delete_collection(collection_name)
    except:
        pass
    
    collection = chroma_client.create_collection(collection_name)
    
    print(f"Embedding {len(chunks)} chunks...")
    
    batch_size = 10
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i+batch_size]
        
        embeddings = get_embeddings(batch)
        ids = [f"{ticker}_chunk_{j}" for j in range(i, i+len(batch))]
        
        collection.add(
            documents=batch,
            embeddings=embeddings,
            ids=ids
        )
        
        print(f"  Stored chunks {i} to {i+len(batch)}...")
        time.sleep(7)
    
    print(f"All chunks stored in ChromaDB! ✅")
    return collection


def retrieve_relevant_chunks(question, collection, top_k=5):
    """Find most relevant chunks for a question"""
    
    question_embedding = get_embeddings([question])[0]
    
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k
    )
    
    relevant_chunks = results['documents'][0]
    print(f"Found {len(relevant_chunks)} relevant chunks")
    
    return relevant_chunks


def generate_answer(question, relevant_chunks, company_name):
    """Generate analyst style answer using Gemini"""
    
    time.sleep(3)
    
    context = "\n\n".join(relevant_chunks)
    
    prompt = f"""You are a professional equity research analyst. 
    
Based on the following excerpts from {company_name}'s 10-K annual report, answer the question in a clear, professional manner.

CONTEXT FROM 10-K FILING:
{context}

QUESTION: {question}

Provide a concise, data-driven answer like a financial analyst would. Include specific numbers and facts where available."""

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    
    return response.text


def ask_question(question, ticker="AAPL"):
    """Full RAG pipeline: question → retrieve → answer"""
    
    print(f"\n{'='*50}")
    print(f"Question: {question}")
    print('='*50)
    
    collection = chroma_client.get_collection(f"{ticker}_10k")
    relevant_chunks = retrieve_relevant_chunks(question, collection)
    answer = generate_answer(question, relevant_chunks, ticker)
    
    print(f"\nAnswer:\n{answer}")
    return answer


# ── Main ──────────────────────────────────────────
if __name__ == "__main__":

    # Chunks already stored - skip embedding, go straight to questions!
    ask_question("What are Apple's main revenue streams?", "AAPL")
    ask_question("What are the key risk factors for Apple?", "AAPL")
    ask_question("What was Apple's total revenue?", "AAPL")