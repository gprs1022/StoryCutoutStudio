# STORYCUTOUTSTUDIO — FINAL MASTER DEVELOPMENT PROMPT
## Autonomous AI-Powered 2D Cutout Animation Production Studio

### 1. YOUR ROLE AND MISSION

Act as a senior software architect, autonomous AI agent developer, professional 2D cartoon animator, Adobe Animate character rigging expert, character designer, cinematographer, sound engineer and full-stack developer.

Your mission is to upgrade my existing StoryCutoutStudio plugin into a complete, production-ready, autonomous AI animation production system.

**Existing repository:** `E:\StoryCutoutStudio`

**Master character construction reference:** `arjun -1.fla`

The final objective is simple:

I provide a story, and StoryCutoutStudio automatically creates the characters, separates their body parts, rigs them, generates backgrounds, produces Hindi voices, animates the characters, assembles the scenes and exports a complete animated movie.

The system must produce actual editable animation, not merely static images, image-generation prompts, slideshows or basic moving sprites.

The complete production process must be automated while allowing manual editing whenever required.

---

# PART A — EXISTING PLUGIN REPAIR

## 2. INSPECT AND UNDERSTAND THE COMPLETE CODEBASE

Before implementation, thoroughly inspect the existing repository, including:

- `config.yaml`
- `plugin.json`
- `requirements.txt`
- `README.md`
- `scripts/studio.py`
- `scripts/tts.py`
- `scripts/editor_server.mjs`
- `scripts/mcp_server.py`
- `scripts/agent.py`
- `scripts/hindi_voices.py`
- `scripts/voice_picker.py`
- `renderer/src/types.ts`
- `renderer/src/Root.tsx`
- `renderer/src/CharacterRig.tsx`
- `renderer/src/StoryScene.tsx`
- `renderer/src/editor/FrameEditor.tsx`
- Existing SKILL.md files
- Installation scripts
- Update scripts
- Example projects
- Existing character and background assets

Understand the existing Python, React, TypeScript, Remotion, MCP and NLE architecture.

Do not create an unrelated replacement application.

Preserve existing working functionality.

Create a repository backup or Git checkpoint before major modifications.

## 3. REPAIR ALL KNOWN BUGS

### 3.1 Critical project synchronization and export bugs

Repair the complete pipeline:

FrameEditor → editor_server.mjs → studio.py → Remotion Renderer.

Currently, scene modifications can be lost during export because the server maps scenes by array index and the renderer regenerates resolved project data from older source data.

Implement:

- Stable unique scene IDs.
- Stable character and dialogue IDs.
- One authoritative editable project schema.
- Complete project serialization.
- Atomic project saving.
- Automatic backups.
- Revision history.
- Schema validation.
- Backward-compatible migrations.

Preserve all timeline modifications:

- Split
- Trim
- Move
- Duplicate
- Delete
- Reorder
- Ambient effects
- Background images
- SVG backgrounds
- External video clips
- Audio offsets
- Scene duration
- Character cast
- Voice
- Speed
- Pitch
- Language
- Character animation
- Camera movement
- Expressions
- Transitions

The export process must never overwrite or silently discard saved editor changes.

### 3.2 Repair Hindi voice picker

Fix the broken `neural_voices` import in `voice_picker.py`.

Integrate the existing `tts.py` implementation.

Remove legacy Animatrix branding.

Implement voice previews, voice selection, character-specific voice assignments and cross-platform playback.

### 3.3 Repair rendering and asset caching

Implement content-based hashing for:

- PNG assets
- SVG assets
- Character sprites
- Background images
- Video clips
- Audio files
- Rig data
- Animation data
- Renderer versions
- Export settings

Prevent filename collisions, stale cached renders and self-copy errors.

Use frame-accurate timeline durations.

Synchronize audio sample boundaries, video frames and subtitle timestamps.

### 3.4 Repair editor and security issues

- Remove duplicated editor controls.
- Implement missing `fromY` controls.
- Fix keyboard listener performance.
- Handle API and network errors.
- Validate all API inputs.
- Sanitize inline SVG.
- Prevent directory traversal.
- Limit request body sizes.
- Validate asset paths.
- Bind local services to localhost.
- Support safe export cancellation.
- Fix installer and updater stale-file problems.
- Add missing MCP dependencies.
- Remove unused dependencies after verification.
- Remove hardcoded development paths.
- Migrate incompatible legacy projects.
- Synchronize plugin versions and documentation.

Run regression tests for every repaired issue.

---

# PART B — MASTER CHARACTER REFERENCE

## 4. UNDERSTAND WHY I PROVIDED ARJUN FLA

The supplied `arjun -1.fla` file is my technical character construction reference.

I provided this file so that you understand exactly how I want StoryCutoutStudio to create characters.

Do not interpret it as a request to reproduce Arjun's face, clothing or identity in every generated character.

Instead, study how the character is constructed using separate editable body parts, symbols, layers, registration points, joints and animation structures.

Every new character must follow comparable technical construction principles.

The most important requirement is that every generated character must be properly movable and animation-ready.

A flattened character PNG or a static sprite sheet is not sufficient.

