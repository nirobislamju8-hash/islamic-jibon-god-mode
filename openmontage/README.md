# OpenMontage Integration — Islamic Jibon

This folder documents how to use the upstream OpenMontage video-production system alongside this repository. It does **not** vendor or copy the upstream application, and it does not replace either existing GitHub Actions workflow.

## Upstream project

- Repository: https://github.com/OpenMontageInc/OpenMontage
- Upstream license: GNU AGPL-3.0 (verify the current upstream `LICENSE` before redistributing or modifying it).
- Upstream quick start currently lists Python 3.10+, FFmpeg, and a supported Node.js 22.x/24.x/26.x release. See the upstream README for exact patched versions and installation steps.

## Islamic Jibon production profile

Use OpenMontage as an optional production/rendering workspace. Keep this repository as the source of truth for approved Bengali scripts, scene directions, and review rules.

- Target: YouTube Long Video, 16:9 (1920×1080); create a separate 9:16 render for Shorts.
- Visuals: consistent 2D cartoon characters, village homes, mosque, pond, river, and shop backgrounds; reuse approved character/reference images across scenes.
- Narration: Bengali male voice, natural and clearly pronounced. Preferred voice direction: grounded Bengali storyteller; do not assume a paid voice API is available.
- Story opening: begin Islamic Jibon scripts with “আসসালামু আলাইকুম ওয়া রহমাতুল্লাহি ওয়া বারাকাতুহু।”
- Religious accuracy: verify Qur'an references and hadith wording/authenticity; never invent a hadith, quotation, historical dialogue, or event. Mark uncertain claims for review.
- Approval gate: generate drafts and renders for owner review only. Never upload, schedule, or publish without explicit approval for that specific video.
- Cost gate: use free/local tools only by default. Do not call paid image, video, music, or voice APIs unless the owner explicitly approves the cost first.

## Android limitation

OpenMontage is a development/rendering project, not an Android app. The upstream setup expects desktop-style Python, Node.js, FFmpeg, and build tooling. Since this workflow is currently Android-only and Termux is not installed, do not attempt a blind install on the phone. Use Android to edit/review repository files; run the renderer later on a compatible Linux/Windows/macOS machine or a suitable remote development environment. Remote compute, storage, and API usage may have costs or usage limits.

## Safe first test

1. Read the upstream `README.md`, `AGENT_GUIDE.md`, `PROJECT_CONTEXT.md`, and `LICENSE` before running anything.
2. Clone the upstream project separately; do not copy its entire tree into this repository.
3. Start with a 10–15 second test using existing approved still images, Piper/local narration if supported, and FFmpeg/Remotion composition.
4. Keep all API keys out of Git; use local environment variables or a secrets manager.
5. Review the exported MP4 and audio before asking for approval. Do not publish automatically.

## Existing workflows

The current workflows remain the existing files under `.github/workflows/`. This integration guide intentionally adds no workflow triggers, secrets, deployment steps, or automatic publishing.