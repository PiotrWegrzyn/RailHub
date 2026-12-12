# To do

Work the player agreed on and that waits for a session to take it.

- Improve the drawings of the trains.
- Improve the look of the menu.
- An AI assistant the player can talk to about the game: it reads the rules and the game's code,
  asks the running game for its state through tools and tells the player what they do wrong. The
  web build would reach the model through a small proxy on Cloud Run with a daily limit and a
  budget kill switch.
- Think through maglev trains: whether and when they come, what they need and how they fit the
  rules.
- Draw the buildings in the game with shaders instead of baking them into sprite sheets, so a
  change to the art shows without rebuilding the sheets.