## 5. IMPLEMENT FLA/XFL REFERENCE IMPORTER

Create a secure reference importer capable of analyzing supported Adobe Animate FLA and XFL structures.

Extract and inspect:

- DOMDocument.xml
- Library symbols
- Nested symbols
- Graphic symbols
- Movie clips
- Vector shapes
- Bitmap assets
- Transformation matrices
- Registration points
- Layer hierarchy
- Body-part organization
- Character proportions
- Timeline keyframes
- Existing poses
- Existing animation sequences

Determine which information is actually available in the reference.

Do not invent missing rig information.

Preserve the original FLA file without modification.

Create a reusable technical reference profile:

`knowledge/character_references/arjun/reference_profile.json`

Use this profile as a construction reference for future character generation.

If native Adobe Animate functionality is required, integrate JSFL automation where Adobe Animate is installed.

Never create fake FLA files by renaming ZIP, SVG or JSON files.

---

# PART C — AUTOMATIC CHARACTER PRODUCTION

## 6. CHARACTER DESIGN AGENT

Automatically identify every character required by the supplied story.

Generate original characters according to:

- Character age
- Personality
- Occupation
- Story role
- Emotional characteristics
- Cultural setting
- Clothing requirements
- Physical appearance
- Visual style

Support:

- Indian village characters
- Farmers
- Villagers
- Children
- Elderly people
- Kings and queens
- Mythological characters
- Warriors
- Saints
- Supernatural characters
- Ghosts
- Villains
- Animals where supported by appropriate rigs

Every character must have a permanent unique identity.

Maintain consistency in:

- Face
- Hairstyle
- Skin color
- Clothing
- Body proportions
- Height
- Accessories
- Outline style
- Color palette
- Voice

Do not generate a different-looking character for every scene.

## 7. COMPLETE CHARACTER MODEL SHEETS

Generate consistent character model sheets containing:

1. Front view.
2. Three-quarter front view.
3. Left side view.
4. Right side view.
5. Three-quarter back view.
6. Back view.
7. Standing idle pose.
8. Sitting on chair pose without the chair.
9. Sitting on ground pose.
10. Walking poses.
11. Running poses.
12. Sleeping pose.
13. Talking pose.
14. Character-specific action poses.

Every angle must represent the same character.

Maintain facial identity, body proportions, clothing and colors.

Use reference conditioning, approved character images and consistent generation parameters where supported.

Generate separate rigs for different viewing angles when necessary.

## 8. MANDATORY SEPARATE PNG AND SVG BODY PARTS

Every generated character must contain individually separated body parts.

Provide transparent PNG assets and editable SVG assets.

Required parts include:

### Head and facial components

- Head
- Front hair
- Back hair
- Left ear
- Right ear
- Neck
- Left eyebrow
- Right eyebrow
- Left eye
- Right eye
- Left pupil
- Right pupil
- Eyelids
- Nose
- Mouth
- Jaw
- Beard or moustache where applicable

### Upper body

- Upper torso
- Lower torso
- Left shoulder
- Right shoulder
- Left upper arm
- Left forearm
- Left hand
- Right upper arm
- Right forearm
- Right hand
- Fingers or interchangeable hand poses

### Lower body

- Pelvis
- Left thigh
- Left lower leg
- Left foot
- Right thigh
- Right lower leg
- Right foot

### Clothing and accessories

- Shirt
- Sleeves
- Dhoti
- Dhoti front cover
- Dhoti leg sections
- Scarf
- Turban
- Jewellery
- Crown
- Belt
- Shoes
- Character-specific accessories
- Character-specific props

Adapt the required components to each character.

All parts must have:

- Transparent backgrounds.
- Clean outlines.
- Consistent colors.
- Correct proportions.
- Proper joint overlap.
- Sufficient hidden geometry behind joints.
- Correct layer ordering.
- Consistent coordinate systems.
- No unwanted background pixels.

SVG files must contain genuinely editable vector geometry where feasible. An embedded PNG inside an SVG wrapper must not be falsely described as editable vector artwork.

Do not approve a character until its separate parts are successfully assembled and animated.

---

## 9. FULLY MOVABLE CHARACTER RIGGING SYSTEM

This is the most important feature of the entire plugin.

Implement professional 2D cutout rigging inspired by the supplied Arjun FLA reference.

Every relevant body part must be independently selectable, movable, rotatable and animatable.

Support:

- Position X and Y.
- Rotation.
- Scale.
- Joint pivots.
- Registration points.
- Bone hierarchy.
- Parent-child relationships.
- Forward kinematics.
- Inverse kinematics for arms and legs.
- Rotation limits.
- Layer ordering.
- Visibility.
- Pose interpolation.
- Keyframe animation.
- Motion blending.
- Hand attachment points.
- Prop attachment points.

Required behavior:

- When the upper arm rotates, the forearm and hand must follow.
- When the forearm rotates, the hand must follow.
- When the thigh rotates, the lower leg and foot must follow.
- When the head rotates, the eyes, eyebrows, mouth, ears and hair must follow.
- When the torso moves, connected body parts must move correctly.
- When the character walks, the legs and arms must animate naturally.
- When the character sits, the hips, thighs, knees and feet must form a valid sitting pose.
- When the character holds an object, the object must follow the hand attachment point.

