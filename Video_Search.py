# !pip install --upgrade git+https://github.com/openai/CLIP.git
# !pip install patchify
# !pip install gdown
# !gdown -O neighborhood720p.mp4 https://drive.google.com/uc?id=14zT7FX65rU3nt190qfninBHDMKai0A7y


import math
import logging
import numpy as np
from matplotlib import pyplot as plt
import cv2
from PIL import Image
from patchify import patchify
import torch
import clip
from tqdm.notebook import tqdm as tqdm

logging.basicConfig(format='%(message)s',level=logging.INFO)


# url = 'https://drive.google.com/uc?id=14zT7FX65rU3nt190qfninBHDMKai0A7y'
# from IPython.display import HTML
# HTML(f"""<video src={url} autoplay loop width=600 controls/>""")


# generator yielding a video frame and a frame timestamp (seconds) each time
def video_frames(path):
  video = cv2.VideoCapture(path)
  fps = video.get(cv2.CAP_PROP_FPS)
  ret, frame = video.read()
  count = 0
  while ret:
    count = count + 1
    frame = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    yield frame,count/fps
    ret, frame = video.read()

# returns a single video frame at the specified timestamp (seconds)
def video_frame(path,timestamp=0):
  video = cv2.VideoCapture(path)
  fps = video.get(cv2.CAP_PROP_FPS)
  video.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000)
  ret,frame = video.read()
  frame = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
  return frame if ret else None

# returns duration of the specified video
def video_duration(path):
  video = cv2.VideoCapture(path)
  fps = video.get(cv2.CAP_PROP_FPS)
  frame_count = video.get(cv2.CAP_PROP_FRAME_COUNT)
  return frame_count/fps



class ClipIndex:
  def __init__(self,patch_size=720//2):
    self.patch_size = patch_size
    self.patch_shape = (self.patch_size,self.patch_size,3)
    self.patch_step = self.patch_size//2
    self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
    logging.info("Loading CLIP Model")
    self.clip_model,self.clip_prep = clip.load('RN50x4',self.device,jit=False)
    # This will be our video
    # index_feature will be a tensor that contains all of the CLIP features encoded for our video
    self.index_features = None
    # contains the metadata for every image feature held in index_features
    self.index_metadata = []

  def indexVideo(self,path,freq=1.0):
    last_index = 0
    duration = video_duration(path)
    logging.info('Indexing: {}'.format(path))
    with tqdm(total=math.ceil(duration)) as progress_bar:
      for frame,timestamp in video_frames(path):
        if timestamp - last_index > freq:
          progress_bar.update(math.floor(timestamp)-progress_bar.n)
          last_index = timestamp
          frame_features = []
          frame_metadata = []
          # chop frame up into patches
          patches = patchify(frame,self.patch_shape,self.patch_step).squeeze()
          # patches is a 2d array of images patches lets unravel into a 1d array of patches
          shape = patches.shape
          patches = patches.reshape(shape[0]*shape[1],*self.patch_shape)
          # clip wants PIL image objects
          pils = []
          for p in patches:
            frame_metadata.append({'path':path,'t':timestamp})
            pils.append(self.clip_prep(Image.fromarray(p)))
          # put all of the images patches into a single tensor
          tensor = torch.stack(pils,dim=0)
          uploaded = tensor.to(self.device)
          # ask CLIP to encode the image features for our patches into a feature vector
          with torch.no_grad():
            frame_features = self.clip_model.encode_image(uploaded)
          assert(frame_features.shape[0] == len(frame_metadata))
          # normalize the image feature vectors so that they all have a length of 1
          frame_features /= frame_features.norm(dim=-1,keepdim=True)
          if self.index_features is not None:
            self.index_features = torch.cat((self.index_features,frame_features),dim=0)
          else:
            self.index_features = frame_features
          self.index_metadata.extend(frame_metadata)
      progress_bar.update(progress_bar.total-progress_bar.n)

  def search(self,query,n=6,threshold=35):
    # ask CLIP to encode our query into a feature vector
    query_tensor = torch.cat([clip.tokenize(query)]).to(self.device)
    with torch.no_grad():
      query_features = self.clip_model.encode_text(query_tensor)
    # normalize the query feature vector so that it has a length of 1
    query_features /= query_features.norm(dim=-1,keepdim=True)
    # do the actual search here by calculating the distances between the query vector
    # and all of the image features from our video with a single dot product
    similarity = (100.0 * query_features @ self.index_features.T)
    # lets pull out the best matches
    values,indices = similarity[0].topk(min(n*10,len(self.index_metadata)))
    # build and return the result set
    result = []
    time=0
    for i,d in enumerate(zip(values,indices)):
      # i: count; d[0]: score; d[1]: index
      meta = self.index_metadata[d[1]]
      if len(result) < n and d[0] > threshold and abs(meta['t']-time) > 0.1:
        time = meta['t']
        result.append({'score':float(d[0]),'path':meta['path'],'t':meta['t']})
    return result
  

def show_results(matches):
  if len(matches) > 0:
    rows = int(math.ceil(len(matches)/2))
    fig,ax = plt.subplots(rows,2,figsize=(20,rows*6))
    a = ax.ravel()
    for i,m in enumerate(matches):
      frame = video_frame(m['path'],timestamp=m['t'])
      a[i].imshow(frame)
      a[i].set_title('time:{} score:{}'.format(round(m['t'],1),round(m['score'],2)))
    for ax in fig.axes:
        ax.axis("off")
    plt.tight_layout()
    plt.show()
  else:
    print('No matches found')

index = ClipIndex()
index.indexVideo('neighborhood720p.mp4')

query = input('Enter Query: ')
n = int(input('How many Images (At Max) You Want: '))
output = index.search(query, n)
image_results = show_results(output)
flag = input('Do You Want to Proceed? [Y/N]')

while True:
    if flag.lower() == 'n':
        break
    else:
        query = input('Enter Query: ')
        n = int(input('How many Images (At Max) You Want: '))
        output = index.search(query, n)
        image_results = show_results(output)
        flag = input('Do You Want to Proceed? [Y/N]')

