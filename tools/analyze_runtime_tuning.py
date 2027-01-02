#!/usr/bin/env python3
"""Enumerate camera, frame-rate, and touch-control strings and ARM64 references."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from machoscan import Bin

binary = os.environ.get("TASM2_BIN")
if not binary or not os.path.isfile(binary):
    raise SystemExit("TASM2_BIN must point to the extracted AmazingSpiderMan2 executable")

binfile = Bin(binary)
address, file_offset, size = binfile.sections["__cstring"]
blob = binfile.data[file_offset:file_offset + size]
pattern = re.compile(
    r"camera|field.?of.?view|fov|zoom|touch|joystick|sensitivity|"
    r"dpad|control.?btn|controlhand|synccontrol|"
    r"input|look.?at|rotation|yaw|pitch|swipe|thumb|virtual|"
    r"frame.?rate|fps|vsync|smooth.?frame|max.?fps|"
    r"mobile|viewport|resolution|graphics|quality|texture|"
    r"shadow|anisotrop|post.?process|bloom|render|detail|"
    r"life|lives|health|energy|stamina|cooldown|damage|"
    r"shop|purchase|freemium|currency|coin|token|store|iap|"
    r"mission|timer|reward|unlock|upgrade",
    re.IGNORECASE,
)
items = []
offset = 0
for raw in blob.split(b"\0"):
    if raw:
        text = raw.decode("utf-8", "replace")
        if pattern.search(text):
            items.append((address + offset, text))
    offset += len(raw) + 1

print(f"EXECUTABLE: {binary}")
print(f"ARM64 __text: {binfile.text_addr:#x} size={binfile.text_size:#x}")
print(f"MATCHING C STRINGS: {len(items)}")
for va, text in items[:260]:
    print(f"STRING {va:#x}: {text[:240]!r}")

print("\n=== REFERENCED CANDIDATES ===")
rendered = 0
for va, text in items:
    refs = binfile.xrefs_to(va)
    if not refs:
        continue
    print(f"\nTARGET {va:#x} {text[:180]!r} refs={len(refs)}")
    for pc in refs[:4]:
        start, end = binfile.func_range(pc)
        print(f"  REF {pc:#x} FUNCTION {start:#x}..{end:#x}")
        print(binfile.disasm_text(max(start, pc - 16), 22))
        rendered += 1
        if rendered >= 160:
            print("REFERENCE OUTPUT CAPPED AT 160 CALL SITES")
            break

print(f"\nREFERENCE CALL SITES PRINTED: {rendered}")


FOCUS_NAMES = {
    "DpadBtnPressWidthFactor", "DpadBtnPressHeightFactor",
    "DpadBtnDragRadiusFactor", "FOVMin", "FOVMax",
    "FPSLimit", "RenderSize", "SyncControlHand",
    "EnableFovReduction", "FovReductionFactorGround",
    "FovReductionFactorAir", "CameraSettings.xml",
    "btnRewardPressed", "UI_purchase_processed",
    "UI_pop_purchase_succeed", "UI_pop_purchase_failed",
    "Iap_hp", "IapLocalData.json", "IapProfileMap.json",
    "ShopItemPriority.json", "life"
}
print("\\n=== COMPLETE FOCUSED FUNCTIONS ===")
for va, label in items:
    if label not in FOCUS_NAMES:
        continue
    refs = binfile.xrefs_to(va)
    if label == "Iap_hp":
        refs = refs[:8]
    for pc in refs:
        start, end = binfile.func_range(pc)
        count = (end - start) // 4
        print(f"\\nFOCUS {label!r} target={va:#x} ref={pc:#x} function={start:#x}..{end:#x}")
        print(binfile.disasm_text(start, count))
