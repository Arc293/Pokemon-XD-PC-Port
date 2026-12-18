Additive Room Example
=====================
A door, a host with a look of his own, and a small room behind the door, added to Agate Village without changing
anything of the town. It is a "place" mod: switch it on in a game that is going (CONTINUE), or off again, and the town is the game's own.

models/host.pkx is NOT in this folder (a person model holds the game's skeleton and animations, so it is made on your own PC):
  python tools/model_convert/gltf_to_pkx.py swap <the model of row 205> <your model.glb> models/host.pkx
(docs/modding/characters-and-models.md). Without it the host keeps the look of the row he copies (the log says so).

Read: docs/modding/rooms.md "Adding to a room of the game", story-objects.md (talk_lua, run_lua), change-data.md "Adding a person row".
