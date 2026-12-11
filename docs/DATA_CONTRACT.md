# Replay data contract

Schema v1.0.0. Each experiment stores one `replay.json` and small API manifest/summary documents. Times are seconds, forces N, positions metres, joints radians, quaternion source wxyz. The manifest keeps run_id, episode, actual_commit, joint_order, original source paths/SHA256, terminal outcome and actual stage/event bookmarks.

- timeline: actual 60Hz final substep table; scoring columns remain offline truth.
- joints: reset sample at time=0, then actual joint_pos/vel and separately retained target. Joint indices map exclusively by name.
- objects: independent peg/socket world poses; reset objects at t=0.
- contact: original 120Hz pair tensors, configured/valid/freshness metadata, raw physical and producer input.
- points: original 120Hz normal/friction point arrays and named opposing bodies, peg COM and native velocity, known gravity, actual socket/hand contact forces. Acceleration is the explicitly labelled finite difference of recorded native velocity.
- events: causal produced records with first-satisfied/confirmation timestamps and tri-state values. No geometry truth is supplied to the producer.
- consumers: original receipts plus `action_time_s=(action_control_step-1)/60`, and scalar `gate` derived from input_valid. This additional indexing field does not alter recorded actions.
- summary: actual existing analysis_summary entry. Support means use all 240 hold samples, not only the second substep.
- harness: original aligned PR14 playback decision receipts; actual execution type retained.

At time t all numeric contact queries choose the greatest acquisition time ≤t. Only 3D pose animation interpolates between actual samples. Null stays null; unconfigured slots use —; missing zero-padding never becomes physical no-contact evidence. Failure freezes at actual terminal. Team sources lacking joints use their own video and no borrowed movement.

Import validations reject duplicate steps, backward time, multiple episodes, nonfinite JSON/trajectory values, incorrect joint count, contact/control misalignment and terminal count mismatch. Source files are opened read-only and their identity is recorded. Existing reports retain their historical scientific limitations.

Live Instrumentation derives causal 120 Hz series from `contact`, joining only completed control/event/point records. Right/left pair instruments explicitly label the distal sensor scope; the independently selectable full-hand point-load sum retains proximal collisions without allocating them to finger channels. E3 faults apply to delivered sensor channels; raw point physics remains available as a separate channel. Derived series retain value=null for INVALID/STALE, last valid position for the gray needle, and causal prefix maxima. Float32 age comparison uses a 10 ns tolerance at 0.1 s to preserve the recorded freshness boundary. No measurement interpolation is used.

Window extrema/mean exclude invalid samples. Peak is maximum signed valid value from the start or user reset reference through playbackTime. Rewind recomputes window and peak from recorded history. Explicit Full Trace and expanded history retain the complete recorded experiment for analysis. Display ranges, threshold visibility, channel substitutions and layout changes affect only the UI. Signed insertion depth includes negative approach values, so the initial display range is −60…60 mm. Signed axial force uses a symmetric zero-centered range. None of these ranges changes scoring or source data.

Version 1.1 adds `rl_records` to a residual run payload. Each record identifies run/episode, source physics/control/time, action control/time, 17-dimensional Actor observation, force slice [12:15], actual forward invocation, raw/gated actions, offset, seven joint corrections, independent sample_valid/sample_fresh/episode_matches/update permission, and subsequent physical response acquisition time. Total socket-on-peg force is retained separately from normal and friction resultants. No new validity dimensions are appended to the Actor. Missing delivered data is null even when the unchanged Actor encodes it as zero padding. Actor-input gauges use independent validity metadata and hold the last valid needle.

`reports/phase_analysis.json` contains paper/engineering parameter metadata, one summary per method/source/run, and `runs[run_id].frames` at original 120 Hz timestamps. Frames include separate normal/friction/total torque vectors and magnitudes for hand/socket, validity, original event results, paper CV/labels, causal online output, and explicitly offline motion-assisted output. The complete offline phase annotation is available for analysis; causal and fused timeline rows truncate at playbackTime. Source controller labels remain reference labels, never detector inputs. Motion-assisted input is not delivered to the Actor.

The physical response of action k is plotted at `response_time_s`, not its earlier action time. Current Contact-to-Action nodes show a pending response until its actual acquisition time. Residual source records use the previous completed physics step, including valid zero; source checks reject old episodes and future steps. Source data, control engine and success criteria remain unchanged.
