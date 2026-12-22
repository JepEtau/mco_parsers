from __future__ import annotations
from copy import deepcopy
import logging
import sys
from pprint import pprint, pformat
import warnings

from hytils import darkgrey, lightblue, lightcyan, lightgreen, lightgrey, red, yellow

from .video_target import get_video_chapter_frame_count
from .db import DB
from .helpers import get_frame_rate
from .logger import parsers_logger as log
from denc import (
    frame_to_ms,
    ms_to_frame,
)
from .types.audio import ChapterAudio
from .types.chapter import Chapter
from .types.video import ChapterVideo
from .types.effect import Effect
from .types.effects import Effects
from .types.src_scene import SrcScene
from .types.scene import Scene



def consolidate_av_tracks(k_ep, k_ch: Chapter = '') -> None:
    fps = get_frame_rate()

    log.debug(lightgreen(f"consolidate_av_tracks: {k_ep}"))
    K_EP_DEBUG, K_CHAPTER_DEBUG = '', ''
    # K_EP_DEBUG = 'ep05'
    # K_CHAPTER_DEBUG = 'prec'
    try:
        db_video = DB[k_ep]['video']['target']
        db_audio = DB[k_ep]['audio']
    except:
        sys.exit(f"consolidate_av_tracks: error, audio or video does not exist in {k_ep}:common")

    # !!!! FR language only

    # prec
    #---------------------------------------------------------------------------
    k_ch = 'prec'
    ch_audio: ChapterAudio = db_audio[k_ch]
    ch_video: ChapterVideo = db_video[k_ch]
    if ch_audio['duration']:
        audio_count = check_audio_duration_multiple_of_frames(ch_audio)
        ch_audio['count'] = audio_count
        video_count = ch_video['count']

        if video_count > audio_count:
            # raise ValueError(red(f"{k_ep}:{k_ch} too many frames ({video_count} > {audio_count})"))
            pass

        elif audio_count > video_count:
            log.debug(yellow(f"[W] {k_ep}:{k_ch} add loop and fadeout {audio_count} > {video_count}"))
            add_loop_and_fadeout_effect(ch_video, ch_audio, k_ep, k_ch)

        else:
            consolidate_last_scene_effect(ch_video)

    # episode
    #---------------------------------------------------------------------------
    k_ch = 'episode'
    # audio/video targets:
    ch_audio: ChapterAudio = db_audio[k_ch]
    ch_video: ChapterVideo = db_video[k_ch]

    audio_count = check_audio_duration_multiple_of_frames(ch_audio)
    ch_audio['count'] = audio_count
    video_count = ch_video['count']

    k_ed_audio_src = db_audio['src']['k_ed']

    log.debug(
        f"{lightcyan('----------------- Consolidate A/V tracks ------------------')}\n"
        f"k_ed_audio_src: {k_ed_audio_src}\n"
        f"chapter: {k_ch}\n"
        f"  - audio_count: {ch_audio['count']}\n"
        f"  - audio_duration: {ch_audio['duration']}\n"
        f"  - video_count : {video_count}\n"
        f"  - video_count (rounded): {ch_video['count']}\n"
    )


    #   episode: 1st scene
    #---------------------------------------------------------------------------
    log.debug(lightblue(f"{k_ep}:{k_ch} First scene"))
    # First scenes
    #   Let's use the first 3 scenes because sometimes replaced by other edition
    #   and nb of frames might differ. e.g. episode 1
    e_s0_vcount: int = sum(
        [ch_video['scenes'][i]['src'].frame_count() for i in range(3)]
    )
    e_s0_acount: int = (
        DB[k_ep]['video'][k_ed_audio_src]['episode']['scenes'][3]['start']
        - ms_to_frame(ch_audio['start'], fps)
    )
    log.debug(f"Target: episode, 3 first scene video count: {e_s0_vcount}, must be {e_s0_acount}")

    if e_s0_vcount > e_s0_acount:
        log.debug(yellow(f"[W] {k_ep}:{k_ch} first scenes are too long ({e_s0_vcount} > {e_s0_acount})"))
        to_remove: int = e_s0_vcount - e_s0_acount

        # Too many frames, add silence and fadein only for episode 1
        # (no prec)
        if db_video['prec']['count'] <= 0:
            avsync: int = to_remove // 2
            log.debug(f"    add silence, use avsync: {avsync}")
            ch_audio['avsync'] = 1000. * avsync / fps
            ch_audio['count'] += avsync
            to_remove -= avsync

        log.debug(f"   remove frames and fadein: {to_remove}")
        src_scene: Scene = ch_video['scenes'][0]['src'].primary_scene()
        src_scene.start += to_remove
        src_scene.count -= to_remove
        ch_video['scenes'][0]['dst']['count'] -= to_remove

        ch_video['count'] -= to_remove
        if 'effects' not in ch_video:
            ch_video['effects'] = Effects()
        fadein_effect = Effect(name='fadein', loop=0, fade=to_remove)
        ch_video['effects'].append(fadein_effect)

        # move from ch_video to scene ?
        # src_scene.effects = Effects(fadein_effect)

    elif e_s0_vcount < e_s0_acount:
        loop_count = e_s0_acount - e_s0_vcount
        # minimum between diff and 2.5s
        fade = min(loop_count, int(2.5 * fps))
        if 'effects' not in ch_video:
            log.debug(red("TODO: add default effects in chapter"))
            raise
            ch_video['effects'] = Effects()

        if e := ch_video['effects'].get_effect('fadein'):
            fade = e.fade
            ch_video['effects'].remove_effect('fadein')

        ch_video['effects'].append(
            Effect(
                name='loop_and_fadein',
                loop=loop_count,
                fade=fade,
            )
        )
        video_count += loop_count
        ch_video['count'] += loop_count
        log.debug(f"Fade in and loop at the beginning of the episode: {loop_count}, fade={fade}")

        warnings.warn(red(f"Fade in and loop at the beginning of the episode: {loop_count}, fade={fade}"))

    video_count = ch_video['count']
    audio_count = ch_audio['count']

    #   episode: last scene
    #---------------------------------------------------------------------------
    log.debug(
        f"{lightblue(f'{k_ep}:{k_ch} Last scene')}\n"
        f" before\n"
        f"  - audio count: {ch_audio['count']}\n"
        f"  - video count: {ch_video['count']}"
    )
    if video_count > audio_count:
        # raise ValueError(red(f"{k_ep}:{k_ch} too many frames"))
        warnings.warn(red(f"{k_ep}:{k_ch} too many frames"))
        to_remove: int = video_count - audio_count
        log.debug(f"    remove frames: {to_remove}")
        last_src_scene: SrcScene = ch_video['scenes'][-1]
        src_scene: Scene = last_src_scene['src'].primary_scene()
        src_scene.count -= to_remove
        last_src_scene['dst']['count'] -= to_remove
        ch_video['count'] -= to_remove

    elif audio_count > video_count:
        last_scene: Scene = ch_video['scenes'][-1]
        add_loop_and_fadeout_effect(ch_video, ch_audio, k_ep, k_ch)
        if log.isEnabledFor(logging.DEBUG):
            log.debug(f"    add loop and fadeout")
            log.debug(pformat(last_scene))
        warnings.warn("    add loop and fadeout")
            # raise

    else:
        consolidate_last_scene_effect(ch_video)

    log.debug(
        f"After:\n"
        f"  - audio count: after: {ch_audio['count']}\n"
        f"  - video count: after: {ch_video['count']}"
    )

    # Report chapter effects (fadein) in first scene
    consolidate_first_scene_effect(ch_video=ch_video)

    log.debug(f"  -> video_count: {ch_video['count']}")
    consolidate_silence(ch_video, ch_audio)

    log.debug(lightcyan(f"-----------------------------------------------------------"))



    # g_asuivre
    #---------------------------------------------------------------------------
    if db_audio['asuivre']['duration'] > 0:
        if db_video['asuivre']['count']:
            log.debug(lightblue(f"{k_ep}:{k_ch} g_asuivre"))
            k_ch = 'g_asuivre'
            ch_audio: ChapterAudio = db_audio[k_ch]
            ch_video: ChapterVideo = db_video[k_ch]
            audio_count = check_audio_duration_multiple_of_frames(ch_audio)
            ch_audio['count'] = audio_count
            ch_video['count'] = ch_audio['count']
            last_scene: Scene = ch_video['scenes'][-1]
            last_scene['effects'] = Effects([
                Effect(
                    name='loop',
                    f_ref=last_scene['src'].last_frame_no(),
                    loop=ch_video['count'] - 1
                )
            ])
            last_scene['dst']['count'] = ch_video['count']
            log.debug(f"  video count: {last_scene['dst']['count']}")
            if k_ep == K_EP_DEBUG:
                if log.isEnabledFor(logging.DEBUG):
                    log.debug(f"\ndb_video: %s:\n--------------------------------------" % (k_ch))
                    log.debug(pformat(ch_video))

    # asuivre
    #---------------------------------------------------------------------------
    if db_audio['asuivre']['duration'] > 0:
        k_ch = 'asuivre'
        ch_audio: ChapterAudio = db_audio[k_ch]
        ch_video: ChapterVideo = db_video[k_ch]
        audio_count = check_audio_duration_multiple_of_frames(ch_audio)
        ch_audio['count'] = audio_count
        video_count = ch_video['count']

        log.debug(lightblue(f"{k_ep}:{k_ch}"))
        log.debug(f" before")
        log.debug(f"  - audio count: {ch_audio['count']}")
        log.debug(f"  - video count: {ch_video['count']}")

        if audio_count > video_count:
            log.debug("add_loop_and_fadeout_effect")
            add_loop_and_fadeout_effect(ch_video, ch_audio, k_ep, k_ch)

        elif video_count > audio_count:
            # raise ValueError(red(f"{k_ep}:{k_ch} too many frames: {video_count} > {audio_count}"))
            warnings.warn(red(f"{k_ep}:{k_ch} too many frames: {video_count} > {audio_count}"))

        else:
            log.debug("consolidate_last_scene_effect")
            consolidate_last_scene_effect(ch_video)

        log.debug(
            f"After:\n"
            f" - audio count: after: {ch_audio['count']}\n"
            f" - video count: after: {ch_video['count']}\n"
        )
        consolidate_silence(ch_video, ch_audio)
        log.debug(lightcyan(f"-----------------------------------------------------------"))


    # g_doc
    #---------------------------------------------------------------------------
    k_ch = 'g_doc'
    ch_audio: ChapterAudio = db_audio[k_ch]
    ch_video: ChapterVideo = db_video[k_ch]

    ch_audio['count'] = ms_to_frame(ch_audio['duration'], fps)
    last_scene = ch_video['scenes'][-1]

    log.debug(lightblue(f"{k_ep}:{k_ch}"))

    if ch_audio['count'] > ch_video['count']:
        # Use last frame to loop
        loop_start = last_scene['src'].last_frame_no()
        loop_count = ch_audio['count'] - ch_video['count']
        log.debug(
            f"{darkgrey(f"[I] Loop on last frame: {loop_count}")}\n"
            f"{k_ch}: loop, last frame={loop_start}, {loop_count} frames"
        )
        last_scene['effects'] = Effects([
            Effect(
                name='loop',
                f_ref=loop_start,
                loop=loop_count
            )
        ])
        last_scene['dst']['count'] += loop_count

    elif ch_video['count'] > ch_audio['count']:
        # Remove some frames: patch src
        to_remove: int = ch_video['count'] - ch_audio['count']
        log.debug(f"{k_ch}: remove {to_remove} frames")
        last_scene['src'].last_scene().count -= to_remove
        last_scene['dst']['count'] = last_scene['src'].last_scene().count

    else:
        log.debug(darkgrey(f"[I] Same duration: {ch_video['count']}f"))

    ch_video['count'] = ch_audio['count']


    # doc
    #---------------------------------------------------------------------------
    k_ch = 'doc'
    ch_audio: ChapterAudio = db_audio[k_ch]
    ch_video: ChapterVideo = db_video[k_ch]
    audio_count = check_audio_duration_multiple_of_frames(ch_audio)
    ch_audio['count'] = audio_count
    video_count = get_video_chapter_frame_count(k_ep, k_ch)

    log.debug(
        f"{lightblue(f"{k_ep}:{k_ch}")}\n"
        f" Before:\n"
        f"  - audio count: {ch_audio['count']}\n"
        f"  - video count: {ch_video['count']}\n"
    )
    if audio_count > video_count:
        add_loop_and_fadeout_effect(ch_video, ch_audio, k_ep, k_ch)
        raise ValueError("must not loop and fadeout")

    elif video_count > audio_count:
        # Remove frames
        # Patch Source frames: verify that the number of frames to extract is correct
        last_scene: Scene = ch_video['scenes'][-1]
        log.debug(red("patch last scene:"), f"last scene frame count: {last_scene['src'].frame_count()}")
        to_remove: int = video_count - audio_count
        log.debug(f"  to_remove: {to_remove}")
        last_scene['dst']['count'] -= to_remove
        last_scene['src'].last_scene().count -= to_remove
        log.debug(f"-> frame count: {last_scene['src'].frame_count()}")
        ch_video['count'] = ch_audio['count']
        # raise ValueError(f"remove frames")
        warnings.warn(red(f"removing frames to be validated"))

    if video_count == audio_count:
        consolidate_last_scene_effect(ch_video)


    log.debug(
        f" After\n"
        f"  - audio count: after: {ch_audio['count']}\n"
        f"  - video count: after: {ch_video['count']}\n"
    )

    consolidate_silence(ch_video, ch_audio)
    log.debug(lightcyan(f"-----------------------------------------------------------"))





