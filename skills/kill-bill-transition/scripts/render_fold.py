#!/usr/bin/env python3
"""Single-file city/product Y-fold renderer. Requires Pillow, NumPy and ffmpeg."""
import argparse,hashlib,json,math,random,re,shutil,subprocess,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageChops
ROOT=Path(__file__).resolve().parent
FFMPEG=shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
FFPROBE=shutil.which('ffprobe') or '/opt/homebrew/bin/ffprobe'

def run(args):
 result=subprocess.run([str(a) for a in args],capture_output=True,text=True)
 if result.returncode:raise RuntimeError(result.stderr[-5000:])
 return result.stdout

def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)

def phase(t,start,duration):return float(t>=start) if duration==0 else max(0,min(1,(t-start)/duration))

def number(value,name,low,high):
 if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:
  raise ValueError(f'{name} must be a finite number in [{low}, {high}]')
 return value

def color(value,name):
 if not isinstance(value,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',value):raise ValueError(f'{name} must be #RRGGBB')

def normalize(raw):
 cfg=dict(raw);mode=cfg.setdefault('mode','city-fold')
 if mode not in ('city-fold','product-fold'):raise ValueError('mode must be city-fold or product-fold')
 product=mode=='product-fold'
 defaults=dict(width=1080 if product else 1920,height=1920 if product else 1080,fps=30,duration=8,
  foldStart=1.5,foldDuration=1.28,horizon=.56 if product else .5,subjectWidth=.65 if product else .565,
  subjectHeight=.43 if product else .331,subjectCenterX=.5,subjectBottom=.56 if product else .505,
  orangeTop='#FB9937',orangeHorizon='#FB8B3C',sunStart=2.8,sunDuration=1.2,sunStartY=1.3,
  sunX=.501,sunY=.36,sunRadius=.2945,sunTop='#DB001C',sunBottom='#FFD21E',
  reflectionStart=2.8,reflectionFade=.45,reflectionDepth=.39,reflectionOpacity=.85,reflectionBrightness=.9,rippleAmplitude=.004,
  title='TIAN TAN',titleColor='#FFD000',titleStart=3.6,titleDuration=.9,titleCenterX=.4965,titleY=.637,titleWidth=.315,titleHeight=.176,titleRise=.20,
  birdStart=2.8,birdFade=.5,birdCount=58,audio=None,decorations=[])
 for key,value in defaults.items():cfg.setdefault(key,value)
 for key in ('sunEnabled','reflectionEnabled','birdsEnabled'):
  cfg.setdefault(key,not product)
  if not isinstance(cfg[key],bool):raise ValueError(f'{key} must be boolean')
 bg=cfg.setdefault('background',{})
 if not isinstance(bg,dict):raise ValueError('background must be an object')
 bg_defaults=dict(top='#E6ECEB',horizon='#CAD8D4',bottom='#172B29') if product else dict(top=cfg['orangeTop'],horizon=cfg['orangeHorizon'],bottom='#000000')
 cfg['background']={**bg_defaults,**bg}
 for key in ('top','horizon','bottom'):color(cfg['background'][key],f'background.{key}')
 for key in ('duration','fps'):number(cfg[key],key,1/120 if key=='duration' else 1,3600 if key=='duration' else 120)
 for key in ('foldStart','foldDuration','sunStart','sunDuration','reflectionStart','reflectionFade','titleStart','titleDuration','birdStart','birdFade'):
  number(cfg[key],key,0,3600)
 for key in ('horizon','subjectCenterX','subjectBottom','sunX','sunY','titleCenterX','titleY'):number(cfg[key],key,0,1)
 if cfg['horizon'] in (0,1):raise ValueError('horizon must be strictly between 0 and 1')
 for key in ('subjectWidth','subjectHeight','sunRadius','reflectionDepth','titleWidth','titleHeight'):number(cfg[key],key,.001,2)
 for key in ('reflectionOpacity','reflectionBrightness'):number(cfg[key],key,0,1)
 for key in ('sunStartY','titleRise'):number(cfg[key],key,-2,3)
 number(cfg['rippleAmplitude'],'rippleAmplitude',0,.1);number(cfg['birdCount'],'birdCount',0,500)
 if not isinstance(cfg['birdCount'],int):raise ValueError('birdCount must be an integer')
 for key in ('sunTop','sunBottom','titleColor'):color(cfg[key],key)
 if 'branding' in cfg:
  b=cfg['branding']
  if not isinstance(b,dict) or b.get('type') not in ('image','text','none'):raise ValueError('branding.type must be image, text or none')
  cfg['branding']=dict(centerX=.5,y=.66,width=.6,height=.18,start=3.6,duration=.9,rise=.15)|b
 elif product:cfg['branding']={'type':'none'}
 if not isinstance(cfg['decorations'],list):raise ValueError('decorations must be a list')
 cfg['decorations']=[dict(centerX=.5,centerY=.32,width=.7,height=.4,start=2.8,duration=1.2,rise=.2,floatAmplitude=0,floatPeriod=4,opacity=1)|d if isinstance(d,dict) else d for d in cfg['decorations']]
 animated=([cfg['branding']] if cfg.get('branding',{}).get('type') not in (None,'none') else [])+cfg['decorations']
 for i,item in enumerate(animated):
  if not isinstance(item,dict):raise ValueError('Each decoration must be an object')
  for key in ('centerX','centerY','y'):
   if key in item:number(item[key],f'asset {i}.{key}',0,1)
  for key in ('width','height'):number(item[key],f'asset {i}.{key}',.001,2)
  for key in ('start','duration'):number(item[key],f'asset {i}.{key}',0,3600)
  number(item['rise'],f'asset {i}.rise',-2,2)
  if 'opacity' in item:number(item['opacity'],f'asset {i}.opacity',0,1)
  if 'floatAmplitude' in item:number(item['floatAmplitude'],f'asset {i}.floatAmplitude',0,1)
  if 'floatPeriod' in item:number(item['floatPeriod'],f'asset {i}.floatPeriod',.001,3600)
 if cfg.get('branding',{}).get('type')=='text':
  if not isinstance(cfg['branding'].get('text'),str) or not cfg['branding']['text'].strip():raise ValueError('branding.text must be nonempty')
  cfg['branding'].setdefault('color','#FFFFFF');color(cfg['branding']['color'],'branding.color')
 cfg.setdefault('keyframes',[max(0,min(cfg['duration']-.001,t)) for t in (0,cfg['foldStart'],cfg['foldStart']+cfg['foldDuration']/2,cfg['foldStart']+cfg['foldDuration'],cfg['duration']-.001)])
 if not isinstance(cfg['keyframes'],list) or not cfg['keyframes']:raise ValueError('keyframes must be a nonempty list')
 for t in cfg['keyframes']:number(t,'keyframe time',0,cfg['duration'])
 return cfg

def resolve_asset(value,base,name,assets):
 if not isinstance(value,str) or not value:raise ValueError(f'{name} must be a file path')
 path=(base/value).resolve()
 if not path.is_file():raise ValueError(f'Missing {name}: {path}')
 digest=hashlib.sha256()
 with path.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
 assets[name]={'path':str(path),'sha256':digest.hexdigest()};return path

def load_pair(source_path,fg_path,size,product):
 with Image.open(source_path) as im:original=ImageOps.exif_transpose(im).convert('RGBA')
 with Image.open(fg_path) as im:
  if 'A' not in im.getbands() and 'transparency' not in im.info:raise ValueError('Foreground requires a real alpha channel')
  fg=ImageOps.exif_transpose(im).convert('RGBA')
 if original.size!=fg.size:raise ValueError('Source and foreground must have identical displayed canvas dimensions (after EXIF orientation)')
 if original.getchannel('A').getextrema()[0]!=255:raise ValueError('Source must be opaque; first place a transparent product on an opaque stage canvas')
 alpha=fg.getchannel('A');bbox=alpha.getbbox()
 if not bbox:raise ValueError('Foreground alpha is empty')
 if product:
  ratio=original.width/original.height;target=size[0]/size[1]
  if not math.isclose(ratio,target,rel_tol=.001):raise ValueError('Product source aspect ratio must match output; arrange the product on a matching stage canvas with padding first')
  cw=min(original.width,original.height*target);ch=min(original.height,original.width/target)
  left=(original.width-cw)/2;top=(original.height-ch)/2
  if bbox[0]<left or bbox[1]<top or bbox[2]>left+cw or bbox[3]>top+ch:raise ValueError('Output crop would cut foreground alpha; rearrange the stage with more padding')
 # Foreground RGB always comes from the source, never from the mask generator.
 foreground=original.copy();foreground.putalpha(alpha)
 return (ImageOps.fit(original.convert('RGB'),size,method=Image.Resampling.LANCZOS),ImageOps.fit(foreground,size,method=Image.Resampling.LANCZOS))

def contained(im,box):
 scale=min(box[0]/im.width,box[1]/im.height)
 return im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)

