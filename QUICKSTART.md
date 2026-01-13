# Quick Start: Enhanced VISTA Search

## 🚀 5-Minute Setup

### 1. Ensure Dependencies
```bash
# Check if Redis is running
redis-cli ping  # Should return: PONG

# If not, start Redis
redis-server --daemonize yes
```

### 2. Index Your Videos
```bash
cd /workspaces/VISTA
python src/indexer.py --video videos/
```

### 3. Run Your First Search
```bash
# Basic search
python src/search_enhanced.py "outdoor scene"

# With frame extraction
python src/search_enhanced.py "person" --extract-frames

# With visualization
python src/search_enhanced.py "person" --visualize
```

## 📋 Common Commands

### Infrastructure Inspection
```bash
# Find potholes
python src/search_enhanced.py "pothole on road" --extract-frames --output-dir potholes/

# Find cracks
python src/search_enhanced.py "crack in pavement" --extract-frames --output-dir cracks/

# Find damage
python src/search_enhanced.py "damaged road surface" --top-k 30 --extract-frames
```

### General Search
```bash
# Simple query
python src/search_enhanced.py "car"

# More specific
python src/search_enhanced.py "red car on highway" --top-k 15

# Weather conditions
python src/search_enhanced.py "rainy weather"
```

## 📂 Output Structure

```
search_results/
├── VID_20251024_162510_t5.04s_HIGH.jpg    # Extracted frame
├── VID_20251024_162522_t3.12s_MEDIUM.jpg  # Another frame
├── extraction_report.json                  # Metadata
└── visualization.png                       # Grid view (if --visualize)
```

## 🎯 Understanding Results

### Confidence Levels
- 🟢 **HIGH** (distance < 1.28): Very similar to query
- 🟡 **MEDIUM** (distance < 1.32): Moderately similar
- 🔴 **LOW** (distance ≥ 1.32): Less similar

### Sample Output
```
🔍 Searching for: 'pothole on road'
✓ Found matches in 2 video(s)

📹 VIDEO: videos/dashcam_route42.mp4
  🟢 Time:  12.34s | Distance: 1.2541 | Confidence: HIGH
  
  📊 SUMMARY
  Best scene : 11.84s - 12.84s
  Confidence : HIGH
```

## 🔧 Troubleshooting

### "FAISS index not found"
```bash
# Run the indexer first
python src/indexer.py --video videos/
```

### "Unable to connect to Redis"
```bash
# Start Redis
redis-server --daemonize yes
redis-cli ping
```

### "No results found"
- Try simpler/more general terms
- Check if videos are indexed
- Verify videos contain the queried content

## 📖 More Help

```bash
# See all options
python src/search_enhanced.py --help

# Read full documentation
cat ENHANCED_SEARCH_README.md
```

## 🎓 Tips for Best Results

1. **Be specific but not too narrow**: "red car" works better than "bright red sports car"
2. **Use visual descriptions**: "person walking" not "pedestrian motion"
3. **Adjust top-k**: Higher values find more matches but may include less relevant results
4. **Combine with extraction**: Visual inspection confirms match quality

---

**You're ready to search! Start with simple queries and experiment.** 🎉
