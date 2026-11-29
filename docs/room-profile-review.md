# Reference-room profile review

Reviewed on 2026-11-29 from the current public source files in Spatial-Lab, Roomtone, linux-theater-dsp, and Film II. This is a source review, not a live measurement session.

## What is sufficiently established for early spatial design

Spatial-Lab's `spatial_lab/layouts/author-5.1.2.yml` documents seven listener-centred 3D direction vectors. Its header says they were copied from Omniphony's `current_layout` and describes them as measured directions. Film II's `timeline.py` contains the same seven vectors, with the same coordinate convention:

- x points right;
- y points towards the screen;
- z points up;
- origin is the listening position.

The vectors are stored in `films/film3/rig/reference-room-profile.json`. They are suitable as the starting geometry for proxy VBAP trajectories, subject to the live channel check below.

## Three different channel orders — do not conflate them

The reference sources describe three layers:

1. **Film2's spatial bus:** `FL, FR, TFL, TFR, C, SL, SR, LFE`. The first seven are VBAP directions; LFE is a separate channel.
2. **Film2's encoded eight-channel file order:** `FL, FR, C, LFE, TFL, TFR, SL, SR`.
3. **The USB interface's physical output ports:** `FL, FR, RL, RR, FC, LFE, SL, SR`.

The two front-height speaker feeds occupy physical interface ports 2 and 3, which are named `RL` and `RR` by the 7.1 USB interface. Those names describe the interface's port labels; they do **not** mean the room contains rear speakers. The centre speaker's physical port suffix is `FC`, while Film2 calls the same logical speaker `C`.

The reference profile contains the expected file-to-physical-port correspondence. It is a map to validate, not a claim that playback has been re-tested after every recent software change.

## Do not use Roomtone's plan-view angles as VBAP geometry

Roomtone's canonical layout schema stores azimuth and elevation for the plan-view display. Its layout documentation explicitly says these values do not change audio processing. Its 5.1.2 preset uses logical names `RL` and `RR` for the two height outputs, whereas Spatial-Lab and Film2 call the same physical loudspeakers `TFL` and `TFR`.

For the 3D panning vectors, use the Spatial-Lab direction vectors, not the Roomtone plan-view angles. Keep the labels connected through the port map instead of pretending all repositories use the same vocabulary.

## Known geometric uncertainty

- Spatial-Lab marks the height-speaker distances (8.5 ft) as provisional.
- It gives the surround distances as rough 3 ft estimates, and notes that the CamillaDSP delay (3.7 ms) and trim (-4.4 dB) suggest nearer 5 ft.
- Room width and depth are listed as 10 ft, but room height and seat-to-back-wall distance are marked provisional.
- Roomtone's documentation says 5.1.2 is the only layout that has run on real hardware. Other layouts are tested in simulation only.

Therefore, do not derive physically accurate source travel times, distance attenuation, air absorption, or Doppler from the profile's estimated distances. For the first Film3 animatic, use directional panning and deliberately stylised distance cues; do not claim metre-accurate propagation. Physical-distance modelling can be added after the distances are measured.

## Live output validation is still a gate

Spatial-Lab's README records a channel-linking problem and describes a version 0.1.1 fix that uses the port's index from the stream. The same README says that this fix has **not yet been confirmed on the live rig**. Roomtone's documentation also warns that identify tones and interface/player port behaviour have limits in the available tests.

Before approving an eight-channel Film3 mix:

1. Run the channel-identification signal through the exact player → PipeWire/CamillaDSP → USB-interface chain that will play the film.
2. Confirm that the physical outputs are, in intended spatial order, FL, FR, TFL, TFR, C, LFE, SL, SR.
3. Confirm that the media decoder maps the encoded file channels to those physical outputs as declared in the reference profile.
4. Confirm whether playback passes through CamillaDSP, and ensure that EQ, delay, trims, and bass management are not applied both in the film and in the playback chain.
5. Save the confirmed result and the software versions as a new, dated approved room profile. Do not silently overwrite this reference snapshot.

The test tones should begin at a low level and follow the safety guidance in the Roomtone and Spatial-Lab documentation.

## Calibration is not a mastering target

Roomtone reports that its five-position autocal run of 2026-10-28 ended in FAIL, was force-applied for delay changes, and had no subsequent measurement to verify the result. Its documentation is appropriately explicit that its thresholds and applied changes are not yet externally validated.

Film3 should not infer that the current playback calibration is perfect, and it should not bake Roomtone/CamillaDSP correction into the film's own mix. The clean authored multichannel master and the room's playback correction are separate layers.
