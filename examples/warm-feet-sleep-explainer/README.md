# Warm Feet / Sleep Science Explainer

This example uses the repository's Blender pipeline to build a 37-second vertical medical-science explainer: `blender-director → character-artist → realistic-style → camera-cinematography → lighting → animation → rendering → compositing → qa-review`.

The scene is procedural and intentionally self-contained. It creates a dark bedroom, a translucent sleeping figure, simplified spine/heart/leg vessels, emissive warm feet, thermal emphasis, a study chart, and camera beats for the eight-shot structure. It is educational visualization, not a clinical model.

## Local Blender render

Use Blender 4.4 or newer:

```bash
blender -b --python scene.py
ffmpeg -framerate 24 -i renders/frame_%04d.png -i audio/narration.wav -i audio/music.mp3 \
  -filter_complex "[1:a]apad=pad_dur=2,atrim=0:37[n];[2:a]atrim=0:37,volume=0.16,afade=t=out:st=35:d=2[m];[n][m]amix=inputs=2:duration=longest[a]" \
  -map 0:v -map '[a]' -t 37 -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 192k /tmp/warm-feet-sleep-explainer.mp4
```

For Blender MCP, open the file in Blender with the addon connected, run the scene script through the MCP execution tool, capture the required QA screenshots, then render the animation. The repository's `.claude/skills/references/mcp-integration.md` and `qa-review` skill define the validation gate.

## GitHub Actions

The repository workflow is manual-only (`workflow_dispatch`) so it never consumes runner time unexpectedly. It downloads Blender 4.4.3 for an x64 GitHub-hosted runner, renders the PNG sequence, adds captions/audio with FFmpeg, and uploads the MP4 as an artifact. Run it from **Actions → Render warm-feet sleep explainer → Run workflow**.

## QA focus

- 9:16 framing and safe caption margins
- Feet remain the warmest emissive focus
- Anatomy is readable and non-graphic
- Camera motion uses eased beats and motivated lens changes
- Chart caption identifies the findings as small-study evidence
- Final output is exactly 37 seconds with narration above music
