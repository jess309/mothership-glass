// SPDX-License-Identifier: GPL-3.0-only
.pragma library

function linear(c) {
    c /= 255
    return c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4)
}

function luminance(r, g, b) {
    return .2126 * linear(r) + .7152 * linear(g) + .0722 * linear(b)
}

// Sample the icon itself, excluding transparent margins, soft shadows and
// antialiased edges. Only nearly uniform neutral glyphs can become masks.
function artwork(pixels) {
    let total = 0, count = 0, low = 1, high = 0, colored = 0
    for (let i = 0; i < pixels.length; i += 4) {
        if (pixels[i+3] < 150) continue
        const r = pixels[i], g = pixels[i+1], b = pixels[i+2]
        const y = luminance(r, g, b)
        total += y
        ++count
        high = Math.max(high, y)
        low = Math.min(low, y)
        if (Math.max(r,g,b) - Math.min(r,g,b) > 30) ++colored
    }
    return count ? { luma: total/count, mono: !colored && high - low < .09 } : null
}

function correction(icon, background) {
    if (!icon || background < 0) return 0
    const ratio = (Math.max(icon.luma, background)+.05) / (Math.min(icon.luma, background)+.05)
    if (ratio >= 3) return 0
    if (icon.mono) return background < .18 ? 1 : -1
    // Keep the palette and internal contrast of detailed artwork. Only
    // lift predominantly dark icons against similarly dark backgrounds.
    if (icon.luma >= .14 || background >= .18) return 0
    return Math.min(.38, (3 - ratio) * .24)
}
