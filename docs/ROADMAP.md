# Roadmap

What we want to build next, in rough order. No dates: this is spare-time work. Each step has a check that says when it is done.

| Step | Done when |
|---|---|
| **Hear changes at once.** Play the settings live in the browser with Web Audio. The current renderer stays for downloads. | A moved slider is heard in under 100 ms |
| **Save and share settings.** Save a Mix Document as a file and use it on another song. Only settings are shared, never audio. | Settings saved from one song load on a different one |
| **Presets.** A few named starting points, stored as partial Mix Documents. | One click sets the mixer |
| **Exchangeable separation.** Put Demucs behind a small interface, so another model can be used, also one with a clear license for its weights. | The tests pass with two providers |
| **Exchangeable language model.** The same for Ollama, plus a set of example requests with expected settings. | Two providers run the same examples, with a score |
| **Desktop app and Windows.** An installer, so nobody needs a terminal. | It starts on a clean Mac and a clean PC |

## Out of scope

- Sharing or hosting audio. Songs stay on the computer of the person who owns them.
- Anything that makes the local app depend on an account or a server.

Small tasks to start with: [GOOD_FIRST_ISSUES.md](GOOD_FIRST_ISSUES.md).
