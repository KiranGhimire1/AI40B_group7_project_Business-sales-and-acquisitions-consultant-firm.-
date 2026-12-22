# Bizznalatics landing page

Plain HTML, CSS and JavaScript. No build step.

| File | What it holds |
| --- | --- |
| `index.html` | All sections and the English text |
| `css/styles.css` | All styling, in page order |
| `js/config.js` | Address of the Flask app, and plan prices |
| `js/i18n.js` | The Nepali text and the language switch |
| `js/scene.js` | Moving clouds, light beam, rain and sunrise (WebGL) |
| `js/main.js` | Hero sequence, scroll scenes, sample dashboard, menu |
| `assets/` | Photos |

## Run it

From the project folder:

    python -m http.server 4173 --directory landing

Then open http://localhost:4173

## Photos

Until a photo is in `assets/`, the page draws a stand-in. Export the images from Stitch and save them with these names:

`valley-storm.jpg`, `valley-sunrise.jpg`, `terraces.jpg`, `notebook.jpg` (cropped to the book), `shop.jpg`, `restaurant.jpg`, `factory.jpg`

## Change the text

English is in `index.html`. Each piece has a `data-t` name, and the Nepali with the same name is in `js/i18n.js`. Change both together.
