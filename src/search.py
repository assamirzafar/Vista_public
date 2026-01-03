import argparse
import logging
import torch
import clip
from faiss_utils import load_index, search_index
from redis_utils import connect_redis, get_metadata

def main():
    logging.basicConfig(level=logging.INFO)
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--query', type=str, required=True)
    parser.add_argument('--top_k', type=int, default=6)
    args = parser.parse_args()
    
    # Load everything
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    logging.info("Loading CLIP Model")
    clip_model, _ = clip.load('RN50', device, jit=False)
    
    logging.info("Loading FAISS index")
    faiss_index = load_index("faiss_index.bin")
    logging.info(f"FAISS has {faiss_index.ntotal} vectors")
    
    logging.info("Connecting to Redis")
    redis_client = connect_redis()
    
    # Encode query
    logging.info(f"Encoding query: '{args.query}'")
    query_tensor = clip.tokenize([args.query]).to(device)
    with torch.no_grad():
        query_features = clip_model.encode_text(query_tensor)
    query_features /= query_features.norm(dim=-1, keepdim=True)
    query_vector = query_features.cpu().numpy()[0]
    
    # Search FAISS
    logging.info(f"Searching for top {args.top_k} matches")
    distances, indices = search_index(faiss_index, query_vector, k=args.top_k * 10)
    
    # Get all video filenames from Redis
    sample_keys = redis_client.keys('*_patch_0')
    video_files = [key.decode('utf-8').replace('_patch_0', '') for key in sample_keys]
    
    logging.info(f"Found videos: {video_files}")
    
    # Get metadata
    results = []
    seen_times = set()
    
    for idx, dist in zip(indices[0], distances[0]):
        # Try each video file
        for video_file in video_files:
            key = f"{video_file}_patch_{int(idx)}"
            
            metadata = get_metadata(redis_client, key)
            
            if metadata:
                video_path = metadata[b'path'].decode('utf-8')
                timestamp = float(metadata[b't'].decode('utf-8'))
                
                # Convert L2 distance to similarity score
                score = max(0, 100 - dist)
                
                # Avoid duplicate timestamps
                if not any(abs(timestamp - t) < 0.1 for t in seen_times):
                    seen_times.add(timestamp)
                    results.append({
                        'score': score,
                        'timestamp': timestamp,
                        'video': video_path,
                        'distance': dist
                    })
                    break  # Found metadata, move to next index
        
        if len(results) >= args.top_k:
            break
    
    # Print results
    print(f"\n{'='*80}")
    print(f"Search Results for: '{args.query}'")
    print(f"{'='*80}\n")
    
    if results:
        for i, r in enumerate(results, 1):
            print(f"Match {i}:")
            print(f"  Score: {r['score']:.2f}")
            print(f"  Timestamp: {r['timestamp']:.2f}s")
            print(f"  Video: {r['video']}")
            print(f"  Distance: {r['distance']:.4f}\n")
    else:
        print("No matches found.\n")
    
    print(f"{'='*80}\n")

if __name__ == "__main__":
    main()