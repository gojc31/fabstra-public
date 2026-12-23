---
name: video-notes
description: >-
  Turn a screen recording, UI bug walkthrough, animation capture, or real-world
  video into a timestamped numbered fix list or structured layout breakdown.
  Inspects raw video and audio natively (Neon read_file or GPT-6.3 Astra) and
  includes a local ffmpeg helper for probing, keyframe extraction, and shrinking
  large clips. Use when the user sends a video/screen recording, asks to pull notes
  or bugs from a recording, or wants frame-by-frame motion/UI feedback.
user-invocable: true
argument-hint: "[path-to-video] [fixes | inventory | motion]"
---

# Video Notes (`video-notes`)

Turn any recording into a concrete, timestamped engineering checklist—without losing spoken nuance, cursor pointers, or visual glitches.

## Modes

Pick the mode from the video and the user's ask (default to **Fixes** for screen recordings):

1. **Fixes (screen recording / bug walkthrough / UI review):**
   - Watch the video and listen to the audio directly.
   - Log every moment the user points at something, pauses, reacts, hits friction, or describes a bug/wish.
   - Output a numbered fix list ordered by priority (or chronology when testing a step-by-step flow), each item tied to an exact `[MM:SS]` timestamp.
2. **Inventory (real-world space, product, or competitor flow):**
   - Catalog what appears in the video, how elements/screens are arranged, transitions between states, and visible visual cues.
   - Mark anything off-camera or blurry as `unknown` instead of guessing.
3. **Motion / Animation QA (short UI transition or physics clip):**
   - Inspect frame-by-frame for stutter, clipping, Z-index pops, layout shift, easing jumps, or state flicker.
   - Cite exact timestamps/frame indices so the fix targets the exact transition.

## Inspection Order (Native Video + Audio First)

1. **Direct native read (default for clips <= 20 MB):**
   - In Antigravity / Neon: call `read_file` directly on the local video path (audio and video are inspected natively—no pre-transcription needed).
   - When delegating deep frame-by-frame UI/motion analysis or video-to-fix coding to **GPT-6.3 Astra** (`high`, authorized native Codex instance, after `codex-helper-quota.py`), pass the video path directly—Astra 6.3 also inspects raw video and audio natively.
2. **Large clip, unsupported container, or tiny unreadable UI text:**
   - Use the bundled local helper (uses `ffprobe` / `ffmpeg`, hidden Windows subprocess, writes only to session **scratch**, never to repo roots):

```powershell
# 1. Inspect duration, resolution, fps, audio, and file size
& "python" -I "$HOME\.agents\skills\video-notes\scripts\video_prep.py" probe "<video-path>"

# 2. Shrink a huge 4K/long recording into a clean 720p MP4 (audio kept) in scratch
& "python" -I "$HOME\.agents\skills\video-notes\scripts\video_prep.py" shrink "<video-path>" --out "<scratch>/clip-720p.mp4" --height 720

# 3. Pull sharp full-res PNG frames at exact timestamps to read tiny text or error toasts
& "python" -I "$HOME\.agents\skills\video-notes\scripts\video_prep.py" frames "<video-path>" --at "00:08,00:24,01:05" --out-dir "<scratch>/video-frames"

# 4. Pull periodic keyframes (useful in text-only harnesses or dense animation QA)
& "python" -I "$HOME\.agents\skills\video-notes\scripts\video_prep.py" keyframes "<video-path>" --interval 3 --max-frames 24 --out-dir "<scratch>/video-frames"
```

   - After extracting frames into `<scratch>/video-frames`, read the relevant PNGs with `read_file` to verify small UI text, stack traces, or exact pixels before writing notes.

## Output Format

### For `fixes` / `motion` mode

Open with a 1–2 line summary (clip length, what surface/flow was recorded, total items found), then a crisp numbered list:

```markdown
1. **[00:12] <Short plain-English title> (`P0` / `P1` / `P2`)**
   - **Observed:** <Exact visual + spoken reaction from the clip.>
   - **Fix:** <Concrete change to make, naming the likely file/component if known.>
```

- **Priority tags:** `P0` = broken flow / crash / wrong data; `P1` = clear UX/visual defect; `P2` = polish / nice-to-have.
- If a word or UI label is genuinely illegible or inaudible, write `[unclear at MM:SS]` and pull a full-res frame with `video_prep.py frames` instead of guessing.
- Group duplicate mentions of the same bug into one numbered item and list all timestamps (`[00:12, 00:48]`).

### For `inventory` mode

1. **Overview** (1–2 lines: subject, duration, camera/viewpoint).
2. **Spatial / Flow Layout** (ordered zones, screens, or steps with `[MM:SS]` anchors).
3. **Key Elements & Details** (bulleted table or list of observed components, text, colors, or measurements).
4. **Unknowns / Not Shown** (anything needed to build that the video did not show).

## Guardrails

- **Read-only by default:** Present the numbered list first and let the user confirm which items to execute (e.g., *"fix 1, 2, and 4"*), unless the user explicitly asked to watch and fix immediately.
- **No external uploads:** Never upload client or personal recordings to third-party transcription or video APIs. Keep all temporary shrunk clips and PNG frames inside the session scratch folder.
- **Respect client boundaries:** On client repos, follow the client's account pins and never pass raw client video/PII to unauthorized model instances.
- **Windows no-popup rule:** `video_prep.py` runs `ffmpeg`/`ffprobe` with `CREATE_NO_WINDOW`; preserve that flag if modified.
