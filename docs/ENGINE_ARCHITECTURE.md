# R5 Baseline Engine Architecture

- Canvas logical scene: 941 × 1672.
- Fixed scene background is rendered once per frame.
- Stationery group performs the initial -3.6° → 0° settle; camera is not rotated.
- Envelope body and inner mouth are rendered before the invitation.
- Flap front/back are projected around a top hinge.
- Full rectangular invitation card is drawn behind the V-shaped front pocket.
- Front pocket is rendered after card to provide physical occlusion.
- One independent DZ seal follows an attached → release → landing path.
- Foreground botanical overlay is drawn after the envelope and is not transformed by the stationery settle.
- Camera push-in occurs only during the final beat.

The implementation is a baseline, not a mandate to retain Canvas 2D if a better architecture materially improves visual fidelity.
