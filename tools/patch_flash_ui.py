#!/usr/bin/env python3
"""Patch the iPhone 5 HUD movie for better touch target size on tall phones.

The game uses a 1136x640 Flash layout and scales controls to the smaller
screen-axis ratio. On a 19.5:9 iPhone display this makes the virtual controls
noticeably smaller than their authored size. This patch enlarges the two
interactive movement pads by 12%, preserving their bottom-left anchor and
scaling their tutorial overlays with them.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

METHOD_ANCHOR = "      public function ROOT_getFlaHeight() : *"
SCALE_CALL_ANCHOR = (
    "         this.scaleByMinRatio(this.Vpadmove,this.rScaleRatioX,"
    "this.rScaleRatioY,0,this.ROOT_getFlaHeight(),0,0);"
)
PATCH_MARKER = "TASM2_TOUCH_TARGET_SCALE_112"

METHOD_SOURCE = """      // TASM2_TOUCH_TARGET_SCALE_112: keep movement controls finger-friendly on tall displays.
      public function scaleTouchControl(param1:Object, param2:Number, param3:Number, param4:Number) : void
      {
         var originalX:Number = param1.x;
         var originalY:Number = param1.y;
         param1.width *= param2;
         param1.height *= param2;
         param1.x = param3 + (originalX - param3) * param2;
         param1.y = param4 + (originalY - param4) * param2;
      }

"""

CALL_SOURCE = """
         // TASM2_TOUCH_TARGET_SCALE_112
         this.scaleTouchControl(this.Dpad,1.12,0,this.rHeight);
         this.scaleTouchControl(this.Vpadmove,1.12,0,this.rHeight);
         this.scaleTouchControl(this.Tutorial.Tutorial_0,1.12,0,this.rHeight);
         this.scaleTouchControl(this.Tutorial.Tutorial_18,1.12,0,this.rHeight);
         this.scaleTouchControl(this.Rbt,1.12,this.rWidth,this.rHeight);
         this.scaleTouchControl(this.Skill,1.12,this.rWidth,this.rHeight);
         this.scaleTouchControl(this.Tutorial.Tutorial_20,1.12,this.rWidth,this.rHeight);
         this.scaleTouchControl(this.Tutorial.Tutorial_21,1.12,this.rWidth,this.rHeight);
         this.scaleTouchControl(this.Tutorial.Tutorial_Skill,1.12,this.rWidth,this.rHeight);"""

def patch_source(source: str) -> str:
    if PATCH_MARKER in source:
        raise ValueError("ActionScript source is already patched")
    if source.count(METHOD_ANCHOR) != 1:
        raise ValueError("Could not uniquely locate ROOT_getFlaHeight method")
    if source.count(SCALE_CALL_ANCHOR) != 1:
        raise ValueError("Could not uniquely locate Vpadmove scaling call")
    source = source.replace(METHOD_ANCHOR, METHOD_SOURCE + METHOD_ANCHOR, 1)
    source = source.replace(SCALE_CALL_ANCHOR, SCALE_CALL_ANCHOR + CALL_SOURCE, 1)
    if source.count("scaleTouchControl(this.Dpad,1.12") != 1:
        raise ValueError("D-pad enlargement insertion did not validate")
    if source.count("scaleTouchControl(this.Vpadmove,1.12") != 1:
        raise ValueError("Virtual-pad enlargement insertion did not validate")
    return source

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_directory", type=Path)
    args = parser.parse_args()
    matches = list(args.source_directory.rglob("Iphone5_Ingame_fla/MainTimeline.as"))
    if len(matches) != 1:
        raise SystemExit(f"Expected one Iphone5_Ingame MainTimeline.as, found {len(matches)}")
    path = matches[0]
    original = path.read_text(encoding="utf-8")
    patched = patch_source(original)
    path.write_text(patched, encoding="utf-8")
    print(f"Patched {path}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
