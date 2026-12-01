"""Fixed locations (heavy media stays out of git)."""
import os
ROOT = os.environ.get('SFV_ROOT', '/home/user/joshua-reels')
FONTS = f'{ROOT}/fonts'
SFX = f'{ROOT}/sfx'
RAW = f'{ROOT}/raw'
BROLL = f'{ROOT}/broll/clean'
W, H, FPS, SR = 1080, 1920, 30, 48000
