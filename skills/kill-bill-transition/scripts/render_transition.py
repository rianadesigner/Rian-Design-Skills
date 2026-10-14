#!/usr/bin/env python3
"""Layered city-sky transitions and explicit legacy posters. Pillow + ffmpeg/ffprobe."""
import argparse
import array
import json
import math
import random
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont, ImageOps


def command(args):
    result = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr[-4000:])
    return result.stdout


def tool(name):
    found = shutil.which(name) or str(Path('/opt/homebrew/bin') / name)
    if not Path(found).is_file():
        raise ValueError(f'{name} is required')
    return found


def rgb(value):
    return ImageColor.getrgb(value)


def font(size, path=None, heavy=False):
    candidates = [path] if path else []
    candidates += ['/System/Library/Fonts/Supplemental/Impact.ttf' if heavy else
                   '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return ImageFont.truetype(candidate, max(8, int(size)))
    raise ValueError('No font found; set font in config to an installed TTF/OTF')


def cover(path, size, alpha=False):
    with Image.open(path) as im:
        return ImageOps.fit(ImageOps.exif_transpose(im).convert('RGBA' if alpha else 'RGB'), size,
                            method=Image.Resampling.LANCZOS)


def check_canvas(path, source_size):
    with Image.open(path) as foreground:
        foreground = ImageOps.exif_transpose(foreground)
        if abs(foreground.width/foreground.height-source_size[0]/source_size[1]) > .002:
            raise ValueError('foreground must use the full source canvas aspect ratio, not a tight subject crop')


def fit_text(text, size, color, font_path=None):
    f = font(400, font_path, True)
    box = f.getbbox(text)
    stamp = Image.new('RGBA', (max(1, box[2] - box[0]), max(1, box[3] - box[1])))
    ImageDraw.Draw(stamp).text((-box[0], -box[1]), text, font=f, fill=color)
    scale = min(size[0]/stamp.width, size[1]/stamp.height)
    return stamp.resize((max(1, round(stamp.width*scale)), max(1, round(stamp.height*scale))), Image.Resampling.LANCZOS)


def demo_city(size, index, time=0, foreground=False, poster=False, colors=None):
    w, h = size
    ink = rgb(colors['ink'])
    im = Image.new('RGBA' if foreground else 'RGB', size, (0, 0, 0, 0) if foreground else '#859196')
    d = ImageDraw.Draw(im)
    if not foreground:
        for y in range(h):
            t = y / h
            d.line((0, y, w, y), fill=(int(104 + 85*t), int(117 + 71*t), int(133 + 30*t)))
        # Slow moving light bars and river reflections establish a moving first state.
        for j in range(14):
            x = ((j * .12 + time * .027) % 1.3 - .15) * w
            y = (.20 + (j % 5) * .062) * h
            d.line((x, y, x + .26*w, y - .02*h), fill='#c5cccb', width=max(1, w//180))
        d.rectangle((0, .76*h, w, h), fill='#657a7e')
        for j in range(30):
            y = (.77 + j*.008) * h
            x = (math.sin(j*8 + time*.8)*.45 + .5)*w
            d.line((x-.12*w, y, x+.12*w, y), fill='#a8b7b1', width=max(1, w//200))
    buildings = [(-.04, .13, .62), (.09, .17, .52), (.22, .12, .67),
                 (.33, .20, [.37, .44, .34][index % 3]), (.53, .13, .57),
                 (.66, .19, [.55, .36, .48][index % 3]), (.85, .19, .64)]
    for n, (x, bw, top) in enumerate(buildings):
        x0, x1, y0, y1 = x*w, (x+bw)*w, top*h, .82*h
        fill = ink if poster else (27+n*4, 36+n*4, 42+n*3)
        d.rectangle((x0, y0, x1, y1), fill=fill)
        if n in (3, 5):
            d.polygon([(x0, y0), ((x+bw*.5)*w, (top-.04)*h), (x1, y0)], fill=fill)
            d.line(((x+bw*.5)*w, (top-.065)*h, (x+bw*.5)*w, y0), fill=fill, width=max(2, w//150))
        for wx in range(3):
            for wy in range(max(1, int((.80-top)*42))):
                if (wx + wy + n) % 4 == 0:
                    continue
                a, b = x0 + (.18+wx*.27)*bw*w, y0 + (wy*.021+.016)*h
                d.rectangle((a, b, a+.055*bw*w, b+.006*h), fill=colors['paper'] if poster else '#87908a')
    # Riverbank and foreground railing hold the same position through the cut.
    d.polygon([(0, .83*h), (.34*w, .79*h), (w, .84*h), (w, h), (0, h)], fill=ink if poster else '#1a262c')
    for j in range(12):
        x = j*w/11
        d.line((x, .79*h, x, .87*h), fill=ink if poster else '#101a21', width=max(2, w//130))
    d.line((0, .805*h, w, .805*h), fill=ink if poster else '#101a21', width=max(3, w//110))
    return im


def poster_layer(size, shot, colors, index, progress=1, font_path=None):
    w, h = size
    layer = Image.new('RGB', size, colors['paper'])
    d = ImageDraw.Draw(layer)
    # A small, bounded overshoot settles before the long hold.
    scale = 1 + .045*math.sin(progress*math.pi)*math.exp(-progress*2)
    cx, cy, r = w*.68, h*.265, min(w*.31, h*.24)*scale
    d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=colors['red'])
    for j in range(5):
        bx, by = w*(.12+j*.032), h*(.16 + abs(j-2)*.008)
        d.line((bx-.013*w, by, bx, by+.005*h, bx+.013*w, by), fill=colors['ink'], width=max(1, w//300))
    title = fit_text(shot['title'].upper(), (int(w*.96), int(h*.27)), colors['ink'], font_path)
    layer.paste(title, ((w-title.width)//2, int(h*.265 + (1-progress)*h*.065)), title)
    return layer


def labels(frame, shot, index, count, colors, font_path=None):
    w, h = frame.size
    d = ImageDraw.Draw(frame)
    small = font(w*.023, font_path)
    pad = w*.048
    d.line((pad, .061*h, w-pad, .061*h), fill=colors['ink'], width=max(1, w//350))
    d.text((pad, .032*h), f'FRAME {index+1:02d} / {count:02d}', font=small, fill=colors['ink'])
    d.text((w*.70, .032*h), 'HOLD / CUT', font=small, fill=colors['ink'])
    d.text((pad, .895*h), shot.get('subtitle', 'A MOMENT BECOMES A POSTER').upper(), font=font(w*.028, font_path), fill=colors['paper'])
    d.text((pad, .93*h), shot.get('label', 'ORIGINAL MOTION STUDY').upper(), font=small, fill=colors['paper'])
    for n in range(11):
        x = pad + n*w*.042
        d.line((x, .967*h, x, .973*h), fill=colors['paper'], width=max(1, w//400))
    return frame


def city_sky_assets(size, shot, font_path):
    """Build independent layers; never recolor or replace the foreground RGB."""
    w, h = size
    start, end = rgb(shot.get('bgStart', '#e8110e')), rgb(shot.get('bgEnd', '#ffd139'))
    pixels = bytearray()
    for y in range(256):
        for x in range(256):
            mix = min(1, (.70*x+.55*y)/255)
            pixels.extend(round(a+(b-a)*mix) for a, b in zip(start, end))
    background = Image.frombytes('RGB', (256, 256), bytes(pixels)).resize(size, Image.Resampling.BILINEAR)
    diameter = max(8, round(h*float(shot.get('sunRadius', .20))*2))
    sun = Image.new('RGBA', (diameter, diameter))
    draw = ImageDraw.Draw(sun)
    for y in range(diameter):
        p = y/max(1, diameter-1)
        draw.line((0, y, diameter, y), fill=(round(218+37*p), round(30+199*p), round(59+124*p), round(250*(1-p)**.7)))
    circle = Image.new('L', sun.size)
    ImageDraw.Draw(circle).ellipse((0, 0, diameter-1, diameter-1), fill=255)
    sun.putalpha(ImageChops.multiply(sun.getchannel('A'), circle))
    title_size = (max(8, round(w*float(shot.get('titleWidth', .64)))), max(8, round(h*float(shot.get('titleHeight', .27)))))
    title = fit_text(shot['title'].upper(), title_size, shot.get('titleColor', '#ffffff'), font_path)
    title = title.resize(title_size, Image.Resampling.LANCZOS)
    alpha = title.getchannel('A')
    stripes = ImageDraw.Draw(alpha)
    pitch = max(2, round(title.height/22))
    for y in range(0, round(title.height*.52), pitch):
        stripes.rectangle((0, y, title.width, y+max(1, pitch//3)-1), fill=0)
    title.putalpha(alpha)
    return background, sun, title


def city_sky_frame(original, mask, assets, shot, elapsed, index):
    w, h = original.size
    background, sun, title = assets
    progress = lambda key, default: min(1, max(0, elapsed/max(.001, float(shot.get(key, default)))))
    ease = lambda p: 1-(1-p)**3
    p_bg = progress('bgDuration', .6)
    frame = Image.blend(original, background, p_bg)
    p_sun = ease(progress('sunDuration', 1.6))
    cx, cy = float(shot.get('sunX', .76))*w, float(shot.get('sunY', .44))*h
    frame.paste(sun, (round(cx-sun.width/2), round(cy-sun.height/2+(1-p_sun)*h*.34)), sun)
    p_title = ease(progress('titleDuration', 1.6))
    title_top = float(shot.get('titleY', .36))*h
    title_layer = Image.new('RGBA', original.size)
    title_layer.paste(title, ((w-title.width)//2, round(title_top+(1-p_title)*title.height*1.5)))
    # The baseline clips the entering title; the top half retains its horizontal cuts.
    ImageDraw.Draw(title_layer).rectangle((0, round(title_top+title.height), w, h), fill=(0, 0, 0, 0))
    frame.paste(title_layer, (0, 0), title_layer)
    # Fixed alpha, current RGB: the real city covers the sun/title, while birds pass in front.
    frame.paste(original, (0, 0), mask)
    bird_time = elapsed-float(shot.get('birdDelay', .65))
    if bird_time > 0 and shot.get('birds', True):
        birds = Image.new('RGBA', original.size)
        d = ImageDraw.Draw(birds)
        rng = random.Random(481+index)
        opacity = round(255*min(1, bird_time/.25))
        for j in range(22):
            depth, phase = rng.random(), rng.random()*math.tau
            speed = .11+depth*.12
            x = (1.15-(bird_time*speed+j*.026)%1.6)*w
            y = (.26+rng.random()*.32+math.sin(bird_time*.9+phase)*.035)*h
            span = (.006+depth**2*.030)*w*(.80+.25*math.sin(bird_time*.8+phase))
            flap = .12+.43*math.sin(bird_time*(6+depth*3)+phase)
            color = (9, 12, 13, opacity)
            d.polygon([(x-span,y-flap*span),(x-.43*span,y-.10*span),(x,y),
                       (x+.45*span,y-.15*span),(x+span,y-flap*span),
                       (x+.45*span,y+.12*span),(x,y+.15*span),(x-.45*span,y+.09*span)], fill=color)
            d.ellipse((x-span*.08,y-span*.10,x+span*.08,y+span*.20), fill=color)
        frame.paste(birds, (0, 0), birds)
    return frame


def beat_track(path, duration, hit_times):
    sr = 44100
    samples = [0.] * int(duration*sr)
    rng = random.Random(1729)
    events = [(t, .24) for t in hit_times] + [(i*.48, .075) for i in range(int(duration/.48)+1)]
    for start, gain in events:
        for k in range(int(sr*.24)):
            pos = int(start*sr)+k
            if pos >= len(samples):
                break
            t = k/sr
            kick = math.sin(2*math.pi*(49*t + 10*(1-math.exp(-t*28)))) * math.exp(-t*22)
            click = (rng.random()*2-1)*math.exp(-t*85)*.35
            samples[pos] += gain*(kick+click)
    pcm = array.array('h', (int(max(-.95, min(.95, v))*32767) for v in samples))
    import sys
    if sys.byteorder != 'little':
        pcm.byteswap()
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, sr, 0, 'NONE', 'not compressed'))
        out.writeframes(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--demo', action='store_true', help='Original geometry algorithm test only; never a reference recreation')
    parser.add_argument('--width', type=int)
    parser.add_argument('--height', type=int)
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    config_path = (args.config or Path(__file__).resolve().parents[1]/'assets/demo-config.json').resolve()
    if not args.config and not args.demo:
        parser.error('Supply --config for production or --demo for an abstract demonstration')
    cfg = json.loads(config_path.read_text())
    style = cfg.get('style', 'city-sky')
    if style not in ('city-sky', 'legacy-poster'):
        raise ValueError('style must be city-sky or legacy-poster')
    base = config_path.parent
    resolve = lambda p: (base/Path(p)).resolve()
    size = (args.width or cfg.get('width', 1920 if style == 'city-sky' else 1080),
            args.height or cfg.get('height', 1080 if style == 'city-sky' else 1920))
    fps = int(cfg.get('fps', 30))
    if any(v < 128 or v % 2 for v in size) or not 1 <= fps <= 60:
        raise ValueError('Use even width/height >=128 and integer fps 1..60')
    colors = {**dict(paper='#efc72b', ink='#141414', red='#df342b'), **cfg.get('colors', {})}
    for value in colors.values():
        rgb(value)
    shots = cfg.get('shots', [])
    if not shots:
        raise ValueError('shots must contain at least one shot')
    settings = [{**cfg, **shot} for shot in shots]
    font_path = str(resolve(cfg['font'])) if cfg.get('font') else None
    if font_path and not Path(font_path).is_file():
        raise ValueError('Configured font does not exist')
    text_content = ''.join(str(s.get(k, '')) for s in shots for k in ('title', 'subtitle', 'label'))
    cjk_chars = {char for char in text_content if '\u2e80' <= char <= '\u9fff' or '\uf900' <= char <= '\ufaff'}
    if not font_path and cjk_chars:
        raise ValueError('Chinese text requires an explicit CJK-capable font path in config')
    if cjk_chars:
        check_font = font(64, font_path)
        missing_glyph = bytes(check_font.getmask('\U0010ffff'))
        if any(bytes(check_font.getmask(char)) == missing_glyph for char in cjk_chars):
            raise ValueError('Configured font is missing one or more Chinese glyphs')
    durations = []
    for shot in settings:
        if not shot.get('title'):
            raise ValueError('Each shot requires title')
        if shot.get('foreground_mode', 'live-mask' if style == 'city-sky' else 'freeze') not in ('live-mask', 'freeze'):
            raise ValueError('foreground_mode must be live-mask or freeze')
        if style == 'legacy-poster' and shot.get('foreground_mode', 'freeze') != 'freeze':
            raise ValueError('legacy-poster only supports foreground_mode=freeze')
        if style == 'city-sky':
            effect = [float(shot.get(k, v)) for k, v in [('bgDuration', .6), ('titleDuration', 1.6), ('sunDuration', 1.6)]]
            if any(v < 0 for v in effect):
                raise ValueError('bgDuration, titleDuration and sunDuration must be nonnegative')
            if shot.get('foreground_style', 'preserve') != 'preserve':
                raise ValueError('city-sky preserves original foreground RGB; silhouette is legacy-poster only')
            values = [float(shot.get('motionDuration', 1.5)), max(1/fps, *effect), float(shot.get('posterDuration', 2.0)), 0]
        else:
            values = [float(shot.get(k, v)) for k, v in
                      [('motionDuration', 1.0), ('snapDuration', .20), ('posterDuration', 2.30), ('transitionDuration', .30)]]
        if any(v < 0 for v in values) or values[0] <= 0 or values[2] <= 0:
            raise ValueError('motionDuration and posterDuration must be positive; other durations nonnegative')
        durations.append([max(1, round(v*fps)) if v else 0 for v in values])
        if not args.demo:
            for key in ('source', 'foreground'):
                if not shot.get(key) or not resolve(shot[key]).is_file():
                    raise ValueError(f'Missing {key} for {shot["title"]}; supply real assets or explicitly use --demo')
            with Image.open(resolve(shot['foreground'])) as fg:
                alpha = ImageOps.exif_transpose(fg).convert('RGBA').getchannel('A').getextrema()
                if fg.format != 'PNG' or alpha[0] == 255 or alpha[1] == 0:
                    raise ValueError('foreground must be a transparent PNG, aligned to the full source frame')
    durations[-1][3] = 0  # Hold the final poster; do not end on an empty sweep.
    output = args.output.resolve()
    sidecars = {k: output.with_name(output.stem+s) for k, s in
                [('probe', '.probe.json'), ('manifest', '.manifest.json'), ('contact', '.contact.jpg')]}
    for target in [output, *sidecars.values()]:
        if target.exists() and not args.overwrite:
            raise ValueError(f'Refusing to overwrite {target}; use --overwrite explicitly')
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg, ffprobe = tool('ffmpeg'), tool('ffprobe')
    total_frames = sum(sum(ds) for ds in durations)
    duration = total_frames/fps
    audio_cfg = cfg.get('audio') or {}
    if audio_cfg and (not audio_cfg.get('file') or not resolve(audio_cfg['file']).is_file()):
        raise ValueError('audio.file does not exist')
    with tempfile.TemporaryDirectory(prefix='poster-render-', dir=output.parent) as td:
        scratch = Path(td)
        hits, contact_samples = [], []
        prepared, resolved_modes = [], []
        offset = 0
        for index, (shot, ds) in enumerate(zip(settings, durations)):
            hits.append((offset+ds[0])/fps)
            for state, local in [('before', ds[0]-1), ('poster', ds[0]+ds[1]+min(ds[2]-1, round(.3*fps)))]:
                contact_samples.append(dict(shot=index+1, state=state, frame=offset+local, seconds=(offset+local)/fps))
            offset += sum(ds)
            if args.demo:
                prepared.append(None)
                resolved_modes.append('original_geometry_test')
                continue
            source = resolve(shot['source'])
            fg = cover(resolve(shot['foreground']), size, True)
            try:
                still = cover(source, size)
            except OSError:
                meta = json.loads(command([ffprobe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', source]))
                video = next((s for s in meta['streams'] if s['codec_type'] == 'video'), None)
                if not video:
                    raise ValueError(f'No video stream in {source}')
                rotation = next((abs(int(s.get('rotation', 0))) % 180 for s in video.get('side_data_list', []) if 'rotation' in s), 0)
                source_size = (video['height'], video['width']) if rotation == 90 else (video['width'], video['height'])
                check_canvas(resolve(shot['foreground']), source_size)
                start = float(shot.get('source_start', 0))
                available = float(video.get('duration', meta['format'].get('duration', 0)))
                mode = shot.get('foreground_mode', 'live-mask' if style == 'city-sky' else 'freeze')
                freeze = float(shot.get('freeze_time', start+ds[0]/fps))
                count = sum(ds) if mode == 'live-mask' else ds[0]
                if mode == 'live-mask' and not 0 <= start <= available-count/fps+.001:
                    raise ValueError(f'live-mask needs {count/fps:.3f}s of source video after source_start; source duration is {available}')
                if mode == 'freeze' and not 0 <= start < freeze < available:
                    raise ValueError(f'freeze requires 0 <= source_start < freeze_time < {available}')
                folder = scratch/f'shot-{index}'
                folder.mkdir()
                vf = f'scale={size[0]}:{size[1]}:force_original_aspect_ratio=increase,crop={size[0]}:{size[1]}'
                decode_fps = fps if mode == 'live-mask' else ds[0]/(freeze-start)
                command([ffmpeg, '-v', 'error', '-ss', start, '-i', source, '-an', '-vf',
                         vf+f',fps={decode_fps}', '-frames:v', count, folder/'%05d.png'])
                paths = sorted(folder.glob('*.png'))
                if not paths:
                    raise ValueError(f'Failed to decode {source}')
                if mode == 'live-mask':
                    if len(paths) < count:
                        raise ValueError('live-mask source ended early; shorten durations or provide a longer clip')
                    frozen = cover(paths[ds[0]-1], size)
                else:
                    freeze_path = folder/'freeze.png'
                    command([ffmpeg, '-v', 'error', '-ss', freeze, '-i', source, '-frames:v', '1', '-vf', vf, freeze_path])
                    frozen = cover(freeze_path, size)
                prepared.append((frozen, fg, paths))
                resolved_modes.append(mode)
            else:
                with Image.open(source) as original:
                    check_canvas(resolve(shot['foreground']), ImageOps.exif_transpose(original).size)
                prepared.append((still, fg, None))
                resolved_modes.append('still-image-mask')
        silent = scratch/'silent.mp4'
        encode_args = [ffmpeg, '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}',
                       '-r', str(fps), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                       '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(silent)]
        with (scratch/'encode.log').open('w+') as log:
            proc = subprocess.Popen(encode_args, stdin=subprocess.PIPE, stderr=log)
            try:
                for index, (shot, ds) in enumerate(zip(settings, durations)):
                    motion, snap, hold, sweep = ds
                    frozen = demo_city(size, index, motion/fps, colors=colors) if args.demo else prepared[index][0]
                    fg = demo_city(size, index, foreground=True, poster=style=='legacy-poster', colors=colors) if args.demo else prepared[index][1]
                    if shot.get('foreground_style') == 'silhouette':
                        alpha = fg.getchannel('A')
                        fg = Image.new('RGBA', size, colors['ink']); fg.putalpha(alpha)
                    if style == 'city-sky':
                        assets = city_sky_assets(size, shot, font_path)
                    else:
                        final = poster_layer(size, shot, colors, index, font_path=font_path)
                        final.paste(fg, (0, 0), fg)
                        labels(final, shot, index, len(shots), colors, font_path)
                    for fi in range(sum(ds)):
                        paths = None if args.demo else prepared[index][2]
                        source_live = resolved_modes[index] == 'live-mask'
                        original = demo_city(size, index, fi/fps, colors=colors) if args.demo else (
                            cover(paths[min(fi, len(paths)-1)], size) if paths and (fi < motion or source_live) else frozen.copy())
                        if fi < motion:
                            frame = original
                        elif style == 'city-sky':
                            frame = city_sky_frame(original, fg.getchannel('A'), assets, shot, (fi-motion+1)/fps, index)
                        elif fi < motion+snap:
                            p = (fi-motion+1)/max(1, snap)
                            frame = poster_layer(size, shot, colors, index, p, font_path)
                            # A directional reveal replaces the background while the foreground stays locked.
                            edge = int(size[0]*p)
                            frame.paste(frozen.crop((edge, 0, size[0], size[1])), (edge, 0))
                            frame.paste(fg, (0, 0), fg)
                            labels(frame, shot, index, len(shots), colors, font_path)
                        else:
                            frame = final.copy()
                            if sweep and fi >= motion+snap+hold:
                                p = (fi-motion-snap-hold+1)/sweep
                                edge = int(size[0]*p)
                                draw = ImageDraw.Draw(frame)
                                if shot.get('direction', 'left') == 'right':
                                    draw.polygon([(size[0]-edge, 0), (size[0], 0), (size[0], size[1]), (size[0]-edge-size[0]*.13, size[1])], fill=colors['ink'])
                                else:
                                    draw.polygon([(0, 0), (edge+size[0]*.13, 0), (edge, size[1]), (0, size[1])], fill=colors['ink'])
                        proc.stdin.write(frame.convert('RGB').tobytes())
                proc.stdin.close()
                if proc.wait():
                    log.seek(0); raise ValueError(log.read())
            except Exception:
                proc.kill(); proc.wait()
                raise
        audio_path = resolve(audio_cfg['file']) if audio_cfg else None
        audio_status = 'provided' if audio_path else 'silent'
        if args.demo and not audio_path:
            audio_path = scratch/'original-beat.wav'
            beat_track(audio_path, duration, hits)
            audio_status = 'original_generated_percussion'
        result = scratch/'result.mp4'
        if audio_path:
            start = max(0, float(audio_cfg.get('start', 0)))
            volume = max(0, min(4, float(audio_cfg.get('volume', .85))))
            fade = max(.01, min(duration, float(audio_cfg.get('fade_out', .35))))
            af = f'volume={volume},afade=t=out:st={max(0,duration-fade)}:d={fade},apad'
            command([ffmpeg, '-v', 'error', '-i', silent, '-ss', start, '-i', audio_path,
                     '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                     '-af', af, '-t', duration, '-movflags', '+faststart', result])
        else:
            shutil.copyfile(silent, result)
        probe = json.loads(command([ffprobe, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', result]))
        thumb_w, thumb_h = 240, round(240*size[1]/size[0])
        selected = '+'.join(f'eq(n,{sample["frame"]})' for sample in contact_samples)
        command([ffmpeg, '-v', 'error', '-i', result, '-vf', f"select='{selected}',scale={thumb_w}:{thumb_h}",
                 '-fps_mode', 'vfr', scratch/'contact-%03d.png'])
        decoded = sorted(scratch.glob('contact-*.png'))
        if len(decoded) != len(contact_samples):
            raise ValueError('Final MP4 contact-frame decoding did not return all requested frames')
        sheet = Image.new('RGB', (thumb_w*len(shots), thumb_h*2), '#e9e5dc')
        for index in range(len(shots)):
            for state in range(2):
                with Image.open(decoded[index*2+state]) as thumb:
                    sheet.paste(thumb, (index*thumb_w, state*thumb_h))
        sheet.save(sidecars['contact'], quality=92)
        probe['format']['filename'] = str(output)
        sidecars['probe'].write_text(json.dumps(probe, ensure_ascii=False, indent=2))
        manifest = dict(mode='original_geometry_algorithm_test' if args.demo else 'source_asset_render', style=style,
                        reference_replication=False, audio_status=audio_status, audio_source=str(audio_path) if audio_cfg else None,
                        output=str(output), config=str(config_path), width=size[0], height=size[1], fps=fps,
                        duration=duration, frame_count=total_frames, shots=shots, frame_durations=durations,
                        foreground_modes=resolved_modes,
                        contact_sheet=str(sidecars['contact']), contact_samples=contact_samples,
                        note='city-sky: original RGB behind a fixed alpha mask, no segmentation or tracking; live-mask requires a stable camera and a sufficiently long source. freeze explicitly stops motion and decodes freeze_time separately, without exact preceding-frame alignment. Source video audio is discarded; only audio.file or demo percussion supplies audio. --demo is original geometry for algorithm checks, not a recreated reference.')
        sidecars['manifest'].write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        result.replace(output)
    print(json.dumps(dict(output=str(output), **{k:str(v) for k,v in sidecars.items()}, audio_status=audio_status), ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f'Error: {exc}')