def graphic(item,size,base,assets,name):
 if item.get('type','image')=='text':
  font_path=resolve_asset(item.get('font'),base,name+'.font',assets);item['font']=str(font_path)
  font=ImageFont.truetype(str(font_path),500);box=font.getbbox(item['text'])
  im=Image.new('RGBA',(max(1,box[2]-box[0]),max(1,box[3]-box[1])))
  ImageDraw.Draw(im).text((-box[0],-box[1]),item['text'],font=font,fill=item['color'])
 else:
  path=resolve_asset(item.get('file'),base,name+'.file',assets)
  with Image.open(path) as opened:
   if opened.format not in ('PNG','WEBP'):raise ValueError(f'{name} must be PNG or WebP')
   if getattr(opened,'n_frames',1)!=1:raise ValueError(f'{name} must be a static image')
   if 'A' not in opened.getbands() and 'transparency' not in opened.info:raise ValueError(f'{name} requires alpha transparency')
   im=ImageOps.exif_transpose(opened).convert('RGBA')
  if not im.getchannel('A').getbbox():raise ValueError(f'{name} alpha is empty')
 return contained(im,(round(size[0]*item['width']),round(size[1]*item['height'])))

def paste_graphic(frame,item,asset,t,center=False):
 if t<item['start']:return
 p=phase(t,item['start'],item['duration']);rise=(1-p)**3;w,h=frame.size
 alpha=smooth(p)*item.get('opacity',1);stamp=asset.copy()
 if alpha<1:stamp.putalpha(stamp.getchannel('A').point(lambda v:round(v*alpha)))
 y=item.get('centerY',item.get('y',0))*h+rise*item['rise']*h
 if center:
  y-=stamp.height/2
  y+=h*item.get('floatAmplitude',0)*math.sin(math.tau*(t-item['start'])/item.get('floatPeriod',4))
 frame.paste(stamp,(round(w*item['centerX']-stamp.width/2),round(y)),stamp)

