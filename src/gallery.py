"""Package the published JSNES captures. Run from the repository root."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess

from PIL import Image

CAPTURES = Path('build/gallery')
MEDIA = Path('media/builds')
BUILDS = [
    ('mmc3', 'MMC3', 'release/sluice-of-life.nes', ''),
    ('mmc5', 'MMC5', 'release/sluice-of-life-mmc5.nes', '?edition=mmc5'),
    ('classic3', 'MMC3 Optimized', 'release/sluice-of-life-mmc3-optimized.nes', '?edition=classic3'),
    ('classic5', 'MMC5 Optimized', 'release/sluice-of-life-mmc5-optimized.nes', '?edition=classic5'),
    ('packer', 'Tile packer', 'web/experimental-packer.bin', '?edition=packer'),
]
# The three paired modes share one cartridge image.
BUILDS.extend([
    ('fx128', 'FX 128', 'web/fx-paired.bin', '?edition=fx&columns=128&detail=paired'),
    ('vector', 'Vector · 192 columns', 'web/fx-paired.bin', '?edition=fx&columns=vector&detail=paired'),
    ('vector-plus', 'Vector Plus · 256 columns', 'web/fx-paired.bin', '?edition=fx&columns=vector-plus&detail=paired'),
    ('depth', 'FX Depth · 128 × 96', 'web/fx-depth.bin', '?edition=fx&columns=128&detail=depth'),
    ('turbo', 'FX Turbo · 96 × 64', 'web/fx-turbo.bin', '?edition=fx&columns=96&detail=turbo'),
])
for key, title in [
    ('paired', 'Paired ray processors'), ('step', 'Hardware ray stepping'),
    ('stream', 'Streaming circuit'), ('circuit', 'Blocking circuit'),
    ('combined', 'Hidden skip + visibility'), ('visibility', 'Visibility clipping'),
    ('skip', 'Hidden floor skip'), ('both', '64 rows + textures'),
    ('uv', '32 rows + textures'), ('64', '64 rows'),
    ('fx', 'Original adaptive FX'),
]:
    suffix = '' if key == 'fx' else '-' + key
    detail = '' if key == 'fx' else '&detail=' + key
    BUILDS.append((key, title, f'web/fx{suffix}.bin', '?edition=fx&columns=adaptive' + detail))
for width in (32, 48, 64, 96, 128, 192, 256):
    BUILDS.append((f'fx-{width}', f'FX · {width} columns', 'web/fx.bin', f'?edition=fx&columns={width}'))

POSES = ['Spillway head', 'Under the bridge', 'On the bridge', 'Floodgate shut',
         'Floodgate open', 'Mirror and reflected drone', 'Lift at the upper dock', 'Window shutter']


def capture(key, rom, query):
    env = dict(os.environ, SLUICE_GALLERY='1', SLUICE_ROM=str(Path(rom).resolve()),
               SLUICE_PACKER='1' if key == 'packer' else '0',
               SLUICE_FX=query.split('columns=')[-1].split('&')[0] if 'columns=' in query else '',
               SLUICE_LOCK_WIDTH='')
    if key in ('fx128', 'depth', 'turbo'):
        env['SLUICE_FX'] = 'adaptive'
        env['SLUICE_LOCK_WIDTH'] = '96' if key == 'turbo' else '128'
    env.pop('SLUICE_ROTATIONS', None)
    subprocess.run(['node', 'src/record_showcase.cjs', CAPTURES / key, 'final'], env=env, check=True)


def export(key, title, rom, query):
    source = CAPTURES / key
    output = MEDIA / key
    output.mkdir(parents=True, exist_ok=True)
    data = json.loads((source / 'showcase.json').read_text())
    assert (source / 'video.rgb').stat().st_size == data['frames'] * 256 * 240 * 3
    for pose in POSES:
        name = pose.lower().replace(' ', '-')
        with Image.open(source / f'pose-{name}.ppm') as image:
            assert image.size == (256, 240)
            image.save(output / f'{name}.png', optimize=True)
    video = output / 'gameplay.mp4'
    subprocess.run([
        'ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
        '-video_size', '256x240', '-framerate', '60.0988', '-i', source / 'video.rgb',
        '-f', 's16le', '-ar', '48000', '-ac', '2', '-i', source / 'audio.s16',
        '-vf', 'scale=768:720:flags=neighbor,setsar=1', '-c:v', 'libx264', '-threads', '3',
        '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
        '-movflags', '+faststart', '-shortest', video,
    ], check=True)
    print(key, video.stat().st_size, flush=True)
    return dict(id=key, name=title, play='./'+query, binary=rom,
                sha256=hashlib.sha256(Path(rom).read_bytes()).hexdigest())


def write_index(builds):
    lines = [
        '# Sluice of Life screenshots and videos', '',
        '[Compare scenes in the browser](https://imperishableneet.github.io/sluice-of-life/gallery.html) · '
        '[Watch all 28 configurations](../all-builds.mp4)', '',
        'Each build has eight 256×240 screenshots. Select the bridge image to open the full set.', '',
        '| Build | Bridge deck | Gameplay |',
        '| --- | --- | --- |',
    ]
    for build in builds:
        key = build['id']
        title = build['name']
        lines.append(f'| {title} | [![{title} on the bridge]({key}/on-the-bridge.png)]({key}/) | '
                     f'[Video]({key}/gameplay.mp4) |')
    (MEDIA / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', action='store_true', help='Run JSNES before exporting each build')
    parser.add_argument('keys', nargs='*', help='Export only these builds, leaving the manifest alone')
    args = parser.parse_args()
    builds = []
    for entry in BUILDS:
        if args.keys and entry[0] not in args.keys:
            continue
        if args.capture:
            capture(entry[0], entry[2], entry[3])
        builds.append(export(*entry))
    if not args.keys:
        write_index(builds)
        (MEDIA / 'gallery.json').write_text(
            json.dumps(dict(poses=POSES, builds=builds), indent=2, ensure_ascii=False) + '\n',
            encoding='utf-8', newline='\n')
