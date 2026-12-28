# Interaction

For keyboard shortcuts, an app driven from the keyboard, text measured before it is drawn, and long
lists with a cursor.

## Measured text

Anything that measures text before drawing it (an SVG layout, a canvas, fitting a width)
waits on `document.fonts.load` for every face it draws in, the italic and bold included.
Measured in the fallback face, a label is sized for other glyphs and clipped once the real
face arrives. A test pins that the faces load before the measuring call.

## Keyboard

A shortcut on a digit or a punctuation key matches `KeyboardEvent.code` (`Digit1`), never
`key`: on AZERTY a bare digit key's `key` is `&`. A letter stays on `key`, which follows the
layout the user reads.

An app driven from the keyboard (a tool, a board, an IDE-like window) keeps these too:

- Every action has a visible control and a key. A key-only action is undiscoverable, and a
  button-only one is slow. Both call the same function. The control's tooltip and
  accessible label name the key.
- A key hint (a key bar, a chip beside a control) shows only keys that act in the current
  state. A hint for a key that does nothing teaches the user to ignore hints.
- Focus is unmistakable: the focused pane is lit and the others recede. A selection is
  solid only in the focused pane. Elsewhere it stays visible but quieter, never cleared,
  so moving back finds it.
- A click never moves the focus out of where the keys go. A button, and a popup's scrim,
  prevent the default of their `mousedown` and act on `click`, so a press on either leaves
  a popup's input focused. A window-level click guard that lets the scrim through is no
  help here: the scrim's own press is the one that blurs the input.
- A state is never told by colour alone. A lamp, a status or a tab's state also carries a
  word or a glyph.

## Long lists

A long list with a cursor (a diff, a table, a board) re-renders only the rows a change
reaches. Each row is a memoised component whose props are what it draws (its line, whether
the cursor is on it), never the whole list or a callback rebuilt each render. A cursor move
then redraws two rows, and a keystroke in a box redraws one. A test counts the renders a
move causes, so a later prop that defeats the memo fails the build rather than lagging.
