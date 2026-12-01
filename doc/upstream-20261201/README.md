# December 1 upstream sync: full Firestorm merge

This round **merges Firestorm master** instead of cherry-picking individual
fixes. Folderstorm's last real merge base was Firestorm `261551764`
(2026-09-06). The [November 1 round](../upstream-20261101/README.md) only
imported selected fixes, so the code was still on the 26.3/26.4 base while
Firestorm moved to 26.5.

| | |
| --- | --- |
| Upstream | `FirestormViewer/phoenix-firestorm` master `4c731f5599f9` (2026-11-28) |
| Previous merge base | `261551764` (2026-09-06) |
| Upstream non-merge commits brought in | 723 |
| Files changed by the merge (vs. Folderstorm main) | about 2,250 |
| Textual conflicts | 61 files, all resolved by hand |
| Viewer version | 26.3.0 → 26.5.0 (upstream `VIEWER_VERSION.txt`) |

After this merge, future syncs are ordinary `git merge firestorm/master`
runs that only see what changed after `4c731f5599f9`.

## What upstream brings

These came from Firestorm master, mostly through its Second Life
`release/26.5` and `develop` merges:

- Second Life 26.5: game controller support and the controller/flycam
  rework, chat history modernization (server chat history, loading
  spinner), WebRTC updates (`StopMicCaptureWhenMuted`, now on by default),
  the Velopack 1.2.161 update, and macOS render-context fixes.
- The Linux window layer is now one SDL3 `llwindowsdl.cpp` (the SDL2 file
  is gone), with a rewritten Linux crash reporter and desktop installer.
- Firestorm features: camera links, bookmarks and tours; pinning floater
  position and size; RLVa for flycam; Ctrl+drag build on HUDs; the Favorite
  Wearables login behaviour; @setoverlay covering snapshots; "switch to
  shared environment after teleport"; portrait texture-preview aspect ratios.
- A large batch of crash, undefined-behaviour and leak fixes (Hecklezz,
  Beq, Trish and LL), plus translation updates.
- Two fixes Folderstorm had already imported in Boost-adapted form
  (`1ecc5eacc`, `7eb2c061f`, disk-cache accounting and watermarks) now come
  in as upstream's own `std::filesystem` versions.

## How conflicts were resolved

The goal everywhere was to keep upstream's code and put Folderstorm's
behaviour back on top. The merge commit message has the full list. The
ones worth a second look:

| Area | Resolution |
| --- | --- |
| Window layer (`llwindow*.h/.cpp`) | Upstream made the size/position getters `const`. `getMonitorRectsInClient()` is kept. The X11 monitor code moved from the deleted `llwindowsdl2.cpp` to SDL3 `llwindowsdl.cpp` (`SDL_GetDisplays`, `SDL_GetWindowSizeInPixels`). Win32 now invalidates the monitor cache inside upstream's new `WM_DISPLAYCHANGE` lambda. |
| Key bindings (`llviewerinput.cpp`) | Upstream changed key actions to take `const LLKeyPressState&`. Character, session and workspace shortcuts were moved to the new signature. |
| Snapshots (`LLViewerWindow::rawSnapshot`) | Folderstorm's RAII cleanup and offscreen monitor capture are kept. Upstream's full-resolution buffer size (`mRT->width/height`, so `RenderResolutionDivisor` is not applied twice) and its wide-aspect FOV crop are adopted. The FOV is restored in the cleanup. |
| RLVa overlay | Upstream now draws through a `glViewport` set to the raw world-view rect, which already covers an offset custom viewport. Folderstorm's hit-test change is kept. |
| Inventory cache | Folderstorm's async loader is kept. It already gunzips into a temp file for each request, which covers upstream's new second-instance guard. |
| IM pipeline (`llimview.*`) | Both upstream's `history_context` (ChatService history) and Folderstorm's assistant `live_sequence` are passed through translation and `processAddingMessage`. Translation callbacks keep Folderstorm's session guards. |
| Velopack (Windows) | Folderstorm's own shortcut handling (`fs_update`) is kept. Upstream's taskbar AppUserModelID scheme is compiled in but switched off (`FS_USE_APP_USER_MODEL_ID = false`). Folderstorm's viewer and host shortcuts don't carry that ID, and a mismatch would split taskbar icons. |
| Build | `00-Common.cmake` takes upstream's new Linux flags and keeps the AVX/AVX2 switch. `configure_firestorm.sh` takes `--run-tests` and the OpenAL switch removal. The in-repo `fs-build-variables` fallback now also exports `LL_BUILD_RELEASE`, `LL_BUILD_RELWITHDEBINFO` and `LL_BUILD_DEBUG`, because upstream CMake now reads those instead of `LL_BUILD`. |
| Linux crash reporter | Upstream's rewrite, with Folderstorm wording. The product name still comes from `VIEWER_CHANNEL` and the database from `BUGSPLAT_DB`. |
| Settings | Folderstorm's `FSOutfitListSortOrder` (with the one-time legacy import at `-1`) stays the only definition. Upstream added the same key. |
| Preferences | Still resizable and taller. The minimum height went up 60 px, to match upstream's 60 px taller panels. |
| CI | The upstream workflows Folderstorm removed (`build.yaml`, `cla.yaml`) stay removed. |
| Removed upstream files | `linux_tools/client-readme.txt` is gone: upstream no longer ships it, so Folderstorm's settings-folder note in it would never reach users anyway. `fsversionvalues.h.in` is gone too, and no Folderstorm code used it. |

