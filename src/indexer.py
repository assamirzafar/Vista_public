import os
import argparse
import logging
import faiss
import torch
from clip_index import ClipIndex
from redis_utils import connect_redis, store_metadata
from faiss_utils import add_vectors_to_faiss

def main(video_folder):
    # Set up logging
    logging.basicConfig(level=logging.INFO)

    # Connect to Redis
    redis_client = connect_redis()

    # Initialize the ClipIndex
    clip_indexer = ClipIndex()
    
    # Initialize FAISS index (will be set after first video)
    faiss_index = None

    # Process each video file in the specified folder
    for video_file in os.listdir(video_folder):
        if video_file.endswith(('.mp4', '.avi', '.mov')):  # Add more formats if needed
            video_path = os.path.join(video_folder, video_file)
            logging.info(f"Indexing video: {video_path}")

            # Index the video
            clip_indexer.indexVideo(video_path)

            # Check if features were extracted
            if (
                clip_indexer.index_features is not None and
                hasattr(clip_indexer.index_features, 'shape') and
                len(clip_indexer.index_features.shape) == 2 and
                clip_indexer.index_features.shape[0] > 0 and
                clip_indexer.index_features.shape[1] > 0
            ):
                # Initialize FAISS index on first valid video
                if faiss_index is None:
                    faiss_index = faiss.IndexFlatL2(clip_indexer.index_features.shape[1])
                    logging.info(f"Initialized FAISS index with dimension {clip_indexer.index_features.shape[1]}")
                
                # Add vectors to FAISS
                add_vectors_to_faiss(faiss_index, clip_indexer.index_features)
                
                # Store metadata in Redis
                for i, metadata in enumerate(clip_indexer.index_metadata):
                    key = f"{video_file}_patch_{i}"
                    store_metadata(redis_client, key, metadata)
                
                logging.info(f"Successfully indexed {video_file}: {clip_indexer.index_features.shape[0]} patches")
            else:
                logging.error(f"No valid features extracted for {video_file}. Skipping FAISS indexing.")
    
    # Save FAISS index if it was created
    if faiss_index is not None:
        from faiss_utils import save_index
        save_index(faiss_index, "faiss_index.bin")
        logging.info("FAISS index saved to faiss_index.bin")
    else:
        logging.warning("No videos were successfully indexed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Index videos for CLIP and store in FAISS and Redis.")
    parser.add_argument('--video', type=str, default='videos', help='Path to the video folder')
    args = parser.parse_args()

    main(args.video)