Your crew, cut out of your own character art.

  <id>.png        the full figure shown in the office (manager, strategist, researcher, hookwriter,
                  scriptwriter, visual, audio, editor, reviewer, lover, webdev)
  faces/<id>.jpg  the small face in the crew panel

To redraw someone: replace their .png with a new cut-out (transparent background, feet at the bottom).

To use a real 3D model for someone (for example a GLB made with Higgsfield image-to-3D or meshy.ai):
  1. put the file here, e.g. chibis/lover.glb
  2. list it in models.json:  { "lover": "lover.glb" }
  3. refresh the office. It is scaled to the same height and stands on the floor.
     If the model has animations named "walk" and "idle", they play automatically.
