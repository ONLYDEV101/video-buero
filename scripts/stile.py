# -*- coding: utf-8 -*-
"""4 Bildstile im Wechsel (User-Freigabe 09.12.: "3-4 Stile im Wechsel, Stimmen wechseln, immer High-End").
Jeder Stil = Zeichenstil (Gemini-Prompt) + Stimme (Edge) + Farblook. zeichnungen.py vergibt den Stil reihum."""

STILE = {
    "tinte": {
        "name": "Ink-Animationsfilm",
        "prompt": "Hand-drawn 2D animated film still, bold clean ink outlines, painted flat colors, cinematic lighting, dark historical mood",
        "stimme": "en-US-AndrewMultilingualNeural", "rate": "+8%",
        "look": "null", "anzahl": 3,
    },
    "zeichentrick": {
        "name": "Zeichentrick",
        "prompt": ("High-end hand-painted 2D cartoon animation still in the style of a modern feature-length animated documentary, "
                   "expressive stylized characters, rich saturated colors, detailed painted backgrounds, soft rim light"),
        "stimme": "en-US-BrianMultilingualNeural", "rate": "+6%",
        "look": "eq=saturation=1.12", "anzahl": 4,
    },
    "noir": {
        "name": "Graphic Novel Noir",
        "prompt": ("Graphic novel panel, high-contrast black and white ink with one single deep red accent color, heavy shadows, "
                   "dramatic low camera angle, cinematic film-noir composition, fine cross-hatching"),
        "stimme": "en-US-ChristopherNeural", "rate": "+4%",
        "look": "hue=s=0.35,eq=contrast=1.12", "anzahl": 3,
    },
    "gemaelde": {
        "name": "Historisches Ölgemälde",
        "prompt": ("Museum-quality oil painting of a historical scene, visible confident brush strokes, dramatic chiaroscuro lighting, "
                   "rich warm earth tones, painterly realism"),
        "stimme": "en-GB-RyanNeural", "rate": "+5%",
        "look": "colorbalance=rm=0.05:gm=0.01:bm=-0.05", "anzahl": 3,
    },
}
REIHE = ["tinte", "zeichentrick", "noir", "gemaelde"]
ZUSATZ = (", full-bleed image without borders or black bars. Uniforms, flags and clothing must match the exact country and decade "
          "of the story (never Nazi German uniforms unless the story is about Nazi Germany). Anatomically correct hands and faces, "
          "no extra fingers. No text, no letters, no signature, no watermark. Scene: ")


def stil(ep):
    return STILE.get(ep.get("stil") or "tinte", STILE["tinte"])