### Compile breaks found after the merge

These merged without textual conflicts but no longer compiled against the
26.5 APIs. They are fixed in their own follow-up commits:

- `LLLiveLSLEditor::onRunningCheckboxClicked/onReset` are now members, so
  Folderstorm's execution hook can't use the old static `self`.
- `LLScriptAssetUpload` takes a compile-target string (for Luau), in both
  the task and the inventory constructor. The assistant's script save
  (`fsobjecttools`) and content save (`fscontentlistener`) now pass `"mono"`.
- `LLViewerObject::saveScript` gained a `template_id` argument.
  `fsobjecttools` passes `LLUUID::null`, like upstream's own callers.
- `mLiveFile` moved from `LLScriptEdCore` to `LLScriptEdContainer`. The
  assistant source-busy checks in `llpreviewscript.cpp` now read it there.
- On Linux, upstream's `llglheaders.h` now pulls `GL/glx.h` into the
  precompiled header. Its X11 macros broke the curated-preferences model:
  `None` clobbered `Effect::None`, and POSIX `read` made the adapter's local
  `read` helper ambiguous. `fspreferencesmodel.h` now undefines `None`, and
  the helper is renamed `readPreference`.
- Source-contract test fixtures were updated for the new signatures.

## Validation

Done in a Linux container (GCC 13):

- Folderstorm helper suite (`indra/newview/tests/folderstorm`, the same as
  the *Folderstorm regressions* workflow): **105/107 pass**. The same two
  tests (`landmark_favorite_folders`, `contents_put_native`) also fail on
  unmerged `main` here: GCC 13 rejects their fixtures with
  `-Werror=sign-compare` and `-Werror=dangling-reference`. They are not
  caused by the merge.
- Upstream Linux installer and launcher tests
  (`indra/newview/linux_tools/tests`), run against the merged `install.sh`
  with Folderstorm's settings-migration prompt: **10 passed, 593 subtests
  passed**.
- XML: every XML file the merge changed parses. No duplicate keys were
  added in `app_settings` (the one duplicate in `client_list_v2.xml` is
  upstream's own).
- Full Linux viewer compile: every translation unit except
  `llmodelpreview.cpp` compiles; see the
  [compile section below](#linux-compile-check).

Not done: Windows/MSVC and macOS builds, packaging, the installer, and any
in-world check. Windows-only paths changed in this merge (`llwindowwin32`,
`llvelopack`, `lldragdropwin32`) were reviewed by reading the code only.

## Decisions for Marty

1. **AppUserModelID (Windows taskbar).** Kept off for now. To turn it on,
   the viewer and host shortcuts in `fsinstallwindows.h` need matching IDs.
2. **`StopMicCaptureWhenMuted` now defaults to on** (upstream 2f9cd9b6).
   Check this against the host microphone grants in a real voice session.
   This also covers the Firestorm half of risk draft #175.
3. **Risk drafts #172–#175** still apply on top of this merge. Their SL
   sources (`432b726d67`, `e7fc2fc32d`, `1af02acdf5`, `c8c22bbfed`,
   `d632b85899`) are SL `develop`-only and not in Firestorm master yet.
   Rebase those drafts onto the new main before deciding on them.
4. **Second Life `develop` after `373addb1`** (about 300 commits) was not
   reviewed this round. Once Firestorm merges its next SL release, the next
   ordinary merge will bring most of it in.

## Linux compile check

The full viewer target (`firestorm-bin`) was configured and compiled with
Makefiles (Release, OpenSim, no FMOD/KDU/Havok, `LL_TESTS=ON`) in a Linux
container, against the merged tree plus the follow-up fixes.

- Every library (`llcommon` through `llui`, `llwindow` with the SDL3 port,
  `llrender` and the rest) compiled.
- Every `newview` translation unit compiles, except as noted below. The
  failures the merge caused are the API breaks listed above, and all of
  them are fixed.
- Seven unchanged Folderstorm files (`fsassistantsocial`, `fschatupload`,
  `fsfloatergifboard`, `fsobjecttools`, `fsposelistener`, `fsreleaseviewer`,
  `fssharedposemanager`, plus `fscrashviewer` for one fortify warning) fail
  only GCC's `-Werror` (`misleading-indentation`, one `uninitialized` in an
  inlined `memcpy`). They compile with `-Wno-error`. These warnings predate
  the merge: the files are unchanged, and Linux `-Werror` was already on.
  They matter only for anyone building Folderstorm on Linux with GCC.
- `llmodelpreview.cpp` was not checked, because the real GLOD package was
  not available here (see below). Upstream and Folderstorm have the same
  file.
- After building, the library tests `llbase64` (including the merged
  Folderstorm binary-message cases), `lldir`, `lldiskcache` and
  `lldiriterator` passed.

Limits of this check: `3p.firestormviewer.org` and the LL S3 bucket were
unreachable from the container. GLOD, discord-rpc, Vivox/SLVoice,
jemalloc, glib, nanosvg and Go 1.25 were replaced with stubs, system
packages or the upstream source headers. Linking and running the viewer
were not attempted.