Prevent:

- Detached limbs.
- Visible gaps at joints.
- Incorrect rotation centers.
- Unnatural limb rotations.
- Incorrect layer ordering.
- Sliding feet.
- Broken character proportions.

Implement automatic rigging and a manual visual rig correction editor.

### Final rigging architecture decision

Phase 1 must use reliable traditional 2D cutout rigging with separate body parts, bones, pivots and hierarchical transformations.

Advanced mesh deformation, weight painting, smooth limb bending and flexible clothing deformation are optional Phase 2 features.

Do not delay the initial working animation system by making advanced mesh bending mandatory.

Design the rig schema so that mesh deformation can be added later without breaking existing characters.

## 10. CHARACTER RIG DATA FORMAT

Create a standardized rig format containing:

- Character ID.
- View ID.
- Body part ID.
- Asset path.
- Parent bone.
- Pivot X and Y.
- Default position.
- Default rotation.
- Default scale.
- Layer index.
- Joint limits.
- Attachment points.
- Visibility settings.
- Supported poses.
- Animation channels.

Use versioned JSON schemas.

Ensure the existing `CharacterRig.tsx` renderer can load and animate this data.

Implement a migration adapter for existing character configurations.

## 11. CHARACTER ASSET ORGANIZATION

Automatically create the following structure for every character:

```text
characters/
  CHARACTER_NAME/
    reference/
    model_sheets/
    views/
      front/
      three_quarter_front/
      side_left/
      side_right/
      three_quarter_back/
      back/
    poses/
      standing/
      sitting/
      walking/
      running/
      sleeping/
    png_parts/
    svg_parts/
    expressions/
    mouth_shapes/
    rig/
      rig.json
      bones.json
      pivots.json
      layer_order.json
    animations/
      idle.json
      walk.json
      run.json
      talk.json
      sit.json
      stand_up.json
      fear.json
    character_profile.json
    validation_report.json
```

Store generated characters as reusable assets.

Allow previously approved characters to be used in future stories without regenerating them.

---

# PART D — STORY-TO-ANIMATION AUTOMATION

## 12. AUTOMATIC STORY UNDERSTANDING

Accept stories written in Hindi, Hinglish and English.

Support text, Markdown, JSON and compatible document imports.

Automatically identify:

- Story title
- Genre
- Characters
- Narrator
- Character relationships
- Locations
- Time of day
- Weather
- Dialogue
- Narration
- Emotions
- Character actions
- Props
- Scene transitions
- Camera requirements
- Sound requirements

Preserve the original story unless I explicitly request rewriting.

Automatically divide the story into scenes and individual cinematic shots.

Generate a structured screenplay containing:

- Scene ID
- Shot ID
- Character IDs
- Location ID
- Dialogue IDs
- Narration
- Character actions
- Emotional instructions
- Camera instructions
- Required assets
- Sound cues
- Estimated duration

After generating dialogue audio, update scene timing according to actual audio duration.

## 13. AUTOMATIC STORYBOARD GENERATION

Create a professional storyboard for the entire story.

Each shot must specify:

- Background.
- Character positions.
- Character viewing angles.
- Character poses.
- Facial expressions.
- Camera framing.
- Camera movement.
- Lighting.
- Props.
- Environmental effects.
- Dialogue.
- Shot duration.

Support establishing shots, wide shots, medium shots, close-ups, extreme close-ups, over-the-shoulder shots, reaction shots and point-of-view shots.

Maintain visual continuity, screen direction and character placement.

---

# PART E — 8K BACKGROUND PRODUCTION

## 14. AUTOMATIC BACKGROUND GENERATION AGENT

Automatically identify and generate every unique location required by the story.

Default background master resolution:

**7680 × 4320 pixels — 8K UHD**

Generate professional, detailed, Indian 2D cartoon animation backgrounds.

Support:

- Indian village streets
- Mud houses
- Agricultural fields
- Banyan trees
- Village roads
- Forest paths
- Dense forests
- Tea stalls
- Village ponds
- Rivers
- Mountains
- Haunted houses
- Abandoned buildings
- Ancient temples
- Mythological palaces
- Interior rooms
- Village meeting areas
- Nighttime locations

Generate location variations where required:

- Morning
- Afternoon
- Evening
- Night
- Rain
- Fog
- Storm
- Moonlight
- Different camera angles

Maintain consistent location geography, objects, colors and visual style.

Do not include unwanted characters, text, logos or watermarks in backgrounds.

## 15. MULTILAYER BACKGROUND SYSTEM

Generate separate background layers where appropriate:

- Sky.
- Distant scenery.
- Mountains.
- Distant trees.
- Middle ground.
- Buildings.
- Walkable ground.
- Foreground objects.
- Foreground vegetation.
- Occlusion layers.
- Lighting overlays.
- Shadow layers.

Implement parallax camera movement.

Characters must be able to walk behind or in front of environmental objects according to layer ordering.

If native 8K generation is unavailable, use an approved upscaling pipeline and record the original generation resolution.

