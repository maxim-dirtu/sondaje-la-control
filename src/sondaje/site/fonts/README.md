# Fonts of the share images (ADR-0019 D6, T-055)

The share images (`og.png`, later the T-056 exports) are rendered with resvg from these files
only (`skip_system_fonts=True`), so no system font can change the output. The files are the
official releases, unmodified.

| File | Font | Version | Source | Licence |
|---|---|---|---|---|
| `Inter-Regular.ttf`, `Inter-SemiBold.ttf`, `Inter-Bold.ttf` | Inter (UI and image text) | 4.1 (font version 4.001) | [rsms/inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1), `Inter-4.1.zip`, `extras/ttf/` | SIL OFL 1.1, no Reserved Font Name: [`Inter-OFL.txt`](Inter-OFL.txt) |
| `SourceSerif4-Regular.ttf` | Source Serif 4 (the finding headline only) | 4.005 | [adobe-fonts/source-serif 4.005R](https://github.com/adobe-fonts/source-serif/releases/tag/4.005R), `source-serif-4.005_Desktop.zip`, `TTF/` | SIL OFL 1.1, Reserved Font Name "Source": [`SourceSerif4-OFL.md`](SourceSerif4-OFL.md) |

SHA-256 (retrieved 2026-12-07):

```text
40d692fce188e4471e2b3cba937be967878f631ad3ebbbdcd587687c7ebe0c82  Inter-Regular.ttf
78a843fade9d4612a5567302fb595b56976eb5fcebf4fea5a5912d638bafcde3  Inter-SemiBold.ttf
288316099b1e0a47a4716d159098005eef7c0066921f34e3200393dbdb01947f  Inter-Bold.ttf
e5a4ee6a3d87bb9024796be390c6771e2a0eb1883dae25effaf57ca01668e24b  SourceSerif4-Regular.ttf
```

Both families cover Ș ș Ț ț with the comma below (U+0218 to U+021B), Ă ă Â â Î î, and
… ≈ − „ ” ← → · –. A file changed here changes the bytes of every image: the determinism test
(`tests/test_og.py`) pins the hash of a fixture image, so update it in the same commit.

The pages keep the system font stack (T-055 Decision 4, owner decision on PR #64): the web
fonts would add about 140 KB to a first visit, above every page-weight budget of `site-check`.
