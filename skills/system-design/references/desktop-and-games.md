# When there is no server: desktop programs and games

What to size and check for a program that runs on the user's own computer.
The load tiers in `right-sizing.md` count requests to a server, and these
systems have none. Each rule carries the ID of its source; the sources are in
`sources.md`. Every fact you record follows `grounding.md`. [mechanics]

## Contents

1. What replaces the load tier
2. Getting a desktop program onto someone's computer
3. Keeping it up to date
4. A game's budget is time per frame
5. Building and exporting a game
6. What still applies

## 1. What replaces the load tier

- Do not give a desktop program or a game a load tier. Say that the tiers do
  not apply, and why. [mechanics]
- Ask instead: how many people have it installed, on which operating
  systems, how a new version reaches them, and for a game the slowest
  machine it must run on and the frame rate it aims for. Record the answers
  as what the owner said. [mechanics]
- Criticality, team and budget are judged as for any other system. [mechanics]

## 2. Getting a desktop program onto someone's computer

- A program that is packaged and distributed should be code signed. [W1]
- Signing certifies that the program was made by its publisher, and an
  unsigned one sets off the security checks of the user's operating system. [W2]
- On Windows, a program with no signature gets a warning that the user must
  click past, and an organisation's policy can stop it altogether. [W4]
- A signed Windows program is still flagged until it has built a
  reputation, and the costlier kind of certificate no longer skips that. [W4]
- On macOS, software distributed outside the store with a Developer ID must
  also be notarized to run under the default settings. [W3]
- Notarization is an automated check for malicious content. It is not a
  review of the app. [W3]
- Signing ties releases to one identity, so who holds the certificate is a
  decision that is hard to undo. Treat it as a major decision. [mechanics]

## 3. Keeping it up to date

- Decide how a new version reaches people before the first outside user
  installs the program. [mechanics]
- An automatic updater delivers a new version without asking the user to
  download it by hand. [W2]
- On macOS, without a valid and consistent signature the system may not
  recognise two builds as the same program, and can ask the user for
  keychain permission again after every update. [W1]

## 4. A game's budget is time per frame

- Measure a game in milliseconds per frame, not in frames per second. [W7]
- The budget follows from the target: 30 frames a second leaves 33.33 ms a
  frame, and 60 leaves 16.66 ms. [W7]
- During play, one frame over the budget is felt as a hitch. Menus and
  loading screens may go over. [W7]
- The target is the owner's choice. Write it down as their choice, and
  check the budget on the slowest machine the game must run on. [mechanics]

## 5. Building and exporting a game

- Exporting a game needs the engine's export templates installed. [W5]
- Write down the engine version the game is built with, so a later build
  uses the same one. [mechanics]
- Exporting can be run from the command line, which lets a release be built
  the same way every time. [W5]
- The engine keeps export passwords and encryption keys in a file of their
  own, which should not be committed or shared. Treat that file as a secret. [W5]
- In the engine's versions 3.x and 4.0 the main export settings file may
  hold credentials too, so treat it as a secret in those versions. [W6]
- Leave the engine's cache folder out of version control, and set up a
  store for large files before the first commit. [W6]

## 6. What still applies

- The floor in `right-sizing.md` holds for every system: version control
  with a copy elsewhere, a way to rebuild, and checks that run. [mechanics]
- Confirmed facts, decision records, the product brief, the quality ladder,
  the project memory and the map are used as for any other system. [mechanics]