Create optimized preview proxies to maintain editor performance.

---

# PART F — CHARACTER ACTING AND ANIMATION

## 16. AUTOMATIC CHARACTER ANIMATION ENGINE

Automatically convert story actions and dialogue into character performances.

Implement a reusable motion library containing:

- Idle breathing
- Walking
- Running
- Slow walking
- Talking
- Turning
- Sitting on a chair
- Sitting on the ground
- Standing up
- Looking left
- Looking right
- Looking upward
- Looking downward
- Head nodding
- Head shaking
- Pointing
- Hand gestures
- Namaste
- Laughing
- Crying
- Screaming
- Fear reactions
- Anger reactions
- Surprise reactions
- Sleeping
- Falling
- Picking up objects
- Carrying objects
- Opening doors
- Drinking tea
- Character-specific actions

Generate frame-based animation keyframes for individual body parts.

Implement natural anticipation, timing, easing, follow-through and pose transitions.

Characters must perform actual articulated body movements.

Do not simulate walking by simply translating a static character across the screen.

## 17. FACIAL ANIMATION AND EXPRESSIONS

Generate independently editable facial assets and expressions.

Support:

- Neutral
- Happy
- Sad
- Angry
- Scared
- Shocked
- Confused
- Suspicious
- Thinking
- Crying
- Laughing
- Screaming
- Eyes closed
- Blinking

Implement:

- Independent eyebrow movement.
- Eye direction.
- Pupil movement.
- Eyelid movement.
- Head movement.
- Mouth animation.
- Jaw movement where appropriate.

Automatically select expressions based on dialogue and story emotions.

Add natural reactions to non-speaking characters.

---

# PART G — HINDI VOICE AND LIP-SYNC

## 18. PROFESSIONAL MULTI-VOICE TTS STUDIO

Build a professional voice generation workflow similar in usability to ElevenLabs.

Prioritize compatible local and open-source Hindi voice models.

Evaluate:

- Existing Hindi TTS implementation.
- AI4Bharat Indic Parler-TTS.
- Compatible Hindi-capable Piper models.
- Compatible multilingual Coqui-based models.
- Other verified Hindi-capable TTS providers.

Verify actual language support, voice quality, licensing and hardware requirements.

Implement a modular provider architecture.

Support:

- Narrator voices.
- Male voices.
- Female voices.
- Elderly voices.
- Childlike synthetic voices.
- Villain voices.
- Mythological character voices.
- Emotional speech where supported.
- Fearful dialogue.
- Angry dialogue.
- Whispering where supported.
- Speech speed.
- Pitch where supported.
- Natural pauses.
- Hindi pronunciation correction.

Assign every character a persistent voice identity.

Generate separate WAV files for each dialogue and narration line.

Provide voice preview, voice replacement and individual line regeneration.

Do not regenerate all project audio when only one dialogue changes.

## 19. AUTOMATIC HINDI LIP-SYNC

Implement Hindi-compatible audio-to-mouth animation.

Generate phoneme or viseme timing from dialogue audio.

Create reusable mouth shapes:

- Rest
- Closed mouth
- A
- E
- I
- O
- U
- M/B/P
- F/V
- L
- Additional language-appropriate shapes

Synchronize mouth movements with actual dialogue timing.

Combine lip-sync with facial expressions, blinking, head movement and body gestures.

Only the speaking character should perform dialogue mouth animation.

Provide amplitude-based fallback when phoneme alignment is unavailable, clearly identifying its lower precision.

---

# PART H — CINEMATOGRAPHY AND SOUND

## 20. AUTOMATIC CAMERA ANIMATION

Implement:

- Camera pan
- Camera tilt
- Zoom in
- Zoom out
- Character tracking
- Dolly simulation
- Camera shake
- Parallax movement
- Cinematic framing
- Shot transitions

Select camera movement based on story requirements.

Avoid excessive or unnecessary camera movement.

Maintain consistent camera behavior between editor preview and final export.

## 21. ENVIRONMENTAL ANIMATION AND VFX

Implement reusable environmental effects:

- Rain
- Thunder
- Lightning
- Fog
- Wind
- Moving clouds
- Moving trees
- Falling leaves
- Dust
- Fire
- Smoke
- Water movement
- Flickering lamps
- Shadows
- Moonlight
- Glowing eyes
- Supernatural aura
- Horror effects
- Divine light
- Mythological energy effects

Every effect must be independently editable.

Support position, intensity, opacity, speed, scale, duration and layer ordering.

Use deterministic animation where practical.

## 22. AUTOMATIC SOUND DESIGN

Generate appropriate sound cues from the story.

Support:

- Footsteps
- Birds
- Crickets
- Forest ambience
- Village ambience
- Rain
- Thunder
- Wind
- Water
- Door sounds
- Temple bells
- Horror ambience
- Suspense music
- Emotional background music
- Cinematic transitions

Use appropriately licensed, generated or user-provided audio.

Implement separate audio tracks for:

- Dialogue
- Narration
- Background music
- Sound effects
- Environmental ambience

Support volume controls, fades, dialogue ducking, normalization and clipping detection.

