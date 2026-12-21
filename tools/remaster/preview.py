"""Run a remaster preview with the same settings as the review cameras."""

import os
import sys


def settings(profile):
    if profile not in ('full', 'half', 'off'):
        raise ValueError('Set KJK_PREVIEW_RT to full, half or off')
    rays = 'off' if profile == 'off' else 'on'
    return dict(
        KJK_LIGHTING='enhanced', KJK_PBR='1', KJK_AA='taa',
        KJK_AO='high', KJK_PHASE5='on', KJK_CONTACT_SHADOWS='on',
        KJK_VOLUMETRICS='ultra' if rays == 'on' else 'high',
        KJK_VOLUMETRICS_STRENGTH='1.0',
        KJK_SSR='half' if profile == 'half' else 'full',
        KJK_RAYS=rays, KJK_RT=rays, KJK_PHASE6=rays,
        KJK_RT_DIRECT='all' if rays == 'on' else 'off',
        KJK_RTGI=rays, KJK_RT_REFLECTIONS=rays,
    )


def configure(env):
    if env.get('KJK_ROOM_ART_CUES') == '':
        del env['KJK_ROOM_ART_CUES']
    # Preserve explicit low-level switches for isolated diagnostics.
    profile = env.get('KJK_PREVIEW_RT')
    if profile:
        env.update(settings(profile))
    else:
        disabled = any(env.get(key) in ('0', 'false', 'off') for key in ('KJK_RAYS', 'KJK_RT', 'KJK_PHASE6'))
        for key, value in settings('off' if disabled else 'full').items():
            env.setdefault(key, value)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('Usage: python3 preview.py <kjk executable> [arguments...]')
    try:
        configure(os.environ)
    except ValueError as error:
        sys.exit(str(error))
    os.execvp(sys.argv[1], sys.argv[1:])