def rgb(value):return tuple(int(value[i:i+2],16) for i in (1,3,5))

def backdrop(cfg,size):
 w,h=size;im=Image.new('RGB',size,cfg['background']['bottom']);d=ImageDraw.Draw(im);top=rgb(cfg['background']['top']);bottom=rgb(cfg['background']['horizon']);line=round(h*cfg['horizon'])
 for y in range(line):
  p=y/max(1,line-1);d.line((0,y,w,y),fill=tuple(round(a+(b-a)*p) for a,b in zip(top,bottom)))
 return im

def sun_asset(cfg,size):
 diameter=max(2,round(size[1]*cfg['sunRadius']*2));im=Image.new('RGBA',(diameter,diameter));d=ImageDraw.Draw(im)
 stops=[rgb(cfg['sunTop']),rgb(cfg['sunBottom'])]
 for y in range(diameter):
  p=y/(diameter-1);d.line((0,y,diameter,y),fill=tuple(round(a+(b-a)*p) for a,b in zip(*stops))+(255,))
 alpha=Image.new('L',(diameter*2,diameter*2));ImageDraw.Draw(alpha).ellipse((0,0,diameter*2-1,diameter*2-1),fill=255)
 im.putalpha(alpha.resize(im.size,Image.Resampling.LANCZOS));return im

