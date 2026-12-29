# NewtonGo changelog

The version is set in `GoGame.ns` (`kGoVersion`) and shown in the app's About slip.
When you build a release, set the same number in NTK's Project Settings.

## 1.4.3 (2026-12-28)

- Turning the screen: the app now lays itself out just after the rotation
  instead of during it, because 1.4.2 could lock up in Einstein, even offline.
  The same fix was confirmed there in NewtonHotline 1.0.3.
- The repository now includes a ready-to-install package, `NewtonGo.pkg`, and
  the script that builds it without NTK.

## 1.4.2 (2026-12-28)

- The app draws its whole background and border when it opens or the screen is
  turned (the same way as NewtonGammon and NewtonHotline).

## 1.4.1 (2026-12-28)

- Turning the screen no longer closes and reopens the app, which ended an online
  connection and could hang. The game, the connection and any open slip all stay.
  The same fix was confirmed in NewtonHotline.

## 1.4.0 (2026-12-21)

- Offline handicap games: after choosing a game under New, a second menu asks
  for a handicap (2 to 9 stones; up to 5 on 9x9). Black's stones go on the usual
  points, White moves first (the Newton plays at once in a game against it), and
  komi is 0.5. The info line and scoring use each game's own komi, and the saved
  game remembers it.
- Online handicap games confirmed on NNGS for all three challenge choices and for
  larger handicaps set by the opponent.

## 1.3.2 (2026-12-21)

- Online: when the server changes the komi during a game (NNGS sets it to 0.5
  after a handicap), the info line shows the new value.
- Handicap games confirmed on NNGS: 9x9 with 2 stones lands on G7 and C3, as on
  the server.

## 1.3.1 (2026-12-21)

- Online handicap: the `handicap N` request now goes out when the first game
  header arrives (the game is under way), not as soon as the match is created.
- Connection log shows the newest lines first.

## 1.3.0 (2026-12-21)

- Online handicap games: three new challenge choices where you play Black with
  2, 3 or 4 stones (9x9, 13x13, 19x19). When the game starts the Newton sends
  `handicap N`; the server's "Handicap N" line places the stones, plays the stone
  sound, and says it's White's move. An opponent's handicap is shown the same way.

## 1.2.2 (2026-12-21)

- Icon as a Mac resource file (`icon/NewtonGo Icons`, with its BasiliskII
  `.rsrc` and `.finf` entries) that NTK's Project Settings can use: PICT 128
  "NewtonGo icon" and its mask, PICT 129 "NewtonGo icon!".

## 1.2.1 (2026-12-20)

- Extras icon: a 32x32 black-and-white picture of a black and a white stone on
  the board, in `icon/` (PICT for NTK, PNG to view).

## 1.2.0 (2026-12-20)

- Prefs in the i menu now opens a preferences slip: a Stone sound on/off
  checkbox (remembered between sessions) and a Connection log button.
- README: lists what's been tested online, and how done works in scoring.

## 1.1.2 (2026-12-20)

- Online: the info line shows the game's komi, read from the server's games list
  when a game starts. The info line is now kept to one line.

## 1.1.1 (2026-12-20)

- Online: a game that ends by scoring now shows the server's score as the result
  (for example "You win: marisag2 7.5 to marisag3 1.0"). The "resigns" messages
  NNGS sends after a scored game no longer replace it.

## 1.1.0 (2026-12-20)

- Online play on IGS and NNGS servers through Newton Internet Enabler (1.1 or 2.0),
  tested against an NNGS server: login with a registered account, player list,
  accepting challenges, moves both ways with clocks, passing and marking dead
  stones, and resigning.
- Login slip with a Servers menu: IGS, go.gameplayer.club (NNGS) and Default.
- NIE endpoint set up the same way as MailV, so no NIE developer kit is needed.
- Stone sound when a stone is placed, in local and online games.
- Info button menu: About, Help, and Prefs (shows the connection log while testing).

## 1.0 (2026-12-20)

- First version: 9x9, 13x13 and 19x19 boards, two players or against the Newton,
  captures, ko, area scoring with 7.5 komi, undo, game saved on close.
