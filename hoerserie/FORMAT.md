# FILE NINE – story bible and file format

English audio drama, played every hour on the Twitch stream "The Archivist". One new episode per day, 4–6 minutes, 550–800 spoken words.
It is always FICTION and always labelled as such (the rest of the channel is true stories).

## Story so far
Read ALL files in `folgen/` before writing. Summary:
- **Elias Ward** – archivist, dry humour, scared but stubborn. Narrator. Learns that he was never born but *typed*.
- **The machine** – black typewriter found in a Berlin cellar in 1945. Whatever is typed comes true, but every sentence costs something: it erases something else. What is written by hand (ink on paper or skin) cannot be eaten. Erased things are kept in hidden rooms of the archive.
- **Mara Voss** – 1960s agent, wry, brave. Could not be killed until midnight, 11 Dec 2026. Lost her brother (name forgotten). Now mortal and ageing; holding her side.
- **Colonel Reese** – polite villain of the "ninth department". Elias' sentence "The bullet never arrives" erased Reese's wife; he does not remember whom he lost. He is dangerous, but pitiable.
- **The girl** (room 217) – the daughter of the ORIGINAL Elias; erased because her name was never written down. Survived as a voice on the phone, calls at 2:17.
- **The old man** – the original Elias Ward, about ninety, in a closet behind room 217, types the life (and the narration!) of every new Elias. There has been one new Elias every year since 1962.

## Arc (guide, may be improved)
5 The Other Elias: the old man explains himself – half truth. He has typed 64 copies to find ONE who can remember the girl's name. Cost of each copy? End: the old man stops narrating and hands over the machine – who is narrating now?
6 The Sixty-Four: the earlier Eliases are kept in the rooms. One of them is hunting.
7 Mara's Brother: opening his room. He is not who she hoped.
8 The Ninth Department: who really runs the Bureau; Reese chooses a side.
9 The Blank Page: the machine starts typing by itself.
10 Her Name: season finale – the name is found, with a real price. Then season 2 (new case, new file, "File Ten"-style mysteries with the same cast).

## Craft rules
- Open with a hook in the first two sentences, before the title card. Short spoken sentences, easy to follow by ear. No line longer than ~55 words.
- One clear question per episode, one real surprise about the middle, one answer that opens a bigger question, a cliffhanger in the last line before the outro.
- New listeners must understand: one or two sentences of recap right before the title.
- Plant and pay off (the spilled coffee, the mirror scar, ink on the hand, 2:17, snow in July). Never contradict earlier episodes.
- Emotion over action. Every episode needs one quiet, human moment and one dry joke.
- Content: invented characters only; no real people, brands, existing franchises, copied plots or quotes. No gore, no sexual content, no slurs, no harm to children shown, no self-harm, no real-world politics. Suitable for everyone from 13.
- Do not present it as true. Last spoken line: `File Nine. Episode <word>: <title>. This story is fiction. Our other files are not.`

## JSON format: `folgen/<N>.json`
```json
{"name":"Title of this episode","naechste":"Title of the next episode",
 "namen":{"F":"NURSE"},
 "neue_bilder":{"22":{"refs":["elias",21],"text":"English image description"}},
 "szenen":[["musik","geheim"],["bild",17],["N","Text."], ...]}
```
`szenen` is a list of cues in order:
- `["<speaker>","text",pause_after_seconds]` – pause optional (default 0.45).
  Speakers: N Elias narrating, E Elias speaking, M Mara on tape (only between `band_an`/`band_aus`), L Mara live, R Colonel Reese, K the girl on the telephone, D the girl in person, O the old man, F extra woman, G extra man (give F/G a label in `namen`).
- `["sfx","name",seconds_to_wait]` – klingel (phone ring), klick, schlag (boom), bandstart, klopfen (3 knocks), strom (power fails), schritte, schritte_nah (footsteps passing), tuer (stone door), herz (heartbeat), tasten (typewriter), uhr (clock), schuss (shot), papier, spieluhr (music box), band_an, band_aus. No other sounds exist.
- `["musik","name"]` – still, spannung, bedrohung, flucht, geheim, finale, aus.
- `["bild",number]` – a picture in `bilder/` or one from `neue_bilder`. Change it every 20–45 s. First one within the first 4 cues.
- `["titel",5.5]` exactly once, after the hook, preceded by `["bild",2]`. `["pause",s]`.
- End: `["musik","aus"],["pause",1.0], last line, ["sfx","schlag",2.6],["bild",n],["musik","still"], outro line, ["pause",3.5]`.

## Pictures (cost money!)
At most **4 new pictures** per episode (hard limit 6); reuse the existing ones otherwise. Number them after the highest file in `bilder/`.
`refs` (max 2) keeps faces consistent: "elias", "mara", "reese", "kind" or an existing picture number. When a ref is used, describe the person again in words (Elias: messy black hair, round glasses, olive coat, crooked dark tie; say "ignore green background"). The art style is added automatically.
Existing: 1 phone in corridor, 2 archive building in rain (title), 3 Elias with photo, 4 tape recorder, 5 Reese in doorway, 6 Elias hiding with headphones, 7 secret room, 8 Elias reading + Mara behind, 9 Mara, 10 typewriter, 11 Mara on bridge 1962, 12 Reese with pistol, 13 Elias with old file, 14 Elias typing + frozen bullet, 15 Reese crying, 16 Elias on the phone, 17 glowing door, 18 bedroom with snow, 19 the girl from behind, 20 Elias and the girl, 21 the old man typing. (Later ones: see `neue_bilder` in folgen/.)

## Check
`cd hoerserie && python3 pruefen.py <N>` must print OK.