def title_asset(cfg,size):
 f=ImageFont.truetype(cfg['font'],900);box=f.getbbox(cfg['title'])
 im=Image.new('RGBA',(box[2]-box[0],box[3]-box[1]));ImageDraw.Draw(im).text((-box[0],-box[1]),cfg['title'],font=f,fill=cfg['titleColor'])
 im=im.resize((round(size[0]*cfg['titleWidth']),round(size[1]*cfg['titleHeight'])),Image.Resampling.LANCZOS)
 alpha=im.getchannel('A');d=ImageDraw.Draw(alpha);pitch=max(2,round(im.height/45));gap=max(1,round(pitch*.38))
 for y in range(0,round(im.height*.48),pitch):d.rectangle((0,y,im.width,y+gap-1),fill=0)
 im.putalpha(alpha);return im

def geometry(cfg,size,foreground):
 bbox=foreground.getchannel('A').getbbox()
 if not bbox:raise ValueError('Foreground alpha is empty')
 crop=foreground.crop(bbox);w,h=size
 final_scale=min(w*cfg['subjectWidth']/crop.width,h*cfg['subjectHeight']/crop.height)
 if cfg['mode']=='product-fold':
  sw,sh=max(1,round(crop.width*final_scale)),max(1,round(crop.height*final_scale));left=round(w*cfg['subjectCenterX']-sw/2);top=round(h*cfg['subjectBottom']-sh)
  if left<0 or top<0 or left+sw>w or top+sh>h:raise ValueError('Final product bounds leave the frame; reduce subject size or adjust subjectCenterX/subjectBottom')
 return bbox,crop,final_scale

def subject_layer(cfg,size,geo,progress):
 bbox,crop,final_scale=geo;w,h=size
 scale=1+(final_scale-1)*progress
 stamp=crop.resize((max(1,round(crop.width*scale)),max(1,round(crop.height*scale))),Image.Resampling.LANCZOS)
 cx=(bbox[0]+bbox[2])/2*(1-progress)+w*cfg['subjectCenterX']*progress
 bottom=bbox[3]*(1-progress)+h*cfg['subjectBottom']*progress
 layer=Image.new('RGBA',size);layer.alpha_composite(stamp,(round(cx-stamp.width/2),round(bottom-stamp.height)))
 return layer

def water_source(cfg,size,geo):
 upper=subject_layer(cfg,size,geo,1).crop((0,0,size[0],round(size[1]*cfg['horizon'])))
 return np.asarray(ImageOps.flip(upper)).copy()

def water_layer(cfg,size,water,t):
 w,h=size;depth=min(water.shape[0],round(h*cfg['reflectionDepth']));rows=np.arange(depth,dtype=np.float32)
 y_index=np.clip(np.rint(rows+np.sin(rows*.085-t*3.6)*2.8+np.sin(rows*.021+t*1.7)*1.3).astype(int),0,water.shape[0]-1)
 amp=w*cfg['rippleAmplitude']*(.20+rows/(h*.30))
 shifts=np.rint(amp*(np.sin(rows*.25-t*5.2)+.45*np.sin(rows*.071+t*2.1))).astype(int)
 xs=(np.arange(w)[None,:]+shifts[:,None])%w
 reflected=water[y_index[:,None],xs,:].copy().astype(np.float32)
 fade=np.clip(1-rows/(h*cfg['reflectionDepth']),0,1)**.65
 bands=.42+.58*(.5+.5*np.sin(rows*1.15+t*5.8))
 alpha=smooth(phase(t,cfg['reflectionStart'],cfg['reflectionFade']))*cfg['reflectionOpacity']
 reflected[:,:,3]*=(fade*bands*alpha)[:,None]
 reflected[:,:,:3]*=cfg['reflectionBrightness']
 layer=Image.fromarray(np.clip(reflected,0,255).astype(np.uint8),'RGBA')
 return layer

def bezier(a,b,c,d,steps=12):
 return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0,1)) for t in [i/steps for i in range(steps+1)]]