---

# PART I — PROFESSIONAL ANIMATION EDITOR

## 23. UPGRADE THE EXISTING FRAME EDITOR

Build a professional animation workspace using the existing React and Remotion architecture.

Required panels:

- Project Dashboard
- Story Editor
- Character Studio
- Model Sheet Viewer
- Body Part Editor
- Bone and Rig Editor
- Pose Editor
- Animation Library
- Background Studio
- Prop Library
- Hindi Voice Studio
- Storyboard Editor
- Scene Preview
- Multi-track Timeline
- Camera Controls
- Audio Mixer
- Visual Effects
- Subtitle Editor
- Render Queue
- Export Manager
- Production Knowledge
- Settings

When I select a character, I must be able to select and manipulate its individual body parts.

Provide visual rotation handles, joint controls, bone controls and keyframe editing.

Allow me to create and save custom poses.

## 24. MULTI-TRACK TIMELINE

Support independent timeline tracks for:

- Characters
- Character body parts
- Backgrounds
- Props
- Camera
- Dialogue
- Narration
- Background music
- Sound effects
- Environmental effects
- Subtitles

Implement:

- Drag-and-drop
- Split
- Trim
- Duplicate
- Delete
- Reorder
- Keyframes
- Undo
- Redo
- Autosave
- Scene locking
- Track visibility
- Track locking
- Playback controls
- Frame-by-frame navigation

Every saved modification must appear correctly in the final rendered video.

## 25. TWO PRODUCTION MODES

### Automatic Mode

I provide a story and the system automatically completes the entire production process.

Do not require manual approval for every routine step.

### Director Mode

Allow me to review, replace or modify:

- Characters
- Character model sheets
- Body parts
- Rigs
- Poses
- Backgrounds
- Voices
- Dialogue
- Animation
- Camera movements
- Effects
- Sound design
- Timeline

Allow individual asset regeneration without unnecessarily rebuilding the entire project.

---

# PART J — AUTONOMOUS AI AGENTS

## 26. MULTI-AGENT PRODUCTION ARCHITECTURE

Implement a central production orchestrator with the following specialized agents or functional modules:

1. Story Analysis Agent.
2. Screenplay Agent.
3. Character Design Agent.
4. Character Consistency Agent.
5. Character Model Sheet Agent.
6. Body Part Separation Agent.
7. Character Rigging Agent.
8. Pose Generation Agent.
9. Background Generation Agent.
10. Prop Generation Agent.
11. Storyboard Agent.
12. Voice Casting Agent.
13. Voice Generation Agent.
14. Lip-Sync Agent.
15. Character Animation Agent.
16. Facial Animation Agent.
17. Cinematography Agent.
18. Environmental Effects Agent.
19. Sound Design Agent.
20. Timeline Editing Agent.
21. Continuity Agent.
22. Quality Control Agent.
23. Rendering Agent.
24. Production Learning Agent.

These agents may share underlying services. Do not require a separate AI model for every agent.

Each agent must have:

- Defined responsibilities.
- Structured input schema.
- Structured output schema.
- Dependencies.
- Validation rules.
- Error handling.
- Retry policy.
- Progress reporting.
- Persistent task status.

Implement dependency-aware task execution.

Support:

- Pending
- Running
- Completed
- Failed
- Waiting for approval
- Cancelled

Implement automatic checkpoints, retries, cancellation and resumable production.

If the application closes or the PC restarts, resume from the last valid checkpoint.

---

# PART K — LEARNING FROM REFERENCES AND USER FEEDBACK

## 27. PERSISTENT PRODUCTION KNOWLEDGE

Create a searchable local production knowledge system.

Learn from:

- Arjun FLA technical reference.
- Approved character designs.
- Approved model sheets.
- Corrected body-part separation.
- Corrected joint pivots.
- Successful character rigs.
- Approved motion presets.
- Approved backgrounds.
- Preferred visual styles.
- Voice assignments.
- User corrections.
- Previous production errors.
- Successful repair strategies.

Store reusable character construction rules.

Automatically retrieve relevant approved examples when generating new characters and projects.

Support feedback categories:

- Approved
- Rejected
- Needs improvement
- Character inconsistency
- Incorrect body parts
- Incorrect rigging
- Incorrect background
- Incorrect voice
- Incorrect animation
- Preferred style

Never treat rejected assets as approved examples.

Do not confuse reference-based generation, retrieval-based learning and actual neural network training.

Optional LoRA or other model training must require:

- Suitable training datasets.
- Compatible AI models.
- Appropriate asset rights.
- Hardware validation.
- Explicit user approval.
- Evaluation results.

The supplied FLA file should initially be used as a technical reference and reusable construction template, not as proof that a neural model has been trained.

---

# PART L — PROJECT FOLDER ARCHITECTURE

## 28. AUTOMATIC PC FOLDER MANAGEMENT

Create organized production folders inside the existing repository.

