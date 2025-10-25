import logging
import cv2


def extract_video_frames(video_path):
    # Function to extract frames from a video file
    pass

def video_duration(video_path):
    """
    Function to calculate the duration of a video file in seconds.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logging.error(f"Could not open video: {video_path}")
        return None
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    
    if fps > 0:
        duration = frame_count / fps
        logging.info(f"Video duration: {duration} seconds")
        return duration
    else:
        logging.error(f"Invalid FPS for video: {video_path}")
        return None

def list_video_files(video_directory):
    # Function to list all video files in the specified directory
    pass

def video_frames(video_path):
    """
    Generator function to yield frames and timestamps from a video file.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_num = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        timestamp = frame_num / fps if fps else 0.0
        yield frame, timestamp
        frame_num += 1
    cap.release()

def patchify(frame, patch_shape, patch_step):
    """
    Function to divide a frame into smaller patches using a sliding window approach.
    
    Args:
        frame: Input image/frame (H, W, C)
        patch_shape: Shape of each patch (patch_h, patch_w, channels)
        patch_step: Step size for sliding window
    
    Returns:
        numpy array of patches with shape (rows, cols, patch_h, patch_w, channels)
    """
    import numpy as np
    
    h, w, c = frame.shape
    patch_h, patch_w, _ = patch_shape
    
    patches_list = []
    rows_list = []
    
    y = 0
    while y + patch_h <= h:
        row_patches = []
        x = 0
        while x + patch_w <= w:
            patch = frame[y:y+patch_h, x:x+patch_w, :]
            row_patches.append(patch)
            x += patch_step
        if row_patches:
            rows_list.append(row_patches)
        y += patch_step
    
    if not rows_list:
        logging.warning("No patches extracted from frame")
        return np.array([])
    
    # Convert to numpy array with shape (rows, cols, patch_h, patch_w, channels)
    max_cols = max(len(row) for row in rows_list)
    patches = np.zeros((len(rows_list), max_cols, patch_h, patch_w, c), dtype=np.uint8)
    
    for i, row in enumerate(rows_list):
        for j, patch in enumerate(row):
            patches[i, j] = patch
    
    return patches