def bird_sprite(phase,bank=0):
 """Hand shaped neck, body, fan tail, and curved wings with separated feather tips."""
 side=280;im=Image.new('RGBA',(side,side));d=ImageDraw.Draw(im)
 def polygon(points,color=(8,10,11,255)):
  d.polygon([(side/2+x*side*.40,side/2+y*side*.40) for x,y in points],fill=color)
 flap=math.sin(phase)
 # Far wing is narrower and slightly foreshortened; near wing includes feather fingers.
 for far in (True,False):
  vertical=(-.90 if far else .96)*(.24+.76*flap)
  if far:vertical=vertical*.72-.12
  back=.55 if far else .44
  tip=(back,vertical)
  path=bezier((-.02,-.015),(.02,vertical*.35),(back*.42,vertical*.95),tip)
  path += [(back+.035,vertical*.82),(back+.13,vertical*.91),(back+.105,vertical*.70),(back+.21,vertical*.79),(back+.15,vertical*.55),(back+.26,vertical*.56)]
  path += bezier(path[-1],(back*.70,vertical*.34),(.28,.055),(.07,.065))
  polygon(path,(17,18,18,250) if far else (8,9,10,255))
 # The asymmetric body reads as a living silhouette in profile, not an M-shaped icon.
 body=bezier((-.45,-.055),(-.35,-.115),(-.20,-.075),(-.11,-.058))
 body+=bezier(body[-1],(.10,-.145),(.31,-.075),(.30,.025))
 body+=bezier(body[-1],(.30,.115),(.04,.135),(-.13,.049))
 body+=bezier(body[-1],(-.27,.005),(-.36,.016),(-.45,-.018))
 polygon(body)
 polygon([(-.43,-.060),(-.58,-.037),(-.43,-.015)])
 polygon([(.23,.035),(.49,-.008),(.455,.052),(.505,.084),(.40,.091),(.24,.074)])
 # Small legs trail from the abdomen on only part of the bank cycle.
 if bank==1:polygon([(.16,.07),(.36,.15),(.40,.14),(.27,.10)])
 return im.rotate(-18+bank*10,resample=Image.Resampling.BICUBIC,expand=False)


def flock(cfg):
 rng=random.Random(5031);birds=[]
 for i in range(cfg['birdCount']):
  birds.append(dict(x=rng.uniform(-.1,1.15),y=rng.uniform(.035,.435),speed=rng.uniform(.040,.095),
                    span=rng.uniform(.006,.017),phase=rng.random()*math.tau,rate=rng.uniform(5.5,9),bank=i%3-1))
 return birds

def draw_birds(cfg,size,t,birds,cache):
 layer=Image.new('RGBA',size);w,h=size
 opacity=smooth(phase(t,cfg['birdStart'],cfg['birdFade']))
 if not opacity:return layer
 for bird in birds:
  age=t-cfg['birdStart'];x=((bird['x']-age*bird['speed']+.14)%1.28-.14)*w
  y=(bird['y']+.018*math.sin(age*1.1+bird['phase']))*h
  span=max(3,round(w*bird['span']*(.85+.15*math.sin(age*.8+bird['phase']))))
  wing_phase=(t*bird['rate']+bird['phase'])%math.tau;step=round(wing_phase/math.tau*20)%20;key=(step,bird['bank'])
  if key not in cache:cache[key]=bird_sprite(step/20*math.tau,bird['bank'])
  stamp=cache[key].resize((span*2,span*2),Image.Resampling.LANCZOS)
  if opacity<1:stamp.putalpha(stamp.getchannel('A').point(lambda v:round(v*opacity)))
  layer.alpha_composite(stamp,(round(x-span),round(y-span)))
 ImageDraw.Draw(layer).rectangle((0,round(h*cfg['horizon']),w,h),fill=(0,0,0,0))
 return layer

