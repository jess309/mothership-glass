# Glass readability check

A virtual KWin 6.8 Wayland session loaded the shipped Glass preset. The scene used Plasma labels with the clear panel helper above the Control Center display and sound rows in the theme’s dialog frame. All content was synthetic. The backgrounds were near-white, near-black and an 18-pixel mosaic of light, dark and saturated colors.

At 100% scale the white menu labels nearly disappeared on the bright background. Light squares in the mosaic interrupted the clock and menu text. The small volume and brightness labels faded into the dark theme’s glass over the bright background. The dark background remained readable.

The clear panel requests no blur, so changing the compositor tint would miss the menu labels. A close shadow now follows text and icons on accelerated panels. The dark Control Center uses a darker local wash and lighter secondary text. The global Glass preset and wallpaper sampling for dock icons are unchanged.

In a repeat capture, the bright-background display percentage had a sampled lightest-to-darkest pixel contrast of 5.2 to 1, up from 3.3 to 1 in the same area. The measurement compares these two captures only. The clear labels retained visible edges across all three backgrounds. The light palette and generated light frame were also checked separately at 125% scale.

To repeat the check, use a disposable Plasma session and confirm Glass is loaded. Compare the clear menu bar and the Sound and Display controls over each background. Check both palettes and verify that the area between menu items remains transparent. Run the clear panel and dock contrast tests for theme restoration and local icon correction.
