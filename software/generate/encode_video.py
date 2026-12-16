"""Assembles frames_4k/*.png into a 4K H.264 MP4 at 30 frames/s, with the jingle
(each GIF frame lasts 100 ms = 3 video frames).

Run:  blender -b --factory-startup -P encode_video.py      (no ffmpeg needed: Blender does the encoding)
Output: Retrotendo_boot_4K.mp4
"""
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
FRAMES = sorted((HERE / "frames_4k").glob("*.png"))
OUT = HERE / "Retrotendo_boot_4K.mp4"
REPEAT = 3                                  # 10 frames/s in the GIF -> 30 frames/s

seq = [im for im in FRAMES for _ in range(REPEAT)]
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 3840, 2160, 100
sc.render.fps, sc.render.fps_base = 30, 1
sc.frame_start, sc.frame_end = 1, len(seq)
ed = sc.sequence_editor_create()
strips = ed.strips if hasattr(ed, "strips") else ed.sequences
s = strips.new_image("frames4k", str(seq[0]), 1, 1)
for im in seq[1:]:
    s.elements.append(im.name)
SOUND = HERE.parent / "sound" / "retrotendo_jingle.wav"    # 8-bit jingle (make_jingle.py), if present
if SOUND.exists():
    strips.new_sound("jingle", str(SOUND), 2, 1)
if hasattr(sc.render.image_settings, "media_type"):
    sc.render.image_settings.media_type = "VIDEO"
sc.render.image_settings.file_format = "FFMPEG"
sc.render.ffmpeg.format = "MPEG4"
sc.render.ffmpeg.codec = "H264"
sc.render.ffmpeg.constant_rate_factor = "PERC_LOSSLESS"
sc.render.ffmpeg.ffmpeg_preset = "GOOD"
if SOUND.exists():
    sc.render.ffmpeg.audio_codec = "AAC"
    sc.render.ffmpeg.audio_bitrate = 192
    sc.render.ffmpeg.audio_channels = "STEREO"
    sc.render.ffmpeg.audio_mixrate = 48000
sc.render.filepath = str(OUT)
bpy.ops.render.render(animation=True)
print("video ->", OUT)