def compose(cfg,size,t,source,geo,bg,sun,title,water,birds,cache,decorations=()):
 w,h=size;progress=smooth(phase(t,cfg['foldStart'],cfg['foldDuration']));frame=bg.copy()
 # The disk itself rises through the horizon; it is never vertically reflected.
 if sun is not None and t>=cfg['sunStart']:
  p=phase(t,cfg['sunStart'],cfg['sunDuration']);p=1-(1-p)**3
  cy=h*(cfg['sunStartY']+(cfg['sunY']-cfg['sunStartY'])*p)
  frame.paste(sun,(round(w*cfg['sunX']-sun.width/2),round(cy-sun.height/2)),sun)
 for item,asset in decorations:paste_graphic(frame,item,asset,t,center=True)
 # Full width is invariant. Only image height collapses into the fixed horizontal center.
 if progress<1:
  strip_h=max(1,round(h*(1-progress)))
  strip=source.resize((w,strip_h),Image.Resampling.LANCZOS)
  frame.paste(strip,(0,round(progress*h*cfg['horizon'])))
 subject=subject_layer(cfg,size,geo,progress);frame.paste(subject,(0,0),subject)
 if water is not None and t>=cfg['reflectionStart']:
  reflection=water_layer(cfg,size,water,t);frame.paste(reflection,(0,round(h*cfg['horizon'])),reflection)
 # The title is above the water reflection, as measured in the new reference.
 if title is not None and 'branding' in cfg:paste_graphic(frame,cfg['branding'],title,t)
 elif title is not None and t>=cfg['titleStart']:
  p=phase(t,cfg['titleStart'],cfg['titleDuration']);rise=1-(1-p)**3
  stamp=title.copy();stamp.putalpha(stamp.getchannel('A').point(lambda v:round(v*smooth(p))))
  x=round(w*cfg['titleCenterX']-stamp.width/2);y=round(h*(cfg['titleY']+(1-rise)*cfg['titleRise']))
  frame.paste(stamp,(x,y),stamp)
 if birds:
  upper_birds=draw_birds(cfg,size,t,birds,cache);frame.paste(upper_birds,(0,0),upper_birds)
 return frame