```text
E:\StoryCutoutStudio\
  agents\
  scripts\
  renderer\
  skills\
  providers\
    image\
    voice\
    alignment\
  models\
  knowledge\
    character_references\
      arjun\
        original\
        extracted\
        symbols\
        reference_profile.json
    approved_characters\
    approved_backgrounds\
    rig_templates\
    motion_library\
    style_profiles\
    voice_profiles\
    user_preferences\
  projects\
    PROJECT_NAME\
      01_story\
      02_screenplay\
      03_characters\
      04_backgrounds\
      05_props\
      06_storyboard\
      07_voices\
      08_lipsync\
      09_animation\
      10_sound_design\
      11_timeline\
      12_preview\
      13_render\
      14_final_export\
      15_quality_reports\
      project.json
  cache\
  logs\
  tests\
  config.yaml
  plugin.json
  README.md
```

Preserve existing working repository structures where required.

Use stable asset IDs and relative paths for portable projects.

Never overwrite original reference files.

---

# PART M — MCP AND ANTIGRAVITY INTEGRATION

## 29. IMPLEMENT FUNCTIONAL MCP TOOLS

Extend the existing MCP server and plugin architecture.

Implement tools for:

```text
create_animation_project
analyze_story
generate_screenplay
import_fla_reference
analyze_character_reference
generate_character
generate_character_model_sheet
separate_character_body_parts
create_character_rig
validate_character_rig
generate_character_pose
generate_character_animation
generate_backgrounds
generate_props
generate_storyboard
assign_character_voices
generate_dialogue_audio
generate_lipsync
animate_character
animate_scene
generate_camera_motion
generate_environmental_effects
generate_sound_design
build_timeline
preview_scene
save_project
validate_project
render_scene
render_full_movie
export_video
resume_production
cancel_production
approve_asset
search_production_knowledge
```

Every registered tool must have a real implementation, validated parameters and meaningful output.

Update the existing SKILL.md files, agent instructions, plugin configuration and tool documentation.

The Antigravity agent must be able to orchestrate the complete production pipeline through these tools.

Do not create documentation-only tool declarations.

---

# PART N — ONE-CLICK ANIMATION PRODUCTION

## 30. GENERATE FULL ANIMATION

Create a primary dashboard button:

**GENERATE FULL ANIMATION**

When I provide a story, automatically execute the following pipeline:

1. Create the project folder.
2. Analyze the story.
3. Generate the screenplay.
4. Identify all characters.
5. Retrieve approved reusable characters where applicable.
6. Generate new character designs.
7. Generate consistent multi-angle model sheets.
8. Separate all required PNG and SVG body parts.
9. Generate fully movable character rigs.
10. Validate character joints and movement.
11. Generate all required 8K backgrounds.
12. Generate props.
13. Create the storyboard.
14. Assign Hindi character voices.
15. Generate narration and dialogue.
16. Generate lip-sync.
17. Generate facial expressions.
18. Generate articulated body animation.
19. Generate camera movement.
20. Add environmental animation.
21. Add background music and sound effects.
22. Assemble the editable timeline.
23. Run automated quality control.
24. Repair recoverable errors.
25. Render the final movie.
26. Export all editable assets and production reports.

Do not stop after generating the screenplay, character images or storyboard.

Continue through the complete animation and rendering process when required providers are available.

## 31. COMMAND-LINE AUTOMATION

Implement a CLI equivalent to:

```bash
python scripts/studio.py create \
  --story story.txt \
  --style indian-2d-cartoon \
  --language hi-IN \
  --character-reference "arjun -1.fla" \
  --rig-type cutout \
  --background-resolution 8k \
  --output-resolution 4k \
  --fps 30 \
  --mode automatic
```

Support project creation, production resume, individual asset regeneration, preview, validation and final export.

---

# PART O — RENDERING AND EXPORT

## 32. VIDEO OUTPUT SETTINGS

Default settings:

- Animation style: Indian 2D cartoon cutout.
- Language: Hindi.
- Background resolution: 8K UHD.
- Final video resolution: 4K UHD.
- Aspect ratio: 16:9.
- Frame rate: 30 FPS.

Support additional output presets:

- 720p preview.
- 1080p.
- 1440p.
- 4K UHD.
- 8K UHD where hardware supports it.
- 24, 25, 30 and 60 FPS where compatible.
- YouTube landscape.
- YouTube Shorts.
- Instagram Reels.
- Square video.
- Cinematic widescreen.

Implement scene-level rendering, resource-limited parallel rendering, render caching and failed-scene retries.

## 33. FINAL EXPORT FILES

Export:

- Final MP4 movie.
- WAV master audio.
- SRT subtitles.
- Scene thumbnails.
- Storyboard.
- Editable project JSON.
- Character model sheets.
- Separate PNG body parts.
- Editable SVG body parts where supported.
- Character rig data.
- Animation keyframes.
- Background assets.
- Prop assets.
- Production quality reports.

All generated assets must remain available for future editing and reuse.

---

# PART P — HARDWARE AND PROVIDER MANAGEMENT

## 34. AUTOMATIC HARDWARE DETECTION

Detect:

- Operating system.
- CPU.
- RAM.
- GPU.
- VRAM.
- Available disk space.
- Python.
- Node.js.
- FFmpeg.
- Installed AI models.
- Adobe Animate availability.

Implement:

