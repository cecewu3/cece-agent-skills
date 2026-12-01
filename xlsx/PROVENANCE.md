# Source and adaptations

This portable edition adapts Anthropic's `xlsx` skill at commit `e4bb5d960d87126ff3b3a8af1a104b7db67560ba`. The package includes the license distributed with that skill. [Pinned source](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/xlsx) · [License](LICENSE.txt)

`SKILL.md` and the English workbook guide adapt the upstream workflow for authoring, model conventions, and formula/cache readback. This edition adds Chinese instructions, a legacy BIFF route, a WLAN budget example, and a read-only inspection script. Recalculation uses the user's compatible spreadsheet application. Upstream runtime-specific automation, schemas, fonts, and third-party binaries are not distributed here. Python libraries and spreadsheet applications are separately installed tools. [Upstream third-party notices](https://github.com/anthropics/skills/blob/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/THIRD_PARTY_NOTICES.md)
