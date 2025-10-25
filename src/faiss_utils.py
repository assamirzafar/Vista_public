import faiss
import numpy as np

def create_index(dim):
    index = faiss.IndexFlatL2(dim)  # Create a flat (non-compressed) index
    return index

def add_vectors(index, vectors):
    index.add(np.array(vectors, dtype=np.float32))  # Add vectors to the index

def add_vectors_to_faiss(index, vectors):
    """
    Wrapper function to add vectors to the FAISS index.
    """
    add_vectors(index, vectors)
    print(f"Added {len(vectors)} vectors to the FAISS index.")

def search_index(index, query_vector, k=5):
    distances, indices = index.search(np.array([query_vector], dtype=np.float32), k)  # Search for the k nearest neighbors
    return distances, indices

def save_index(index, filename):
    faiss.write_index(index, filename)  # Save the index to a file

def load_index(filename):
    return faiss.read_index(filename)  # Load the index from a file