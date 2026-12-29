# Go for Newton

Version 1.4.3. See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

A Go game for the MessagePad 2000/2100 (Newton OS 2.1). It also runs in Einstein.

- 9x9, 13x13 and 19x19 boards
- Play two-player on one Newton, or play Black against the Newton (White)
- Captures, no suicide, simple ko. The game ends when both players pass in a row.
- Area (Chinese) scoring with 7.5 komi. After the second pass, tap any dead groups, then tap **Done**.
- Undo goes back up to 40 moves. In a game against the Newton, Undo also takes back the Newton's reply.
- The game is saved when you close the app and comes back when you open it again.
- The screen rotates.
- **Online play** on IGS (Pandanet), or on any NNGS-style server, through Newton Internet Enabler.

## Files

| File | What it is |
|---|---|
| `NewtonGo.pkg` | The ready-to-install package, always the latest version |
| `NewtonGo_1.4.3.pkg` | The same package, kept by version number |
| `GoGame.f` | The whole game as one NTK text file, with Mac (CR) line endings, ready for NTK |
| `GoGame.ns` | The same source with Unix line endings, for reading or for git |
| `icon/` | Extras icon: Mac resource file for NTK, plus PICT and PNG |
| `pkg/` | Script and compiler patch for building the package without NTK |

After changing `GoGame.ns`, make the NTK copy again:

    tr '\n' '\r' < GoGame.ns > GoGame.f

## Installing

Install `NewtonGo.pkg` like any other package, in Einstein or on the 2100. It appears in Extras as **Go**.

If you built an earlier version yourself with a different Application Symbol, remove that one first. The package uses `Go:fstltna`.

## Building with NTK 1.6.4

1. In NTK, choose **File > New Project**, then open **Project > Settings**:
   - Application Name: `Go`
   - Application Symbol: `Go:fstltna` (any `Name:Signature` you own will work)
   - Platform: `Newton 2.1`
2. Add `GoGame.f` to the project with **Project > Add File**.
3. Make a new layout with **File > New Layout**. Draw one plain **clView** of any size as the base view, then save it as `Go.lyt` and add it to the project.
4. Choose **Project > Mark as Main** (or the equivalent in your NTK version) with `Go.lyt` selected.
5. Make sure `GoGame.f` is listed **above** `Go.lyt` in the project window, so it is processed first. If it isn't, select it and use **Project > Process Earlier**.
6. Open `Go.lyt` and select the base clView. In the Browser, add an **afterScript** slot (Specific > afterScript) with this one line:

   ```
   foreach slot, val in kGoBase do thisView.(slot) := val;
   ```

   This copies every slot from the template into the base view when the project builds. That includes the view class, the methods and the child views, so you don't need to draw anything else in the layout.
