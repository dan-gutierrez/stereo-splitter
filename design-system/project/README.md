Stereo Splitter looks like a quiet piece of studio equipment: neutral grounds, one blue, large round controls. Light and dark are equal; the computer's setting decides.

## Words

- Speak to the listener: "Put any song anywhere in the room." Short sentences, sentence case, no exclamation marks, no emoji.
- Buttons are a verb and an object: "Render full song", "New song".
- Name what people hear, then the number: "Mono-safe", then "−0.4 dB when summed to mono".
- Errors say what happened and what to do next.
- Never use artist names, song titles or lyrics. The example song is called "demo-song".

## Color

- `accent` means "you can act here" or "this much". Use it for the main button, slider fill, icons and focus. No second brand color.
- Put cards (`card`) on the page (`bg`). Separate rows inside a card with `sep`, not with more boxes.
- Set text in `text`, labels and captions in `muted`. Both hold 4.5:1 on `bg`, `card` and `menu-bg` in light and dark.
- `success`, `warning` and `danger` are states. Always write the state in words too.
- Depth: `shadow` lifts cards in light. In dark there is no shadow; `card-border` does the work. `menu-shadow` is for what floats: menu and toast.

## Type

One family, Space Grotesk, from `fonts/SpaceGrotesk.woff2` (SIL Open Font License).

- One `hero-h1` on the start screen, one `track-name` on the mixer. Everything else is 17px or smaller.
- Weight makes the order: 700 for names, 600 for titles and buttons, 500 for controls, 400 for reading.
- Values that change under the hand use `font-variant-numeric: tabular-nums`, so they do not jump.

## Shape and space

The code has no variables for these, so there are no tokens. The values it uses:

- Corners: 999px for buttons, badges and segmented controls; 18px for cards; 22px for the drop zone; 14px for menu, banner and the large icon tile; 9px for stem icons and menu rows.
- Column: 860px at most, 24px at the sides, 16px on a phone (640px and narrower).
- Cards: 20px 22px inside, 14px between.

## Motion

Short and useful: 0.2s for color, 0.26s for the segmented control, 0.32s when a screen arrives. With "reduce motion" on, all of it stops.

## Icons

Line icons drawn for the page: 24px grid, 1.8px line, round ends. "Other" is the only filled one. The four stem icons are in `assets/Icons` and the mark is in `assets/Logos`, both in `accent` (`#0a84ff`). In the page the icons take the text color around them.

## Proposals: what the code does not agree on

Nothing here is changed in the tokens or the page.

1. **Text that is hard to read.** Needed is 4.5:1. Measured in light: white on `accent` 3.65 (also in dark), `accent` on `card` 3.65 and on `accent-tint` 2.91 to 3.15, `danger` on its banner 2.77, `success` on `card` 2.02, `warning` on `card` 2.06. In dark: `accent` on `accent-tint` over a card 3.54. The four signal colors are the same in both themes, and they are chosen for dark. Proposal: give light its own, darker values.
2. **`muted` on `control`** (badges, segmented controls) is 4.41 in light and 4.44 in dark, just short.
3. **Eleven text sizes in use, many nearly equal:** 10, 11.5, 12, 12.5, 13, 14, 15, 16, 17 and 22px, and 36 to 50px for the title. Proposal: 11.5 becomes 12, 12.5 becomes 13, 16 becomes 15 or 17.
4. **Corners nearly equal:** 8, 9 and 10px; 14 and 16px; 18 and 22px. Proposal: 9, 14 and 18, as variables.
5. **`track` and `control-strong`** are nearly the same gray (22% and 28% in light, 34% and 40% in dark). One would do.
6. **No variables for space and corners.** They are written out in each rule.