def consolidate_av_tracks_g_debut_fin(k_ch: Chapter) -> None:
    """This function compares the audio and video tracks of a generique
    It aligns these 2 durations by:
    - adding silences
    - adding frames (loop, loop and fadeout)
    """
    log.debug(darkgrey(f"[I] consolidate_av_tracks_g_debut_fin: {k_ch}"))
    log.debug(f"  language: {DB[k_ch]['audio']['lang']}")
    frame_rate = get_frame_rate()
    if k_ch not in ('g_debut', 'g_fin'):
        return

    # video and audio tracks
    ch_video: ChapterVideo = DB[k_ch]['video']
    ch_audio: ChapterAudio = DB[k_ch]['audio']

    # Get nb of frames for the video track
    video_count: int = get_video_chapter_frame_count(k_ep='', k_ch=k_ch)

    # # Align video track to a multiple of seconds
    # ch_video['count'] = int(fps * int(1 + ch_video['count'] / fps))
    # if video_count != ch_video['count']:
    #     ch_video['silence'] = ch_video['count'] - video_count

    # Get the duration in ms
    audio_duration = ch_audio['duration']
    if 'avsync' in ch_audio:
        audio_duration += ch_audio['avsync']

    # Add silence because audio track is generated with this
    if 'silence' in ch_audio:
        audio_duration += ch_audio['silence']
    else:
        log.debug(ch_audio)
        raise

    log.debug(f"  audio duration (silence included): {audio_duration/1000:.03f}s")
    initial_audio_count = ms_to_frame(audio_duration, frame_rate)
    log.debug(f"  audio count: {initial_audio_count}")

    # Align audio track to a multiple of seconds
    rounded_audio_duration = 1000 * int(1 + float(audio_duration)/1000)
    audio_count = ms_to_frame(rounded_audio_duration, frame_rate)
    log.debug(f"rounded audio count: {audio_count}")
    if frame_to_ms(audio_count, frame_rate) != audio_duration:
        ch_audio['segments'].append({
            'start': 0,
            'end': 0,
            'silence': frame_to_ms(audio_count, frame_rate) - audio_duration
        })

    # Update audio duration and nb of frames
    ch_audio['count'] = audio_count
    ch_audio['duration'] = frame_to_ms(audio_count, frame_rate)


    log.debug(lightcyan(f"----------------- Consolidate A/V tracks ------------------"))
    log.debug(f"chapter: {k_ch}")
    log.debug(f"  - audio_count: {ch_audio['count']}")
    log.debug(f"  - audio_duration: {ch_audio['duration']}")
    log.debug(f"  - video_count : {video_count}")
    log.debug(f"  - video_count (rounded): {ch_video['count']}")
    # plog.debug(db_video)

    # Align audio and video duration
    scenes: list[Scene] = ch_video['scenes']
    ch_video['silence'] = ms_to_frame(ch_audio['silence'], frame_rate)
    ch_video['silence'] += (audio_count - initial_audio_count)

    video_and_silence_count = ch_video['count'] + ch_video['silence']

    log.debug(f"  video + silence: {video_and_silence_count} vs audio_count: {audio_count}")
    # raise

    # The following consildation are done for g_debut/g_fin
    # because g_reporatge/g_asuivre video count uses audio count
    if audio_count > video_and_silence_count:
        # Frames shall be added: use the loop effect for this
        last_scene: Scene = scenes[-1]
        frame_no = last_scene['src'].last_frame_no()
        log.debug(f"  -> add video frames, video({video_and_silence_count}) < audio ({audio_count})")
        loop_count = audio_count - video_and_silence_count

        fade: int = 25
        if (effect := ch_video['effects'].get_effect('fadeout')):
            fade = effect.fade

        if 'effects' not in last_scene:
            last_scene['effects'] = Effects()

        # Transform the fadeout effect in loop_and_fadeout
        if effect := last_scene['effects'].get_effect('fadeout'):
            warnings.warn(red("consolidate_av_tracks_g_debut_fin - verify this"))
            effect.name = 'loop_and_fadeout'
            effect.f_ref = frame_no
            effect.loop = loop_count
            effect.fade = fade

        else:
            last_scene['effects'].append(
                Effect(
                    name='loop_and_fadeout',
                    f_ref=frame_no,
                    loop=loop_count,
                    fade=fade,
                )
            )

        last_scene['dst']['count'] += loop_count
        ch_video['count'] += loop_count
        log.debug(f"  -> video_count: {ch_video['count']}")
        log.debug(lightcyan(f"-----------------------------------------------------------"))


    elif video_and_silence_count > audio_count:
        # Add silence to the audio track by adding a new segment
        raise
        log.debug(f"  -> add audio silence, video({video_and_silence_count}) > audio ({audio_count})")
        video_duration = frame_to_ms(video_and_silence_count, frame_rate)
        audio_duration = ch_audio['duration']
        silence_duration = video_duration - audio_duration
        ch_audio['segments'].append({
            'start': 0,
            'end': 0,
            'silence': silence_duration,
        })
        ch_audio['count'] = ch_video['count']
        ch_audio['duration'] += silence_duration

        log.debug(f"  -> audio: {ch_audio['count']}")

        if (effect := ch_video['effects'].get_effect('fadeout')):
            raise NotImplementedError("fadeout for g_debut/g_fin")
            last_scene: Scene = scenes[-1]
            frame_no = last_scene['src'].last_frame_no() - effect.fade
            if 'effect' not in last_scene:
                last_scene['effects'] = Effects()
            last_scene['effects'].append(
                Effect(
                    name='fadeout',
                    f_ref=frame_no,
                    loop=0,
                    fade=effect.fade
                )
            )
        log.debug(lightcyan(f"-----------------------------------------------------------"))


    elif video_count == audio_count:
        log.debug(f"  - audio = video = {audio_count}")
        consolidate_last_scene_effect(ch_video=ch_video)


    # Report chapter effects (fadein) in first scene, there is no loop in generiques
    consolidate_first_scene_effect(ch_video=ch_video)


    if 'silence' in ch_audio and ch_audio['silence']:
        ch_video['silence'] = ch_audio['count'] - ch_video['count']
        log.debug(f"add silence: {ch_video['silence']}")
        # raise


