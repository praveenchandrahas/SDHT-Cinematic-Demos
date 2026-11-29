# Production design

## Visual language

### The motif

The recurring form is a curved contour, usually a ring or partial ring. Its identity changes:

1. A faint boundary around a point.
2. A travelling contour.
3. Interference fringes where contours overlap.
4. A stable seam or repeated structure in a material.
5. A topographic or atmospheric boundary in the landscape.
6. A travelling disturbance across the landscape.
7. The original point, revealed as the seed of the whole sequence.

The transition between these states must be visible in shape, motion, material, or lighting—not concealed by a succession of unrelated dissolves.

### Palette and contrast

Begin with deep, controlled blacks and restrained highlights. The first luminous element should be small enough that its appearance matters. As the film grows, add reflected light, texture, atmosphere, and broader tonal ranges rather than merely increasing exposure.

The world should feel tactile and physically coherent: fine particulate detail, layered surfaces, subtle roughness, and atmospheric depth. Avoid the familiar science-fiction defaults of glowing blue wireframes, random particles, and neon grids unless a particular shot has a strong reason to use them.

The landscape is a single designed place, not a travelogue. A dark mineral basin or plain is the current visual direction because it can plausibly inherit the opening's ring structures and offers long sightlines for distance cues. This remains a proposal; the animatic and visual tests may reveal a better environment.

### Camera

Film II's continuous camera journey is not to be repeated. Film III uses three camera modes: near-stillness during the first impulse, controlled traversal as structure emerges, and a held wide composition during the travelling signal. The final movement contracts perspective and scale.

Camera motion should be motivated by changing scale or revealing material continuity. Avoid gratuitous barrel rolls, rapid fly-throughs, and shake used to fake impact.

### Procedural and authored assets

Use Blender procedural geometry, shader networks, particles, volumes, and animation where they produce controllable continuity. Use simulations, photographed textures, scanned assets, or stock footage where they improve the result. Procedural generation is not itself the aesthetic.

Any external asset entering the film needs a source URL, creator, licence, acquisition date, local filename, and checksum recorded in an asset manifest. Do not commit unlicensed stock files or assume that a web preview grants reuse rights.

## Spatial audio grammar

The reference room is a real 5.1.2 system. Film II's current timeline documents seven directional speaker vectors (FL, FR, C, SL, SR, TFL, TFR) plus a separate LFE channel. The eight-channel file order is:

**FL, FR, C, LFE, TFL, TFR, SL, SR**

The panning engine's seven-speaker order is:

**FL, FR, TFL, TFR, C, SL, SR**

The two orders are intentionally different. They must never be interchanged casually. Confirm the current playback mapping with a channel-identification test before approving any mix.

### Direction and motion

- Build paths from the measured speaker directions, not from a generic Dolby layout diagram.
- Compose motion inside the actual speaker hull. A source behind the listener may collapse onto side speakers; do not imply discrete rear localisation that the system cannot provide.
- The height pair is front-height. Use it for plausible elevated sources and vertical ambience, not a fictitious full overhead ring.
- A moving point should not jump between speakers. Interpolate direction and level, and inspect the rendered channel gains or energy vector over time.

### Distance and environment

VBAP can locate a direction; it does not by itself create convincing distance. Distance must also be composed through level, high-frequency attenuation, direct-to-reverberant ratio, transient detail, and arrival timing. Each effect should be chosen for the scene rather than applied as a generic preset.

Reverberation should imply the environment's size and material. Keep early reflections distinct when they communicate a surface or boundary; let later energy become denser and less localisable. Avoid filling every channel with decorrelated noise simply to make the mix sound wide.

### Bass and LFE

Bass is a structural layer, not a spectacle switch. Give the LFE channel deliberate events and controlled envelopes; do not use continuous subsonic content or arbitrary boosts to manufacture scale. Check for room rattles, clipping, excessive sustained energy, and interaction with the system's bass management. Low-frequency content must be evaluated at the seat on the actual rig.

Do not bake the room's calibration EQ, speaker delays, or trims into the film master if those are already applied by the playback chain. The film should provide a clean authored mix; the calibrated system should perform its own correction once.

## Picture and mastering

The current SDHT documentation describes a projector path tone-mapped to a measured peak around 60 nits. Film II's code also experiments with scene-linear EXR and HDR10/SDR encoding. These are useful precedents, but they do not establish Film III's final mastering target.

- Keep a scene-linear image master and define the nits scale explicitly.
- Produce an SDR version appropriate to the actual projector path.
- Produce an HDR10 version only with verified transfer characteristics and metadata; check it through the same playback chain that will be used in the room.
- Do not assume that a correctly tagged HDR10 file will be displayed as intended by the projector.
- Preserve highlight detail and black-level separation in both deliverables. Avoid making critical detail depend on peak luminance unavailable to the real display.
- Validate flash behaviour, frame completeness, frame rate, colour metadata, and audio/video synchronisation after encoding.

Initial production resolution is 1920×1080 at 24 fps. Reconsider only after checking the actual display path and render cost.

## Emotional dynamics

The mix should grow in complexity, not simply in average level. The contrast between the first quiet impulse, the dense middle, the held landscape, and the final contraction is the main dynamic structure. A quieter passage after a large event is not dead time; it is how the audience perceives scale.
