# Video Indexer with CLIP, FAISS, and Redis

## Overview
The Video Indexer project is a real-time video indexing pipeline that processes video streams by extracting frames, dividing them into smaller overlapping patches, and encoding them using OpenAI's CLIP model. The encoded vectors are stored in a FAISS database for high-speed similarity searches, while contextual metadata (camera ID, timestamps, frame coordinates) is stored in Redis. This dual-database approach enables efficient video search and retrieval: FAISS tells us **what** matches, while Redis tells us **where** and **when**.

## Features
- 🎥 **Video Processing**: Extract frames from video files with configurable frequency
- 🔲 **Patchify Strategy**: Break frames into smaller overlapping patches to detect small objects/events
- 🧠 **CLIP Encoding**: Encode patches into 640-dimensional feature vectors using CLIP (RN50x4 model)
- ⚡ **FAISS Integration**: Store and search vectors with lightning-fast similarity matching
- 💾 **Redis Metadata Storage**: Store contextual information (path, timestamps, coordinates)
- 📁 **Flexible Input**: Process single video files or entire folders
- 🔄 **Persistent Storage**: Save FAISS index to disk for later retrieval

## Project Structure
```
video-indexer/
├── src/
│   ├── indexer.py        # Main script for processing videos
│   ├── clip_index.py     # ClipIndex class for frame patching and CLIP encoding
│   ├── faiss_utils.py    # FAISS database operations (add, search, save, load)
│   ├── redis_utils.py    # Redis connection and metadata storage
│   └── utils.py          # Utility functions (video_duration, video_frames, patchify)
├── videos/               # Directory for input video files
├── requirements.txt      # Python dependencies
├── faiss_index.bin       # Saved FAISS index (generated after indexing)
└── README.md             # Project documentation
```

## Prerequisites
- Python 3.8+
- Redis server (running locally on port 6379)
- CUDA-compatible GPU (optional, for faster CLIP encoding)

## Installation

1. **Clone the repository:**
```bash
git clone https://github.com/assamirzafar/VISTA.git
cd VISTA/video-indexer
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Start Redis server:**
```bash
# On Linux/Mac
redis-server

# On Windows (with Redis installed)
redis-server.exe
```

## Usage

### Process a Single Video File
```bash
python3 src/indexer.py --video videos/my_video.mp4
```

### Process All Videos in a Folder
```bash
python3 src/indexer.py --video videos/
```

### Process Default Folder (videos/)
```bash
python3 src/indexer.py
```


## Pipeline Architecture

The project is divided into two main components:

### 1. Real-Time Indexing Pipeline
1. **Frame Extraction**: Extract frames from video files at specified intervals (default: 1 frame per second)
2. **Patchify**: Divide each frame into smaller overlapping patches (360x360 pixels with 50% overlap)
   - Default patch size: 360x360 pixels
   - Overlap: 180 pixels (50%)
   - Typical output: 5x9 grid = 45 patches per frame
3. **CLIP Encoding**: Encode each patch using CLIP (RN50x4) into 640-dimensional feature vectors
4. **FAISS Storage**: Add feature vectors to FAISS index for fast similarity search
5. **Redis Storage**: Store metadata for each patch:
   - Video file path
   - Timestamp
   - Patch coordinates within the frame
6. **Persistence**: Save FAISS index to `faiss_index.bin` for later retrieval

### 2. Dual-Database Approach
- **FAISS**: High-speed vector similarity search (tells us **what** matches)
- **Redis**: Contextual metadata storage (tells us **where** and **when**)

## Example Output
```
Connected to Redis
INFO:root:Loading CLIP Model
INFO:root:Processing single video file: videos/my_video.mp4
INFO:root:Video duration: 8.98 seconds
INFO:root:Patchify output shape: (5, 9, 360, 360, 3)
INFO:root:CLIP features shape: torch.Size([45, 640])
INFO:root:Final index_features shape: (360, 640)
INFO:root:Initialized FAISS index with dimension 640
Added 360 vectors to the FAISS index.
INFO:root:Successfully indexed my_video.mp4: 360 patches
INFO:root:FAISS index saved to faiss_index.bin
```

## Configuration

### Patch Size
Modify the patch size in `src/clip_index.py`:
```python
clip_indexer = ClipIndex(patch_size=360)  # Default: 360x360 pixels
```

### Frame Sampling Frequency
Modify the frequency parameter in `src/clip_index.py`:
```python
clip_indexer.indexVideo(video_path, freq=1.0)  # Extract 1 frame per second
```

### FAISS Index Type
Modify the index type in `src/faiss_utils.py`:
```python
faiss_index = faiss.IndexFlatL2(dim)  # L2 distance (Euclidean)
# Or use cosine similarity:
# faiss_index = faiss.IndexFlatIP(dim)  # Inner product
```

## Dependencies
Key dependencies (see `requirements.txt` for full list):
- `torch` - PyTorch for deep learning
- `clip` - OpenAI CLIP model
- `faiss-cpu` or `faiss-gpu` - Vector similarity search
- `redis` - Redis client for metadata storage
- `opencv-python` - Video processing
- `Pillow` - Image processing
- `tqdm` - Progress bars
- `numpy` - Numerical operations

## Troubleshooting

### Redis Connection Error
Ensure Redis server is running:
```bash
redis-cli ping
# Should return: PONG
```

### CUDA Out of Memory
Reduce batch size or use CPU:
```python
# In clip_index.py
self.device = 'cpu'  # Force CPU usage
```

### Video Format Not Supported
Add more video formats in `src/indexer.py`:
```python
if video_file.endswith(('.mp4', '.avi', '.mov', '.mkv', '.flv')):
```

## Future Enhancements
- [ ] RabbitMQ integration for message queuing
- [ ] Real-time video stream processing
- [ ] Web API for video search
- [ ] Multi-camera support
- [ ] Batch processing optimization
- [ ] Distributed processing with multiple workers

## Contributing
Contributions are welcome! Please feel free to submit a Pull Request.

## License
This project is licensed under the MIT License. See the LICENSE file for more details.

## Acknowledgments
- OpenAI for the CLIP model
- Facebook Research for FAISS
- Redis Labs for Redis

---
**Developed by AI Club**