def check_audio_duration_multiple_of_frames(ch_audio: ChapterAudio) -> int:
    fps = get_frame_rate()
    audio_duration: float = ch_audio['duration']
    audio_count = ms_to_frame(audio_duration, fps)
    audio_count_rounded = float(int((audio_duration * fps / 1000) + 0.5))
    audio_count_float = (audio_duration * fps / 1000)
    if audio_count_float != audio_count_rounded:
        raise ValueError(f"consolidate_av_tracks: correct or remove this (add an audio segment), {k_ep}:{k_ch}")
        # Add silence to the latest segment
        s = ch_audio['segments'][-1]
        silence = int(((audio_count_rounded - audio_count_float) * 1000 / fps) + 0.5)
        if 'segments' in s.keys():
            s['silence'] += silence
        else:
            s['silence'] = silence

        ch_audio['duration'] = int(audio_count_rounded * 1000 / fps)
        audio_count = audio_count_rounded
        warnings.warn(f"consolidate_av_tracks: {k_ep}:{k_ch}: add a silence to round the audio duration: {silence}")
    return audio_count


def add_loop_and_fadeout_effect(
    ch_video: ChapterVideo,
    ch_audio: ChapterAudio,
    k_ep: str, k_ch: Chapter
):
    # Frames shall be added: use the loop (and fadeout) effect for this
    video_count = ch_video['count']
    audio_count = ch_audio['count']
    log.debug(
        f"{lightgrey(f"\t{k_ep}:{k_ch}: ")}\n"
        f"video({video_count}) < audio ({audio_count}): add video frames"
    )
    last_scene: Scene = ch_video['scenes'][-1]
    loop_count: int = audio_count - video_count

    # Reuse part's fade if already defined in config files
    ch_fade: int = 0
    if ch_video['effects'].has_effect('fadeout'):
        ch_fade = ch_video['effects'].get_effect('fadeout').fade
    last_scene['effects'] = Effects([
        Effect(
            name='loop_and_fadeout',
            f_ref=last_scene['src'].last_frame_no(),
            loop=loop_count,
            fade=max(ch_fade, min(loop_count, 25))
        )
    ])
    last_scene['dst']['count'] += loop_count
    ch_video['count'] += loop_count




