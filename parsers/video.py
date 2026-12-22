from __future__ import annotations
import sys

from hytils import red, yellow

from .db import DB
from .types.video import ChapterVideo
from .types.chapter import Chapter


def get_chapter_video(k_ep: str, k_ch: Chapter) -> ChapterVideo | None:
    """Returns the target video object"""
    ch_video: ChapterVideo
    if k_ch in ('g_debut', 'g_fin'):
        ch_video = DB[k_ch]['video']

    elif k_ep == 'ep00':
        sys.exit(red("Missing episode no."))

    else:
        ch_video = DB[k_ep]['video']['target'][k_ch]

    # Do not generate clip for unused chapters
    if 'count' not in ch_video:
        print(yellow(f"warning: no \'count\' in {k_ep}:{k_ch} -> no scenes"))
        return None

    if ch_video['count'] <= 0:
        return None

    return ch_video