def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'render-config.json');p.add_argument('--output',type=Path,required=True)
 p.add_argument('--width',type=int);p.add_argument('--height',type=int);p.add_argument('--overwrite',action='store_true');a=p.parse_args()
 raw=json.loads(a.config.read_text())
 if not isinstance(raw,dict):raise ValueError('Config must be a JSON object')
 cfg=normalize(raw);base=a.config.resolve().parent;assets={}
 size=(a.width if a.width is not None else cfg['width'],a.height if a.height is not None else cfg['height']);fps=cfg['fps'];n=round(cfg['duration']*fps)
 if any(isinstance(v,bool) or not isinstance(v,int) or v<128 or v%2 or v>8192 for v in size):raise ValueError('Use even integer output dimensions in [128, 8192]')
 if n<1:raise ValueError('Duration must produce at least one video frame')
 actual_duration=n/fps
 out=a.output.resolve();side={k:out.with_name(out.stem+s) for k,s in [('probe','.probe.json'),('manifest','.manifest.json'),('contact','.contact.jpg')]}
 keydir=out.with_name(out.stem+'-frames')
 for path in [out,*side.values(),keydir]:
  if path.exists() and not a.overwrite:raise ValueError(f'Refusing to overwrite {path}')
 source_path=resolve_asset(cfg.get('source'),base,'source',assets);fg_path=resolve_asset(cfg.get('foreground'),base,'foreground',assets)
 audio_path=resolve_asset(cfg['audio'],base,'audio',assets) if cfg['audio'] is not None else None
 source,fg=load_pair(source_path,fg_path,size,cfg['mode']=='product-fold');geo=geometry(cfg,size,fg)
 bg=backdrop(cfg,size);sun=sun_asset(cfg,size) if cfg['sunEnabled'] else None
 water=water_source(cfg,size,geo) if cfg['reflectionEnabled'] else None;birds=flock(cfg) if cfg['birdsEnabled'] else [];cache={}
 branding=cfg.get('branding');title=None
 if branding is None:
  cfg['font']=str(resolve_asset(cfg.get('font'),base,'legacy_title.font',assets));title=title_asset(cfg,size)
 elif branding['type']!='none':title=graphic(branding,size,base,assets,'branding')
 decorations=[(item,graphic(item,size,base,assets,f'decorations[{i}]')) for i,item in enumerate(cfg['decorations'])]
 destinations={out,*side.values(),keydir}
 if any(Path(item['path']) in destinations for item in assets.values()) or a.config.resolve() in destinations:raise ValueError('Output cannot overwrite input assets or config')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='fold-render-',dir=out.parent) as tmp:
  tmp=Path(tmp);silent=tmp/'silent.mp4';result=tmp/'result.mp4'
  proc=subprocess.Popen([FFMPEG,'-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size[0]}x{size[1]}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(silent)],stdin=subprocess.PIPE)
  try:
   for i in range(n):proc.stdin.write(compose(cfg,size,i/fps,source,geo,bg,sun,title,water,birds,cache,decorations).tobytes())
   proc.stdin.close()
   if proc.wait():raise RuntimeError('Video encoding failed')
  except Exception:proc.kill();proc.wait();raise
  if audio_path:
   run([FFMPEG,'-v','error','-i',silent,'-i',audio_path,'-map','0:v:0','-map','1:a:0','-c:v','copy','-af','apad','-c:a','aac','-b:a','256k','-t',actual_duration,'-movflags','+faststart',result])
  else:shutil.copyfile(silent,result)
  probe=json.loads(run([FFPROBE,'-v','error','-show_streams','-show_format','-of','json',result]));probe['format']['filename']=str(out)
  times=cfg['keyframes'];ids=sorted({min(n-1,round(t*fps)) for t in times});selected='+'.join(f'eq(n,{i})' for i in ids)
  run([FFMPEG,'-v','error','-i',result,'-vf',f"select='{selected}'",'-fps_mode','vfr',tmp/'key-%03d.png'])
  paths=sorted(tmp.glob('key-*.png'));assert len(paths)==len(ids)
  shots={i:Image.open(path).convert('RGB') for i,path in zip(ids,paths)};keydir.mkdir(exist_ok=True)
  sw=min(480,round(360*size[0]/size[1]));sh=round(sw*size[1]/size[0]);cols=min(4,len(times))
  sheet=Image.new('RGB',(sw*cols,(sh+28)*math.ceil(len(times)/cols)),(25,25,25));d=ImageDraw.Draw(sheet);font=ImageFont.load_default(size=17)
  for j,t in enumerate(times):
   im=shots[min(n-1,round(t*fps))];im.save(keydir/f'{t:04.2f}s.jpg',quality=95)
   x=(j%cols)*sw;y=(j//cols)*(sh+28);sheet.paste(im.resize((sw,sh),Image.Resampling.LANCZOS),(x,y));d.text((x+8,y+sh+4),f'{t:.2f} s',font=font,fill='white')
  sheet.save(side['contact'],quality=95)
  final_subject=subject_layer(cfg,size,geo,1).getchannel('A').getbbox();bounds=[round(final_subject[0]/size[0],4),round(final_subject[1]/size[1],4),round(final_subject[2]/size[0],4),round(final_subject[3]/size[1],4)]
  manifest=dict(config_path=str(a.config.resolve()),input_config=raw,config=cfg,assets=assets,output=str(out),size=size,fps=fps,frame_count=n,duration=actual_duration,
   foreground_bounds_normalized=bounds,foreground_rgb='source image RGB with supplied foreground alpha',
   enabled={key:cfg[key] for key in ('sunEnabled','reflectionEnabled','birdsEnabled')},
   branding=branding['type'] if branding else 'legacy-striped-text',decoration_count=len(decorations),
   method='Photo folds on Y at constant width. Foreground scales uniformly. Decorations are never reflected; optional reflection samples foreground only. Branding is above reflection.',
   audio={'status':'provided' if audio_path else 'silent','padding':'silence to video duration' if audio_path else None},
   sample_frames=[{'requested_seconds':t,'frame':min(n-1,round(t*fps)),'actual_seconds':min(n-1,round(t*fps))/fps} for t in times])
  side['probe'].write_text(json.dumps(probe,indent=2));side['manifest'].write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
  result.replace(out)
 print(json.dumps({'output':str(out),**{k:str(v) for k,v in side.items()}},ensure_ascii=False))
if __name__=='__main__':main()