def consolidate_last_scene_effect(ch_video: ChapterVideo) -> None:
    # Get fadeout from chapter and put it in last scene
    if ch_effect := ch_video['effects'].get_effect('fadeout'):
        last_scene: Scene = ch_video['scenes'][-1]
        last_scene['effects'] = Effects([
            Effect(
                name='fadeout',
                f_ref=last_scene['dst']['count'] - ch_effect.fade,
                fade=ch_effect.fade
            )
        ])
        log.debug(darkgrey(f"[I] add fadeout effect: {ch_effect.fade}"))



def consolidate_first_scene_effect(ch_video: ChapterVideo) -> None:
    if ch_effect := ch_video['effects'].get_effect('fadein'):
        first_scene: Scene = ch_video['scenes'][0]
        if 'effects' not in first_scene:
            first_scene['effects'] = Effects()
        effect = deepcopy(ch_effect)
        effect.f_ref = first_scene['src'].first_frame_no()
        first_scene['effects'].append(effect)

    elif ch_effect := ch_video['effects'].get_effect('loop_and_fadein'):
        first_scene: Scene = ch_video['scenes'][0]
        if 'effects' not in first_scene:
            first_scene['effects'] = Effects()
        effect = deepcopy(ch_effect)
        effect.f_ref = first_scene['src'].first_frame_no()
        first_scene['effects'].append(effect)



def consolidate_silence(
    ch_video: ChapterVideo,
    ch_audio: ChapterVideo,
) -> None:
    if 'silence' in ch_audio and ch_audio['silence']:
        ch_video['silence'] = ms_to_frame(
            ch_audio['silence'], frame_rate=get_frame_rate()
        )
        log.debug(darkgrey(f"[I] add silence: {ch_video['silence']}"))
