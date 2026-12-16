"""Make a silent, original-left gameplay reel from paired KJK fixed-clock films."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile


def film(path, fps):
    header, *times = path.with_suffix('.txt').read_text().splitlines()
    w, h = map(int, header.split('x'))
    if (not times or w * 9 != h * 16 or path.stat().st_size != w*h*3*len(times)
            or any(abs(int(t) - i*1000/fps) >= 1 for i, t in enumerate(times))):
        raise ValueError(f'Expected 16:9 RGB24 film with fixed {fps} fps timestamps at {path}')
    return header, times


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shot', nargs=3, metavar=('LABEL', 'OFF.rgb', 'ON.rgb'),
                        action='append', required=True)
    parser.add_argument('--fps', type=int, default=60, choices=range(16, 121), metavar='FPS')
    parser.add_argument('--skip', type=int, default=0, help='Discard this many warm-up frames per shot')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or args.out.suffix != '.mp4':
        parser.error('Choose a new .mp4 destination')
    ff = ['ffmpeg', '-nostdin', '-n', '-v', 'error']
    with tempfile.TemporaryDirectory() as folder:
        listing = Path(folder) / 'shots.txt'
        clips = []
        for i, (label, original, remaster) in enumerate(args.shot, 1):
            if not re.fullmatch('[a-zA-Z0-9 ._-]{1,48}', label):
                parser.error('Use short alphanumeric shot names')
            dims, times = film(Path(original), args.fps)
            if (film(Path(remaster), args.fps) != (dims, times)
                    or not 0 <= args.skip < len(times)):
                parser.error(f'Check duration, dimensions and warm-up for {label}')
            inputs = []
            for path in (original, remaster):
                inputs.extend(['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', dims,
                               '-framerate', str(args.fps), '-i', path])
            graph = (f'[0:v][1:v]hstack,trim=start_frame={args.skip},setpts=PTS-STARTPTS,'
                     'scale=2560:720:flags=lanczos,pad=2560:808:0:88:color=0x10161e,'
                     'drawbox=x=1279:y=88:w=2:h=720:t=fill:color=0x10161e')
            for title, x, color in [('ORIGINAL   /   REMASTER OFF', '36', 'dbe4ee'),
                                    ('REMASTER ON', '1316', '74ddd6'),
                                    (f'{i:02}    {label}', 'w-tw-36', 'f5cb91')]:
                graph += (f",drawtext=font=Sans:text='{title}':fontsize=30:"
                          f"fontcolor=0x{color}:x={x}:y=(88-th)/2")
            clip = Path(folder) / f'{i}.mp4'
            subprocess.run(ff + inputs + ['-filter_complex', graph, '-an', '-pix_fmt', 'yuv420p',
                           '-c:v', 'libx264', '-threads', '6', '-preset', 'veryfast', '-crf', '16',
                           str(clip)], check=True)
            clips.append(f"file '{clip.name}'\n")
        listing.write_text(''.join(clips))
        subprocess.run(ff + ['-f', 'concat', '-i', str(listing), '-c', 'copy',
                             '-movflags', '+faststart', str(args.out)], check=True)


if __name__ == '__main__':
    main()