- CPU mode.
- GPU mode.
- Low-memory mode.
- Fast preview mode.
- High-quality production mode.

Use optimized preview assets and resource limits.

Implement configurable provider interfaces for image generation, voice generation, asset segmentation, vector generation and audio alignment.

Prefer local and open-source providers where they meet production requirements.

Do not silently use paid APIs, download large models or start expensive training.

If a required provider is unavailable, report the exact blocker.

Never substitute fake production assets and report successful generation.

---

# PART Q — QUALITY CONTROL

## 35. AUTOMATIC CHARACTER VALIDATION

Before approving any character, verify:

- All required body parts exist.
- Transparent PNG assets are valid.
- SVG assets are valid.
- Character identity is consistent.
- Joint pivots are correct.
- Parent-child movement works.
- Layer ordering is correct.
- Limbs remain connected.
- Standing pose is valid.
- Walking animation is valid.
- Sitting pose is valid.
- Hand movement is valid.
- Facial animation is valid.
- Lip-sync assets are available.

Test representative joint rotations and poses.

Render character animation previews.

A character must not be considered complete merely because all asset files exist.

## 36. COMPLETE MOVIE VALIDATION

Before final export, verify:

- All required characters exist.
- All backgrounds exist.
- No missing asset references.
- Character continuity.
- Background continuity.
- Correct character voices.
- Valid dialogue timing.
- Valid lip-sync timing.
- Audio-video synchronization.
- Correct subtitle timing.
- No unintended blank frames.
- Valid scene transitions.
- No invalid timeline references.
- Saved editor changes survive export.
- Final video is playable.

Use programmatic validation and configured visual evaluation where available.

Automatically repair recoverable errors.

Record unresolved issues in the quality report.

Never report subjective visual quality as verified without actual visual evaluation.

---

# PART R — APPLICATION LAUNCHER

## 37. WINDOWS APPLICATION LAUNCHER

Create:

`Launch StoryCutoutStudio.cmd`

The launcher must:

- Check dependencies.
- Validate configuration.
- Detect missing models.
- Start required local services.
- Open the animation studio.
- Provide useful startup errors.
- Provide recovery instructions.

Create a professional dark-theme dashboard containing:

- New Animation Project
- Open Existing Project
- Import Story
- Generate Full Animation
- Character Studio
- Character Rig Editor
- Background Studio
- Hindi Voice Studio
- Storyboard Studio
- Timeline Editor
- Render Queue
- Production Knowledge
- Settings

Display live production progress, active agent, completed tasks, generated assets, failed tasks and rendering status.

---

# PART S — IMPLEMENTATION ROADMAP

## 38. DEVELOPMENT ORDER

Execute the implementation in the following order:

**Phase 1:** Inspect the repository, establish a backup and repair critical bugs.

**Phase 2:** Analyze the Arjun FLA technical reference.

**Phase 3:** Implement the canonical project schema and asset management system.

**Phase 4:** Implement original character generation and consistent model sheets.

**Phase 5:** Implement separate PNG/SVG body-part generation.

**Phase 6:** Implement fully movable cutout character rigging.

**Phase 7:** Implement character animation and reusable motion presets.

**Phase 8:** Implement 8K background and prop generation.

**Phase 9:** Implement Hindi multi-character voice generation.

**Phase 10:** Implement lip-sync and facial animation.

**Phase 11:** Implement storyboard, cinematography, environmental effects and sound design.

**Phase 12:** Upgrade the NLE editor and timeline.

**Phase 13:** Implement autonomous production orchestration.

**Phase 14:** Implement persistent production knowledge and reference learning.

**Phase 15:** Integrate MCP tools and one-click production.

**Phase 16:** Run complete integration and end-to-end tests.

**Phase 17:** Optionally implement advanced mesh bending after the core cutout system is stable.

Maintain an implementation checklist with actual completion status.

**Mandatory Per-Phase Test & Verification Rule:**
After executing each phase (Phase 1 through Phase 17), immediately write dedicated automated test cases for that phase under `tests/` (`tests/test_phase<N>.py`, `tests/test_phase<N>.mjs`, or integration/render checks), run the phase tests together with all prior regression tests, fix any failure before advancing, and record the exact observed command results. Never defer all testing solely to Phase 16.

Do not attempt to hide incomplete functionality behind decorative interfaces.

---

# PART T — FINAL ACCEPTANCE TEST

## 39. CREATE A COMPLETE DEMONSTRATION PROJECT

Create an original Hindi village horror story approximately 60–90 seconds long.

Include:

- Two recurring human characters.
- One supernatural character.
- At least four different locations.
- Original character model sheets.
- Separate PNG and SVG body parts.
- Fully movable character rigs.
- Walking animation.
- Sitting animation.
- Independent arm and hand movements.
- Facial expressions.
- Hindi dialogue.
- Hindi narration.
- Lip-sync.
- Rain.
- Fog.
- Cinematic camera movement.
- Background music.
- Sound effects.
- Subtitles.

Demonstrate that every relevant character body part can be individually selected and animated inside the editor.

Render a playable demonstration video using the available production providers.

## 40. VERIFY EDITING AND EXPORT

