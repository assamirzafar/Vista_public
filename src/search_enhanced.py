"""
Enhanced VISTA Search Pipeline
Combines features from PR #1 and PR #2 with additional improvements
Contributors: PR #1 (architecture), PR #2 (functional implementation)
"""

import sys
import argparse
import torch
import clip
import cv2
import json
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass

from clip_index import ClipIndex
from faiss_utils import load_index, search_index
from redis_utils import connect_redis, get_metadata

# ============================================================================
# Configuration Constants
# ============================================================================

# Path to the FAISS index file
FAISS_INDEX_PATH = "faiss_index.bin"

# Default number of search results to retrieve from FAISS
DEFAULT_SEARCH_RESULTS = 20

# Time window (in seconds) around best match for scene summary
# Used to show a range like "5.0s - 6.0s" instead of just "5.5s"
SCENE_WINDOW_SECONDS = 0.5

# CLIP distance thresholds for confidence scoring
# Lower distance = higher similarity to query
# These values are tuned based on CLIP's L2 distance characteristics
CONFIDENCE_HIGH_THRESHOLD = 1.28    # Very similar to query
CONFIDENCE_MEDIUM_THRESHOLD = 1.32  # Moderately similar to query
# Anything above MEDIUM threshold is considered LOW confidence


# ============================================================================
# Data Classes
# ============================================================================

@dataclass
class SearchMatch:
    """Represents a single search match result."""
    video_path: str
    timestamp: float
    distance: float
    redis_key: str
    confidence: str


@dataclass
class SearchConfig:
    """Configuration for the search pipeline."""
    top_k: int = DEFAULT_SEARCH_RESULTS
    faiss_index_path: str = FAISS_INDEX_PATH
    extract_frames: bool = False
    visualize: bool = False
    output_dir: str = "search_results"


# ============================================================================
# Enhanced Search Pipeline
# ============================================================================

