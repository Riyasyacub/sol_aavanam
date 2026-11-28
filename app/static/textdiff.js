"use strict";

// Word-by-word comparison, so the user can see what correction changed.
function diffWords(before, after) {
  const a = before.split(/\s+/).filter(Boolean);
  const b = after.split(/\s+/).filter(Boolean);
  // length[i][j]: longest run of shared words in a[i..] and b[j..].
  const length = Array.from({ length: a.length + 1 }, () =>
    new Uint16Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--) {
    for (let j = b.length - 1; j >= 0; j--) {
      length[i][j] = a[i] === b[j]
        ? length[i + 1][j + 1] + 1
        : Math.max(length[i + 1][j], length[i][j + 1]);
    }
  }

  const parts = [];
  const add = (type, word) => {
    const last = parts[parts.length - 1];
    if (last?.type === type) last.text += ` ${word}`;
    else parts.push({ type, text: word });
  };
  let i = 0;
  let j = 0;
  while (i < a.length || j < b.length) {
    if (i < a.length && j < b.length && a[i] === b[j]) {
      add("same", a[i]);
      i++;
      j++;
    } else if (i < a.length && (j >= b.length || length[i + 1][j] >= length[i][j + 1])) {
      add("removed", a[i++]);
    } else {
      add("added", b[j++]);
    }
  }
  return parts;
}

if (typeof module !== "undefined") module.exports = { diffWords };
