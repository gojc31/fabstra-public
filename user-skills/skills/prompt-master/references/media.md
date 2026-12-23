# Images, video, voice and coded motion

Contents: Image from scratch; Image edit; Video; Voice; Coded animation and 3D.

## Image from scratch (Nano Banana, GPT Image)

Both read full sentences better than keyword lists. Default shape:

```
[Type of image and its purpose: "Product photo for the homepage of a small bakery"].
[Subject with concrete detail: material, colour, pose, count.]
[Setting, and what is in front and behind.]
[Light: source, direction, softness.] [Camera: angle, distance, lens.]
[Style or medium, described by its parts.]
[Text in the image, in quotes, with the lettering described; or "No text."]
Aspect ratio [16:9].
```

- Say what the image is for; it changes the choices.
- Describe what is there: "an empty street at dawn" works better than "no cars".
- Write the wording first, then ask for the image with that exact text. Check the spelling in the result.
- **Transparent background** (Nano Banana 3): set transparency in the settings and describe only the subject. Words such as "checkerboard" or "white background" damage the edges. For glass or smoke, say it is semi-transparent.
- Describe a look by its features, not by a living artist, studio or brand.
- Expect a round or two. Change one thing per round and restate what stays.
- Settings (model, size, transparency) go in the setup line, not in the prompt.
- **Midjourney** (V9 is the default): describe the picture the same way, then put parameters at the very end: `--ar 16:9`, `--raw` for a plainer look, `--no text, people` for what to leave out. Add `--v` only when the user names a version. To change an image or reuse a person, use its Edit Model; `--oref` works only with `--v 7`.

## Image edit

Tell the user to attach the image. Describe only the change.

```
Using the attached image, change only [element] to [new state].
Keep everything else exactly the same: [face, pose, clothing, product label, background, light, framing].
The change should [match the light, sit behind the cup, follow the fabric folds].
```

Combining images: number them ("Image 1: the bottle. Image 2: the shelf"), say what comes from each and describe the final scene. For a face, logo or label that must survive, describe it in detail as well.

A real person: keep the edit to what they would accept, and do not place them somewhere they were not.

## Video (Kling, Seedance, Gemini Omni Flash)

Most reliable from an approved still, which fixes the look. The prompt then covers movement only:

```
[One slow camera move, with direction and speed.]
[One or two small motions in the scene.]
[What stays still.]
No new objects, no text, no logos.
```

- One shot per prompt. Several shots are several prompts sharing the same subject wording.
- From text only, put subject, setting, light and style first, then the movement.
- Leave out names of studios, artists, brands and characters; some models reject the whole job.
- Words, figures, interfaces and logos are added in the edit, not generated.
- **Gemini Omni Flash** (up to 15 seconds) makes its own sound, so add a line for what is heard, or "no music, no speech". It replaced the Veo 3.1 previews, which left the Gemini API on 2026-10-22.
- Setup line: duration, aspect ratio (same as the still), resolution, sound on or off. Price it before running.

## Voice (ElevenLabs)

The prompt is the script itself plus delivery marks. Voice choice matters most: a calm voice will not shout well.

- **Eleven v4 and v3:** delivery tags in square brackets just before the words: `[warm, unhurried]`, `[whispers]`, `[sighs]`. Describe the voice, not an action, since a tag can be read as a sound effect. Pauses come from punctuation, ellipses and line breaks. These versions ignore `<break>` tags.
- **Older v2 models:** `<break time="1.0s" />` up to 3 seconds, used sparingly.
- Capitals add stress to a word. Use them once or twice in a script.
- Write numbers, dates, money, web addresses and abbreviations as spoken: "forty-five dollars", "March fourth", "example dot com".
- Difficult names: on v4 write IPA between slashes; on other models respell the word or use a pronunciation dictionary. Listen before relying on it.
- Two speakers: label each line and give each a different voice.

```
[warm, unhurried] Closing the books used to take us nine days.
[lighter] Last month... it took three.
```

## Coded animation and 3D

For Claude or GPT writing the code (canvas, SVG, WebGL, Blender).

- Describe how things move: weight, speed, what leads and what follows, where it settles. "A foot stays planted until the next step."
- Describe the whole scene: subject, setting, light, camera and the moment that matters.
- Ask for real geometry and physics rather than a flat image being warped.
- Name the tool only if it is required.
- Set the checks: frames per second, a reduced-motion version, no console errors, and "look at several frames in sequence and fix jumps before you finish".
