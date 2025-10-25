import torch
import logging
import math
from tqdm import tqdm
from PIL import Image
import clip
from utils import video_duration, video_frames, patchify
import numpy as np
class ClipIndex:
    def __init__(self, patch_size=720//2):
        self.patch_size = patch_size
        self.patch_shape = (self.patch_size, self.patch_size, 3)
        self.patch_step = self.patch_size // 2
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        logging.info("Loading CLIP Model")
        self.clip_model, self.clip_prep = clip.load('RN50x4', self.device, jit=False)
        self.index_features = np.array([])  # Initialize as an empty numpy array
        self.index_metadata = []

    def indexVideo(self, path, freq=1.0):
        logging.info(f"Processing video: {path}")
        duration = video_duration(path)
        if duration is None or duration <= 0:
            logging.error(f"Could not determine duration for video: {path}")
            return
        logging.info('Indexing: {}'.format(path))
        last_index = 0
        self.index_features = None
        self.index_metadata = []
        with tqdm(total=math.ceil(duration)) as progress_bar:
            for frame, timestamp in video_frames(path):
                if frame is None:
                    logging.warning(f"No frame extracted at timestamp {timestamp}.")
                    continue
                logging.info(f"Extracted frame at timestamp {timestamp}.")
                if timestamp - last_index > freq:
                    progress_bar.update(math.floor(timestamp) - progress_bar.n)
                    last_index = timestamp
                    frame_features = []
                    frame_metadata = []
                    patches = patchify(frame, self.patch_shape, self.patch_step)
                    logging.info(f"Patchify output shape: {getattr(patches, 'shape', None)}")
                    try:
                        patches = patches.squeeze()
                        shape = patches.shape
                        patches = patches.reshape(shape[0] * shape[1], *self.patch_shape)
                    except Exception as e:
                        logging.error(f"Patchify error: {e}")
                        continue
                    pils = []
                    for p in patches:
                        frame_metadata.append({'path': path, 't': timestamp})
                        try:
                            pils.append(self.clip_prep(Image.fromarray(p)))
                        except Exception as e:
                            logging.error(f"Image.fromarray error: {e}")
                    if not pils:
                        logging.warning("No valid patches for CLIP encoding.")
                        continue
                    tensor = torch.stack(pils, dim=0)
                    uploaded = tensor.to(self.device)
                    with torch.no_grad():
                        frame_features = self.clip_model.encode_image(uploaded)
                    logging.info(f"CLIP features shape: {frame_features.shape}")
                    assert(frame_features.shape[0] == len(frame_metadata))
                    frame_features /= frame_features.norm(dim=-1, keepdim=True)
                    if self.index_features is not None:
                        self.index_features = torch.cat((self.index_features, frame_features), dim=0)
                    else:
                        self.index_features = frame_features
                    self.index_metadata.extend(frame_metadata)
            progress_bar.update(progress_bar.total - progress_bar.n)
        # Convert to numpy array if not None
        if self.index_features is not None:
            self.index_features = self.index_features.cpu().numpy()
            logging.info(f"Final index_features shape: {self.index_features.shape}")
        else:
            logging.warning("No features extracted for this video.")

    def search(self, query, n=6, threshold=35):
        query_tensor = torch.cat([clip.tokenize(query)]).to(self.device)
        with torch.no_grad():
            query_features = self.clip_model.encode_text(query_tensor)
        query_features /= query_features.norm(dim=-1, keepdim=True)
        similarity = (100.0 * query_features @ self.index_features.T)
        values, indices = similarity[0].topk(min(n * 10, len(self.index_metadata)))
        result = []
        time = 0
        for i, d in enumerate(zip(values, indices)):
            meta = self.index_metadata[d[1]]
            if len(result) < n and d[0] > threshold and abs(meta['t'] - time) > 0.1:
                time = meta['t']
                result.append({'score': float(d[0]), 'path': meta['path'], 't': meta['t']})
        return result