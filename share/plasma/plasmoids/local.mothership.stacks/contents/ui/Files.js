// SPDX-License-Identifier: GPL-3.0-only
.pragma library
function kind(name, directory) {
    if (directory) return "Folders"
    const n = name.toLowerCase()
    if (/^(screenshot|screen shot|spectacle|screen capture)[ _.-]/.test(n)) return "Screenshots"
    const ext = n.split(".").pop()
    if (/^(jpg|jpeg|png|gif|bmp|heic|heif|webp|tiff?|avif|exr|svg|dng|raw|ico)$/.test(ext)) return "Images"
    if (/^(mp4|m4v|mov|avi|mkv|webm|mpg|mpeg)$/.test(ext)) return "Movies"
    if (/^(mp3|m4a|flac|aac|ogg|opus|wav|aiff)$/.test(ext)) return "Audio"
    if (ext === "pdf") return "PDFs"
    if (/^(zip|tar|gz|xz|rar|7z|tgz|bz2|zst|iso|deb|rpm|dmg|pkg)$/.test(ext)) return "Archives"
    if (/^(txt|odt|docx?|xlsx?|pptx?|csv|md|pages|rtf|ods|odp|epub)$/.test(ext)) return "Documents"
    if (/^(sh|py|rs|js|ts|css|html|c|cpp|h|java|json|qml|xml|toml|go|yaml|yml)$/.test(ext)) return "Code"
    if (/^(desktop|appimage|app|exe)$/.test(ext)) return "Applications"
    return "Other"
}
function icon(type) {
    return ({"Folders":"folder","Images":"image-x-generic","Screenshots":"image-x-generic",
        "Movies":"video-x-generic","Audio":"audio-x-generic","PDFs":"application-pdf",
        "Documents":"x-office-document","Archives":"package-x-generic","Code":"text-x-script",
        "Applications":"application-x-executable"})[type] || "text-x-generic"
}
