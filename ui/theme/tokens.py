"""Design tokens — the only place colors and fonts are defined (see DESIGN.md §2, §3).

String values are used both in the QSS template ({{token}}) and by QPainter code.
Tuple values (r, g, b, a) are painter-only colors with transparency.
"""

FONT_FAMILIES = ["Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI", "Helvetica Neue", "Arial"]
BASE_POINT_SIZE = 10

LIGHT = {
    "bg.canvas": "#F5F3EE",
    "bg.surface": "#FFFFFF",
    "bg.sunken": "#EFECE6",
    "bg.hover": "#F0EEE8",
    "border.subtle": "#E6E1D8",
    "border.strong": "#CFC8BC",
    "text.primary": "#23272E",
    "text.secondary": "#5B606A",
    "text.muted": "#8A8F98",
    "text.onAccent": "#FFFFFF",
    "accent": "#2F6F62",
    "accent.hover": "#285F54",
    "accent.pressed": "#1F4D44",
    "accent.subtle": "#E4EFEB",
    "accent.border": "#97B7B0",
    "highlight": "#E3A43B",
    "highlight.strong": "#9A6212",
    "success": "#3C8D5A",
    "success.bg": "#E6F2EA",
    "warning": "#B7791F",
    "warning.bg": "#FBF1DE",
    "danger": "#B4493F",
    "danger.bg": "#F8E7E4",
    "info": "#2F6F62",
    "info.bg": "#E4EFEB",
    "checker.a": "#FFFFFF",
    "checker.b": "#ECE8E1",
    # painter-only (with alpha)
    "overlay.scrim": (35, 39, 46, 115),
    "overlay.pill": (35, 39, 46, 205),
    "overlay.outline": (35, 39, 46, 150),
    "overlay.guide": (255, 255, 255, 90),
    "shadow": (35, 39, 46, 22),
}

# Optional secondary theme: warm graphite, never black (DESIGN.md §2.3).
DUSK = dict(LIGHT)
DUSK.update({
    "bg.canvas": "#26272B",
    "bg.surface": "#2F3035",
    "bg.sunken": "#222326",
    "bg.hover": "#36373C",
    "border.subtle": "#3A3B41",
    "border.strong": "#4A4B52",
    "text.primary": "#ECEAE4",
    "text.secondary": "#B5B2AA",
    "text.muted": "#85837D",
    "text.onAccent": "#16201E",
    "accent": "#6FB3A2",
    "accent.hover": "#7FC0AF",
    "accent.pressed": "#5E9E8E",
    "accent.subtle": "#2F4541",
    "accent.border": "#4F7D72",
    "highlight.strong": "#E3A43B",
    "success.bg": "#263A2E",
    "warning.bg": "#3D3122",
    "danger.bg": "#402826",
    "info": "#6FB3A2",
    "info.bg": "#2F4541",
    "checker.a": "#3A3B41",
    "checker.b": "#303136",
})
