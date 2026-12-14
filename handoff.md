# Cell Organelles handoff · December 14, 2026

[Open Cell Organelles](https://dr-garcia-cell-organelles.netlify.app/) · [Chapter 3 Cells](https://dr-garcia-composite-cell.netlify.app/) · [Membrane Transport](https://dr-garcia-membrane-transport.netlify.app/) · [Cell Cycle](https://dr-garcia-cell-cycle.netlify.app/)

[GitHub repository](https://github.com/victogarcia4/dr-garcia-cell-organelles) · [Course alignment](plan.md)

## Student experience

Cell Organelles is the first card on the Chapter 3 Cells page. All three lessons link to their two peers and the chapter home. Keep the four menus together when changing any address.

The 3:53 film follows milk protein secretion and compares the other cell structures. Eight chapters use original 3D teaching models, synthetic US English narration from Kokoro af_heart, descriptive transcripts, English captions and a still-frame listening mode. The size, color, timing and arrangement of the components are simplified. Slides 3–23 and the Chapter 3 cell component table guided the lesson. Original instructor materials remain local.

The app offers a five-step guided route, 18 shuffled function matches, eight selectable features, three audio scenarios with text and a five-question quiz with scene review. The matching score counts correct first attempts. All questions allow retries and activities do not send scores to a server.

## Files

The Desktop folder is `Cell Organelles`. Back up the Video folder separately, including the 1080p MP4, .en.vtt captions and .txt transcript. The master has 5,586 frames at 24 fps with AAC narration, embedded English subtitles, eight chapters and a credits chapter. The static app uses 720p video with external WebVTT captions, a timeline in app/data.js, three MP3s and a descriptive transcript. The repository contains the app and production scripts. The local master, archive, generated cache and voice models stay outside Git.

| MP4 | Bytes | SHA-256 |
| --- | ---: | --- |
| Video/Cell Organelles.mp4 | 207513735 | 5db5474c1cfc9cd1d2bfb1d69be2a79d595a38e7d6f8e466412abee66a396823 |
| app/media/cell-organelles.mp4 | 56775725 | 587edd54a3dac35fe10b6459b55649e06c1cc50135d2133c97682572e33509a9 |

## Maintenance

Use the production Windows machine with Segoe UI, Python 3.12, OpenGL 3.3 and KOKORO_DIR pointing to the directory holding kokoro-v1.0.onnx and voices-v1.0.bin. Run these commands from the project root. The first movie command generates preview frames.

```powershell
python -m pip install -r production/requirements.txt
python -X utf8 production/voice.py
python -X utf8 production/movie.py
python -X utf8 production/movie.py render
python -X utf8 production/package.py
python -X utf8 production/archive.py
```

After changing narration, check scene timing, review jumps, filenames, poster selection, the two transcripts, displayed duration and checksums. To change the matching prompts, keep the bank in app/study.js and the study guide in app/index.html consistent. The chapter landing page uses previews.py and the sibling rendering projects to generate text-free images.

Preview via `python production/preview.py` at http://127.0.0.1:4514/. Push changes to main. Publish the app directory directly with `netlify deploy --site c48f5cd7-fe05-49f6-aa69-b16cfa1e5c68 --dir app --no-build --prod`. The local `cell-organelles-netlify.zip` is an alternate upload with headers included.

## Verification

Both MP4s decoded completely with consistent frame timing. All 60 caption cues matched the narration script in sequence. The site archive matched the app files. Chrome testing covered chapter seeking, transcript jumps, caption display, playback rate, still listening mode, all 18 matches and retry scoring, the four other activities, keyboard navigation, high contrast, reduced motion, 200% text, extra spacing and viewport widths from 320 to 1440 pixels.

Faculty review of the content and human review of speech, caption timing, screen reader behavior and physical mobile devices remain open.