7. For the Extras icon, copy the `icon` folder's `NewtonGo Icons` file into your BasiliskII shared folder **together with** its hidden `.rsrc` and `.finf` entries (merge them into the shared folder's own `.rsrc` and `.finf` folders). On the Mac it's a ResEdit resource file holding `PICT` 128 "NewtonGo icon" and its mask, `PICT` 129 "NewtonGo icon!". Add it to the project with **Project > Add File**, then in **Project Settings**, choose "NewtonGo icon" from the icon's **Resource** menu (and "NewtonGo icon!" for the mask, if there's a menu for it). `NewtonGo-icon.png` is the same picture, to view.
8. Choose **Project > Build Package**, then download the package to Einstein or to the 2100.

## Building without NTK

The included package was made with [tntk](https://github.com/ekoeppen/tntk) on Linux. You need CMake, a C++ compiler, flex, bison and Python 3 with Pillow.

    git clone https://github.com/ekoeppen/tntk && cd tntk
    cmake -S . -B build -DUSE_DCL=OFF
    patch -p1 -d build/_deps/newt0-src < ../NewtonGo/pkg/newt0-fixes.patch
    cmake --build build
    cd ../NewtonGo
    python3 pkg/build.py ../tntk/build/tntk ../tntk/examples/native

The patch matters; NewtonGammon's README explains why.

## Playing

- Tap the **i** button in the lower left corner for a menu:
  - **About** shows the version and contact details.
  - **Help** shows a short how-to-play note.
  - **Prefs** opens the preferences: turn the stone sound on or off, and view the connection log (the last few lines from the server, useful when something goes wrong online).
- Tap an intersection to place a stone. A small dot marks the last move.
- **New** opens a menu where you pick the board size and whether you play the Newton or another person, then a second menu for a handicap: 2 to 9 stones for Black (up to 5 on 9x9). In a handicap game White moves first and komi is 0.5.
- **Pass** passes your turn. During scoring this button changes to **Done**.
- **Undo** takes back moves. Using it during scoring cancels the scoring and returns to the game.
- When scoring, tap a group to mark it dead (a grey X appears) and tap it again to unmark it. Then tap **Done**. Small squares show each side's territory.

## Playing online

You'll need Newton Internet Enabler 1.1 or 2.0 installed and a working Internet setup (on a real 2100, or in an Einstein build that has networking).

1. Tap **Online**. The login slip suggests `igs.joyjoy.net`, port `6969`. Port `7777` also works. The slip remembers the last server, port and name you used. Tap **Servers** to pick IGS, the NNGS server at `go.gameplayer.club`, or **Default** (IGS as `guest`); your choice is saved as the server to use next time.
2. Enter your IGS account name and password, or type `guest` with no password. Then tap **Connect**. The password field shows what you type, and the password is sent unencrypted, just as with any IGS telnet client. The game never saves the password.
3. While you're online, the buttons change:
   - **Players** lists who's open for a game (up to 18 names, with players marked ! listed first). Tap a name, then choose the size, time and colour, and the game sends the challenge. The last three choices are handicap games, where you play Black with 2, 3 or 4 stones; once the game starts the Newton asks the server for the stones, and White moves first.
   - **Pass** passes, and becomes **Done** during scoring.
   - **Resign** resigns, after asking you to confirm.
   - **Log off** disconnects and brings back the local game you had before going online.
4. When someone challenges you, a slip asks you to accept or decline. If you're already in a game, the challenge is declined automatically.
5. Tap the board to play. The server has the final say: your stone only appears once the server echoes the move back. The info line shows both clocks, with byo-yomi stones left in brackets.
6. After two passes, tap dead stones (the server confirms each one), then tap **Done**. Marking or unmarking a group after someone has said done cancels it, so both players say done again. The server's result appears in the status line.
7. The info line shows both clocks and the game's komi.

For another NNGS server, enter its host and port. The protocol is nearly the same; the game sends both IGS's and NNGS's command for client mode.

### What's been tested

Online play has been tested on an NNGS server (go.gameplayer.club) from Einstein with NIE 2.0:
registered login, the player list, challenges in both directions, moves both ways with clocks,
komi and the stone sound, resigning, scoring through to the final result, and handicap games (all three challenge choices, and larger handicaps set by the opponent).

Not tested yet:

- **IGS itself** with a registered account. IGS uses the same protocol, and guest login and the
  player list do work there.
- **Time running out**, and **adjourned games**.
- **Turning the screen in the middle of an online game** (turning it is confirmed in Einstein).

If something goes wrong online, **i > Prefs > Connection log** shows the last lines the server sent.

## Notes on the Newton opponent

The Newton plays using simple rules rather than looking ahead. It captures, saves its groups from atari, puts your groups in atari, avoids self-atari and leaves its own eyes empty. It passes when it has nothing useful left to play. It gives beginners a fair game on 9x9 but is easy to beat on 19x19. Expect it to think noticeably longer on 19x19 than on 9x9.

## If NTK reports an error

- **Undefined constant `ROM_fontSystem9` or `ROM_fontSystem10Bold`:** replace it with
  `{family: 'espy, face: 0, size: 9}` or `{family: 'espy, face: 1, size: 10}`.
- **Undefined `vfLtGray` or `vfGray`:** replace it with `vfWhite` (plainer, but it works).
- **The About text shows as one long line:** replace each `\n` in `kGoAboutText` with `\u000D\u`.
- **Undefined `goBase` (warning):** this is expected and harmless. Child views find `goBase` at run time through their parent.
