# DOCX source and changes

The upstream work is Anthropic's `skills/docx` at commit `e4bb5d960d87126ff3b3a8af1a104b7db67560ba`, distributed under Apache License 2.0. Its skill-specific license is included verbatim. [Pinned source](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx) · [License](LICENSE.txt) · [Pinned license](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx/LICENSE.txt)

The local SKILL.md and practice reference adapt the upstream guidance on creation, layout, OOXML edits, comments, revisions and visual validation. This edition adds capability-based routes, template preservation, a Python example and a read-only package comparison tool. Upstream scripts, schemas, comment templates and platform-specific rendering shims are not bundled.

The upstream repository's third-party notices identify imageio, imageio-ffmpeg, FFmpeg, Pillow and fonts. This package redistributes none of those components. Word, python-docx, docx-js and rendering utilities are optional tools supplied by the user's environment. [Upstream third-party notices](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/THIRD_PARTY_NOTICES.md)
