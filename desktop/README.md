# LiftPlan for Windows

A small Rust program (Tauri) that opens the live app, https://gabecarv.github.io/liftplan/, in its own window. The app is still `../index.html`: a release there reaches the desktop by itself. Only changes in this folder need a new installer.

- `src/main.rs`: the window, and which links stay inside or open in the browser. The web page has no access to the Rust side.
- `start/`: the page shown for a moment at launch, and when the first launch has no internet.
- `test/`: installs the built app on a Windows machine and drives it (tabs, exports, links, one window, offline).

The "Desktop app" GitHub Action builds the installer and runs those checks. The installer is not signed, so Windows may warn before running it.

Workouts stay on that computer, separate from the phone, until device sync ships.
