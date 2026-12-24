# Expo poster

A1 portrait (594 x 841 mm), made from the website's own page [`web/src/poster/`](../../web/src/poster/), so it
uses the same colours and type as the site. Open `poster.html` on the site to see it; add `?theme=light` for the
lighter print.

| File | Use |
|---|---|
| `tradeguard-poster-A1-dark.pdf` | Matches the website. Final size, no bleed. Send this if the print shop does not ask for bleed. |
| `tradeguard-poster-A1-dark-print-3mm-bleed.pdf` | Same, with 3 mm bleed on every side (600 x 847 mm). Send this if the shop asks for bleed. |
| `tradeguard-poster-A1-light-*.pdf` | Light background: uses much less ink and is easier to read under bright hall lights. |

## Printing

- **Size:** A1 is best (readable from about two metres). A0 to A3 have the same shape, so any A-size works from the
  same PDF; the smallest text (the fine print and the source line) gets hard to read below A2.
- Tell the shop: one page, print at 100% (do not "fit to page"), colour, matt or satin paper. The PDFs are vector,
  with the fonts embedded, so there is no resolution to worry about. The QR code is part of the vector artwork.
- A full dark background prints heavily and can show small marks on some inkjet plotters. If the shop warns about
  that, use the light version.
- Print one small test (A4 or A3) first and scan the QR code with a phone.

## Changing it

Edit `web/src/poster/Poster.tsx` and `poster.css`, run `cd web && npm run build`, then export again (Chrome: open
`poster.html`, Print, paper A1, margins none, background graphics on, Save as PDF). If the website address changes,
regenerate `web/src/poster/qr.ts` (it is a QR code for the address, made once with the `segno` package).
Booth number: add it to the header in `Poster.tsx`; it is not on the poster yet.
