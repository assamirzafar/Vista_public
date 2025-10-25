# Video Indexer

## Overview
The Video Indexer project is designed to process video files by extracting frames, patchifying them, encoding the patches using the CLIP model, and storing the resulting vectors in a FAISS database. Additionally, metadata related to the video patches is stored in a Redis database. This project provides a streamlined pipeline for video analysis and retrieval.

## Project Structure
```
video-indexer
├── src
│   ├── indexer.py        # Main script for processing video files
│   ├── clip_index.py     # Contains the ClipIndex class for frame patching and encoding
│   ├── faiss_utils.py     # Functions for interacting with the FAISS database
│   ├── redis_utils.py     # Functions for connecting to Redis and storing metadata
│   └── utils.py          # Utility functions for video processing
├── requirements.txt       # Project dependencies
├── .gitignore             # Files and directories to ignore in version control
└── README.md              # Project documentation
```

## Installation
To set up the project, clone the repository and install the required dependencies:

```bash
git clone <repository-url>
cd video-indexer
pip install -r requirements.txt
```

## Usage
To run the video indexing pipeline, use the following command:

```bash
python src/indexer.py <path_to_video_file>
```

Replace `<path_to_video_file>` with the path to the video file you wish to process.

## Pipeline Architecture
1. **Frame Extraction**: The video is processed to extract frames at specified intervals.
2. **Patchifying**: Each frame is divided into smaller patches for detailed analysis.
3. **Encoding**: The patches are encoded into feature vectors using the CLIP model.
4. **Storage**: The encoded vectors are added to a FAISS database for efficient similarity searches.
5. **Metadata Storage**: Relevant metadata, such as timestamps and coordinates, is stored in a Redis database.

## Contributing
Contributions to the Video Indexer project are welcome. Please submit a pull request or open an issue for any enhancements or bug fixes.

## License
This project is licensed under the MIT License. See the LICENSE file for more details.