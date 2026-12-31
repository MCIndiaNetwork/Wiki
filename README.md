# MCIndia Network wiki

The pages of https://mcindia.net/wiki. Change a page here and the website shows it
about 5 minutes later. No website update is needed.

## Change a page
1. Open the file in `pages/` on GitHub.
2. Press the pencil button, change the text, press **Commit changes**.
3. Look at the **Actions** tab: a green tick means it is published. A red cross
   means something is wrong; open it and read the line that starts with `ERROR`.
   The website keeps the old pages until it is green again.

## Add a page
Press **Add file → Create new file** and name it `pages/<section>/<name>.md`
(small letters, numbers and `-` only). Paste this and change it:

```
---
title: Bread of the Road
server: survival
category: Food
rarity: rare
icon:
summary: One short sentence about this page.
tags: [food, farm]
order: 100
---
## Where you get it
Write here. Link another page like this: [[items/bread-of-the-road]] or [[items/bread-of-the-road|your own words]].
```

| Line | What to write |
|---|---|
| title | name shown on the page (needed) |
| server | `survival`, `oneblock` or `network` (needed) |
| summary | one short sentence, used in lists and search (needed) |
| category | group inside the section, used by the filter |
| rarity | empty, `common`, `uncommon`, `rare`, `epic`, `legendary`, `mythic`, `divine` |
| icon | empty, or a picture like `images/bread.png` |
| tags | extra words that search should find |
| order | small numbers come first |
| hidden | `true` keeps the page off the website |
| facts | lines `- Name: value`, shown in a box |

You can use headings (`##`), lists (`-`), **bold**, tables, quotes (`>`), links and
pictures from `images/`. HTML is not shown.

A new section is a new folder with a file `_section.md`:

```
---
title: Fish
summary: Every fish and where to catch it.
layout: item
order: 50
---
```
`layout` is `guide`, `item`, `boss` or `lore`.

## The "Popular" row
`popular.txt` lists the pages shown first on the wiki home, one per line, like `start/how-to-join`.

## Crafting grid
````
```recipe
result: Torch x4
row:  ;; Coal ;;
row:  ;; Stick ;;
row:  ;;  ;;
```
````
Three `row:` lines, three places in each, split by `;;`.

## Pages made by the computer
Many pages come from the game files. They have these two lines:

```
<!-- wikigen:start -->
<!-- wikigen:end -->
```
Text **between** them is written again at the next update. Write your own text
**above or below** them and it stays. To keep your own title, summary or other top
line, add `locked: [summary]` at the top of the page.

## Rules
- This repository is public, also the hidden pages. Write nothing secret.
- No things that players cannot use yet, no secret places, no puzzle answers,
  no staff commands, no player names.
- Only pictures that we drew ourselves. Never pictures from packs we bought.
- Use simple English.
