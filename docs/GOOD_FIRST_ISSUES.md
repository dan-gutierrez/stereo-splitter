# Good first issues

Small, separate tasks. Each names where to start and how you know it is done. They are not on GitHub as issues yet; open one before you begin, so two people do not do the same work.

1. **Speak slider values.** Screen readers read "0.25" where the page shows "0.25 Hz". Set `aria-valuetext` where the label is written: `buildStemCard` and `labelMaster` in `shells/web/js/mixer.js`. Done when a page test reads "18 ms" from the width slider.
2. **Double-click a slider to reset it.** Start in `buildStemCard`, with `defaultStem` for the values. Done when a page test moves a slider and resets it.
3. **Mute and solo.** The quietest volume is -24 dB, which you can still hear. Add `mute` to `schema/mix_document.schema.json`, `core/mix_document.py`, `server/render.py` and the stem card. Done when a muted stem adds nothing to the render.
4. **Same orbit in preview and full render.** A preview starts every sweep at zero. Give `apply_mode` in `core/dsp.py` a start time and pass the start of the window from `server/render.py`. Done when the preview equals the same part of a full 8D render before the reverb.
5. **Show and empty the cache.** Add a route for its size and a button to empty it. Start in `server/jobs.py`. Done when a song that is open is never removed.
6. **Readable status colors in light mode.** Green, orange and red text on white is hard to read; the numbers are in `design-system/project/README.md`. Done when each pair reaches 4.5:1.
7. **A Windows start script.** The same steps as `start.sh`, in PowerShell. Done when it works on a clean Windows 11 computer.
8. **Try Linux for real.** Run `./start.sh` and `tools/check_separation.py` on a Linux computer and write down what is missing.
