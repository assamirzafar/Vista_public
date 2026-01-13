# Enhanced VISTA Search Pipeline

A professional, production-ready search pipeline that combines semantic video search with frame extraction and visualization capabilities.

## Overview

This enhanced search pipeline enables natural language search over video content, making it perfect for infrastructure inspection, dashcam analysis, and content discovery tasks. It combines the best features from multiple implementations with significant improvements in error handling, performance, and usability.

## Key Features

- **Semantic Search**: Use natural language queries to find specific content in videos
- **CLIP-Powered**: Leverages OpenAI's CLIP for understanding visual semantics
- **Efficient Retrieval**: FAISS-based similarity search for fast results
- **Frame Extraction**: Automatically extract matching frames for inspection
- **Visualization**: Display results in organized matplotlib grids
- **Confidence Scoring**: Know how well matches align with your query
- **Error Handling**: Robust error handling with helpful messages
- **Configurable**: Fully configurable through command-line arguments

## Installation

All dependencies should already be installed. If not:

```bash
pip install torch git+https://github.com/openai/CLIP.git faiss-cpu redis numpy Pillow opencv-python tqdm matplotlib
```

Ensure Redis is running:

```bash
redis-server --daemonize yes
redis-cli ping  # Should return: PONG
```

## Quick Start

### 1. Index Your Videos

First, index your video files:

```bash
python src/indexer.py --video videos/
```

### 2. Search Videos

Basic search:

```bash
python src/search_enhanced.py "pothole on road"
```

Search with frame extraction:

```bash
python src/search_enhanced.py "car accident" --extract-frames
```

Search with visualization:

```bash
python src/search_enhanced.py "damaged pavement" --visualize
```

Full pipeline:

```bash
python src/search_enhanced.py "road crack" --top-k 30 --extract-frames --visualize --output-dir results/
```

## Command-Line Options

```
positional arguments:
  query                 Text description of what to find in videos

optional arguments:
  --top-k N            Number of results to retrieve (default: 20)
  --extract-frames     Extract frames at match timestamps
  --visualize          Show matplotlib visualization of results
  --output-dir DIR     Output directory for frames and reports (default: search_results)
  --faiss-index PATH   Path to FAISS index file (default: faiss_index.bin)
```

## Use Cases

### Infrastructure Inspection

Perfect for identifying road damage from dashcam footage:

```bash
# Find potholes
python src/search_enhanced.py "pothole on road" --extract-frames

# Find cracks
python src/search_enhanced.py "crack in pavement" --visualize

# Find damaged surfaces
python src/search_enhanced.py "damaged road surface" --top-k 30 --extract-frames
```

### Dashcam Analysis

Analyze driving footage:

```bash
# Find specific objects
python src/search_enhanced.py "pedestrian crossing street"

# Find weather conditions
python src/search_enhanced.py "rain on windshield"

# Find traffic situations
python src/search_enhanced.py "traffic jam cars stopped"
```

### Content Discovery

Search video archives:

```bash
# Find outdoor scenes
python src/search_enhanced.py "outdoor landscape trees"

# Find specific times of day
python src/search_enhanced.py "sunset sky orange"

# Find activities
python src/search_enhanced.py "person walking dog"
```

## Output

### Console Output

The search displays results grouped by video with confidence indicators:

```
🔍 Searching for: 'pothole on road'
✓ Found matches in 2 video(s)

================================================================================
SEARCH RESULTS
================================================================================

📹 VIDEO: videos/dashcam_route42.mp4
----------------------------------------
  🟢 Time:  12.34s | Distance: 1.2541 | Confidence: HIGH   | Key: dashcam_route42.mp4_patch_123
  🟡 Time:  45.67s | Distance: 1.2987 | Confidence: MEDIUM | Key: dashcam_route42.mp4_patch_456

  📊 SUMMARY
  ----------------------------------------
  Best scene : 11.84s - 12.84s
  Distance   : 1.2541
  Confidence : HIGH
```

### Extracted Frames

When using `--extract-frames`, images are saved with descriptive names:

```
search_results/
├── dashcam_route42_t12.34s_HIGH.jpg
├── dashcam_route42_t45.67s_MEDIUM.jpg
└── extraction_report.json
```

### Extraction Report

JSON report with complete metadata:

```json
[
  {
    "video": "videos/dashcam_route42.mp4",
    "timestamp": 12.34,
    "confidence": "HIGH",
    "distance": 1.2541,
    "frame_path": "search_results/dashcam_route42_t12.34s_HIGH.jpg"
  }
]
```

### Visualization

When using `--visualize`, creates a matplotlib grid showing matching frames with color-coded confidence levels:

- 🟢 Green border: HIGH confidence (distance < 1.28)
- 🟡 Orange border: MEDIUM confidence (distance < 1.32)
- 🔴 Red border: LOW confidence (distance ≥ 1.32)

## How It Works

1. **Query Encoding**: Your text query is encoded into a 1024-dimensional vector using CLIP
2. **Similarity Search**: FAISS finds the most similar image patches in the indexed videos
3. **Metadata Retrieval**: Redis provides video paths and timestamps for matches
4. **Confidence Scoring**: Matches are scored based on CLIP distance
5. **Frame Extraction**: (Optional) Extract the actual video frames
6. **Visualization**: (Optional) Display frames in an organized grid

## Architecture

```
Text Query → CLIP Encoder → Query Vector
                                ↓
                         FAISS Index
                                ↓
                    Similarity Search (top-k)
                                ↓
                    Redis Metadata Lookup
                                ↓
                    Results (video + timestamp)
                                ↓
        ┌───────────────────────┴───────────────────┐
        ↓                                           ↓
   Frame Extraction                          Visualization
   (save as images)                        (matplotlib grid)
```

## Performance Tips

- **Adjust `--top-k`**: Higher values find more matches but take longer
- **Use `--extract-frames`** only when needed (I/O intensive)
- **Redis Performance**: Uses `scan_iter` for efficient key lookup
- **FAISS Performance**: L2 distance is fast even with large indices

## Troubleshooting

### FAISS Index Not Found

```bash
❌ Error: FAISS index file not found at 'faiss_index.bin'
```

**Solution**: Run the indexer first:
```bash
python src/indexer.py --video videos/
```

### Redis Connection Failed

```bash
❌ Error: Unable to connect to Redis
```

**Solution**: Start Redis:
```bash
redis-server --daemonize yes
```

### No Results Found

```bash
⚠️  No results found for this query.
```

**Solutions**:
- Try different/simpler search terms
- Check if videos are indexed
- Use more general descriptions

## Configuration

All magic numbers are extracted to named constants at the top of `search_enhanced.py`:

```python
FAISS_INDEX_PATH = "faiss_index.bin"
DEFAULT_SEARCH_RESULTS = 20
SCENE_WINDOW_SECONDS = 0.5
CONFIDENCE_HIGH_THRESHOLD = 1.28
CONFIDENCE_MEDIUM_THRESHOLD = 1.32
```

Adjust these values to tune the search behavior for your specific use case.

## Credits

This enhanced implementation combines contributions from:
- **PR #1**: Class-based architecture and code organization
- **PR #2**: Functional CLIP + FAISS + Redis integration
- **Additional improvements**: Error handling, configurability, visualization, and frame extraction

## License

Same as the main VISTA project.
