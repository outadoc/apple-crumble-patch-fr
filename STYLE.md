# French style guide

Conventions used in `po/`. Follow them when translating new or changed
strings so the translation stays consistent. The technical rules that
`tools/build.py` enforces are in CONTRIBUTING.md, "Translation rules for French".

## Tone

British dark comedy about a dysfunctional family, with grief under the
surface. Dialogue is casual and spoken, in short lines. Adapt the jokes so
they're funny in French rather than translating them literally. Emotional
scenes should stay natural and understated, never melodramatic.

<details>
<summary>Story context (major spoilers)</summary>

Jess (Jessica, 25, unemployed, anime and manga fan, sarcastic) comes back
to her childhood home for Easter, which is also Grandma's 84th birthday.
The twist: Grandma died the year before in a car crash in the fog, on a
cliff road, and Jess was driving. Jess is in denial. On the therapist's
instructions, the family plays along, and Millie bakes the apple crumble.

- Mum (Susan): in a cleaning-product MLM, bad with money, paints rusty
  sinks, passive-aggressive.
- Hannah: workaholic event planner, judgemental.
- Millie: the youngest, still lives at home, chaotic, keeps changing what
  she studies.
- Uncle Alan: Mum's brother, immature, gives Jess pun nicknames.
- Thera: Dr Matthew Goodwin, the therapist.

</details>

## Address

- Family members use *tu* with each other.
- Jess and Dr Goodwin use *vous* with each other. He calls her « Jessica ».
- Menus and settings use infinitives or nouns (« Reprendre »,
  « Paramètres »). Quest descriptions are Jess speaking in the first
  person, casually (negation often without *ne*).

## Names and terms

| English | French |
| --- | --- |
| Mum | Maman |
| Grandma | Mamie (« votre grand-mère » when Dr Goodwin speaks) |
| pumpkin (Grandma to Jess) | ma puce |
| Dr. Goodwin | le Dr Goodwin; « Docteur Goodwin » when addressed |
| Alan's nicknames for Jess | Jessotron, Jessinette (Jessler), Jessicool (Chestica), Jessticule (Jessticle), Jessy |
| apple crumble | crumble aux pommes |
| Easter egg hunt | chasse aux oeufs |
| shed | cabane (du jardin) |
| owls | chouettes |
| air pistol | pistolet à air comprimé |
| golden syrup | sirop d’or |
| will | testament |
| USB stick | clé USB |
| disco ball | boule à facettes |
| questionnaire / form | questionnaire / formulaire |
| relaxation exercise | exercice de relaxation |
| delusions | délire |
| MLM | vente pyramidale |
| Nevermind (dialogue option) | Laisse tomber |
| Ascension level 3 | Ascension niveau 3 |
| pounds, quid, grand | livres (`20 000 livres`, U+00A0 as thousands separator) |

Unchanged: character names, Picola (« bonbons Picola »), Wyvern Sphere,
Shrabble, GameDawg, BangBangClean / Bang Bang Clean, Kicking Turnips,
Pretty Princess Battle, Kitsukashi, Boiler, film titles, and the people's
names, companies and brands in the credits.

## Stage directions

| English | French |
| --- | --- |
| *She sighs. | *Elle soupire. |
| *She laughs. / *He laughs. | *Elle rit. / *Il rit. |
| *She gasps. | *Elle a le souffle coupé. |
| *She grumbles. | *Elle grommelle. |
| *She snorts. | *Elle pouffe. |
| *She giggles. | *Elle glousse. |
| *She shrieks. | *Elle pousse un cri strident. |

## UI terms

Nouvelle partie, Reprendre, Charger, Sauvegarder, Sauvegarder et quitter,
Paramètres, Langue, Graphismes, Commandes, Journal, Inventaire, Choses à
faire, Album photo, Succès (achievements), Sauvegarde auto.

## Typography

- U+00A0 before `: ; ! ?` and inside « », never U+202F. Use `?!` and `!!`
  with no space between the marks.
- Typographic apostrophe `’`, ellipsis `…`, French quotes « ».
- Keep silences such as `......` as they are in the English.
- Keep a leading `_` (inner monologue) and the `-` continuation dashes at
  the start or end of a line.
- Write `oe` / `OE`: the fonts lack `œ`.
- `ASCII only` entries (PixelifySans): no accents, straight `'`.
