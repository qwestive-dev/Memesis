# Mimbo artwork

The original ASCII silhouette is the default Mimbo genome. Visual components
are generated from the same character renderer and actual archived results.

| File | Use |
|---|---|
| [avatar.png](avatar.png) / [avatar.svg](avatar.svg) | Square profile mark |
| [banner.svg](banner.svg) | Repository header |
| [social-preview.png](social-preview.png) | 1280 × 640 repository social preview |
| [wordmark-transparent.svg](wordmark-transparent.svg) | Background-free wordmark |
| [wordmark-mono.svg](wordmark-mono.svg) | Monochrome terminal wordmark |
| [character-sheet.svg](character-sheet.svg) | Expanded character reference |
| [evolution.gif](evolution.gif) | Actual seed-99 champion frames |
| [fitness.svg](fitness.svg) | Recorded local fitness trajectory |
| [strategy-comparison.svg](strategy-comparison.svg) | Recorded benchmark comparison |
| [migration-comparison.svg](migration-comparison.svg) | Paired migration and isolation results |
| [champion-gallery.svg](champion-gallery.svg) | Six archived champion captions and appearances |

Palette: background `#101310`, warm white `#eaf0e6`, terminal lime
`#caff70`, muted `#9ba99a`, border `#343d32`. DejaVu Sans Mono or a
monospace fallback. Keep the silhouette, expression and posture legible
at small sizes.

Reproduce the identity SVGs with `python -m scripts.render_identity` and the
champion gallery with `python -m scripts.export_archive`. Optional raster
exports use Pillow and the DejaVu fonts: `python -m scripts.render_identity --raster`.
Pillow is not a runtime dependency of Memesis.
