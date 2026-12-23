# Changelog

## Unreleased

### Fixed

- "New song" stops a running separation. Before, Demucs kept running, and opening the same song again could mix up the files of both runs.
- A server restart during a separation is reported. Before, the page waited forever.
- Leaving during an upload no longer opens the song later.
- The same file can be chosen again after an error. `.aif` files are accepted.
- A file dropped beside the drop zone no longer replaces the page.
- A preview is as loud as the same part of the song. Before, a loud chorus in a quiet song was turned down.
- The tempo is accurate to 0.3 BPM on test tracks. Before, 120 BPM was measured as 117.5, so synced sweeps drifted.
- Tempo choices of the assistant match the buttons on the page.
- Wrong values in a render request no longer cause a server error.
- Another size of the assistant's model no longer counts as installed. A model that answers too slowly gives a clear message.
- The setup starts again after a broken download, and the browser opens when the server is ready.
- Setup needs Demucs 4.1, which no longer depends on torchaudio for saving files.

### Changed

- The page loads nothing from outside; the font is included.
- Requests from other websites are refused.
- `start.sh` sets up and starts on Mac and Linux. Python 3.10 or newer is needed.
- The page is split into several files, the server into routes, jobs and rendering.
- The project is under the MIT license.
