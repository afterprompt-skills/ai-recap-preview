# AI Recap

Turn a year of conversations into 11 interactive story cards. See your busiest day, scratch off three quiz answers and find out which line you kept sending back.

## Get started

Download [ai-recap.zip](https://github.com/afterprompt-skills/ai-recap/raw/refs/heads/main/ai-recap.zip) and add it as a custom skill in Claude. Enable the skill, then ask

> Make my AI Recap for this year using the chats you can access.

Open the resulting HTML in a browser. Tap either side, swipe or use the arrow keys. Select **All cards** to jump to a story. Scratch the quiz panels or focus one and press Enter.

## Personalize your story

Each card shows a character icon, **My Story** and the time since the recap was generated. The label starts at **Just now** and changes to minutes, hours and days. No photo is required.

Tap the icon to choose a JPEG, PNG or WebP from your device. The photo appears on all cards in this view only. It stays in your browser and resets when you reload the file. Tap Play to resume if paused.

## Try the sample locally

With Python 3.9 or newer, run this command from the repository root.

```sh
python -X utf8 scripts/render.py assets/example.json sample.html
```

The sample uses fictional data. The HTML includes all three fonts and runs offline.

## What the numbers mean

The counter reads ChatGPT or Claude conversation exports in ZIP or JSON format. It counts user messages within the selected year and time zone. Native CLI logs require a separate conversion. Missing figures appear as dashes. The time receipt needs your own estimates or measured comparisons.

Both Python scripts use the standard library and run locally. If you give a chat export to an AI assistant, that service receives the file. Share only the material you want it to process. Review your cards before sharing them with anyone else.

## License

The skill and story template are available under the [MIT License](./LICENSE). You may remove the small “Made with Afterprompt” credit from the cards. Keep the license notices when redistributing the software or substantial portions of it.

The bundled fonts retain their own [SIL Open Font Licenses](./assets).
