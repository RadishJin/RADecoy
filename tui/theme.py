"""Colors. All taken from the logo: white paper, black ink, one dark red."""
from textual.theme import Theme

PAPER = "#fafafa"
INK = "#0b0b0b"
RED = "#8a0f16"          # accent, also the tip of the symbol
RED_TIP_RGB = (125, 8, 15)
INK_RGB = (11, 11, 11)
MUTED = "#6e6e6e"
DISABLED = "#b4b4b4"
PANEL = "#ececea"
ERROR = "#c0121b"

RADECOY_THEME = Theme(
    name="radecoy",
    primary=RED,
    secondary=INK,
    accent=RED,
    warning=RED,
    error=ERROR,
    success=INK,
    foreground=INK,
    background=PAPER,
    surface=PAPER,
    panel=PANEL,
    boost="#00000010",
    dark=False,
)
