"""Local STFT attenuation for manually identified impact sounds; not source separation."""
from pathlib import Path
import argparse,json
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter
from scipy.io import wavfile

def envelope(t,points):
 a,b,c,d=map(float,points)
 if not (0<=a<b<=c<d):raise ValueError('Envelope must satisfy 0 <= start < attack_end <= release_start < end')
 e=np.zeros_like(t);q=(t>=a)&(t<b);e[q]=.5-.5*np.cos(np.pi*(t[q]-a)/(b-a));e[(t>=b)&(t<=c)]=1
 q=(t>c)&(t<d);e[q]=.5+.5*np.cos(np.pi*(t[q]-c)/(d-c));return e

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',default=str(Path(__file__).with_name('example.json')));p.add_argument('--out',default=None);p.add_argument('--strength',type=float,default=None);args=p.parse_args()
 cp=Path(args.config).resolve();cfg=json.loads(cp.read_text(encoding='utf-8-sig'))
 src=(cp.parent/cfg['input']).resolve();out=Path(args.out).resolve() if args.out else cp.parent/'outputs'/'repaired.wav'
 if out==src or out.exists():raise ValueError('Output already exists or would overwrite input. Choose a new --out path.')
 fs,pcm=wavfile.read(src)
 if pcm.ndim not in [1,2] or (pcm.ndim==2 and pcm.shape[1]>2):raise ValueError('Use mono or stereo WAV.')
 mono=pcm.ndim==1
 if pcm.dtype==np.int16:x=pcm.astype(float)/32768
 elif pcm.dtype==np.int32:x=pcm.astype(float)/2147483648
 elif pcm.dtype==np.uint8:x=(pcm.astype(float)-128)/128
 elif np.issubdtype(pcm.dtype,np.floating):x=pcm.astype(float)
 else:raise ValueError('Unsupported WAV format. Export a PCM WAV first.')
 if mono:x=x[:,None]
 if not np.isfinite(x).all() or np.max(np.abs(x))>1:raise ValueError('Nonfinite or out-of-range input.')
 n=int(cfg.get('window_points',2048));hop=int(cfg.get('hop_points',256))
 if not (0<hop<n<=len(x)):raise ValueError('Invalid window or hop size.')
 duration=len(x)/fs;strength=cfg.get('strength',1) if args.strength is None else args.strength
 if not (0<=strength<=1):raise ValueError('Strength must be between 0 and 1 (blend amount, not noise reduction percentage).')
 if not signal.check_NOLA(signal.get_window('hann',n),n,n-hop):raise ValueError('Window/hop fails overlap reconstruction constraint.')
 f,t,z=signal.stft(x.T,fs=fs,window='hann',nperseg=n,noverlap=n-hop)
 a=np.sqrt(np.mean(abs(z)**2,axis=0));mask=np.ones_like(a)
 for event in cfg['events']:
  for key in ['envelope','low_envelope']:
   if not 0<=event[key][0]<event[key][-1]<=duration:raise ValueError('Event interval lies outside the recording.')
  refsel=np.zeros_like(t,dtype=bool)
  for start,end in event['reference_intervals']:
   if not (0<=start<end<=duration):raise ValueError('Reference interval outside recording.')
   refsel|=(t>=start)&(t<=end)
  if refsel.sum()<3:raise ValueError('Reference intervals contain too few STFT frames.')
  ref=np.median(a[:,refsel],axis=1)
  ratio=np.clip(.85*ref[:,None]/(a+1e-9),.08,1)
  ratio=gaussian_filter(ratio,(1.2,.8))
  m=1-envelope(t,event['envelope'])[None,:]*(1-ratio)
  cutoff=float(event.get('low_cutoff_hz',700));depth=float(event.get('low_attenuation_db',12))
  if not (0<cutoff<fs/2 and 0<=depth<=24):raise ValueError('Invalid low frequency settings.')
  low=1/(1+(f/cutoff)**6)
  m*=10**(-depth/20*low[:,None]*envelope(t,event['low_envelope'])[None,:])
  mask*=m
 _,y=signal.istft(z*mask[None,:,:],fs=fs,window='hann',nperseg=n,noverlap=n-hop)
 y=x+strength*(y.T[:len(x)]-x)
 if not np.isfinite(y).all() or np.max(np.abs(y))>=1:raise ValueError('Output would clip. Lower input gain and retry; no silent normalization is applied.')
 out.parent.mkdir(parents=True,exist_ok=True)
 encoded=np.clip(np.rint(y*32768),-32768,32767).astype(np.int16)
 wavfile.write(out,fs,encoded[:,0] if mono else encoded)
 report={'input':str(src),'output':str(out),'sample_rate':fs,'duration_s':duration,'channels':x.shape[1],'strength':strength,'window_ms':n/fs*1000,'hop_ms':hop/fs*1000,'sample_peak':float(abs(y).max()),'automatic_source_separation':False}
 out.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