class EnhancedSearchPipeline:
    """
    Enhanced VISTA search pipeline for semantic video search.
    
    This pipeline enables natural language search over video content by:
    1. Encoding text queries using CLIP
    2. Finding similar visual content using FAISS similarity search
    3. Retrieving video metadata (path, timestamp) from Redis
    4. Optionally extracting and visualizing matching frames
    
    Key Features:
    - Text-to-video search using CLIP embeddings
    - Efficient similarity search with FAISS
    - Frame extraction for visual inspection
    - Matplotlib-based visualization
    - Confidence scoring for match quality
    
    Use Cases:
    - Infrastructure inspection (potholes, cracks, damage)
    - Content discovery in video archives
    - Automated video tagging and categorization
    """
    
    def __init__(self, config: Optional[SearchConfig] = None):
        """
        Initialize the search pipeline.
        
        Args:
            config: Optional configuration object. Uses defaults if not provided.
        """
        self.config = config or SearchConfig()
        
        # Load CLIP model
        print("Loading CLIP model...")
        self.clip_index = ClipIndex()
        self.clip_model = self.clip_index.clip_model
        self.device = self.clip_index.device
        
        # Load FAISS index with error handling
        print(f"Loading FAISS index from {self.config.faiss_index_path}...")
        try:
            self.faiss_index = load_index(self.config.faiss_index_path)
            print(f"FAISS index loaded successfully: {self.faiss_index.ntotal} vectors")
        except FileNotFoundError:
            print(f"\n❌ Error: FAISS index file not found at '{self.config.faiss_index_path}'")
            print("Please run the indexer first to create the FAISS index:")
            print("  python src/indexer.py --video videos/")
            raise
        except Exception as e:
            print(f"\n❌ Error: Failed to load FAISS index from '{self.config.faiss_index_path}'")
            print(f"Details: {e}")
            print("The index file may be corrupted. Try re-running the indexer.")
            raise
        
        # Connect to Redis with error handling
        print("Connecting to Redis...")
        try:
            self.redis_client = connect_redis()
            # Verify connection
            self.redis_client.ping()
            print("Redis connection established")
        except Exception as e:
            print("\n❌ Error: Unable to connect to Redis")
            print("Please ensure Redis is running:")
            print("  redis-server --daemonize yes")
            print(f"Details: {e}")
            raise
    
    def encode_text_query(self, query_text: str) -> torch.Tensor:
        """
        Encode text query into CLIP embedding vector.
        
        Args:
            query_text: Natural language description of desired content
            
        Returns:
            Normalized CLIP embedding vector (1024-dimensional for RN50)
        """
        with torch.no_grad():
            tokens = clip.tokenize([query_text]).to(self.device)
            text_features = self.clip_model.encode_text(tokens)
            text_features /= text_features.norm(dim=-1, keepdim=True)
        
        return text_features.cpu().numpy().astype("float32")[0]
    
    def search(self, query_text: str) -> Dict[str, List[SearchMatch]]:
        """
        Search videos based on text query.
        
        Args:
            query_text: Natural language description of desired content
                       Examples: "pothole on road", "car accident", "sunset"
            
        Returns:
            Dictionary mapping video paths to list of matches.
            Returns empty dict if no matches found.
        """
        print(f"\n🔍 Searching for: '{query_text}'")
        
        # Encode query
        query_vector = self.encode_text_query(query_text)
        
        # FAISS search
        distances, indices = search_index(
            self.faiss_index, 
            query_vector, 
            k=self.config.top_k
        )
        
        # Fetch metadata from Redis
        results_by_video = {}
        
        for faiss_id, dist in zip(indices[0], distances[0]):
            pattern = f"_patch_{faiss_id}"
            
            # Use scan_iter instead of keys() for better performance
            # This avoids blocking Redis when dealing with large datasets
            matching_keys = []
            for key in self.redis_client.scan_iter(match=f"*{pattern}"):
                matching_keys.append(key.decode() if isinstance(key, bytes) else key)
            
            for key in matching_keys:
                metadata = get_metadata(self.redis_client, key)
                if not metadata:
                    continue
                
                # Decode metadata
                metadata = {
                    k.decode() if isinstance(k, bytes) else k: 
                    v.decode() if isinstance(v, bytes) else v 
                    for k, v in metadata.items()
                }
                
                video_path = metadata.get("path")
                if video_path is None:
                    continue
                
                timestamp = float(metadata.get("t", 0))
                confidence = self._calculate_confidence(float(dist))
                
                match = SearchMatch(
                    video_path=video_path,
                    timestamp=timestamp,
                    distance=float(dist),
                    redis_key=key,
                    confidence=confidence
                )
                
                if video_path not in results_by_video:
                    results_by_video[video_path] = []
                
                results_by_video[video_path].append(match)
        
        # Handle no results case
        if not results_by_video:
            print("\n⚠️  No results found for this query.")
            print("💡 Tips:")
            print("  - Try different search terms")
            print("  - Check if videos are indexed (run indexer.py)")
            print("  - Try more general descriptions")
            return {}
        
        print(f"✓ Found matches in {len(results_by_video)} video(s)")
        return results_by_video
    
    def _calculate_confidence(self, distance: float) -> str:
        """
        Calculate confidence level from CLIP distance.
        
        CLIP uses L2 distance in the normalized embedding space.
        Lower distance means higher similarity to the query.
        
        Args:
            distance: L2 distance from FAISS
            
        Returns:
            Confidence level: "HIGH", "MEDIUM", or "LOW"
        """
        if distance < CONFIDENCE_HIGH_THRESHOLD:
            return "HIGH"
        elif distance < CONFIDENCE_MEDIUM_THRESHOLD:
            return "MEDIUM"
        else:
            return "LOW"
    
    def print_results(self, results_by_video: Dict[str, List[SearchMatch]]):
        """
        Print search results in formatted, human-readable output.
        
        Args:
            results_by_video: Search results grouped by video
        """
        if not results_by_video:
            return
        
        print("\n" + "="*80)
        print("SEARCH RESULTS")
        print("="*80 + "\n")
        
        for video, matches in results_by_video.items():
            print(f"📹 VIDEO: {video}")
            print("-" * (10 + len(video)))
            
            # Sort matches by time
            matches.sort(key=lambda x: x.timestamp)
            
            for m in matches:
                confidence_emoji = {
                    "HIGH": "🟢",
                    "MEDIUM": "🟡", 
                    "LOW": "🔴"
                }[m.confidence]
                
                print(
                    f"  {confidence_emoji} Time: {m.timestamp:6.2f}s | "
                    f"Distance: {m.distance:.4f} | "
                    f"Confidence: {m.confidence:6s} | "
                    f"Key: {m.redis_key}"
                )
            
            # Print summary of best match
            best_match = min(matches, key=lambda x: x.distance)
            start_time = max(0.0, best_match.timestamp - SCENE_WINDOW_SECONDS)
            end_time = best_match.timestamp + SCENE_WINDOW_SECONDS
            
            print("\n  📊 SUMMARY")
            print("  " + "-"*40)
            print(f"  Best scene : {start_time:.2f}s - {end_time:.2f}s")
            print(f"  Distance   : {best_match.distance:.4f}")
            print(f"  Confidence : {best_match.confidence}")
            print("\n")
        
        print("="*80 + "\n")
    
    def extract_frames(
        self, 
        results_by_video: Dict[str, List[SearchMatch]], 
        max_per_video: int = 5
    ) -> List[Dict]:
        """
        Extract frames at match timestamps and save as images.
        
        This is useful for visual inspection, reporting, and documentation.
        
        Args:
            results_by_video: Search results grouped by video
            max_per_video: Maximum number of frames to extract per video
            
        Returns:
            List of extraction metadata dictionaries
        """
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(exist_ok=True)
        
        print(f"\n📸 Extracting frames to: {output_dir}")
        
        all_extractions = []
        
        for video_path, matches in results_by_video.items():
            print(f"\n  Processing: {video_path}")
            
            # Select best matches
            best_matches = sorted(matches, key=lambda x: x.distance)[:max_per_video]
            
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                print(f"    ⚠️  Could not open video: {video_path}")
                continue
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            video_name = Path(video_path).stem
            
            for match in best_matches:
                frame_number = int(match.timestamp * fps)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                ret, frame = cap.read()
                
                if ret:
                    # Generate descriptive filename
                    frame_filename = (
                        f"{video_name}_t{match.timestamp:.2f}s_"
                        f"{match.confidence}.jpg"
                    )
                    frame_path = output_dir / frame_filename
                    cv2.imwrite(str(frame_path), frame)
                    
                    all_extractions.append({
                        'video': video_path,
                        'timestamp': match.timestamp,
                        'confidence': match.confidence,
                        'distance': match.distance,
                        'frame_path': str(frame_path)
                    })
                    
                    print(f"    ✓ {frame_filename}")
                else:
                    print(f"    ⚠️  Could not extract frame at {match.timestamp:.2f}s")
            
            cap.release()
        
        # Save extraction report as JSON
        report_path = output_dir / "extraction_report.json"
        with open(report_path, 'w') as f:
            json.dump(all_extractions, f, indent=2)
        
        print(f"\n✅ Extracted {len(all_extractions)} frames")
        print(f"📄 Report saved: {report_path}")
        
        return all_extractions
    
    def visualize_results(
        self, 
        results_by_video: Dict[str, List[SearchMatch]], 
        max_per_video: int = 4
    ):
        """
        Visualize search results using matplotlib grid layout.
        
        Creates a visualization showing the best matching frames from each video,
        organized in a grid with confidence indicators.
        
        Args:
            results_by_video: Search results grouped by video
            max_per_video: Maximum number of frames to show per video
        """
        if not results_by_video:
            print("No results to visualize")
            return
        
        print("\n🎨 Creating visualization...")
        
        num_videos = len(results_by_video)
        fig, axes = plt.subplots(
            num_videos, max_per_video, 
            figsize=(16, 4 * num_videos), 
            squeeze=False
        )
        
        for row_idx, (video_path, matches) in enumerate(results_by_video.items()):
            video_name = Path(video_path).stem
            best_matches = sorted(matches, key=lambda x: x.distance)[:max_per_video]
            
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS) if cap.isOpened() else 30
            
            for col_idx in range(max_per_video):
                ax = axes[row_idx, col_idx]
                
                if col_idx < len(best_matches):
                    match = best_matches[col_idx]
                    
                    if cap.isOpened():
                        frame_number = int(match.timestamp * fps)
                        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                        ret, frame = cap.read()
                        
                        if ret:
                            # Convert BGR to RGB for matplotlib
                            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            ax.imshow(frame_rgb)
                            
                            # Color-code by confidence
                            color_map = {
                                'HIGH': 'green', 
                                'MEDIUM': 'orange', 
                                'LOW': 'red'
                            }
                            title_color = color_map[match.confidence]
                            
                            ax.set_title(
                                f"{video_name}\n"
                                f"t={match.timestamp:.1f}s ({match.confidence})\n"
                                f"dist={match.distance:.3f}",
                                color=title_color, 
                                fontsize=9,
                                fontweight='bold'
                            )
                        else:
                            ax.text(0.5, 0.5, 'Frame\nError', 
                                   ha='center', va='center', fontsize=12)
                    else:
                        ax.text(0.5, 0.5, 'Video\nError', 
                               ha='center', va='center', fontsize=12)
                else:
                    # Empty cell
                    pass
                
                ax.set_xticks([])
                ax.set_yticks([])
                ax.spines['top'].set_visible(True)
                ax.spines['right'].set_visible(True)
                ax.spines['bottom'].set_visible(True)
                ax.spines['left'].set_visible(True)
            
            if cap.isOpened():
                cap.release()
        
        plt.tight_layout()
        
        # Save visualization
        output_path = Path(self.config.output_dir)
        output_path.mkdir(exist_ok=True)
        viz_file = output_path / "visualization.png"
        
        plt.savefig(viz_file, dpi=150, bbox_inches='tight')
        print(f"✅ Visualization saved: {viz_file}")
        
        # Try to display (will work in interactive environments)
        try:
            plt.show()
        except:
            print("   (Display not available in this environment)")


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main entry point for enhanced search CLI."""
    parser = argparse.ArgumentParser(
        description='Enhanced VISTA Search - Semantic video search using CLIP',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic search
  python src/search_enhanced.py "pothole on road"
  
  # Search with frame extraction
  python src/search_enhanced.py "car accident" --extract-frames
  
  # Search with visualization
  python src/search_enhanced.py "damaged pavement" --visualize
  
  # Full pipeline with custom parameters
  python src/search_enhanced.py "road crack" --top-k 30 --extract-frames --visualize --output-dir results/

Use Cases:
  - Infrastructure inspection (potholes, cracks, damage)
  - Dashcam footage analysis
  - Content discovery in video archives
  - Automated video categorization
        """
    )
    
    parser.add_argument(
        'query',
        type=str,
        help='Text description of what to find in videos'
    )
    
    parser.add_argument(
        '--top-k',
        type=int,
        default=DEFAULT_SEARCH_RESULTS,
        help=f'Number of results to retrieve (default: {DEFAULT_SEARCH_RESULTS})'
    )
    
    parser.add_argument(
        '--extract-frames',
        action='store_true',
        help='Extract frames at match timestamps'
    )
    
    parser.add_argument(
        '--visualize',
        action='store_true',
        help='Show matplotlib visualization of results'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='search_results',
        help='Output directory for extracted frames and reports (default: search_results)'
    )
    
    parser.add_argument(
        '--faiss-index',
        type=str,
        default=FAISS_INDEX_PATH,
        help=f'Path to FAISS index file (default: {FAISS_INDEX_PATH})'
    )
    
    args = parser.parse_args()
    
    # Build configuration
    config = SearchConfig(
        top_k=args.top_k,
        faiss_index_path=args.faiss_index,
        extract_frames=args.extract_frames,
        visualize=args.visualize,
        output_dir=args.output_dir
    )
    
    try:
        # Initialize pipeline
        pipeline = EnhancedSearchPipeline(config)
        
        # Run search
        results = pipeline.search(args.query)
        
        if results:
            # Print results
            pipeline.print_results(results)
            
            # Extract frames if requested
            if config.extract_frames:
                pipeline.extract_frames(results)
            
            # Visualize if requested
            if config.visualize:
                pipeline.visualize_results(results)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Search interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
