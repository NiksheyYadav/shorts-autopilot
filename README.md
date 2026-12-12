# shorts-autopilot

A Claude Code skill that runs a weekly faceless YouTube Shorts pipeline in a modern 3D style: research, fact-check, script, ElevenLabs voice, Three.js + HyperFrames video, earshot sound, high-quality render, frame checks, private YouTube upload, and a human approval gate.

Install: `npx skills add <owner>/shorts-autopilot`, then follow `SKILL.md` (setup once, then the weekly run).

Needs: Node 20+, ffmpeg, Python 3.10+, an ElevenLabs key (voice), a Google Cloud OAuth Desktop client (YouTube upload), earshot (from GitHub). Secrets stay in a local `.env`; nothing publishes without a human yes.
