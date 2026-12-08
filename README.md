# JurisDefenceAI – Website Package

Advocate website with the JurisDefenceAI legal-information app. It is fully static: no server, no API key and no paid service.

## Folder layout
```
index.html          Advocate website (click "Open JurisDefenceAI" to open the app)
jurisdefenceai/
  index.html        JurisDefenceAI app: Bare Acts reader, legal guides, judgments, forms, notes, calculators
library/            Judgment PDFs and Bare Act PDFs (library/acts/)
```

## Put it online (free)
1. Create a free GitHub repository and upload the contents of this folder (index.html at the top level).
2. Settings → Pages → Deploy from a branch → `main` / root → Save.
3. Open the address GitHub shows (for example https://yourname.github.io/repository-name/).

## Before public launch
- Check the sample Act text against the official India Code (https://www.indiacode.nic.in/) before relying on any section.
- Check the judgment links and court addresses once a month; they can change.
- Keep the disclaimer: general legal information, not advice, not reviewed by an advocate.

## Bare Acts and PDFs
- `library/acts/` holds one PDF (or text file) per Act. The "Free PDFs" page and the Act reader link to these files, so upload this folder with the rest of the site.
- Acts whose text was read reliably are shown section by section. The other Acts open their original PDF in the reader.
- To add or replace an Act: put its file in `library/acts/` with a lowercase name using underscores, add its entry to `tools/acts_manifest.json`, then run `python3 tools/build_acts.py <folder-of-txt-files>` and upload `jurisdefenceai/acts-index.js` and `jurisdefenceai/acts/`.