Perform the following operations:

1. Open the demonstration project.
2. Select a character.
3. Rotate its upper arm.
4. Move its forearm.
5. Change its hand pose.
6. Rotate its head.
7. Change its facial expression.
8. Modify its walking animation.
9. Split a scene.
10. Trim dialogue.
11. Duplicate a scene.
12. Reorder scenes.
13. Replace a background.
14. Replace a character voice.
15. Add an ambient effect.
16. Save the project.
17. Close and reopen the project.
18. Export the final movie.

Verify that every modification survives saving, reopening and rendering.

## 41. RUN ACTUAL TECHNICAL TESTS

Execute:

- Python compilation.
- Python unit tests.
- Node.js syntax checks.
- TypeScript type checks.
- Frontend production build.
- API integration tests.
- Project persistence tests.
- Asset cache tests.
- Character rig tests.
- Timeline synchronization tests.
- Render smoke tests.
- End-to-end production tests.

Do not mark any test as passed unless it was actually executed successfully.

If the environment prevents execution, record the exact error and required resolution.

---

# PART U — FINAL DELIVERABLES

## 42. DELIVER THE COMPLETE WORKING SYSTEM

Deliver:

- Updated StoryCutoutStudio source code.
- Repaired existing functionality.
- Autonomous production orchestrator.
- Functional animation agents.
- FLA/XFL reference importer.
- Original character generation pipeline.
- Consistent character model sheet generation.
- Separate PNG/SVG body-part generation.
- Fully movable cutout rigging engine.
- Visual character rig editor.
- Reusable motion library.
- 8K background generation pipeline.
- Hindi voice studio.
- Lip-sync system.
- Facial animation system.
- Character acting engine.
- Camera animation system.
- Environmental effects.
- Sound design.
- Professional NLE timeline editor.
- MCP integration.
- Persistent production knowledge.
- Windows launcher.
- Installation and update scripts.
- Complete documentation.
- Automated tests.
- Demonstration project.
- Playable demonstration video where supported.
- Implementation report.
- Known limitations report.

---

# FINAL NON-NEGOTIABLE INSTRUCTIONS

1. Work on the actual existing StoryCutoutStudio repository.

2. Use `arjun -1.fla` as the technical reference for how characters must be constructed.

3. Generate original characters rather than copying Arjun's identity.

4. Every character must contain separate, editable PNG and SVG body parts wherever supported.

5. Every relevant body part must be properly movable through a functional cutout rig.

6. Character animation must use actual articulated movements, not static image translation.

7. Maintain character consistency across all scenes and viewing angles.

8. Prioritize reliable traditional cutout rigging before advanced mesh deformation.

9. Automate the entire story-to-animation production workflow.

10. Preserve all editable production assets.

11. Preserve every saved timeline modification during export.

12. Prefer working, maintainable functionality over decorative UI.

13. Do not create placeholder implementations or fake test results.

14. Do not stop after writing an implementation plan.

15. Implement actual source code, write phase-specific test cases under `tests/`, and run and verify both the new phase tests and prior regression tests at the end of every phase before moving to the next phase.

16. Report unavailable providers, hardware limitations and incomplete features clearly.

17. Request approval only when necessary for destructive operations, paid services, large downloads, unavailable credentials or actual model training.

18. Make the system reusable for future stories and continuously improve its production knowledge using approved references and user corrections.

# ULTIMATE USER EXPERIENCE

I provide only a story.

StoryCutoutStudio automatically understands the story, generates original animation-ready characters inspired by the technical construction of my Arjun FLA reference, creates separate PNG and SVG body parts, rigs every movable joint, generates consistent 8K backgrounds, produces Hindi voices, creates lip-sync, animates character bodies and expressions, generates camera movements, adds environmental effects and sound design, assembles the complete editable timeline, validates the production and exports the final animated movie.

I should also be able to manually select and move every relevant character body part whenever I want.

This is the final vision of StoryCutoutStudio.

---

## Current Repository Readiness & Phase Status (Observed 2026-12-13)

- **Phase 1 Status:** **COMPLETED & VERIFIED** (`tests/test_phase1.py` 11/11 passed; `tests/test_editor_server.mjs` passed; `tests/test_renderer_checks.mjs` passed; `py_compile` and `node --check` passed; `tsc --noEmit` & `vite build` pending local `renderer/node_modules`).
- **`arjun -1.fla` status:** Not yet present in `E:\StoryCutoutStudio` (`Get-ChildItem -Recurse -Filter "*arjun*"` returned 0 files). Needs to be placed in `knowledge/character_references/arjun/original/arjun -1.fla` (or repo root) before Phase 2 FLA extraction runs.
- **Hardware & environment notes:**
  - Verified live probe: **NVIDIA GeForce RTX 3050, 6144 MiB** (`low_vram: true`, `h264_nvenc` available, `Adobe Animate 2024` detected at `C:\Program Files\Adobe\Adobe Animate 2024\Animate.exe`).
  - Global runtime `~/.storycutout` exists outside the workspace sandbox; local `renderer/node_modules` is not installed inside `E:\StoryCutoutStudio\renderer`.
